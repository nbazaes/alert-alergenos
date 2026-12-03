package cl.allerscan.offline.pipeline

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import android.content.Context
import kotlinx.serialization.json.Json
import java.io.File
import java.nio.LongBuffer
import kotlin.math.exp
import kotlin.math.roundToInt

/**
 * Clasificador multi-etiqueta BETO ONNX INT8 (28 clases: 14 directos + 14 trazas)
 * ejecutado 100% on-device mediante ONNX Runtime Android.
 */
class BetoOnnxClassifier(
    private val context: Context,
    private val taxonomyMatcher: MinsalTaxonomyMatcher,
) {
    private val json = Json { ignoreUnknownKeys = true }

    @Volatile
    private var initialized = false
    private var ortEnv: OrtEnvironment? = null
    private var ortSession: OrtSession? = null
    private var tokenizer: WordPieceTokenizer? = null
    private var meta: BetoLabelsMeta? = null

    val isAvailable: Boolean
        get() = runCatching {
            val assets = context.assets.list("beto")?.toSet() ?: emptySet()
            "model_int8.onnx" in assets && "labels.json" in assets && "vocab.txt" in assets
        }.getOrDefault(false)

    @Synchronized
    private fun ensureLoaded() {
        if (initialized) return

        val metaJson = context.assets.open("beto/labels.json").bufferedReader().use { it.readText() }
        val loadedMeta = json.decodeFromString(BetoLabelsMeta.serializer(), metaJson)
        val loadedTokenizer = context.assets.open("beto/vocab.txt").use { stream ->
            WordPieceTokenizer.fromStream(stream, maxLength = loadedMeta.maxLength)
        }

        // Copiamos el modelo ONNX una sola vez al cache interno para que OrtSession pueda
        // cargarlo vía mmap sin duplicar 175 MB en heap de Java.
        val modelFile = ensureModelFileOnDisk()
        val env = OrtEnvironment.getEnvironment()
        val sessionOptions = OrtSession.SessionOptions().apply {
            setIntraOpNumThreads(4)
            setOptimizationLevel(OrtSession.SessionOptions.OptLevel.ALL_OPT)
        }
        val session = env.createSession(modelFile.absolutePath, sessionOptions)

        this.meta = loadedMeta
        this.tokenizer = loadedTokenizer
        this.ortEnv = env
        this.ortSession = session
        this.initialized = true
    }

    private fun ensureModelFileOnDisk(): File {
        val targetDir = File(context.filesDir, "beto_models").apply { mkdirs() }
        val targetFile = File(targetDir, "model_int8.onnx")
        val assetFd = context.assets.openFd("beto/model_int8.onnx")
        val expectedLength = assetFd.length
        assetFd.close()

        if (targetFile.exists() && targetFile.length() == expectedLength) {
            return targetFile
        }

        context.assets.open("beto/model_int8.onnx").use { input ->
            targetFile.outputStream().use { output ->
                input.copyTo(output, bufferSize = 64 * 1024)
            }
        }
        return targetFile
    }

    fun classify(
        rawText: String,
        userAllergenCodes: Set<String>,
    ): List<AllergenFinding> {
        ensureLoaded()

        val currentEnv = ortEnv ?: return emptyList()
        val currentSession = ortSession ?: return emptyList()
        val currentTokenizer = tokenizer ?: return emptyList()
        val currentMeta = meta ?: return emptyList()

        val focusedText = extractIngredientsFocus(rawText)
        val encoded = currentTokenizer.encode(focusedText)
        val shape = longArrayOf(1L, currentTokenizer.maxLength.toLong())

        val inputIdsTensor = OnnxTensor.createTensor(currentEnv, LongBuffer.wrap(encoded.inputIds), shape)
        val attentionMaskTensor = OnnxTensor.createTensor(currentEnv, LongBuffer.wrap(encoded.attentionMask), shape)

        val logits: FloatArray = try {
            val inputs = mapOf(
                "input_ids" to inputIdsTensor,
                "attention_mask" to attentionMaskTensor,
            )
            currentSession.run(inputs).use { results ->
                @Suppress("UNCHECKED_CAST")
                val outputArray = results[0].value as Array<FloatArray>
                outputArray[0]
            }
        } finally {
            inputIdsTensor.close()
            attentionMaskTensor.close()
        }

        val (taxFindings, taxNegations) = taxonomyMatcher.analyzeText(rawText, userAllergenCodes)
        val taxByKey = taxFindings.associateBy { it.allergenCode to it.category }
        val negatedCodes = taxNegations.map { it.allergenCode }.toSet()
        val traceCodesFromTax = taxFindings.filter { it.category == "traza" }.map { it.allergenCode }.toSet()
        val normFullText = MinsalTaxonomyMatcher.normalizeText(rawText)
        val nameMap = taxonomyMatcher.allergenNameMap
        val threshold = currentMeta.threshold
        // BETO fue entrenado con pos_weight (~9.9x) para maximizar Recall.
        // Si la taxonomía MINSAL no encontró coincidencia exacta, exigimos alta confianza (>= 0.85)
        // Y presencia de al menos una raíz léxica del alérgeno (evita alucinaciones por ruido OCR,
        // pero conserva detección ante typos reales como "metobisulfito" -> "sulfit").
        val unverifiedThreshold = maxOf(threshold, 0.85)

        val findings = mutableListOf<AllergenFinding>()
        for ((idx, label) in currentMeta.labels.withIndex()) {
            if (idx >= logits.size) break
            val prob = 1.0 / (1.0 + exp(-logits[idx].toDouble()))
            if (prob < threshold) continue

            val parts = label.split(":", limit = 2)
            if (parts.size != 2) continue
            val prefix = parts[0]
            val code = parts[1]
            val nameEs = nameMap[code] ?: continue
            val roundedScore = (prob * 1000.0).roundToInt() / 1000.0

            if (prefix == "trace") {
                val taxMatch = taxByKey[code to "traza"]
                if (taxMatch == null) {
                    if (prob < unverifiedThreshold || code in negatedCodes || !hasLexicalStem(code, normFullText)) {
                        continue
                    }
                }
                findings.add(
                    AllergenFinding(
                        allergenCode = code,
                        allergenNameEs = nameEs,
                        category = "traza",
                        matchedTerm = taxMatch?.matchedTerm ?: "trazas de ${nameEs.lowercase()}",
                        evidenceSnippet = taxMatch?.evidenceSnippet ?: focusedText.take(90),
                        confidence = roundedScore,
                        matchesUserProfile = code in userAllergenCodes,
                        explanationEs = taxMatch?.explanationEs
                            ?: "BETO detectó advertencia de contaminación cruzada ($nameEs).",
                    ),
                )
            } else {
                val taxMatch = taxByKey[code to "derivado_oculto"] ?: taxByKey[code to "directo"]
                // Si la taxonomía clasificó este alérgeno explícitamente como traza (ej. cadena de suministro)
                // y no como ingrediente directo, no sobreescribirlo como directo.
                if (taxMatch == null && code in traceCodesFromTax) continue
                if (taxMatch == null) {
                    if (prob < unverifiedThreshold || code in negatedCodes || !hasLexicalStem(code, normFullText)) {
                        continue
                    }
                }
                val category = taxMatch?.category ?: "directo"
                findings.add(
                    AllergenFinding(
                        allergenCode = code,
                        allergenNameEs = nameEs,
                        category = category,
                        matchedTerm = taxMatch?.matchedTerm ?: nameEs.lowercase(),
                        evidenceSnippet = taxMatch?.evidenceSnippet ?: focusedText.take(90),
                        confidence = roundedScore,
                        matchesUserProfile = code in userAllergenCodes,
                        explanationEs = taxMatch?.explanationEs
                            ?: "BETO detectó presencia de $nameEs en la lista de ingredientes.",
                    ),
                )
            }
        }

        return findings
    }

    companion object {
        private val PURE_NUMBER_LINE = Regex("^[\\d.,%\\s/()-]+$")
        private val NUTRITION_NOISE_HINTS = listOf(
            "informacion nutricional",
            "porciones por envase",
            "porcion",
            "azucares totales",
            "grasa total",
            "grasas saturadas",
            "hidratos",
            "energia",
            "kcal",
            "sodio (mg)",
            "proteinas (g)",
            "disponibles (g)",
        )

        /**
         * Filtra líneas de tabla nutricional y basura OCR corta (< 4 caracteres)
         * para entregar a BETO un texto limpio centrado en los ingredientes y trazas.
         */
        fun extractIngredientsFocus(rawText: String): String {
            val cleanedLines = rawText.lines()
                .map { it.trim() }
                .filter { line ->
                    if (line.length < 4) return@filter false
                    if (PURE_NUMBER_LINE.matches(line)) return@filter false
                    val norm = MinsalTaxonomyMatcher.normalizeText(line)
                    if (NUTRITION_NOISE_HINTS.any { norm.contains(it) }) return@filter false
                    true
                }

            val joined = cleanedLines.joinToString(" ").ifBlank { rawText }
            return joined.take(1200)
        }

        private val ALLERGEN_STEMS: Map<String, List<String>> = mapOf(
            "gluten" to listOf("glut", "trig", "cebad", "centen", "aven", "malt", "espelta", "semol", "seitan", "harina"),
            "leche" to listOf("lech", "lactos", "lacte", "casein", "suero", "queso", "yogur", "mantequill", "crema", "manjar", "nata"),
            "huevo" to listOf("huev", "album", "lisozim", "e1105", "clara", "yema", "mayones", "vitelin", "ovomuc"),
            "mani" to listOf("mani", "cacahu", "arachis"),
            "frutos_secos" to listOf("nuez", "nuec", "almendr", "avellan", "pistach", "macadami", "pecan", "caju", "anacard", "mazapan", "gianduj", "pralin", "frutos secos"),
            "soya" to listOf("soya", "soja", "lecitin", "tofu", "tempeh", "edamam", "tamari", "shoyu", "miso"),
            "pescado" to listOf("pescad", "atun", "salmon", "jurel", "merluz", "sardin", "anchoa", "bacala", "surimi", "kanikama", "dashi"),
            "crustaceos" to listOf("crustac", "camaron", "langost", "jaiba", "cangrej", "centoll", "krill", "marisc", "quitosan", "chitosan"),
            "moluscos" to listOf("molusc", "chorit", "mejillon", "almej", "macha", "ostra", "calamar", "pulpo", "jibia", "ostion"),
            "sulfitos" to listOf("sulfit", "bisulfit", "azufre", "e220", "e221", "e222", "e223", "e224", "e226", "e227", "e228", "sin 22"),
            "sesamo" to listOf("sesam", "ajonjol", "tahin", "halva", "gomasi"),
            "mostaza" to listOf("mostaz", "sinapis", "brassica"),
            "apio" to listOf("apio", "apium", "celeriac"),
            "lupino" to listOf("lupin", "altramuz"),
        )

        fun hasLexicalStem(allergenCode: String, normalizedText: String): Boolean {
            val stems = ALLERGEN_STEMS[allergenCode] ?: return false
            return stems.any { normalizedText.contains(it) }
        }
    }
}

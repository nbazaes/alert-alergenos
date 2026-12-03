package cl.allerscan.offline.pipeline

import android.content.Context
import android.graphics.Bitmap
import android.net.Uri
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/**
 * Orquestador end-to-end 100% offline:
 * ImagePreprocessor -> Guardrail Pre -> ML Kit OCR -> Guardrail Post
 * -> BETO ONNX INT8 + Taxonomía MINSAL -> Semáforo determinista.
 */
class AllerScanPipeline(
    private val context: Context,
    val taxonomyMatcher: MinsalTaxonomyMatcher,
    private val ocrEngine: MlKitOcrEngine = MlKitOcrEngine(),
    private val betoClassifier: BetoOnnxClassifier = BetoOnnxClassifier(context, taxonomyMatcher),
    private val config: GuardrailConfig = GuardrailConfig(),
) {
    suspend fun analyzeUri(
        uri: Uri,
        userAllergenCodes: Set<String>,
        strictTraces: Boolean,
        userSeverities: Map<String, AllergenSeverity> = emptyMap(),
        onStageChanged: (String) -> Unit = {},
    ): PipelineOutput = withContext(Dispatchers.Default) {
        onStageChanged("Preprocesando imagen y evaluando nitidez...")
        val preprocessed = ImagePreprocessor.preprocessUri(context, uri)
        analyzePreprocessed(preprocessed, userAllergenCodes, strictTraces, userSeverities, onStageChanged)
    }

    suspend fun analyzeBitmap(
        bitmap: Bitmap,
        userAllergenCodes: Set<String>,
        strictTraces: Boolean,
        userSeverities: Map<String, AllergenSeverity> = emptyMap(),
        onStageChanged: (String) -> Unit = {},
    ): PipelineOutput = withContext(Dispatchers.Default) {
        onStageChanged("Preprocesando imagen y evaluando nitidez...")
        val preprocessed = ImagePreprocessor.preprocessBitmap(bitmap)
        analyzePreprocessed(preprocessed, userAllergenCodes, strictTraces, userSeverities, onStageChanged)
    }

    private suspend fun analyzePreprocessed(
        preprocessed: PreprocessedImage,
        userAllergenCodes: Set<String>,
        strictTraces: Boolean,
        userSeverities: Map<String, AllergenSeverity>,
        onStageChanged: (String) -> Unit,
    ): PipelineOutput {
        val t0 = System.currentTimeMillis()
        val taxonomyVersion = taxonomyMatcher.taxonomy.taxonomyVersion

        // 1) Guardrail sanitario previo
        val preGuardrail = SanitaryGuardrail.evaluatePreExtraction(preprocessed.metrics, config)
        val enhancedBitmap = preprocessed.bitmap
        if (!preGuardrail.passed || enhancedBitmap == null) {
            return PipelineOutput(
                status = "blocked_low_quality",
                verdict = Verdict.BLOQUEADO,
                guardrail = preGuardrail,
                rawIngredientsText = "",
                findings = emptyList(),
                negationsDetected = emptyList(),
                summaryEs = preGuardrail.blockedReason ?: "Imagen bloqueada por baja calidad.",
                metadata = ScanMetadata(
                    latencyMs = System.currentTimeMillis() - t0,
                    engineUsed = "android-guardrail",
                    taxonomyVersion = taxonomyVersion,
                ),
            )
        }

        // 2) OCR local 100% on-device (ML Kit Text Recognition v2)
        onStageChanged("Leyendo lista de ingredientes (OCR offline)...")
        val ocr = ocrEngine.recognize(enhancedBitmap)

        // 3) Guardrail sanitario posterior
        val postGuardrail = SanitaryGuardrail.evaluatePostExtraction(
            preGuardrail = preGuardrail,
            isReadable = ocr.text.isNotBlank(),
            unreadableReason = if (ocr.text.isBlank()) "No se detectó texto legible en el envase." else null,
            ocrConfidence = ocr.confidence,
            rawText = ocr.text,
            config = config,
        )
        if (!postGuardrail.passed) {
            return PipelineOutput(
                status = "blocked_low_quality",
                verdict = Verdict.BLOQUEADO,
                guardrail = postGuardrail,
                rawIngredientsText = ocr.text,
                findings = emptyList(),
                negationsDetected = emptyList(),
                summaryEs = postGuardrail.blockedReason ?: "Texto bloqueado por baja confianza de lectura.",
                metadata = ScanMetadata(
                    latencyMs = System.currentTimeMillis() - t0,
                    engineUsed = "mlkit-ocr-guardrail",
                    taxonomyVersion = taxonomyVersion,
                ),
            )
        }

        // 4) Clasificación BETO ONNX INT8 + cruce determinista con taxonomía MINSAL
        val engineUsed: String
        val betoFindings: List<AllergenFinding> = if (betoClassifier.isAvailable) {
            onStageChanged("Analizando alérgenos con BETO ONNX (offline)...")
            val result = runCatching { betoClassifier.classify(ocr.text, userAllergenCodes) }
            if (result.isSuccess) {
                engineUsed = "mlkit-ocr + beto-onnx-int8"
                result.getOrDefault(emptyList())
            } else {
                engineUsed = "mlkit-ocr + minsal-taxonomy"
                emptyList()
            }
        } else {
            engineUsed = "mlkit-ocr + minsal-taxonomy"
            emptyList()
        }

        onStageChanged("Cruzando con taxonomía MINSAL (14 alérgenos)...")
        val (mergedFindings, mergedNegations) = taxonomyMatcher.mergeFindings(
            rawText = ocr.text,
            modelFindings = betoFindings,
            userAllergenCodes = userAllergenCodes,
        )

        val (verdict, summaryEs) = computeTrafficLightVerdict(
            findings = mergedFindings,
            userAllergenCodes = userAllergenCodes,
            strictTraces = strictTraces,
            userSeverities = userSeverities,
        )

        return PipelineOutput(
            status = "completed",
            verdict = verdict,
            guardrail = postGuardrail,
            rawIngredientsText = ocr.text,
            findings = mergedFindings,
            negationsDetected = mergedNegations,
            summaryEs = summaryEs,
            metadata = ScanMetadata(
                latencyMs = System.currentTimeMillis() - t0,
                engineUsed = engineUsed,
                taxonomyVersion = taxonomyVersion,
            ),
        )
    }

    companion object {
        /**
         * Semáforo determinista y auditable (idéntico a backend/app/pipeline/orchestrator.py):
         * - ALERGIA (directo o derivado oculto) -> NO_APTO (alerta roja).
         * - INTOLERANCIA solamente (directo o derivado oculto) -> PRECAUCION_TRAZAS (advertencia amarilla).
         * - TRAZA -> PRECAUCION_TRAZAS (o NO_APTO solo si strictTraces=true y la restricción es ALERGIA).
         */
        fun computeTrafficLightVerdict(
            findings: List<AllergenFinding>,
            userAllergenCodes: Set<String>,
            strictTraces: Boolean = false,
            userSeverities: Map<String, AllergenSeverity> = emptyMap(),
        ): Pair<Verdict, String> {
            if (userAllergenCodes.isEmpty()) {
                return if (findings.isNotEmpty()) {
                    val names = findings.map { it.allergenNameEs }.toSortedSet()
                    Verdict.PRECAUCION_TRAZAS to
                        "Aún no has configurado alergias en tu perfil. Se detectaron alérgenos generales en el envase: ${names.joinToString(", ")}."
                } else {
                    Verdict.APTO to
                        "No se detectaron los 14 alérgenos obligatorios MINSAL en la etiqueta (configura tu perfil para alertas personalizadas)."
                }
            }

            fun severityOf(code: String): AllergenSeverity =
                userSeverities[code] ?: AllergenSeverity.ALERGIA

            val matchedDirectOrHidden = findings.filter {
                it.matchesUserProfile && (it.category == "directo" || it.category == "derivado_oculto")
            }
            val matchedAllergyDirect = matchedDirectOrHidden.filter { severityOf(it.allergenCode) == AllergenSeverity.ALERGIA }
            val matchedIntoleranceDirect = matchedDirectOrHidden.filter { severityOf(it.allergenCode) == AllergenSeverity.INTOLERANCIA }
            val matchedTraces = findings.filter {
                it.matchesUserProfile && it.category == "traza"
            }

            if (matchedAllergyDirect.isNotEmpty()) {
                val highlights = matchedAllergyDirect.take(3).map { f ->
                    val prefix = if (f.category == "derivado_oculto") "derivado oculto de " else ""
                    "${f.matchedTerm} ($prefix${f.allergenNameEs})"
                }
                return Verdict.NO_APTO to
                    "NO APTO para tu perfil: se detectó ${highlights.joinToString(", ")}."
            }

            if (matchedIntoleranceDirect.isNotEmpty()) {
                val highlights = matchedIntoleranceDirect.take(3).map { f ->
                    val prefix = if (f.category == "derivado_oculto") "derivado oculto de " else ""
                    "${f.matchedTerm} ($prefix${f.allergenNameEs})"
                }
                return Verdict.PRECAUCION_TRAZAS to
                    "PRECAUCIÓN POR INTOLERANCIA: se detectó ${highlights.joinToString(", ")} (configurado como intolerancia en tu perfil)."
            }

            if (matchedTraces.isNotEmpty()) {
                val traceNames = matchedTraces.map { it.allergenNameEs }.toSortedSet()
                val hasAllergyTrace = matchedTraces.any { severityOf(it.allergenCode) == AllergenSeverity.ALERGIA }
                return if (strictTraces && hasAllergyTrace) {
                    Verdict.NO_APTO to
                        "NO APTO (modo estricto en trazas): la etiqueta advierte posible contaminación cruzada de ${traceNames.joinToString(", ")}."
                } else {
                    Verdict.PRECAUCION_TRAZAS to
                        "PRECAUCIÓN POR TRAZAS: sin ingredientes directos de tu perfil, pero advierte posible contaminación cruzada con ${traceNames.joinToString(", ")}."
                }
            }

            return Verdict.APTO to
                "APTO para tu perfil: no se detectaron ingredientes directos, derivados ocultos ni trazas de tus restricciones configuradas."
        }
    }
}

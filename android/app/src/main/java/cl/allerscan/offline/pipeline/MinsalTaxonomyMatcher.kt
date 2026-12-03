package cl.allerscan.offline.pipeline

import kotlinx.serialization.json.Json
import java.text.Normalizer
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/**
 * Motor determinista sobre la taxonomía curada MINSAL (14 alérgenos obligatorios).
 * Réplica exacta de backend/app/pipeline/taxonomy_matcher.py.
 */
class MinsalTaxonomyMatcher(
    val taxonomy: MinsalTaxonomy,
) {
    private val normalizedTracePhrases: List<String> =
        taxonomy.tracePhrases.map { normalizeText(it) }

    private val normalizedNegationPhrases: List<String> =
        taxonomy.negationPhrases.map { normalizeText(it) }

    val allergenNameMap: Map<String, String> =
        taxonomy.allergens.associate { it.code to it.nameEs }

    val validCodes: Set<String> = allergenNameMap.keys

    fun getCatalog(): List<AllergenCatalogItem> = taxonomy.allergens.map { item ->
        AllergenCatalogItem(
            code = item.code,
            nameEs = item.nameEs,
            descriptionEs = item.descriptionEs,
            exampleDerivatives = item.hiddenDerivatives.take(4).map { it.term },
        )
    }

    fun analyzeText(
        rawText: String,
        userAllergenCodes: Set<String>,
    ): Pair<List<AllergenFinding>, List<NegationDetected>> {
        // Unir saltos de línea simples (\n) en espacios para no partir frases de trazas
        // envueltas en varias líneas (ej. "puede compartir cadena de suministro\ncon lácteos").
        val unfoldedText = SINGLE_NEWLINE_REGEX.replace(rawText, " ")
        val clauses = CLAUSE_SPLIT_REGEX.split(unfoldedText)
            .map { it.trim() }
            .filter { it.isNotEmpty() }
            .ifEmpty {
                if (unfoldedText.trim().isNotEmpty()) listOf(unfoldedText.trim()) else emptyList()
            }

        val findings = mutableListOf<AllergenFinding>()
        val negations = mutableListOf<NegationDetected>()
        val seenFindings = mutableSetOf<Triple<String, String, String>>()
        val seenNegations = mutableSetOf<Pair<String, String>>()

        for (clause in clauses) {
            val normClause = normalizeText(clause)
            val isTraceClause = normalizedTracePhrases.any { normClause.contains(it) }

            for (allergen in taxonomy.allergens) {
                val code = allergen.code
                val nameEs = allergen.nameEs

                // 1) Negación explícita (ej. "libre de gluten"), solo si NO es una cláusula precautoria de trazas
                var negatedHere = false
                if (!isTraceClause) {
                    for (neg in normalizedNegationPhrases) {
                        for (term in allergen.directTerms) {
                            val termNorm = normalizeText(term)
                            val negRegex = Regex(
                                "${Regex.escape(neg)}\\s*(?:de\\s+)?${Regex.escape(termNorm)}(?![a-z0-9])",
                            )
                            val mNeg = negRegex.find(normClause)
                            if (mNeg != null) {
                                negatedHere = true
                                val key = code to mNeg.value
                                if (seenNegations.add(key)) {
                                    negations.add(
                                        NegationDetected(
                                            allergenCode = code,
                                            matchedPhrase = clause.take(100).trim(),
                                        ),
                                    )
                                }
                                break
                            }
                        }
                        if (negatedHere) break
                    }
                }
                if (negatedHere) continue

                // 2) Derivados químicos ocultos (más específicos primero)
                for (deriv in allergen.hiddenDerivatives) {
                    val termNorm = normalizeText(deriv.term)
                    val match = termPattern(termNorm).find(normClause)
                    if (match != null) {
                        val category = if (isTraceClause) "traza" else "derivado_oculto"
                        val key = Triple(code, category, termNorm)
                        if (seenFindings.add(key)) {
                            findings.add(
                                AllergenFinding(
                                    allergenCode = code,
                                    allergenNameEs = nameEs,
                                    category = category,
                                    matchedTerm = deriv.term,
                                    evidenceSnippet = extractSnippet(clause, match.range.first, match.range.last + 1),
                                    confidence = 0.93,
                                    matchesUserProfile = code in userAllergenCodes,
                                    explanationEs = if (category == "traza") {
                                        "Posible contaminación cruzada (${deriv.term}): ${deriv.explanationEs}"
                                    } else {
                                        deriv.explanationEs
                                    },
                                ),
                            )
                        }
                    }
                }

                // 3) Términos directos
                for (term in allergen.directTerms) {
                    val termNorm = normalizeText(term)
                    val match = termPattern(termNorm).find(normClause)
                    if (match != null) {
                        val category = if (isTraceClause) "traza" else "directo"
                        val key = Triple(code, category, termNorm)
                        if (seenFindings.add(key)) {
                            findings.add(
                                AllergenFinding(
                                    allergenCode = code,
                                    allergenNameEs = nameEs,
                                    category = category,
                                    matchedTerm = term,
                                    evidenceSnippet = extractSnippet(clause, match.range.first, match.range.last + 1),
                                    confidence = 0.95,
                                    matchesUserProfile = code in userAllergenCodes,
                                    explanationEs = if (category == "traza") {
                                        "Declaración precautoria de trazas de ${nameEs.lowercase()}."
                                    } else {
                                        "Ingrediente directo identificado en la etiqueta ($nameEs)."
                                    },
                                ),
                            )
                        }
                        break
                    }
                }
            }
        }

        return findings to negations
    }

    fun mergeFindings(
        rawText: String,
        modelFindings: List<AllergenFinding>,
        userAllergenCodes: Set<String>,
    ): Pair<List<AllergenFinding>, List<NegationDetected>> {
        val (taxFindings, taxNegations) = analyzeText(rawText, userAllergenCodes)
        val merged = mutableListOf<AllergenFinding>()
        val seenKeys = mutableSetOf<Triple<String, String, String>>()

        for (item in modelFindings) {
            val code = item.allergenCode.trim().lowercase()
            if (code !in validCodes) continue
            val normTerm = normalizeText(item.matchedTerm)
            val key = Triple(code, item.category, normTerm)
            if (seenKeys.add(key)) {
                merged.add(
                    item.copy(
                        allergenCode = code,
                        allergenNameEs = allergenNameMap[code] ?: item.allergenNameEs,
                        confidence = (item.confidence * 1000.0).roundToInt() / 1000.0,
                        matchesUserProfile = code in userAllergenCodes,
                    ),
                )
            }
        }

        val existingCodeCat = merged.map { it.allergenCode to it.category }.toSet()
        for (tf in taxFindings) {
            val key = Triple(tf.allergenCode, tf.category, normalizeText(tf.matchedTerm))
            if (key in seenKeys) continue
            if ((tf.allergenCode to tf.category) in existingCodeCat && tf.category == "directo") {
                continue
            }
            seenKeys.add(key)
            merged.add(tf)
        }

        val categoryRank = mapOf("directo" to 0, "derivado_oculto" to 1, "traza" to 2)
        merged.sortWith(
            compareBy<AllergenFinding>(
                { if (it.matchesUserProfile) 0 else 1 },
                { categoryRank[it.category] ?: 3 },
                { -it.confidence },
            ),
        )

        return merged to taxNegations
    }

    companion object {
        private val DIACRITICS_REGEX = Regex("\\p{Mn}+")
        private val MULTISPACE_REGEX = Regex("\\s+")
        private val SINGLE_NEWLINE_REGEX = Regex("(?<!\\n)\\r?\\n(?!\\n)")
        private val CLAUSE_SPLIT_REGEX = Regex("(?:\\r?\\n){2,}|[.;]+")

        private val json = Json { ignoreUnknownKeys = true }

        fun fromJsonString(jsonContent: String): MinsalTaxonomyMatcher {
            val parsed = json.decodeFromString(MinsalTaxonomy.serializer(), jsonContent)
            return MinsalTaxonomyMatcher(parsed)
        }

        fun normalizeText(text: String): String {
            val decomposed = Normalizer.normalize(text.lowercase(), Normalizer.Form.NFD)
            val withoutAccents = DIACRITICS_REGEX.replace(decomposed, "")
            return MULTISPACE_REGEX.replace(withoutAccents, " ").trim()
        }

        private fun termPattern(termNorm: String): Regex =
            Regex("(?<![a-z0-9])${Regex.escape(termNorm)}(?![a-z0-9])", RegexOption.IGNORE_CASE)

        private fun extractSnippet(rawText: String, startIdx: Int, endIdx: Int): String {
            val start = max(0, startIdx - 25)
            val end = min(rawText.length, endIdx + 35)
            return rawText.substring(start, end).trim()
        }
    }
}

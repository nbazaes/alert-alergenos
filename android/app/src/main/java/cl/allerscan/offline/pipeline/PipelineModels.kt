package cl.allerscan.offline.pipeline

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
enum class Verdict {
    APTO,
    PRECAUCION_TRAZAS,
    NO_APTO,
    BLOQUEADO,
}

@Serializable
enum class AllergenSeverity {
    ALERGIA,
    INTOLERANCIA,
}

@Serializable
data class ImageQualityMetrics(
    val validImage: Boolean,
    val width: Int,
    val height: Int,
    val sharpnessScore: Double,
    val brightnessMean: Double,
    val contrastStd: Double,
    val errorMessage: String? = null,
)

@Serializable
data class GuardrailConfig(
    val minSharpnessScore: Double = 45.0,
    val minBrightnessMean: Double = 35.0,
    val maxBrightnessMean: Double = 245.0,
    val minImageWidth: Int = 320,
    val minImageHeight: Int = 240,
    val minContrastStd: Double = 12.0,
    val minOcrConfidence: Double = 0.65,
)

@Serializable
data class GuardrailResult(
    val passed: Boolean,
    val width: Int = 0,
    val height: Int = 0,
    val sharpnessScore: Double = 0.0,
    val brightnessMean: Double = 0.0,
    val contrastStd: Double = 0.0,
    val ocrConfidence: Double = 0.0,
    val blockedReason: String? = null,
)

@Serializable
data class AllergenFinding(
    val allergenCode: String,
    val allergenNameEs: String,
    val category: String, // "directo" | "derivado_oculto" | "traza"
    val matchedTerm: String,
    val evidenceSnippet: String,
    val confidence: Double,
    val matchesUserProfile: Boolean,
    val explanationEs: String,
)

@Serializable
data class NegationDetected(
    val allergenCode: String,
    val matchedPhrase: String,
)

@Serializable
data class AllergenCatalogItem(
    val code: String,
    val nameEs: String,
    val descriptionEs: String,
    val exampleDerivatives: List<String>,
)

@Serializable
data class ScanMetadata(
    val latencyMs: Long,
    val engineUsed: String,
    val taxonomyVersion: String,
)

@Serializable
data class PipelineOutput(
    val status: String, // "completed" | "blocked_low_quality"
    val verdict: Verdict,
    val guardrail: GuardrailResult,
    val rawIngredientsText: String,
    val findings: List<AllergenFinding>,
    val negationsDetected: List<NegationDetected>,
    val summaryEs: String,
    val metadata: ScanMetadata,
)

@Serializable
data class HiddenDerivativeDef(
    val term: String,
    @SerialName("explanation_es")
    val explanationEs: String,
)

@Serializable
data class AllergenTaxonomyEntry(
    val code: String,
    @SerialName("name_es")
    val nameEs: String,
    @SerialName("description_es")
    val descriptionEs: String,
    @SerialName("direct_terms")
    val directTerms: List<String> = emptyList(),
    @SerialName("hidden_derivatives")
    val hiddenDerivatives: List<HiddenDerivativeDef> = emptyList(),
)

@Serializable
data class MinsalTaxonomy(
    @SerialName("taxonomy_version")
    val taxonomyVersion: String = "1.0.0",
    @SerialName("trace_phrases")
    val tracePhrases: List<String> = emptyList(),
    @SerialName("negation_phrases")
    val negationPhrases: List<String> = emptyList(),
    val allergens: List<AllergenTaxonomyEntry> = emptyList(),
)

@Serializable
data class BetoLabelsMeta(
    @SerialName("base_model")
    val baseModel: String = "",
    @SerialName("taxonomy_version")
    val taxonomyVersion: String = "1.0.0",
    @SerialName("max_length")
    val maxLength: Int = 256,
    val threshold: Double = 0.5,
    val labels: List<String> = emptyList(),
)

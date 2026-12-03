package cl.allerscan.offline.pipeline

import kotlin.math.roundToInt

/**
 * Guardrail sanitario no negociable (réplica exacta de backend/app/pipeline/guardrail.py).
 * Ante fotos borrosas, oscuras, sobreexpuestas o baja confianza OCR, nunca adivina:
 * bloquea el veredicto y pide repetir la captura.
 */
object SanitaryGuardrail {

    fun evaluatePreExtraction(
        metrics: ImageQualityMetrics,
        config: GuardrailConfig = GuardrailConfig(),
    ): GuardrailResult {
        if (!metrics.validImage) {
            return GuardrailResult(
                passed = false,
                blockedReason = metrics.errorMessage ?: "Imagen inválida o corrupta.",
            )
        }

        val reasons = mutableListOf<String>()
        if (metrics.width < config.minImageWidth || metrics.height < config.minImageHeight) {
            reasons.add(
                "resolución muy baja (${metrics.width}x${metrics.height}px; mínimo ${config.minImageWidth}x${config.minImageHeight}px)",
            )
        }
        if (metrics.sharpnessScore < config.minSharpnessScore) {
            reasons.add(
                "imagen borrosa o desenfocada (nitidez ${"%.1f".format(metrics.sharpnessScore)} < ${"%.1f".format(config.minSharpnessScore)})",
            )
        }
        if (metrics.brightnessMean < config.minBrightnessMean) {
            reasons.add(
                "iluminación insuficiente (brillo ${"%.1f".format(metrics.brightnessMean)} < ${"%.1f".format(config.minBrightnessMean)})",
            )
        } else if (metrics.brightnessMean > config.maxBrightnessMean) {
            reasons.add(
                "exceso de brillo/reflejo que impide leer el texto (brillo ${"%.1f".format(metrics.brightnessMean)} > ${"%.1f".format(config.maxBrightnessMean)})",
            )
        }
        if (metrics.contrastStd < config.minContrastStd) {
            reasons.add("contraste demasiado bajo para distinguir tipografía")
        }

        if (reasons.isNotEmpty()) {
            return GuardrailResult(
                passed = false,
                width = metrics.width,
                height = metrics.height,
                sharpnessScore = metrics.sharpnessScore,
                brightnessMean = metrics.brightnessMean,
                contrastStd = metrics.contrastStd,
                ocrConfidence = 0.0,
                blockedReason = "Por seguridad sanitaria bloqueamos el veredicto: " +
                    reasons.joinToString("; ") +
                    ". Acerca la cámara, evita reflejos y vuelve a fotografiar la lista de ingredientes.",
            )
        }

        return GuardrailResult(
            passed = true,
            width = metrics.width,
            height = metrics.height,
            sharpnessScore = metrics.sharpnessScore,
            brightnessMean = metrics.brightnessMean,
            contrastStd = metrics.contrastStd,
            ocrConfidence = 0.0,
            blockedReason = null,
        )
    }

    fun evaluatePostExtraction(
        preGuardrail: GuardrailResult,
        isReadable: Boolean,
        unreadableReason: String?,
        ocrConfidence: Double,
        rawText: String,
        config: GuardrailConfig = GuardrailConfig(),
    ): GuardrailResult {
        val roundedConf = (ocrConfidence * 1000.0).roundToInt() / 1000.0
        val base = preGuardrail.copy(ocrConfidence = roundedConf)

        if (!isReadable) {
            val reason = unreadableReason ?: "No se detectó una lista de ingredientes legible en la fotografía."
            return base.copy(
                passed = false,
                blockedReason = "Veredicto bloqueado por seguridad sanitaria: $reason Enfoca directamente el bloque de 'Ingredientes' y repite la captura.",
            )
        }

        if (ocrConfidence < config.minOcrConfidence) {
            return base.copy(
                passed = false,
                blockedReason = "Confianza de lectura insuficiente (${(ocrConfidence * 100).toInt()}% < ${(config.minOcrConfidence * 100).toInt()}%). " +
                    "Por seguridad sanitaria no adivinamos ingredientes; toma una nueva foto más nítida.",
            )
        }

        if (rawText.trim().length < 8) {
            return base.copy(
                passed = false,
                blockedReason = "El texto extraído es demasiado corto o está cortado. Asegúrate de capturar la lista completa de ingredientes.",
            )
        }

        return base.copy(passed = true, blockedReason = null)
    }
}

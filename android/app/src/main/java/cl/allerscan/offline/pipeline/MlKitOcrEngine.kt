package cl.allerscan.offline.pipeline

import android.graphics.Bitmap
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import kotlinx.coroutines.tasks.await

data class OcrResult(
    val text: String,
    val confidence: Double,
    val lineCount: Int,
)

/**
 * Motor OCR 100% on-device basado en Google ML Kit Text Recognition v2 (modelo bundled en el APK).
 * Cero llamadas de red.
 */
class MlKitOcrEngine {

    private val recognizer by lazy {
        TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
    }

    suspend fun recognize(bitmap: Bitmap): OcrResult {
        val inputImage = InputImage.fromBitmap(bitmap, 0)
        val visionText = recognizer.process(inputImage).await()

        val lines = mutableListOf<String>()
        var weightedConfSum = 0.0
        var totalWeight = 0.0
        var validConfCount = 0

        for (block in visionText.textBlocks) {
            for (line in block.lines) {
                val cleaned = line.text.trim()
                if (cleaned.isEmpty()) continue
                lines.add(cleaned)

                val conf = line.confidence
                if (conf > 0f) {
                    val weight = cleaned.length.toDouble()
                    weightedConfSum += conf.toDouble() * weight
                    totalWeight += weight
                    validConfCount++
                }
            }
        }

        val fullText = lines.joinToString("\n").trim()
        val avgConfidence = when {
            fullText.isEmpty() -> 0.0
            totalWeight > 0.0 && validConfCount > 0 -> (weightedConfSum / totalWeight).coerceIn(0.0, 1.0)
            // Si el dispositivo no expone confianza por línea pero extrajo texto denso
            fullText.length >= 20 -> 0.82
            else -> 0.60
        }

        return OcrResult(
            text = fullText,
            confidence = avgConfidence,
            lineCount = lines.size,
        )
    }
}

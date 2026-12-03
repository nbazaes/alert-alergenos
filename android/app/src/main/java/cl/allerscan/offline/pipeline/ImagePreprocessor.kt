package cl.allerscan.offline.pipeline

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.Matrix
import android.net.Uri
import androidx.exifinterface.media.ExifInterface
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sqrt

data class PreprocessedImage(
    val bitmap: Bitmap?,
    val metrics: ImageQualityMetrics,
)

/**
 * Preprocesamiento controlado en dispositivo (equivalente a backend/app/pipeline/preprocessor.py):
 * - Decodifica y corrige orientación EXIF.
 * - Redimensiona proporcionalmente a máx. 1800px para mantener baja latencia.
 * - Calcula nitidez (varianza del Laplaciano 3x3), brillo promedio y contraste (desv. estándar).
 * - Aplica estiramiento de contraste suave y ligero realce de bordes solo si sharpness < 600.
 */
object ImagePreprocessor {

    private const val MAX_SIDE_PX = 1800

    fun preprocessUri(context: Context, uri: Uri): PreprocessedImage {
        val rawBitmap = decodeBitmapWithExif(context, uri)
            ?: return PreprocessedImage(
                bitmap = null,
                metrics = ImageQualityMetrics(
                    validImage = false,
                    width = 0,
                    height = 0,
                    sharpnessScore = 0.0,
                    brightnessMean = 0.0,
                    contrastStd = 0.0,
                    errorMessage = "No se pudo decodificar la imagen seleccionada.",
                ),
            )
        return preprocessBitmap(rawBitmap)
    }

    fun preprocessBitmap(input: Bitmap): PreprocessedImage {
        val origW = input.width
        val origH = input.height
        if (origW <= 0 || origH <= 0) {
            return PreprocessedImage(
                bitmap = null,
                metrics = ImageQualityMetrics(
                    validImage = false,
                    width = 0,
                    height = 0,
                    sharpnessScore = 0.0,
                    brightnessMean = 0.0,
                    contrastStd = 0.0,
                    errorMessage = "Imagen vacía o corrupta.",
                ),
            )
        }

        val maxSide = max(origW, origH)
        val workBitmap = if (maxSide > MAX_SIDE_PX) {
            val scale = MAX_SIDE_PX.toFloat() / maxSide.toFloat()
            val targetW = max(1, (origW * scale).roundToInt())
            val targetH = max(1, (origH * scale).roundToInt())
            Bitmap.createScaledBitmap(input, targetW, targetH, true)
        } else {
            input.copy(Bitmap.Config.ARGB_8888, false)
        }

        val w = workBitmap.width
        val h = workBitmap.height
        val pixels = IntArray(w * h)
        workBitmap.getPixels(pixels, 0, w, 0, 0, w, h)

        val gray = IntArray(w * h)
        var sumGray = 0.0
        for (i in pixels.indices) {
            val p = pixels[i]
            val r = (p shr 16) and 0xFF
            val g = (p shr 8) and 0xFF
            val b = p and 0xFF
            val y = ((299 * r + 587 * g + 114 * b) / 1000)
            gray[i] = y
            sumGray += y
        }

        val n = gray.size.toDouble()
        val brightnessMean = sumGray / n

        var sumSqDiff = 0.0
        for (y in gray) {
            val d = y - brightnessMean
            sumSqDiff += d * d
        }
        val contrastStd = sqrt(sumSqDiff / n)

        // Varianza del Laplaciano 3x3 (equivalente a cv2.Laplacian(gray, CV_64F).var())
        val sharpnessScore = computeLaplacianVariance(gray, w, h)

        // Mejora visual controlada: contraste suave y realce de bordes solo si sharpness < 600
        val enhanced = enhanceForOcr(pixels, w, h, applySharpen = sharpnessScore < 600.0)

        return PreprocessedImage(
            bitmap = enhanced,
            metrics = ImageQualityMetrics(
                validImage = true,
                width = origW,
                height = origH,
                sharpnessScore = (sharpnessScore * 100.0).roundToInt() / 100.0,
                brightnessMean = (brightnessMean * 100.0).roundToInt() / 100.0,
                contrastStd = (contrastStd * 100.0).roundToInt() / 100.0,
            ),
        )
    }

    internal fun computeLaplacianVariance(gray: IntArray, w: Int, h: Int): Double {
        if (w < 3 || h < 3) return 0.0
        val count = ((w - 2) * (h - 2)).toDouble()
        var sum = 0.0
        var sumSq = 0.0

        for (y in 1 until h - 1) {
            val rowOffset = y * w
            val prevOffset = (y - 1) * w
            val nextOffset = (y + 1) * w
            for (x in 1 until w - 1) {
                val lap = (
                    gray[prevOffset + x] +
                        gray[nextOffset + x] +
                        gray[rowOffset + x - 1] +
                        gray[rowOffset + x + 1] -
                        4 * gray[rowOffset + x]
                    ).toDouble()
                sum += lap
                sumSq += lap * lap
            }
        }

        val mean = sum / count
        return max(0.0, (sumSq / count) - (mean * mean))
    }

    private fun enhanceForOcr(pixels: IntArray, w: Int, h: Int, applySharpen: Boolean): Bitmap {
        // Estiramiento de contraste percentil 2%..98% en luminancia (suave, sin quemar reflejos)
        val hist = IntArray(256)
        for (p in pixels) {
            val r = (p shr 16) and 0xFF
            val g = (p shr 8) and 0xFF
            val b = p and 0xFF
            val y = (299 * r + 587 * g + 114 * b) / 1000
            hist[y]++
        }
        val total = pixels.size
        val lowTarget = (total * 0.02).toInt()
        val highTarget = (total * 0.98).toInt()

        var acc = 0
        var low = 0
        var high = 255
        for (i in 0..255) {
            acc += hist[i]
            if (acc >= lowTarget) {
                low = i
                break
            }
        }
        acc = 0
        for (i in 0..255) {
            acc += hist[i]
            if (acc >= highTarget) {
                high = i
                break
            }
        }

        val span = max(1, high - low)
        val stretched = IntArray(pixels.size)
        for (i in pixels.indices) {
            val p = pixels[i]
            val r = clampByte(((p shr 16 and 0xFF) - low) * 255 / span)
            val g = clampByte(((p shr 8 and 0xFF) - low) * 255 / span)
            val b = clampByte(((p and 0xFF) - low) * 255 / span)
            stretched[i] = Color.rgb(r, g, b)
        }

        val finalPixels = if (applySharpen && w >= 3 && h >= 3) {
            val out = stretched.copyOf()
            // Unsharp mask ligero 3x3 (factor 0.25)
            for (y in 1 until h - 1) {
                val row = y * w
                for (x in 1 until w - 1) {
                    val idx = row + x
                    val c = stretched[idx]
                    val n1 = stretched[idx - w]
                    val n2 = stretched[idx + w]
                    val n3 = stretched[idx - 1]
                    val n4 = stretched[idx + 1]

                    val r = sharpenChannel(c shr 16 and 0xFF, n1 shr 16 and 0xFF, n2 shr 16 and 0xFF, n3 shr 16 and 0xFF, n4 shr 16 and 0xFF)
                    val g = sharpenChannel(c shr 8 and 0xFF, n1 shr 8 and 0xFF, n2 shr 8 and 0xFF, n3 shr 8 and 0xFF, n4 shr 8 and 0xFF)
                    val b = sharpenChannel(c and 0xFF, n1 and 0xFF, n2 and 0xFF, n3 and 0xFF, n4 and 0xFF)
                    out[idx] = Color.rgb(r, g, b)
                }
            }
            out
        } else {
            stretched
        }

        val result = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
        result.setPixels(finalPixels, 0, w, 0, 0, w, h)
        return result
    }

    private fun sharpenChannel(c: Int, n1: Int, n2: Int, n3: Int, n4: Int): Int {
        val avg = (n1 + n2 + n3 + n4) / 4
        return clampByte(c + (c - avg) / 4)
    }

    private fun clampByte(v: Int): Int = min(255, max(0, v))

    private fun decodeBitmapWithExif(context: Context, uri: Uri): Bitmap? {
        val orientation = context.contentResolver.openInputStream(uri)?.use { stream ->
            runCatching {
                ExifInterface(stream).getAttributeInt(
                    ExifInterface.TAG_ORIENTATION,
                    ExifInterface.ORIENTATION_NORMAL,
                )
            }.getOrDefault(ExifInterface.ORIENTATION_NORMAL)
        } ?: ExifInterface.ORIENTATION_NORMAL

        val boundsOpts = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        context.contentResolver.openInputStream(uri)?.use { stream ->
            BitmapFactory.decodeStream(stream, null, boundsOpts)
        }
        if (boundsOpts.outWidth <= 0 || boundsOpts.outHeight <= 0) return null

        var sampleSize = 1
        while (max(boundsOpts.outWidth, boundsOpts.outHeight) / sampleSize > MAX_SIDE_PX * 2) {
            sampleSize *= 2
        }

        val decodeOpts = BitmapFactory.Options().apply {
            inSampleSize = sampleSize
            inPreferredConfig = Bitmap.Config.ARGB_8888
        }
        val decoded = context.contentResolver.openInputStream(uri)?.use { stream ->
            BitmapFactory.decodeStream(stream, null, decodeOpts)
        } ?: return null

        val degrees = when (orientation) {
            ExifInterface.ORIENTATION_ROTATE_90 -> 90f
            ExifInterface.ORIENTATION_ROTATE_180 -> 180f
            ExifInterface.ORIENTATION_ROTATE_270 -> 270f
            else -> 0f
        }
        if (degrees == 0f) return decoded

        val matrix = Matrix().apply { postRotate(degrees) }
        val rotated = Bitmap.createBitmap(decoded, 0, 0, decoded.width, decoded.height, matrix, true)
        if (rotated !== decoded) decoded.recycle()
        return rotated
    }
}

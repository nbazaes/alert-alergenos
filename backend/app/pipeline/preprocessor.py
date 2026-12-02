from dataclasses import dataclass
import cv2
import numpy as np


@dataclass
class ImageQualityMetrics:
    valid_image: bool
    width: int
    height: int
    sharpness_score: float
    brightness_mean: float
    contrast_std: float
    error_message: str | None = None


def preprocess_image(image_bytes: bytes) -> tuple[bytes | None, ImageQualityMetrics]:
    """
    Preprocesamiento controlado con OpenCV:
    1. Decodifica y valida formato/dimensiones.
    2. Mide nitidez (varianza del Laplaciano), brillo promedio y contraste (desv. estándar).
    3. Mejora contraste local con CLAHE sobre canal L (LAB) y ligero realce de bordes
       para facilitar la lectura de letra diminuta (4-6 pt) en envases curvos.
    """
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return None, ImageQualityMetrics(
            valid_image=False,
            width=0,
            height=0,
            sharpness_score=0.0,
            brightness_mean=0.0,
            contrast_std=0.0,
            error_message="No se pudo decodificar la imagen. Sube un archivo JPG, PNG o WEBP válido.",
        )

    height, width = img.shape[:2]

    # Redimensionar si es excesivamente grande (>1800px) para mantener latencia <10s sin perder nitidez
    max_side = max(width, height)
    work_img = img
    if max_side > 1800:
        scale = 1800.0 / max_side
        work_img = cv2.resize(img, (int(width * scale), int(height * scale)), interpolation=cv2.INTER_AREA)

    gray = cv2.cvtColor(work_img, cv2.COLOR_BGR2GRAY)
    sharpness_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness_mean = float(np.mean(gray))
    contrast_std = float(np.std(gray))

    # Mejora visual controlada: CLAHE suave en luminancia; unsharp mask solo si la foto no viene ya sobre-nítida
    lab = cv2.cvtColor(work_img, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
    l_enhanced = clahe.apply(l_chan)
    enhanced = cv2.cvtColor(cv2.merge((l_enhanced, a_chan, b_chan)), cv2.COLOR_LAB2BGR)

    if sharpness_score < 600.0:
        blurred = cv2.GaussianBlur(enhanced, (0, 0), sigmaX=1.0)
        sharpened = cv2.addWeighted(enhanced, 1.25, blurred, -0.25, 0)
    else:
        sharpened = enhanced

    ok, encoded = cv2.imencode(".jpg", sharpened, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    if not ok:
        return None, ImageQualityMetrics(
            valid_image=False,
            width=width,
            height=height,
            sharpness_score=sharpness_score,
            brightness_mean=brightness_mean,
            contrast_std=contrast_std,
            error_message="Error interno al codificar la imagen preprocesada.",
        )

    return encoded.tobytes(), ImageQualityMetrics(
        valid_image=True,
        width=width,
        height=height,
        sharpness_score=round(sharpness_score, 2),
        brightness_mean=round(brightness_mean, 2),
        contrast_std=round(contrast_std, 2),
    )

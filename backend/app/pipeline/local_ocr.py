from dataclasses import dataclass
from functools import lru_cache

import cv2
import numpy as np


@dataclass
class LocalOCRResult:
    available: bool
    text: str
    confidence: float
    word_count: int
    engine: str = "paddleocr-onnx"
    reason: str | None = None


@lru_cache(maxsize=1)
def _get_rapidocr_engine():
    from rapidocr_onnxruntime import RapidOCR

    # PaddleOCR v4 ONNX: detector DBNet + clasificador de orientación + reconocedor SVTR (CPU)
    return RapidOCR()


def _run_rapidocr_on_array(ocr_engine, img: np.ndarray) -> tuple[str, float, int]:
    result, _ = ocr_engine(img)
    if not result:
        return "", 0.0, 0

    lines: list[str] = []
    confs: list[float] = []
    for item in result:
        if len(item) < 3:
            continue
        text = str(item[1]).strip()
        try:
            score = float(item[2])
        except (TypeError, ValueError):
            continue
        if text and score >= 0.40:
            lines.append(text)
            confs.append(score)

    if not lines:
        return "", 0.0, 0

    full_text = " ".join(lines).translate(str.maketrans("（），。：；", "(),.:;"))
    word_count = len(full_text.split())
    avg_conf = sum(confs) / len(confs)
    return full_text, round(avg_conf, 3), word_count


def extract_text_local_ocr(image_bytes: bytes) -> LocalOCRResult:
    """
    OCR neuronal 100% local basado en PaddleOCR v4 ONNX (rapidocr-onnxruntime).
    Maneja envases curvos, fondos coloreados, sombras y rotación automática de 90°.
    """
    try:
        ocr_engine = _get_rapidocr_engine()
    except Exception as exc:
        return LocalOCRResult(False, "", 0.0, 0, "paddleocr-onnx", f"RapidOCR no disponible: {exc}")

    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return LocalOCRResult(False, "", 0.0, 0, "paddleocr-onnx", "Imagen no decodificable.")

    text, conf, words = _run_rapidocr_on_array(ocr_engine, img)

    # Si una foto de celular vino rotada 90° (texto de lado), probar rotación 90° horario
    if len(text) < 25 or conf < 0.65:
        rot90 = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
        t90, c90, w90 = _run_rapidocr_on_array(ocr_engine, rot90)
        if len(t90) > len(text) and c90 >= conf:
            text, conf, words = t90, c90, w90

    if len(text.strip()) < 20:
        return LocalOCRResult(
            True,
            text,
            0.0,
            words,
            "paddleocr-onnx",
            "Poco texto legible con PaddleOCR ONNX.",
        )

    return LocalOCRResult(
        available=True,
        text=text,
        confidence=conf,
        word_count=words,
        engine="paddleocr-onnx",
        reason=None,
    )

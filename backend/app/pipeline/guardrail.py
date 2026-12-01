from ..config import Settings
from ..schemas import GuardrailResult
from .preprocessor import ImageQualityMetrics


def evaluate_pre_extraction_guardrail(
    metrics: ImageQualityMetrics,
    settings: Settings,
) -> GuardrailResult:
    """
    Guardrail sanitario previo a la inferencia:
    Bloquea imágenes corruptas, demasiado pequeñas, borrosas, muy oscuras o sobreexpuestas.
    """
    if not metrics.valid_image:
        return GuardrailResult(
            passed=False,
            blocked_reason=metrics.error_message or "Imagen inválida o corrupta.",
        )

    reasons: list[str] = []
    if metrics.width < settings.min_image_width or metrics.height < settings.min_image_height:
        reasons.append(
            f"resolución muy baja ({metrics.width}x{metrics.height}px; mínimo {settings.min_image_width}x{settings.min_image_height}px)"
        )
    if metrics.sharpness_score < settings.min_sharpness_score:
        reasons.append(
            f"imagen borrosa o desenfocada (nitidez {metrics.sharpness_score:.1f} < {settings.min_sharpness_score:.1f})"
        )
    if metrics.brightness_mean < settings.min_brightness_mean:
        reasons.append(
            f"iluminación insuficiente (brillo {metrics.brightness_mean:.1f} < {settings.min_brightness_mean:.1f})"
        )
    elif metrics.brightness_mean > settings.max_brightness_mean:
        reasons.append(
            f"exceso de brillo/reflejo que impide leer el texto (brillo {metrics.brightness_mean:.1f} > {settings.max_brightness_mean:.1f})"
        )
    if metrics.contrast_std < 12.0:
        reasons.append("contraste demasiado bajo para distinguir tipografía")

    if reasons:
        return GuardrailResult(
            passed=False,
            width=metrics.width,
            height=metrics.height,
            sharpness_score=metrics.sharpness_score,
            brightness_mean=metrics.brightness_mean,
            contrast_std=metrics.contrast_std,
            ocr_confidence=0.0,
            blocked_reason=(
                "Por seguridad sanitaria bloqueamos el veredicto: "
                + "; ".join(reasons)
                + ". Acerca la cámara, evita reflejos y vuelve a fotografiar la lista de ingredientes."
            ),
        )

    return GuardrailResult(
        passed=True,
        width=metrics.width,
        height=metrics.height,
        sharpness_score=metrics.sharpness_score,
        brightness_mean=metrics.brightness_mean,
        contrast_std=metrics.contrast_std,
        ocr_confidence=0.0,
        blocked_reason=None,
    )


def evaluate_post_extraction_guardrail(
    pre_guardrail: GuardrailResult,
    is_readable: bool,
    unreadable_reason: str | None,
    ocr_confidence: float,
    raw_text: str,
    settings: Settings,
) -> GuardrailResult:
    """
    Guardrail sanitario posterior a la extracción:
    Si el motor de IA reporta etiqueta ilegible/cortada o la confianza es menor al umbral,
    bloquea el veredicto y pide repetir la captura sin adivinar.
    """
    result = pre_guardrail.model_copy(update={"ocr_confidence": round(ocr_confidence, 3)})

    if not is_readable:
        reason = unreadable_reason or "No se detectó una lista de ingredientes legible en la fotografía."
        result.passed = False
        result.blocked_reason = (
            f"Veredicto bloqueado por seguridad sanitaria: {reason} "
            "Enfoca directamente el bloque de 'Ingredientes' y repite la captura."
        )
        return result

    if ocr_confidence < settings.min_ocr_confidence:
        result.passed = False
        result.blocked_reason = (
            f"Confianza de lectura insuficiente ({int(ocr_confidence * 100)}% < "
            f"{int(settings.min_ocr_confidence * 100)}%). "
            "Por seguridad sanitaria no adivinamos ingredientes; toma una nueva foto más nítida."
        )
        return result

    if len((raw_text or "").strip()) < 8:
        result.passed = False
        result.blocked_reason = (
            "El texto extraído es demasiado corto o está cortado. "
            "Asegúrate de capturar la lista completa de ingredientes."
        )
        return result

    return result

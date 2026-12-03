from pathlib import Path
from google import genai
from google.genai import types

from ..config import Settings
from ..schemas import LLMExtractionOutput, LLMFinding, LLMNegation
from .beto_classifier import classify_with_beto_onnx, is_beto_available
from .local_ocr import extract_text_local_ocr
from .prompts import build_allergen_extraction_prompt
from .taxonomy_matcher import analyze_text_with_taxonomy


DEMO_PRESETS: dict[str, str] = {
    "galleta": (
        "Ingredientes: Harina de trigo fortificada, azúcar, aceite vegetal de palma, "
        "lactosuero en polvo, caseinato de sodio, lecitina de soya, sal, extracto de malta. "
        "Puede contener trazas de maní y almendras. Libre de huevo."
    ),
    "trazas": (
        "Ingredientes: Maíz molido, aceite de maravilla alto oleico, sal de mar. "
        "Libre de gluten. Elaborado en líneas que también procesan leche y soya."
    ),
    "apto": (
        "Ingredientes: Agua purificada, pulpa de manzana 40%, pulpa de pera 30%, "
        "ácido ascórbico (vitamina C). Libre de gluten. Sin lactosa."
    ),
    "sulfitos": (
        "Ingredientes: Damascos deshidratados, conservante metabisulfito de sodio (E223), "
        "aceite de girasol. Puede contener trazas de nueces."
    ),
}


def run_ai_extraction(
    enhanced_jpeg_bytes: bytes,
    settings: Settings,
    filename_hint: str = "",
) -> tuple[LLMExtractionOutput, str]:
    """
    Ejecuta el motor de IA configurado:
    - 'gemini': Gemini Flash con Structured Outputs (JSON estricto).
    - 'hybrid': Cascada Nivel 2 (Tesseract local + BETO ONNX + Taxonomía MINSAL).
                Solo llama a Gemini Flash si la confianza OCR local es baja o falta el modelo ONNX.
    - 'demo': Modo respaldo determinista offline (para pruebas o Plan B en defensa).
    """
    mode = (settings.ai_engine_mode or "gemini").strip().lower()

    if mode == "demo":
        return _run_demo_extraction(filename_hint), "demo-offline-taxonomy"

    if mode == "hybrid":
        return _run_hybrid_cascade(enhanced_jpeg_bytes, settings)

    if mode == "gemini":
        if not settings.gemini_api_key or settings.gemini_api_key.startswith("tu_api_key"):
            raise RuntimeError(
                "GEMINI_API_KEY no configurada en .env. Configura tu clave real de Gemini "
                "o cambia AI_ENGINE_MODE=demo en .env para probar en modo respaldo offline."
            )
        return _run_gemini_extraction(enhanced_jpeg_bytes, settings), settings.gemini_model

    raise RuntimeError(f"AI_ENGINE_MODE no soportado: {mode}. Usa 'gemini', 'hybrid' o 'demo'.")


def _is_clean_spanish_ocr(text: str) -> bool:
    """
    Gate de calidad textual para la cascada híbrida:
    Detecta si el OCR local pegó palabras en español sin espacios (ej. 'Contieneglutenmaniyoya')
    o si solo leyó la tabla nutricional sin capturar el bloque de ingredientes.
    """
    tokens = [t.strip(".,;:()[]{}\"'") for t in text.split() if t.strip(".,;:()[]{}\"'")]
    if len(tokens) < 8:
        return False
    glued_tokens = [t for t in tokens if len(t) >= 18 and "/" not in t and "-" not in t]
    if (len(glued_tokens) / len(tokens)) >= 0.08:
        return False
    avg_len = sum(len(t) for t in tokens) / len(tokens)
    if avg_len > 10.5:
        return False
    lower = text.lower()
    anchors = ("ingredient", "contiene", "traza", "puede contener", "elaborado en", "formula", "excipiente")
    return any(a in lower for a in anchors)


def _run_hybrid_cascade(
    enhanced_jpeg_bytes: bytes,
    settings: Settings,
) -> tuple[LLMExtractionOutput, str]:
    """
    Cascada inteligente para minimizar llamadas a Gemini:
    1. Intenta OCR local (PaddleOCR ONNX) + BETO ONNX en CPU.
    2. Si OCR alcanza confianza >= local_ocr_min_confidence, texto >= 20 caracteres
       y pasa el gate de calidad textual (sin palabras pegadas), responde 100% local.
    3. En caso contrario (foto curva/brillo/texto pegado), escala a Gemini Flash.
    """
    beto_dir = Path(settings.beto_model_dir)
    if is_beto_available(beto_dir):
        ocr = extract_text_local_ocr(enhanced_jpeg_bytes)
        clean_ocr = _is_clean_spanish_ocr(ocr.text)
        print(
            f"[Hybrid] OCR local ({ocr.engine}) available={ocr.available} conf={ocr.confidence:.2f} "
            f"words={ocr.word_count} clean={clean_ocr} min_conf={settings.local_ocr_min_confidence:.2f} "
            f"preview={ocr.text[:80]!r}",
            flush=True,
        )
        if (
            ocr.available
            and ocr.confidence >= settings.local_ocr_min_confidence
            and len(ocr.text.strip()) >= 20
            and clean_ocr
        ):
            try:
                beto_out = classify_with_beto_onnx(
                    raw_text=ocr.text,
                    ocr_confidence=ocr.confidence,
                    model_dir=beto_dir,
                )
                return beto_out, f"{ocr.engine} + beto-onnx"
            except Exception as exc:
                print(f"[Hybrid] Error en BETO ONNX ({exc}), escalando a Gemini fallback.")
                pass

    if not settings.gemini_api_key or settings.gemini_api_key.startswith("tu_api_key"):
        raise RuntimeError(
            "Cascada híbrida requirió fallback a Gemini (confianza OCR local insuficiente o falta "
            "ml/artifacts/beto_allergens/model.onnx), pero GEMINI_API_KEY no está configurada."
        )
    return _run_gemini_extraction(enhanced_jpeg_bytes, settings), f"{settings.gemini_model} (fallback)"


def _run_gemini_extraction(
    enhanced_jpeg_bytes: bytes,
    settings: Settings,
) -> LLMExtractionOutput:
    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = build_allergen_extraction_prompt()

    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=[
            types.Part.from_bytes(data=enhanced_jpeg_bytes, mime_type="image/jpeg"),
            prompt,
        ],
        config=types.GenerateContentConfig(
            temperature=0.0,
            response_mime_type="application/json",
            response_schema=LLMExtractionOutput,
        ),
    )

    if response.parsed is not None:
        return response.parsed

    if response.text:
        return LLMExtractionOutput.model_validate_json(response.text)

    return LLMExtractionOutput(
        is_readable_ingredients_label=False,
        unreadable_reason="El motor de visión no devolvió contenido legible.",
        ocr_confidence=0.0,
        raw_ingredients_text="",
        findings=[],
        negations_detected=[],
    )


def _run_demo_extraction(filename_hint: str) -> LLMExtractionOutput:
    hint = (filename_hint or "").lower()
    if "apto" in hint or "jugo" in hint or "manzana" in hint:
        sample_text = DEMO_PRESETS["apto"]
    elif "traza" in hint or "maiz" in hint or "snack" in hint:
        sample_text = DEMO_PRESETS["trazas"]
    elif "sulfito" in hint or "damasco" in hint or "vino" in hint:
        sample_text = DEMO_PRESETS["sulfitos"]
    else:
        sample_text = DEMO_PRESETS["galleta"]

    findings, negations = analyze_text_with_taxonomy(sample_text, user_allergen_codes=set())
    return LLMExtractionOutput(
        is_readable_ingredients_label=True,
        unreadable_reason=None,
        ocr_confidence=0.92,
        raw_ingredients_text=sample_text,
        findings=[
            LLMFinding(
                allergen_code=f.allergen_code,
                category=f.category,
                matched_term=f.matched_term,
                evidence_snippet=f.evidence_snippet,
                confidence=f.confidence,
                explanation_es=f.explanation_es,
            )
            for f in findings
        ],
        negations_detected=[
            LLMNegation(allergen_code=n.allergen_code, matched_phrase=n.matched_phrase)
            for n in negations
        ],
    )

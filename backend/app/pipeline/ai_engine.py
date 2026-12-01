from google import genai
from google.genai import types

from ..config import Settings
from ..schemas import LLMExtractionOutput, LLMFinding, LLMNegation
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
    - 'demo': Modo respaldo determinista offline (para pruebas o Plan B en defensa).
    """
    mode = (settings.ai_engine_mode or "gemini").strip().lower()

    if mode == "demo":
        return _run_demo_extraction(filename_hint), "demo-offline-taxonomy"

    if mode == "gemini":
        if not settings.gemini_api_key or settings.gemini_api_key.startswith("tu_api_key"):
            raise RuntimeError(
                "GEMINI_API_KEY no configurada en .env. Configura tu clave real de Gemini "
                "o cambia AI_ENGINE_MODE=demo en .env para probar en modo respaldo offline."
            )
        return _run_gemini_extraction(enhanced_jpeg_bytes, settings), settings.gemini_model

    raise RuntimeError(f"AI_ENGINE_MODE no soportado: {mode}. Usa 'gemini' o 'demo'.")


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

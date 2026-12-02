from app.config import Settings
from app.pipeline import ai_engine
from app.pipeline.local_ocr import LocalOCRResult
from app.schemas import LLMExtractionOutput, LLMFinding


def test_hybrid_cascade_uses_local_beto_when_ocr_confident(monkeypatch):
    monkeypatch.setattr(ai_engine, "is_beto_available", lambda _dir: True)
    monkeypatch.setattr(
        ai_engine,
        "extract_text_local_ocr",
        lambda _bytes: LocalOCRResult(
            available=True,
            text="Ingredientes: harina de trigo, caseinato de sodio, sal.",
            confidence=0.91,
            word_count=8,
            engine="paddleocr-onnx",
        ),
    )

    called_gemini = {"flag": False}

    def _fake_beto(raw_text, ocr_confidence, model_dir):
        return LLMExtractionOutput(
            is_readable_ingredients_label=True,
            ocr_confidence=ocr_confidence,
            raw_ingredients_text=raw_text,
            findings=[
                LLMFinding(
                    allergen_code="leche",
                    category="derivado_oculto",
                    matched_term="caseinato de sodio",
                    evidence_snippet="caseinato de sodio",
                    confidence=0.94,
                    explanation_es="Derivado de proteína láctea.",
                )
            ],
            negations_detected=[],
        )

    def _fake_gemini(*_args, **_kwargs):
        called_gemini["flag"] = True
        raise AssertionError("Gemini no debería ser llamado cuando OCR local + BETO superan el umbral")

    monkeypatch.setattr(ai_engine, "classify_with_beto_onnx", _fake_beto)
    monkeypatch.setattr(ai_engine, "_run_gemini_extraction", _fake_gemini)

    cfg = Settings(ai_engine_mode="hybrid", local_ocr_min_confidence=0.80, gemini_api_key="dummy")
    out, engine_used = ai_engine.run_ai_extraction(b"fake-jpg", cfg)

    assert engine_used == "paddleocr-onnx + beto-onnx"
    assert called_gemini["flag"] is False
    assert out.findings[0].allergen_code == "leche"


def test_hybrid_cascade_falls_back_to_gemini_on_low_ocr_confidence(monkeypatch):
    monkeypatch.setattr(ai_engine, "is_beto_available", lambda _dir: True)
    monkeypatch.setattr(
        ai_engine,
        "extract_text_local_ocr",
        lambda _bytes: LocalOCRResult(
            available=True,
            text="ingr.. borroso",
            confidence=0.42,
            word_count=2,
        ),
    )

    called_gemini = {"flag": False}

    def _fake_gemini(*_args, **_kwargs):
        called_gemini["flag"] = True
        return LLMExtractionOutput(
            is_readable_ingredients_label=True,
            ocr_confidence=0.95,
            raw_ingredients_text="Ingredientes: leche entera.",
            findings=[],
            negations_detected=[],
        )

    monkeypatch.setattr(ai_engine, "_run_gemini_extraction", _fake_gemini)

    cfg = Settings(
        ai_engine_mode="hybrid",
        local_ocr_min_confidence=0.80,
        gemini_api_key="real-key-mock",
        gemini_model="gemini-2.5-flash",
    )
    _, engine_used = ai_engine.run_ai_extraction(b"fake-jpg", cfg)

    assert called_gemini["flag"] is True
    assert engine_used == "gemini-2.5-flash (fallback)"

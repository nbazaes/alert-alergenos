import cv2
import numpy as np

from app.config import Settings
from app.pipeline.orchestrator import compute_traffic_light_verdict, run_allerscan_pipeline
from app.pipeline.taxonomy_matcher import analyze_text_with_taxonomy, get_valid_allergen_codes


def _make_blurry_image_bytes() -> bytes:
    img = np.full((480, 640, 3), 128, dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def _make_sharp_image_bytes() -> bytes:
    img = np.full((600, 800, 3), 220, dtype=np.uint8)
    lines = [
        "INGREDIENTES: Harina de trigo, azucar,",
        "caseinato de sodio, lactosuero, lecitina",
        "de soya. Puede contener trazas de mani.",
    ]
    for i, text in enumerate(lines):
        cv2.putText(img, text, (30, 120 + i * 70), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (15, 15, 15), 2)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def test_taxonomy_has_14_minsal_allergens():
    codes = get_valid_allergen_codes()
    assert len(codes) == 14
    assert {"gluten", "leche", "huevo", "mani", "frutos_secos", "soya", "sulfitos"}.issubset(codes)


def test_hidden_derivatives_and_negations():
    text = (
        "Ingredientes: Almidón de maíz, caseinato de sodio, extracto de malta. "
        "Libre de huevo. Puede contener trazas de maní."
    )
    findings, negations = analyze_text_with_taxonomy(text, user_allergen_codes={"leche", "mani"})

    codes_and_cats = {(f.allergen_code, f.category) for f in findings}
    assert ("leche", "derivado_oculto") in codes_and_cats
    assert ("gluten", "derivado_oculto") in codes_and_cats
    assert ("mani", "traza") in codes_and_cats
    assert all(f.allergen_code != "huevo" for f in findings)
    assert any(n.allergen_code == "huevo" for n in negations)

    verdict, _ = compute_traffic_light_verdict(findings, user_allergen_codes={"leche", "mani"})
    assert verdict == "NO_APTO"


def test_traces_precaution_vs_strict_mode():
    text = "Ingredientes: Maíz, sal. Libre de gluten. Puede contener trazas de maní."
    findings, _ = analyze_text_with_taxonomy(text, user_allergen_codes={"mani"})

    verdict_normal, _ = compute_traffic_light_verdict(findings, {"mani"}, strict_traces=False)
    verdict_strict, _ = compute_traffic_light_verdict(findings, {"mani"}, strict_traces=True)

    assert verdict_normal == "PRECAUCION_TRAZAS"
    assert verdict_strict == "NO_APTO"


def test_guardrail_blocks_blurry_image():
    cfg = Settings(ai_engine_mode="demo")
    out = run_allerscan_pipeline(
        image_bytes=_make_blurry_image_bytes(),
        user_allergen_codes={"leche"},
        settings=cfg,
    )
    assert out.status == "blocked_low_quality"
    assert out.verdict == "BLOQUEADO"
    assert out.guardrail.passed is False
    assert out.guardrail.blocked_reason is not None


def test_demo_pipeline_passes_sharp_image():
    cfg = Settings(ai_engine_mode="demo")
    out = run_allerscan_pipeline(
        image_bytes=_make_sharp_image_bytes(),
        user_allergen_codes={"leche"},
        filename_hint="galleta.jpg",
        settings=cfg,
    )
    assert out.status == "completed"
    assert out.verdict == "NO_APTO"
    assert out.guardrail.passed is True
    assert out.metadata.latency_ms < 10000


def test_intolerance_returns_caution_and_supply_chain_trace_is_not_direct():
    text = (
        "Ingredientes: agua, avena, sal.\n"
        "No contiene ingredientes lácteos, pero puede compartir cadena de suministro\ncon lácteos."
    )
    findings, _ = analyze_text_with_taxonomy(text, user_allergen_codes={"leche"})
    assert any(f.allergen_code == "leche" and f.category == "traza" for f in findings)
    assert not any(f.allergen_code == "leche" and f.category == "directo" for f in findings)

    v_trace, _ = compute_traffic_light_verdict(
        findings, {"leche"}, strict_traces=False, user_severities={"leche": "alergia"}
    )
    assert v_trace == "PRECAUCION_TRAZAS"

    direct_milk, _ = analyze_text_with_taxonomy("Ingredientes: leche descremada.", user_allergen_codes={"leche"})
    v_intol, summary = compute_traffic_light_verdict(
        direct_milk, {"leche"}, strict_traces=False, user_severities={"leche": "intolerancia"}
    )
    assert v_intol == "PRECAUCION_TRAZAS"
    assert "INTOLERANCIA" in summary

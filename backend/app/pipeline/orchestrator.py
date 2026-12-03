import time
from dataclasses import dataclass

from ..config import Settings, get_settings
from ..schemas import AllergenFinding, GuardrailResult, NegationDetected, ScanMetadata
from .ai_engine import run_ai_extraction
from .guardrail import evaluate_post_extraction_guardrail, evaluate_pre_extraction_guardrail
from .preprocessor import preprocess_image
from .prompts import PROMPT_VERSION
from .taxonomy_matcher import get_taxonomy_version, merge_llm_and_taxonomy_findings


@dataclass
class PipelineOutput:
    status: str  # completed | blocked_low_quality
    verdict: str  # APTO | PRECAUCION_TRAZAS | NO_APTO | BLOQUEADO
    guardrail: GuardrailResult
    raw_ingredients_text: str
    findings: list[AllergenFinding]
    negations_detected: list[NegationDetected]
    summary_es: str
    metadata: ScanMetadata


def compute_traffic_light_verdict(
    findings: list[AllergenFinding],
    user_allergen_codes: set[str],
    strict_traces: bool = False,
    user_severities: dict[str, str] | None = None,
) -> tuple[str, str]:
    """
    Cálculo determinista y auditable del semáforo de seguridad:
    - NO_APTO (rojo): ingrediente directo/oculto marcado como 'alergia' en el perfil
      (o traza de 'alergia' si strict_traces=True).
    - PRECAUCION_TRAZAS (amarillo): ingrediente directo/oculto marcado solo como 'intolerancia',
      o advertencia de trazas sin strict_traces de alergia.
    - APTO (verde): sin hallazgos del perfil configurado.
    """
    if not user_allergen_codes:
        if findings:
            names = sorted({f.allergen_name_es for f in findings})
            return (
                "PRECAUCION_TRAZAS",
                "Aún no has configurado alergias en tu perfil. Se detectaron alérgenos generales en el envase: "
                + ", ".join(names)
                + ".",
            )
        return (
            "APTO",
            "No se detectaron los 14 alérgenos obligatorios MINSAL en la etiqueta (configura tu perfil para alertas personalizadas).",
        )

    sev_map = user_severities or {}

    def _severity(code: str) -> str:
        return (sev_map.get(code) or "alergia").strip().lower()

    matched_direct_or_hidden = [
        f for f in findings if f.matches_user_profile and f.category in ("directo", "derivado_oculto")
    ]
    matched_allergy_direct = [f for f in matched_direct_or_hidden if _severity(f.allergen_code) == "alergia"]
    matched_intolerance_direct = [f for f in matched_direct_or_hidden if _severity(f.allergen_code) == "intolerancia"]
    matched_traces = [
        f for f in findings if f.matches_user_profile and f.category == "traza"
    ]

    if matched_allergy_direct:
        highlights = [
            f"{f.matched_term} ({'derivado oculto de ' if f.category == 'derivado_oculto' else ''}{f.allergen_name_es})"
            for f in matched_allergy_direct[:3]
        ]
        return (
            "NO_APTO",
            "NO APTO para tu perfil: se detectó " + ", ".join(highlights) + ".",
        )

    if matched_intolerance_direct:
        highlights = [
            f"{f.matched_term} ({'derivado oculto de ' if f.category == 'derivado_oculto' else ''}{f.allergen_name_es})"
            for f in matched_intolerance_direct[:3]
        ]
        return (
            "PRECAUCION_TRAZAS",
            "PRECAUCIÓN POR INTOLERANCIA: se detectó "
            + ", ".join(highlights)
            + " (configurado como intolerancia en tu perfil).",
        )

    if matched_traces:
        trace_names = sorted({f.allergen_name_es for f in matched_traces})
        has_allergy_trace = any(_severity(f.allergen_code) == "alergia" for f in matched_traces)
        if strict_traces and has_allergy_trace:
            return (
                "NO_APTO",
                "NO APTO (modo estricto en trazas): la etiqueta advierte posible contaminación cruzada de "
                + ", ".join(trace_names)
                + ".",
            )
        return (
            "PRECAUCION_TRAZAS",
            "PRECAUCIÓN POR TRAZAS: sin ingredientes directos de tu perfil, pero advierte posible contaminación cruzada con "
            + ", ".join(trace_names)
            + ".",
        )

    return (
        "APTO",
        "APTO para tu perfil: no se detectaron ingredientes directos, derivados ocultos ni trazas de tus restricciones configuradas.",
    )


def run_allerscan_pipeline(
    image_bytes: bytes,
    user_allergen_codes: set[str],
    strict_traces: bool = False,
    filename_hint: str = "",
    settings: Settings | None = None,
    user_severities: dict[str, str] | None = None,
) -> PipelineOutput:
    """
    Pipeline controlado end-to-end:
    OpenCV -> Guardrail Pre -> Motor IA (JSON estricto) -> Guardrail Post -> Taxonomía MINSAL -> Semáforo.
    """
    cfg = settings or get_settings()
    t0 = time.perf_counter()
    taxonomy_version = get_taxonomy_version()

    # 1) Preprocesamiento OpenCV
    enhanced_bytes, quality = preprocess_image(image_bytes)
    pre_guardrail = evaluate_pre_extraction_guardrail(quality, cfg)
    if not pre_guardrail.passed or enhanced_bytes is None:
        latency_ms = int((time.perf_counter() - t0) * 1000)
        return PipelineOutput(
            status="blocked_low_quality",
            verdict="BLOQUEADO",
            guardrail=pre_guardrail,
            raw_ingredients_text="",
            findings=[],
            negations_detected=[],
            summary_es=pre_guardrail.blocked_reason or "Imagen bloqueada por baja calidad.",
            metadata=ScanMetadata(
                latency_ms=latency_ms,
                engine_used="opencv-guardrail",
                taxonomy_version=taxonomy_version,
                prompt_version=PROMPT_VERSION,
            ),
        )

    # 2) Extracción estructurada con motor de IA
    llm_output, engine_used = run_ai_extraction(
        enhanced_jpeg_bytes=enhanced_bytes,
        settings=cfg,
        filename_hint=filename_hint,
    )

    # 3) Guardrail posterior (legibilidad + umbral de confianza)
    post_guardrail = evaluate_post_extraction_guardrail(
        pre_guardrail=pre_guardrail,
        is_readable=llm_output.is_readable_ingredients_label,
        unreadable_reason=llm_output.unreadable_reason,
        ocr_confidence=llm_output.ocr_confidence,
        raw_text=llm_output.raw_ingredients_text,
        settings=cfg,
    )
    if not post_guardrail.passed:
        latency_ms = int((time.perf_counter() - t0) * 1000)
        return PipelineOutput(
            status="blocked_low_quality",
            verdict="BLOQUEADO",
            guardrail=post_guardrail,
            raw_ingredients_text=llm_output.raw_ingredients_text,
            findings=[],
            negations_detected=[],
            summary_es=post_guardrail.blocked_reason or "Lectura bloqueada por baja confianza.",
            metadata=ScanMetadata(
                latency_ms=latency_ms,
                engine_used=engine_used,
                taxonomy_version=taxonomy_version,
                prompt_version=PROMPT_VERSION,
            ),
        )

    # 4) Cruce verificable con taxonomía local MINSAL
    findings, negations = merge_llm_and_taxonomy_findings(
        raw_text=llm_output.raw_ingredients_text,
        llm_findings=llm_output.findings,
        llm_negations=llm_output.negations_detected,
        user_allergen_codes=user_allergen_codes,
    )

    # 5) Semáforo determinista
    verdict, summary_es = compute_traffic_light_verdict(
        findings=findings,
        user_allergen_codes=user_allergen_codes,
        strict_traces=strict_traces,
        user_severities=user_severities,
    )

    latency_ms = int((time.perf_counter() - t0) * 1000)
    return PipelineOutput(
        status="completed",
        verdict=verdict,
        guardrail=post_guardrail,
        raw_ingredients_text=llm_output.raw_ingredients_text,
        findings=findings,
        negations_detected=negations,
        summary_es=summary_es,
        metadata=ScanMetadata(
            latency_ms=latency_ms,
            engine_used=engine_used,
            taxonomy_version=taxonomy_version,
            prompt_version=PROMPT_VERSION,
        ),
    )

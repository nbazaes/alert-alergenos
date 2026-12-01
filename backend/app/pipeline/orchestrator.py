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
) -> tuple[str, str]:
    """
    Cálculo determinista y auditable del semáforo de seguridad:
    - NO_APTO: existe al menos un ingrediente directo o derivado oculto del perfil del usuario
      (o una traza si el usuario activó `strict_traces=True`).
    - PRECAUCION_TRAZAS: no hay directos/derivados del perfil, pero sí trazas que coinciden con el perfil.
    - APTO: no se detectaron alérgenos ni trazas del perfil configurado.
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

    matched_direct_or_hidden = [
        f for f in findings if f.matches_user_profile and f.category in ("directo", "derivado_oculto")
    ]
    matched_traces = [
        f for f in findings if f.matches_user_profile and f.category == "traza"
    ]

    if matched_direct_or_hidden:
        highlights = [
            f"{f.matched_term} ({'derivado oculto de ' if f.category == 'derivado_oculto' else ''}{f.allergen_name_es})"
            for f in matched_direct_or_hidden[:3]
        ]
        return (
            "NO_APTO",
            "NO APTO para tu perfil: se detectó " + ", ".join(highlights) + ".",
        )

    if matched_traces:
        trace_names = sorted({f.allergen_name_es for f in matched_traces})
        if strict_traces:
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

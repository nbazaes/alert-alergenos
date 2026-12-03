import json
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import desc
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Scan, ScanFeedback, User, UserRestriction
from ..pipeline.orchestrator import run_allerscan_pipeline
from ..schemas import (
    AllergenFinding,
    GuardrailResult,
    NegationDetected,
    ScanMetadata,
    ScanResultResponse,
)
from ..security import get_current_user

router = APIRouter(prefix="/api/scans", tags=["Escáner e Historial"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


def _scan_model_to_response(scan: Scan, feedback_count: int = 0) -> ScanResultResponse:
    guardrail_data = json.loads(scan.image_quality_json or "{}")
    findings_data = json.loads(scan.detected_findings_json or "[]")
    negations_data = json.loads(scan.negations_json or "[]")

    return ScanResultResponse(
        scan_id=scan.id,
        product_label=scan.product_label,
        status=scan.status,
        verdict=scan.verdict,
        guardrail=GuardrailResult(**guardrail_data) if guardrail_data else GuardrailResult(passed=False),
        raw_ingredients_text=scan.extracted_text,
        findings=[AllergenFinding(**item) for item in findings_data],
        negations_detected=[NegationDetected(**item) for item in negations_data],
        summary_es=scan.summary_es,
        metadata=ScanMetadata(
            latency_ms=scan.latency_ms,
            engine_used=scan.engine_used,
            taxonomy_version=scan.taxonomy_version,
            prompt_version=scan.prompt_version,
        ),
        created_at=scan.created_at,
        feedback_count=feedback_count,
    )


@router.post("/analyze", response_model=ScanResultResponse)
async def analyze_label(
    image: UploadFile = File(...),
    product_label: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if image.content_type and not image.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo debe ser una imagen (JPG, PNG o WEBP).",
        )

    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="La imagen está vacía.")
    if len(image_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="La imagen supera el máximo permitido de 10 MB.",
        )

    restrictions = db.query(UserRestriction).filter(UserRestriction.user_id == current_user.id).all()
    user_allergens = {r.allergen_code for r in restrictions}
    user_severities = {r.allergen_code: r.severity for r in restrictions}

    try:
        output = run_allerscan_pipeline(
            image_bytes=image_bytes,
            user_allergen_codes=user_allergens,
            strict_traces=current_user.strict_traces,
            filename_hint=f"{product_label or ''} {image.filename or ''}",
            user_severities=user_severities,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error procesando la etiqueta: {exc}",
        )

    scan = Scan(
        user_id=current_user.id,
        product_label=(product_label or "").strip()[:140] or None,
        status=output.status,
        verdict=output.verdict,
        blocked_reason=output.guardrail.blocked_reason,
        confidence_score=output.guardrail.ocr_confidence,
        latency_ms=output.metadata.latency_ms,
        image_quality_json=output.guardrail.model_dump_json(),
        extracted_text=output.raw_ingredients_text,
        detected_findings_json=json.dumps([f.model_dump() for f in output.findings], ensure_ascii=False),
        negations_json=json.dumps([n.model_dump() for n in output.negations_detected], ensure_ascii=False),
        summary_es=output.summary_es,
        engine_used=output.metadata.engine_used,
        taxonomy_version=output.metadata.taxonomy_version,
        prompt_version=output.metadata.prompt_version,
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)

    return _scan_model_to_response(scan, feedback_count=0)


@router.get("/history", response_model=list[ScanResultResponse])
def get_scan_history(
    limit: int = 30,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    safe_limit = max(1, min(limit, 100))
    scans = (
        db.query(Scan)
        .filter(Scan.user_id == current_user.id)
        .order_by(desc(Scan.created_at))
        .limit(safe_limit)
        .all()
    )

    results: list[ScanResultResponse] = []
    for s in scans:
        fb_count = db.query(ScanFeedback).filter(ScanFeedback.scan_id == s.id).count()
        results.append(_scan_model_to_response(s, feedback_count=fb_count))
    return results


@router.get("/{scan_id}", response_model=ScanResultResponse)
def get_scan_detail(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scan = db.query(Scan).filter(Scan.id == scan_id, Scan.user_id == current_user.id).first()
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Escaneo no encontrado.")
    fb_count = db.query(ScanFeedback).filter(ScanFeedback.scan_id == scan.id).count()
    return _scan_model_to_response(scan, feedback_count=fb_count)

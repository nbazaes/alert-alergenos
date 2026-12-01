import json
from pathlib import Path
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import ROOT_DIR, get_settings
from ..database import get_db
from ..models import Scan, ScanFeedback, User
from ..pipeline.prompts import PROMPT_VERSION
from ..pipeline.taxonomy_matcher import get_taxonomy_version
from ..security import get_current_user

router = APIRouter(prefix="/api/evaluation", tags=["Evaluación y Monitoreo MLOps"])


@router.get("/summary")
def get_evaluation_and_monitoring_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Entrega métricas operacionales reales de la BD (latencia, confianza, bloqueos guardrail,
    reportes de error) más el último reporte de evaluación cuantitativa del golden dataset si existe.
    """
    settings = get_settings()

    total_scans = db.query(func.count(Scan.id)).scalar() or 0
    blocked_scans = db.query(func.count(Scan.id)).filter(Scan.status == "blocked_low_quality").scalar() or 0
    avg_latency_ms = db.query(func.avg(Scan.latency_ms)).scalar() or 0.0
    avg_confidence = (
        db.query(func.avg(Scan.confidence_score))
        .filter(Scan.status == "completed")
        .scalar()
        or 0.0
    )
    total_feedback = db.query(func.count(ScanFeedback.id)).scalar() or 0
    false_negative_reports = (
        db.query(func.count(ScanFeedback.id))
        .filter(ScanFeedback.error_type == "falso_negativo")
        .scalar()
        or 0
    )

    verdict_counts = {
        row[0]: row[1]
        for row in db.query(Scan.verdict, func.count(Scan.id)).group_by(Scan.verdict).all()
    }

    # Cargar último reporte del golden dataset si existe
    reports_dir = ROOT_DIR / "evaluation" / "reports"
    latest_report = None
    if reports_dir.exists():
        json_reports = sorted(reports_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        if json_reports:
            try:
                latest_report = json.loads(json_reports[0].read_text(encoding="utf-8"))
            except Exception:
                latest_report = None

    return {
        "system": {
            "ai_engine_mode": settings.ai_engine_mode,
            "gemini_model": settings.gemini_model,
            "taxonomy_version": get_taxonomy_version(),
            "prompt_version": PROMPT_VERSION,
            "min_ocr_confidence": settings.min_ocr_confidence,
            "min_sharpness_score": settings.min_sharpness_score,
        },
        "operational_monitoring": {
            "total_scans": total_scans,
            "blocked_by_guardrail": blocked_scans,
            "blocked_rate": round(blocked_scans / total_scans, 3) if total_scans else 0.0,
            "avg_latency_ms": round(float(avg_latency_ms), 1),
            "avg_confidence": round(float(avg_confidence), 3),
            "total_error_reports": total_feedback,
            "false_negative_reports": false_negative_reports,
            "verdict_distribution": verdict_counts,
        },
        "golden_dataset_report": latest_report,
    }

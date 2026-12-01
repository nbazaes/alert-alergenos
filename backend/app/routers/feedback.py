from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Scan, ScanFeedback, User
from ..schemas import FeedbackCreateRequest, FeedbackResponse
from ..security import get_current_user

router = APIRouter(prefix="/api/scans", tags=["Feedback y Reportes MLOps"])


@router.post("/{scan_id}/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def report_scan_error(
    scan_id: str,
    payload: FeedbackCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scan = db.query(Scan).filter(Scan.id == scan_id, Scan.user_id == current_user.id).first()
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Escaneo no encontrado.")

    fb = ScanFeedback(
        scan_id=scan.id,
        user_id=current_user.id,
        error_type=payload.error_type,
        expected_verdict=payload.expected_verdict,
        comment=payload.comment.strip(),
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)

    return FeedbackResponse(
        id=fb.id,
        scan_id=fb.scan_id,
        error_type=fb.error_type,
        expected_verdict=fb.expected_verdict,
        comment=fb.comment,
        created_at=fb.created_at,
    )

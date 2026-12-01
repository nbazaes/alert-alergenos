import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    """Cuenta seudonimizada: sin RUT, sin nombre real ni datos personales sensibles."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    alias: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    strict_traces: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    restrictions: Mapped[list["UserRestriction"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    scans: Mapped[list["Scan"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    feedbacks: Mapped[list["ScanFeedback"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class UserRestriction(Base):
    """Alergia o intolerancia configurada por el usuario respecto a los 14 alérgenos MINSAL."""

    __tablename__ = "user_restrictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True, nullable=False)
    allergen_code: Mapped[str] = mapped_column(String(40), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), default="alergia", nullable=False)  # alergia | intolerancia
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="restrictions")


class Scan(Base):
    """Registro auditable de cada escaneo de etiqueta nutricional."""

    __tablename__ = "scans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True, nullable=False)
    product_label: Mapped[str | None] = mapped_column(String(140), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # completed | blocked_low_quality
    verdict: Mapped[str] = mapped_column(String(32), nullable=False)  # APTO | PRECAUCION_TRAZAS | NO_APTO | BLOQUEADO
    blocked_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    image_quality_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    detected_findings_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    negations_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    summary_es: Mapped[str] = mapped_column(Text, default="", nullable=False)

    engine_used: Mapped[str] = mapped_column(String(64), default="gemini", nullable=False)
    taxonomy_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="scans")
    feedbacks: Mapped[list["ScanFeedback"]] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )


class ScanFeedback(Base):
    """Reportes de error de lectura enviados por usuarios para monitoreo MLOps."""

    __tablename__ = "scan_feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scan_id: Mapped[str] = mapped_column(String(36), ForeignKey("scans.id"), index=True, nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True, nullable=False)
    error_type: Mapped[str] = mapped_column(String(40), nullable=False)  # falso_negativo | falso_positivo | ocr_incorrecto | otro
    expected_verdict: Mapped[str | None] = mapped_column(String(32), nullable=True)
    comment: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    scan: Mapped["Scan"] = relationship(back_populates="feedbacks")
    user: Mapped["User"] = relationship(back_populates="feedbacks")

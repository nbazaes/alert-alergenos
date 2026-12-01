from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


# ==========================================================
# Autenticación y Perfil Seudonimizado
# ==========================================================

class RegisterRequest(BaseModel):
    alias: str = Field(..., min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(..., min_length=6, max_length=128)


class LoginRequest(BaseModel):
    alias: str = Field(..., min_length=3, max_length=40)
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    alias: str
    user_id: str


class RestrictionItem(BaseModel):
    allergen_code: str
    severity: Literal["alergia", "intolerancia"] = "alergia"


class ProfileUpdateRequest(BaseModel):
    strict_traces: bool = False
    restrictions: list[RestrictionItem] = Field(default_factory=list)


class ProfileResponse(BaseModel):
    user_id: str
    alias: str
    strict_traces: bool
    restrictions: list[RestrictionItem]
    created_at: datetime


class AllergenCatalogItem(BaseModel):
    code: str
    name_es: str
    description_es: str
    example_derivatives: list[str]


# ==========================================================
# Contratos estrictos del Pipeline de IA (JSON Output)
# ==========================================================

class GuardrailResult(BaseModel):
    passed: bool
    width: int = 0
    height: int = 0
    sharpness_score: float = 0.0
    brightness_mean: float = 0.0
    contrast_std: float = 0.0
    ocr_confidence: float = 0.0
    blocked_reason: str | None = None


class AllergenFinding(BaseModel):
    allergen_code: str
    allergen_name_es: str
    category: Literal["directo", "derivado_oculto", "traza"]
    matched_term: str
    evidence_snippet: str = ""
    confidence: float = Field(ge=0.0, le=1.0)
    matches_user_profile: bool = False
    explanation_es: str


class NegationDetected(BaseModel):
    allergen_code: str
    matched_phrase: str


class ScanMetadata(BaseModel):
    latency_ms: int
    engine_used: str
    taxonomy_version: str
    prompt_version: str


class ScanResultResponse(BaseModel):
    scan_id: str
    product_label: str | None = None
    status: Literal["completed", "blocked_low_quality"]
    verdict: Literal["APTO", "PRECAUCION_TRAZAS", "NO_APTO", "BLOQUEADO"]
    guardrail: GuardrailResult
    raw_ingredients_text: str
    findings: list[AllergenFinding]
    negations_detected: list[NegationDetected]
    summary_es: str
    metadata: ScanMetadata
    created_at: datetime
    feedback_count: int = 0


# ==========================================================
# Structured Output schema esperado desde el LLM (Gemini)
# ==========================================================

class LLMFinding(BaseModel):
    allergen_code: str = Field(
        description="Código exacto de la taxonomía MINSAL (gluten, leche, huevo, mani, frutos_secos, soya, pescado, crustaceos, moluscos, sulfitos, sesamo, mostaza, apio, lupino)."
    )
    category: Literal["directo", "derivado_oculto", "traza"]
    matched_term: str = Field(description="Término exacto tal como aparece en la etiqueta.")
    evidence_snippet: str = Field(description="Fragmento corto de la etiqueta donde aparece.")
    confidence: float = Field(ge=0.0, le=1.0)
    explanation_es: str = Field(description="Explicación breve y clara en español para el consumidor.")


class LLMNegation(BaseModel):
    allergen_code: str
    matched_phrase: str


class LLMExtractionOutput(BaseModel):
    is_readable_ingredients_label: bool = Field(
        description="True solo si la imagen contiene una lista de ingredientes o declaración de alérgenos legible."
    )
    unreadable_reason: str | None = Field(
        default=None,
        description="Si is_readable_ingredients_label es False, explicar brevemente por qué (borrosa, cortada, no es etiqueta).",
    )
    ocr_confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confianza estimada de lectura completa del texto de ingredientes (0.0 a 1.0).",
    )
    raw_ingredients_text: str = Field(
        description="Transcripción fiel del bloque de ingredientes y declaraciones de alérgenos/trazas."
    )
    findings: list[LLMFinding] = Field(default_factory=list)
    negations_detected: list[LLMNegation] = Field(default_factory=list)


# ==========================================================
# Feedback / Reporte de Errores
# ==========================================================

class FeedbackCreateRequest(BaseModel):
    error_type: Literal["falso_negativo", "falso_positivo", "ocr_incorrecto", "otro"]
    expected_verdict: Literal["APTO", "PRECAUCION_TRAZAS", "NO_APTO", "BLOQUEADO"] | None = None
    comment: str = Field(default="", max_length=500)


class FeedbackResponse(BaseModel):
    id: int
    scan_id: str
    error_type: str
    expected_verdict: str | None
    comment: str
    created_at: datetime

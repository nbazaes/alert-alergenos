from pathlib import Path
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]
TAXONOMY_PATH = Path(__file__).resolve().parent / "data" / "taxonomy_minsal_v1.json"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Motor de IA
    ai_engine_mode: str = "gemini"  # "gemini" | "hybrid" | "demo"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    local_ocr_min_confidence: float = 0.80
    beto_model_dir: str = str(ROOT_DIR / "ml" / "artifacts" / "beto_allergens")

    # Seguridad y autenticación
    jwt_secret_key: str = "allerscan-dev-secret-change-in-production-min-32-bytes"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    # Base de datos
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'data' / 'allerscan.db').as_posix()}"

    # Guardrail sanitario
    min_sharpness_score: float = 45.0
    min_brightness_mean: float = 35.0
    max_brightness_mean: float = 245.0
    min_image_width: int = 320
    min_image_height: int = 240
    min_ocr_confidence: float = 0.65

    # CORS
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

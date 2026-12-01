from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .database import init_db
from .pipeline.prompts import PROMPT_VERSION
from .pipeline.taxonomy_matcher import get_taxonomy_version
from .routers import auth, evaluation, feedback, profile, scans


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


settings = get_settings()

app = FastAPI(
    title="AllerScan AI API",
    description=(
        "Escáner inteligente de ingredientes y alérgenos ocultos anclado a los "
        "14 alérgenos obligatorios del MINSAL (Chile) con guardrail sanitario."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(scans.router)
app.include_router(feedback.router)
app.include_router(evaluation.router)


@app.get("/api/health", tags=["Salud"])
def health_check():
    cfg = get_settings()
    return {
        "status": "ok",
        "service": "allerscan-ai",
        "ai_engine_mode": cfg.ai_engine_mode,
        "taxonomy_version": get_taxonomy_version(),
        "prompt_version": PROMPT_VERSION,
    }

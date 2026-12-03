# AGENTS.md — AllerScan AI

Guía operativa para agentes de código y desarrolladores en **AllerScan AI** (Escáner Inteligente de Ingredientes y Alérgenos Ocultos — TI2082 INACAP).

## Reglas críticas del dominio y seguridad
- **Guardrail sanitario (no negociable):** ante fotos borrosas, oscuras, sobreexpuestas o con confianza OCR bajo el umbral (`MIN_OCR_CONFIDENCE`), el pipeline **nunca adivina**; devuelve `status: "blocked_low_quality"` y `verdict: "BLOQUEADO"`.
- **Privacidad por diseño:** cuentas seudonimizadas (solo `alias`, nunca RUT, correo ni nombre real), contraseñas hasheadas con `bcrypt`, autenticación JWT y solo fotografías de envases comerciales.
- **Secretos y artefactos pesados:** nunca commitear `.env`, `*.db`, `.venv/`, `node_modules/`, `.hallmark/` ni `ml/artifacts/` (`model.onnx` pesa ~420 MB y vive en GitHub Releases `v1.0.0`).
- **Prioridad métrica:** minimizar falsos negativos (**Recall ≥ 90%**, **Accuracy ≥ 85%**, **latencia < 10 s**).

## Estructura del repositorio
- `backend/` — FastAPI + SQLite (`SQLAlchemy`) + OpenCV + PaddleOCR ONNX + BETO ONNX + Gemini Flash fallback.
  - `backend/app/data/taxonomy_minsal_v1.json` — Taxonomía versionada de los 14 alérgenos obligatorios MINSAL, derivados químicos ocultos, trazas y negaciones.
  - `backend/app/pipeline/` — `preprocessor.py`, `guardrail.py`, `local_ocr.py`, `beto_classifier.py`, `ai_engine.py`, `taxonomy_matcher.py`, `prompts.py`, `orchestrator.py`.
  - `backend/app/routers/` — `auth.py`, `profile.py`, `scans.py`, `feedback.py`, `evaluation.py`.
  - `backend/tests/` — `test_pipeline.py`, `test_hybrid.py`, `test_api.py`.
- `frontend/` — React 18 + Vite + Tailwind CSS v3 rediseñado con tema **Hallmark Refract** (`water/pool`).
- `ml/` — Entrenamiento Nivel 2: `build_dataset.py` (autocontenido), `train_beto.py`, `AllerScan_BETO_Colab.ipynb`, `data/openfoodfacts_chile.jsonl`, `data/labels.json`.
- `evaluation/` — Plantillas del *golden dataset* (25–30 envases) y `run_evaluation.py`.
- `docs/` — `PLAN_MLOPS.md` (1 página, Criterio 3.1.4), `generate_presentation.py` y `Presentacion_AllerScan_AI.pptx` (estilo corporativo INACAP, sin notas de presentador).

## Arquitectura del pipeline de IA (`AI_ENGINE_MODE`)
1. `hybrid` *(recomendado)*: OpenCV → Guardrail Pre → **PaddleOCR v4 ONNX (`rapidocr-onnxruntime`)** → si confianza `≥ LOCAL_OCR_MIN_CONFIDENCE` (`0.65`) y `len(text) ≥ 20`, clasifica con **BETO ONNX** (`paddleocr-onnx + beto-onnx`, 0 llamadas a Gemini) → si no, escala a **Gemini Flash (`fallback`)** → cruce determinista con taxonomía MINSAL → semáforo + SQLite.
2. `gemini`: usa directamente Gemini Flash (`google-genai` con Structured Outputs `LLMExtractionOutput`).
3. `demo`: modo respaldo determinista offline sin API key.

## Convenciones del Frontend (Refract / Hallmark)
- Todos los colores y fuentes pasan por tokens OKLCH en `frontend/src/tokens.css` (mapeados en `frontend/tailwind.config.js`). Evitar paletas stock de Tailwind (`slate-*`, `indigo-*`, etc.) y evitar `backdrop-blur`.
- Tipografía: **Funnel Display** (títulos/cifras) + **Funnel Sans** (cuerpo/etiquetas en *sentence case*, nunca `uppercase tracking-wide` a 12 px).
- Barras superior e inferior móvil usan `.rf-bar` con `--color-bar-opaque` para evitar transparencia en Brave Android.
- `<CausticsCanvas paused />` se mantiene fijo (sin botón de pausar).
- Al escanear se muestra `AnalysisModal` a pantalla completa y al cerrar se hace scroll y foco automático al resultado.
- En `ProfilePage.jsx`, `Alergia` usa `bg-danger` e `Intolerancia` usa `bg-caution`.

## Comandos principales
```bash
# Backend (dev)
backend/.venv/bin/uvicorn app.main:app --app-dir backend --reload --host 0.0.0.0 --port 8000

# Frontend (dev / build)
npm --prefix frontend run dev
npm --prefix frontend run build

# Pruebas automatizadas
PYTHONPATH=backend backend/.venv/bin/pytest backend/tests -v

# Evaluación Golden Dataset
backend/.venv/bin/python evaluation/run_evaluation.py --dataset evaluation/golden_dataset.template.json --mode text-only

# Descargar modelo BETO v2 ONNX (Release v1.0.0)
curl -L -o beto_allergens_onnx.zip https://github.com/nbazaes/alert-alergenos/releases/download/v1.0.0/beto_allergens_onnx.zip
unzip -o beto_allergens_onnx.zip -d . && rm -f beto_allergens_onnx.zip

# Regenerar presentación INACAP (.pptx)
backend/.venv/bin/python docs/generate_presentation.py
```

## Detalles técnicos importantes (evitar regresiones)
- **Python 3.14:** usar `rapidocr-onnxruntime` (ONNX puro), no `paddlepaddle`.
- **BETO (`dccuchile/bert-base-spanish-wwm-cased`):** su token `[PAD]` tiene ID `1` (no `0`); `beto_classifier.py` debe resolver `tokenizer.token_to_id("[PAD]")`.
- **Entrenamiento multi-etiqueta (28 clases):** usar `BCEWithLogitsLoss(pos_weight)` para compensar el desbalance ~1:10; en `transformers 5.x` usar `warmup_steps` (no `warmup_ratio`); en PyTorch 2.6+ exportar ONNX con `dynamo=False`.
- **`ml/build_dataset.py`:** mantenerlo 100% autocontenido (sin importar `backend/app/config.py` ni `pydantic_settings`) para que corra limpio en Google Colab.
- **`preprocessor.py`:** aplicar *unsharp mask* solo si `sharpness_score < 600` para no amplificar grano en cámaras móviles de 12 MP.

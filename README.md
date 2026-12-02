# AllerScan AI — Escáner Inteligente de Ingredientes y Alérgenos Ocultos

MVP web desarrollado para la asignatura **Aplicaciones Inteligencia Artificial (TI2082 — INACAP)**, alineado con los criterios **3.1.1, 3.1.2, 3.1.3 y 3.1.4**.

AllerScan AI permite configurar un perfil de alergias/intolerancias sobre los **14 alérgenos obligatorios del MINSAL (Chile)**, fotografiar o subir la lista de ingredientes de un envase real y obtener en menos de 10 segundos un **semáforo de seguridad** (**Apto / Precaución por Trazas / No Apto**) o un **bloqueo sanitario** si la foto es borrosa o ilegible.

---

## Arquitectura del Pipeline Controlado (Cascada Híbrida Nivel 2)

```text
Foto de envase (Cámara móvil / Archivo)
   │
   ▼
[1] Preprocesamiento OpenCV (Nitidez Laplaciano, Brillo, Contraste CLAHE)
   │
   ▼
[2] Guardrail Sanitario Pre-Inferencia ──(borrosa/oscura/cortada)──► BLOQUEADO (no adivina)
   │
   ▼
[3] OCR Local Neuronal: PaddleOCR v4 ONNX (rapidocr-onnxruntime, soporta color/curvas/90°)
   │
   ├── Confianza OCR ≥ 65% ──► [4A] BETO ONNX local (U. de Chile, 28 clases MINSAL, 0 API)
   │
   └── Confianza OCR < 65% ──► [4B] Fallback Gemini Flash (Structured Outputs JSON)
   │
   ▼
[5] Cruce determinista con Taxonomía MINSAL v1 (14 alérgenos + derivados químicos + trazas + negaciones)
   │
   ▼
[6] Semáforo personalizado + Persistencia SQLite (bcrypt) + Telemetría MLOps + Reporte de errores
```

---

## Requisitos previos

- **Python 3.11+** (probado en Python 3.14)
- **Node.js 18+** y **npm**
- Una API Key de Google Gemini (`GEMINI_API_KEY`) para el fallback o modo `gemini`, o bien `AI_ENGINE_MODE=demo` para pruebas offline.

---

## Instalación y ejecución local

### 1. Clonar y configurar variables de entorno
```bash
git clone https://github.com/nbazaes/alert-alergenos.git
cd alert-alergenos
cp .env.example .env
```

Edita `.env` y elige el modo del motor de IA:
- **`AI_ENGINE_MODE=hybrid`** *(Recomendado — Nivel 2)*: ejecuta **PaddleOCR ONNX + BETO ONNX** 100% local en CPU (0 llamadas a Gemini) y escala a Gemini Flash solo si la foto es difícil (`LOCAL_OCR_MIN_CONFIDENCE=0.65`).
- **`AI_ENGINE_MODE=gemini`**: usa siempre Gemini Flash (Structured Outputs).
- **`AI_ENGINE_MODE=demo`**: modo respaldo offline sin API key.

### 2. Descargar el modelo BETO entrenado (`model.onnx`) desde GitHub Releases
El modelo `model.onnx` (~420 MB) no se almacena en el historial de Git; está publicado en el **Release `v1.0.0`**:

```bash
curl -L -o beto_allergens_onnx.zip \
  https://github.com/nbazaes/alert-alergenos/releases/download/v1.0.0/beto_allergens_onnx.zip
unzip -o beto_allergens_onnx.zip -d .
rm -f beto_allergens_onnx.zip
```

Verifica que queden `model.onnx`, `tokenizer.json` y `labels.json` en `ml/artifacts/beto_allergens/`.

### 3. Backend (FastAPI + SQLite + OpenCV + PaddleOCR ONNX + BETO ONNX)
```bash
python3 -m venv backend/.venv
source backend/.venv/bin/activate
pip install -r backend/requirements.txt

# Iniciar API en http://127.0.0.1:8000 (Swagger en /docs)
uvicorn app.main:app --app-dir backend --reload --host 0.0.0.0 --port 8000
```

### 4. Frontend (React + Vite + Tailwind CSS)
En otra terminal:
```bash
cd frontend
npm install
npm run dev
```

Abre **http://localhost:5173** en tu navegador (o usa `--host` para probar desde el celular en la misma red Wi-Fi).

---

## Re-entrenamiento de BETO (MLOps / Nivel 2)

El modelo local **BETO v2** (`dccuchile/bert-base-spanish-wwm-cased`, 28 etiquetas multi-label: 14 directos/derivados + 14 trazas) alcanzó en validación **97.1% micro Recall**, **97.5% macro Recall** y **91.8% F1**.

Para re-entrenarlo con nuevos datos (sumando escaneos reales de SQLite y el caché versionado `ml/data/openfoodfacts_chile.jsonl`):
- **En Google Colab (GPU T4 gratis, ~4 min):** abre [`ml/AllerScan_BETO_Colab.ipynb`](ml/AllerScan_BETO_Colab.ipynb), ejecuta las celdas y descarga el nuevo `beto_allergens_onnx.zip`.
- **En local:**
  ```bash
  python3 ml/build_dataset.py --samples 2000 --openfoodfacts 600
  python3 ml/train_beto.py --epochs 8 --batch-size 16 --lr 5e-5 --threshold 0.50
  ```

---

## Evaluación cuantitativa (Golden Dataset de 25–30 envases)

Plantillas en [`evaluation/golden_dataset.template.json`](evaluation/golden_dataset.template.json) y [`evaluation/golden_dataset.template.csv`](evaluation/golden_dataset.template.csv):

```bash
# Baseline rápido sobre texto etiquetado
backend/.venv/bin/python evaluation/run_evaluation.py --dataset evaluation/golden_dataset.template.json --mode text-only

# Evaluación end-to-end con tus fotos reales en evaluation/images/
backend/.venv/bin/python evaluation/run_evaluation.py --dataset evaluation/golden_dataset.template.json --mode image-pipeline
```

---

## Pruebas automatizadas y Documentación

```bash
PYTHONPATH=backend backend/.venv/bin/pytest backend/tests -v
```

- **Plan de ciclo de vida MLOps (1 página):** [`docs/PLAN_MLOPS.md`](docs/PLAN_MLOPS.md)
- **Presentación de defensa (Fase 3):** [`docs/Presentacion_AllerScan_AI.pptx`](docs/Presentacion_AllerScan_AI.pptx)

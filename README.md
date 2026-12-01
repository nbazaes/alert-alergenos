# AllerScan AI — Escáner Inteligente de Ingredientes y Alérgenos Ocultos

MVP web desarrollado para la asignatura **Aplicaciones Inteligencia Artificial (TI2082)**, basado en el preinforme aprobado de Fase 1 y alineado con los criterios **3.1.3** y **3.1.4**.

AllerScan AI permite a personas con alergias o intolerancias alimentarias (o sus cuidadores) configurar su perfil sobre los **14 alérgenos obligatorios del MINSAL (Chile)**, fotografiar o subir la etiqueta de ingredientes de un envase real y obtener en menos de 10 segundos un **semáforo de seguridad** (**Apto / Precaución por Trazas / No Apto**) o un **bloqueo sanitario** si la foto no es legible.

---

## Arquitectura del Pipeline Controlado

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
[3] Motor de IA (Gemini Flash Structured Outputs JSON estrictos / Modo Demo offline)
   │
   ▼
[4] Guardrail Post-Inferencia (Legibilidad + Confianza >= 0.65) ───► BLOQUEADO si baja confianza
   │
   ▼
[5] Cruce determinista con Taxonomía MINSAL v1 (14 alérgenos + derivados químicos + trazas + negaciones)
   │
   ▼
[6] Semáforo personalizado + Persistencia SQLite + Telemetría MLOps + Reporte de errores
```

---

## Requisitos previos

- **Python 3.11+** (probado en Python 3.14)
- **Node.js 18+** y **npm**
- Una API Key de Google Gemini (`GEMINI_API_KEY`) para el modo real, o bien usar `AI_ENGINE_MODE=demo` para pruebas offline / respaldo de demo.

---

## Instalación y ejecución local

### 1. Configurar variables de entorno
Copia la plantilla `.env.example` a `.env` en la raíz del proyecto:

```bash
cp .env.example .env
```

Edita `.env` y define:
- `AI_ENGINE_MODE=gemini` y tu `GEMINI_API_KEY=...` (modo producción/real), **o**
- `AI_ENGINE_MODE=demo` (modo respaldo offline que ejecuta OpenCV + guardrail real + taxonomía MINSAL sin requerir API key).

### 2. Backend (FastAPI + SQLite + OpenCV + Gemini)

```bash
python3 -m venv backend/.venv
source backend/.venv/bin/activate
pip install -r backend/requirements.txt

# Iniciar servidor API en http://127.0.0.1:8000 (Swagger en /docs)
uvicorn app.main:app --app-dir backend --reload --host 0.0.0.0 --port 8000
```

### 3. Frontend (React + Vite + Tailwind CSS)

En otra terminal:

```bash
cd frontend
npm install
npm run dev
```

Abre en el navegador: **http://localhost:5173**

---

## Evaluación cuantitativa (Golden Dataset de 25–30 envases)

El repositorio incluye plantillas listas en [`evaluation/golden_dataset.template.json`](evaluation/golden_dataset.template.json) y [`evaluation/golden_dataset.template.csv`](evaluation/golden_dataset.template.csv).

1. **Evaluación rápida de taxonomía, derivados ocultos, negaciones y semáforo:**
   ```bash
   backend/.venv/bin/python evaluation/run_evaluation.py --dataset evaluation/golden_dataset.template.json --mode text-only
   ```
2. **Evaluación end-to-end con tus 25–30 fotografías reales:**
   - Guarda las fotos en `evaluation/images/` (`env01.jpg`, `env02.jpg`, ...).
   - Completa el etiquetado *ground truth* en tu archivo JSON/CSV.
   - Ejecuta:
     ```bash
     backend/.venv/bin/python evaluation/run_evaluation.py --dataset evaluation/golden_dataset.template.json --mode image-pipeline
     ```
3. El script calcula **Recall en alérgenos (meta ≥ 90%)**, **Accuracy global (meta ≥ 85%)**, **matriz de confusión** y **tiempo promedio (meta < 10 s)**, guardando el reporte en `evaluation/reports/` para visualizarlo automáticamente en la pestaña **Métricas** de la app web.

---

## Pruebas automatizadas

```bash
PYTHONPATH=backend backend/.venv/bin/pytest backend/tests -v
```

---

## Privacidad y MLOps

- **Privacidad por diseño:** Cuentas seudonimizadas (solo alias, sin RUT ni nombre real), contraseñas hasheadas con `bcrypt`, secretos aislados en `.env` y envío exclusivo de fotografías de envases comerciales.
- **Plan de ciclo de vida MLOps (1 página):** Ver [`docs/PLAN_MLOPS.md`](docs/PLAN_MLOPS.md).

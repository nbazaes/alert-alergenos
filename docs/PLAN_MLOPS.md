# Plan de Ciclo de Vida y MLOps — AllerScan AI

**Criterio 3.1.4 (Gestión integral del ciclo de vida de IA)** · **Versión:** 1.0 · **Alcance:** MVP a Producción Controlada

AllerScan AI opera en un dominio sensible a la salud (alergias e intolerancias alimentarias). Por ello, el sistema **no trata el modelo ni las reglas como archivos estáticos**, sino como artefactos versionados, monitoreados y auditables.

---

## 1. Versionado de Código, Taxonomía, Prompts y Datos

Cada escaneo persistido en la tabla `scans` registra la tupla exacta que produjo el veredicto (`engine_used`, `taxonomy_version`, `prompt_version`), garantizando reproducibilidad total:

| Artefacto | Ubicación en repositorio | Estrategia de versionado |
| :--- | :--- | :--- |
| **Código de aplicación y pipeline** | `backend/`, `frontend/` | Git (SemVer `vMAJOR.MINOR.PATCH`), ramas por funcionalidad y PRs revisados. |
| **Taxonomía MINSAL y derivados** | `backend/app/data/taxonomy_minsal_v1.json` | Campo `taxonomy_version` SemVer en JSON; cada nuevo derivado químico o cambio normativo incrementa versión. |
| **Prompts estructurados** | `backend/app/pipeline/prompts.py` | Constante `PROMPT_VERSION` sincronizada con esquema Pydantic `LLMExtractionOutput`. |
| **Golden Dataset (25–30+ envases)** | `evaluation/golden_dataset.*.json` + `images/` | Dataset etiquetado congelado por versión (`v1.0`, `v1.1`) + reportes históricos en `evaluation/reports/`. |

---

## 2. Monitoreo Continuo en Operación

La aplicación registra telemetría por cada escaneo (`scans`) y reportes de error de usuarios (`scan_feedback`), visibles en tiempo real en la pestaña **Métricas** (`/api/evaluation/summary`):

1. **Calidad visual y tasa de bloqueo del Guardrail (`blocked_rate`):** porcentaje de fotos rechazadas por nitidez OpenCV (`sharpness_score`) o baja confianza OCR (`ocr_confidence < 0.65`).
2. **Confianza promedio (`avg_confidence`):** detecta degradación por cambios de cámara, iluminación o actualizaciones del modelo base (drift de entrada).
3. **Latencia extremo a extremo (`avg_latency_ms`):** alerta si supera la meta de experiencia de usuario (**< 10.000 ms**).
4. **Reportes de error del usuario (`scan_feedback`):** clasificados en `falso_negativo` (crítico sanitario), `falso_positivo` y `ocr_incorrecto`.

---

## 3. Gatillos de Re-calibración, Actualización y Re-entrenamiento

No se despliega ningún cambio a producción sin re-ejecutar `evaluation/run_evaluation.py` y verificar que se mantienen **Recall ≥ 90%**, **Accuracy ≥ 85%** y **Latencia < 10 s**.

| Evento / Gatillo observado | Acción correctiva en el ciclo de vida |
| :--- | :--- |
| **≥ 1 reporte confirmado de Falso Negativo** (ej. nuevo derivado químico o aditivo no reconocido) | Incorporación inmediata del caso al *golden dataset*, actualización de `taxonomy_minsal_v1.json` y/o ajuste de prompt; re-evaluación completa antes de publicar nueva versión. |
| **Recall en Golden Dataset < 90% o Accuracy < 85%** tras cambio de modelo base (ej. nueva versión de Gemini) | Ajuste de `PROMPT_VERSION`, refuerzo del *matcher* determinista local o rollback a la versión anterior del modelo. |
| **Tasa de bloqueo del Guardrail > 25% sostenida** | Re-calibración de umbrales OpenCV (`MIN_SHARPNESS_SCORE`, `MIN_BRIGHTNESS_MEAN`) y mejora de la guía visual de captura en el frontend. |
| **Latencia promedio > 8 s o indisponibilidad de API** | Optimización de compresión/redimensionado en OpenCV, cambio de modelo ligero o activación de contingencia local/OCR. |
| **Cambio normativo MINSAL o reformulación masiva de mercado** | Revisión semestral programada del diccionario de 14 alérgenos y ampliación del *golden dataset* (+10 envases por ciclo). |

---

## 4. Roles Técnicos que Sostienen la Solución

- **Ingeniero de IA / ML (ML Engineer):** Mantiene el pipeline OpenCV + Gemini/OCR, diseña y versiona prompts, calibra los umbrales del guardrail sanitario y ejecuta las corridas de evaluación sobre el *golden dataset*.
- **Ingeniero de Datos / Curador de Taxonomía:** Gestiona el etiquetado *ground truth* de envases chilenos, audita reportes de `scan_feedback` y actualiza `taxonomy_minsal_v1.json` (sinónimos químicos y normativa MINSAL) junto con asesoría nutricional.
- **Desarrollador Full-Stack:** Mantiene la interfaz responsiva React/Tailwind, la API FastAPI, la autenticación seudonimizada (`bcrypt`) y la persistencia SQLite/PostgreSQL.
- **DevOps / MLOps Engineer:** Administra el repositorio Git, pipelines CI/CD (ejecución automática de `pytest` y `run_evaluation.py`), gestión segura de secretos (`.env`/vault), respaldo de base de datos y alertas de latencia/errores.

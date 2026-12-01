# Preinforme Fase 1: Definición y Propuesta

| **Área Académica** | Tecnología Aplicada | **Carrera** | Ingeniería en Informática |
| :--- | :--- | :--- | :--- |
| **Asignatura** | Aplicaciones Inteligencia Artificial | **Código / Fase** | TI2082 – Fase 1 (10%) |
| **Proyecto** | **AllerScan AI:** Escáner de Ingredientes y Alérgenos Ocultos | **Fecha** | 26-11-2026 |
| **Integrantes** | *[Nombre Integrante 1]*, *[Nombre Integrante 2]*, *[Nombre Integrante 3]* | **Docente** | *[Nombre Docente]* |

> **Síntesis de la Propuesta (Criterios 3.1.1 y 3.1.2):** Aplicación web responsiva basada en Visión/OCR y NLP estructurado que analiza fotografías reales de etiquetas nutricionales, detecta alérgenos directos, derivados químicos ocultos y trazas según normativa MINSAL, y entrega en menos de 10 segundos un semáforo sanitario seguro y auditable.

---

## 1) Problema e Impacto ("¿Cuál es el dolor?")
Al comprar alimentos envasados, las personas con alergias o intolerancias alimentarias deben revisar manualmente etiquetas impresas en letra diminuta (4 a 6 pt), con bajo contraste y nomenclatura química poco intuitiva: alérgenos críticos aparecen como *caseinato de sodio* o *lactosuero* (leche), *albúmina* o *lisozima* (huevo), o *extracto de malta* y *proteína vegetal hidrolizada* (gluten/soya), junto con alertas ambiguas de contaminación cruzada (*"puede contener trazas"*).

* **Impacto en tiempo:** Revisar un producto nuevo y buscar sus compuestos tarda entre **90 y 180 segundos por envase**, sumando 15 a 30 minutos adicionales por compra.
* **Impacto en errores, dinero y salud:** En Chile cerca del 1% de la población es celíaca y entre un 3% y 8% presenta alergias o intolerancias alimentarias (MINSAL / Fundación Convivir). Lecturas apresuradas o reformulaciones silenciosas provocan compras desechadas ($3.000 a $15.000 CLP por producto) y reacciones alérgicas que pueden requerir urgencia médica.

## 2) Usuario Final ("¿A quién le afecta?")
* **Usuarios primarios:** Personas con alergias alimentarias (proteína de leche APLV, huevo, maní, frutos secos, soya, pescados/mariscos, sulfitos), enfermedad celíaca o intolerancia a la lactosa.
* **Usuarios secundarios:** Padres y cuidadores que compran colaciones escolares para niños alérgicos, y adultos mayores o personas con dificultad visual para leer tipografía pequeña en sala de ventas.

## 3) Justificación del Uso de IA y Arquitectura Controlada ("¿Por qué IA?")
* **Insuficiencia de BD tradicional (`EAN`) e `if/else`:** (1) Los fabricantes cambian recetas o plantas (agregando trazas) manteniendo el mismo código de barras, y muchas marcas locales chilenas no existen en bases públicas; (2) las fotos reales sufren curvatura, brillos y sombras que requieren OCR/visión neuronal; y (3) reglas `if/else` o Regex fallan ante ruido del OCR, sinónimos químicos y **matices semánticos o negaciones** (distinguir *"libre de gluten"*, *"almidón modificado de maíz"*, *"puede contener trazas de leche"* y *"contiene leche"*).
* **Diferenciación técnica (¿Por qué no es solo enviar una foto a un chat genérico como ChatGPT?):** Implementamos un **pipeline controlado**: preprocesamiento de imagen + extracción anclada a una **taxonomía local de los 14 alérgenos normativos del MINSAL y sus derivados químicos**, salidas estructuradas **JSON**, persistencia de perfiles e historial en base de datos y **evaluación cuantitativa (*Recall* y *Accuracy*)** sobre un dataset propio etiquetado de 25 a 30 productos reales.

## 4) Propuesta de Valor, Métricas y Seguridad Sanitaria
* **Propuesta de valor:** El usuario configura su perfil de alergias, fotografía los ingredientes del envase y obtiene un **semáforo de seguridad** (**Apto / Precaución por Trazas / No Apto**), destacando qué ingrediente directo, derivado oculto o traza activó la alerta en lenguaje simple y guardando su historial.
* **Métricas de éxito (evaluadas en 25–30 envases reales):** **Recall $\ge$ 90%** en detección de alérgenos (minimizando falsos negativos riesgosos), **Accuracy $\ge$ 85%** en el semáforo global y reducción del tiempo de consulta de **90–120 s a menos de 10 s**.
* **Manejo de capturas borrosas o ilegibles (*Guardrail* sanitario):** El sistema evalúa la legibilidad y confianza de extracción; si no alcanza el umbral mínimo, **no adivina** (por seguridad sanitaria), bloquea el veredicto y solicita repetir la captura.

## 5) Datos, Privacidad y Resguardo
* **Origen de los datos:** Dataset propio de **25 a 30 fotografías reales de envases de supermercados chilenos**, etiquetados manualmente (*ground truth*) bajo los 14 alérgenos obligatorios del Reglamento Sanitario de los Alimentos (MINSAL), junto a un diccionario local de sinónimos químicos y aditivos.
* **Privacidad y resguardo:** Solo se capturan **envases comerciales** (sin rostros, voz ni datos de terceros). El perfil de alergias se protege mediante **cuentas seudonimizadas** (sin RUT ni nombre legal), contraseñas hasheadas con `bcrypt`, credenciales en `.env` y envío exclusivo de la imagen/texto del envase al motor de IA.

## 6) Stack Tecnológico y Alcance del MVP

| **Capa** | **Tecnologías Seleccionadas** | **Rol en el MVP y Ciclo de Vida** |
| :--- | :--- | :--- |
| **Interfaz Web** | React + Tailwind CSS | App web responsiva utilizable desde navegador de escritorio y cámara móvil. |
| **Backend y BD** | Python, FastAPI, SQLite (`SQLAlchemy`) | API REST, perfiles seudonimizados, historial de escaneos, logs y feedback. |
| **Pipeline de IA** | OpenCV + PaddleOCR / API Gemini Flash (JSON) | Mejora visual, lectura de etiqueta y cruce estructurado contra taxonomía MINSAL. |
| **MLOps Base** | Git/GitHub + Logs de inferencia + Test Set | Versionado de código/taxonomía/prompts, monitoreo de baja confianza y re-evaluación. |

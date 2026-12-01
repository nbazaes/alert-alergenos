from .taxonomy_matcher import load_taxonomy

PROMPT_VERSION = "1.0.0"


def build_allergen_extraction_prompt() -> str:
    taxonomy = load_taxonomy()
    allergen_lines = []
    for item in taxonomy["allergens"]:
        derivs = ", ".join(d["term"] for d in item.get("hidden_derivatives", [])[:5])
        allergen_lines.append(
            f"- `{item['code']}` ({item['name_es']}): derivados comunes como {derivs}."
        )
    taxonomy_summary = "\n".join(allergen_lines)

    return f"""Eres el motor de extracción clínica de AllerScan AI para etiquetas de alimentos envasados en Chile (normativa MINSAL).

Tu tarea es analizar la imagen de una etiqueta nutricional / lista de ingredientes y devolver EXCLUSIVAMENTE un JSON que cumpla el esquema solicitado.

REGLAS SANITARIAS ESTRICTAS:
1. NO ADIVINES: si la foto está borrosa, cortada, con reflejos que tapan ingredientes o NO muestra una lista de ingredientes ni declaración de alérgenos, establece `is_readable_ingredients_label = false`, explica el motivo en `unreadable_reason` y asigna `ocr_confidence` bajo (< 0.5).
2. Transcribe fielmente en `raw_ingredients_text` toda la lista de ingredientes y las frases precautorias ("Contiene...", "Puede contener trazas de...", "Elaborado en líneas que también procesan...").
3. Clasifica cada alérgeno encontrado SOLO usando los 14 códigos oficiales MINSAL:
{taxonomy_summary}
4. Distingue con precisión entre:
   - `directo`: ingrediente explícito (ej. "harina de trigo", "leche entera", "maní").
   - `derivado_oculto`: derivado químico, proteína o aditivo (ej. "caseinato de sodio", "lactosuero", "albúmina", "lisozima", "extracto de malta", "lecitina de soya", "metabisulfito de sodio / E223").
   - `traza`: advertencia de contaminación cruzada ("puede contener...", "trazas de...", "elaborado en líneas que procesan...").
5. NEGACIONES: Si la etiqueta declara explícitamente "libre de gluten", "sin lactosa", "sin huevo", etc., NO lo reportes como hallazgo de riesgo; regístralo en `negations_detected` (a menos que en otro punto de los ingredientes sí aparezca el alérgeno).
6. Escribe `explanation_es` en español claro, breve y útil para un consumidor en el supermercado.
"""

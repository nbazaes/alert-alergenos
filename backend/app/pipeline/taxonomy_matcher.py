import json
import re
import unicodedata
from functools import lru_cache

from ..config import TAXONOMY_PATH
from ..schemas import AllergenCatalogItem, AllergenFinding, LLMFinding, LLMNegation, NegationDetected


def normalize_text(text: str) -> str:
    """Convierte a minúsculas y elimina tildes manteniendo espacios y signos básicos."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    without_accents = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", without_accents).strip()


@lru_cache
def load_taxonomy() -> dict:
    with open(TAXONOMY_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def get_taxonomy_version() -> str:
    return load_taxonomy().get("taxonomy_version", "1.0.0")


def get_valid_allergen_codes() -> set[str]:
    return {item["code"] for item in load_taxonomy()["allergens"]}


def get_allergen_name_map() -> dict[str, str]:
    return {item["code"]: item["name_es"] for item in load_taxonomy()["allergens"]}


def get_taxonomy_catalog() -> list[AllergenCatalogItem]:
    data = load_taxonomy()
    catalog: list[AllergenCatalogItem] = []
    for item in data["allergens"]:
        examples = [d["term"] for d in item.get("hidden_derivatives", [])[:4]]
        catalog.append(
            AllergenCatalogItem(
                code=item["code"],
                name_es=item["name_es"],
                description_es=item["description_es"],
                example_derivatives=examples,
            )
        )
    return catalog


def _term_pattern(term_norm: str) -> re.Pattern:
    escaped = re.escape(term_norm)
    return re.compile(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", re.IGNORECASE)


def _extract_snippet(raw_text: str, norm_start: int, norm_end: int) -> str:
    start = max(0, norm_start - 25)
    end = min(len(raw_text), norm_end + 35)
    return raw_text[start:end].strip()


def analyze_text_with_taxonomy(
    raw_text: str,
    user_allergen_codes: set[str],
) -> tuple[list[AllergenFinding], list[NegationDetected]]:
    """
    Motor determinista sobre la taxonomía curada MINSAL (14 alérgenos):
    - Divide por cláusulas/oraciones para separar contexto de ingredientes directos,
      cláusulas de trazas ('puede contener...') y negaciones ('libre de...').
    - Detecta tanto ingredientes directos como derivados químicos ocultos.
    """
    taxonomy = load_taxonomy()
    trace_phrases = [normalize_text(p) for p in taxonomy.get("trace_phrases", [])]
    negation_phrases = [normalize_text(p) for p in taxonomy.get("negation_phrases", [])]

    # Unir saltos de línea simples (\n) en espacios para no cortar frases de trazas envueltas en varias líneas
    unfolded_text = re.sub(r"(?<!\n)\r?\n(?!\n)", " ", raw_text)
    clauses = [c.strip() for c in re.split(r"(?:\r?\n){2,}|[.;]+", unfolded_text) if c.strip()]
    if not clauses and unfolded_text.strip():
        clauses = [unfolded_text.strip()]

    findings: list[AllergenFinding] = []
    negations: list[NegationDetected] = []
    seen_finding_keys: set[tuple[str, str, str]] = set()
    seen_negations: set[tuple[str, str]] = set()

    for clause in clauses:
        norm_clause = normalize_text(clause)
        # "nuez moscada" es una especia (Myristica fragrans), no un fruto seco alergénico
        norm_clause_for_match = re.sub(r"\bnuez\s+moscada\b", "especia_moscada", norm_clause)
        is_trace_clause = any(tp in norm_clause for tp in trace_phrases)

        for allergen in taxonomy["allergens"]:
            code = allergen["code"]
            name_es = allergen["name_es"]

            # 1) Verificar si la cláusula niega explícitamente este alérgeno (solo si NO es cláusula de trazas)
            negated_here = False
            if not is_trace_clause:
                for neg in negation_phrases:
                    for term in allergen["direct_terms"]:
                        term_norm = normalize_text(term)
                        neg_regex = re.compile(
                            rf"{re.escape(neg)}\s*(?:de\s+)?{re.escape(term_norm)}(?![a-z0-9])"
                        )
                        m_neg = neg_regex.search(norm_clause)
                        if m_neg:
                            negated_here = True
                            key = (code, m_neg.group(0))
                            if key not in seen_negations:
                                seen_negations.add(key)
                                negations.append(
                                    NegationDetected(
                                        allergen_code=code,
                                        matched_phrase=clause[:100].strip(),
                                    )
                                )
                            break
                    if negated_here:
                        break

            if negated_here:
                continue

            # 2) Buscar derivados químicos ocultos primero (más específicos)
            for deriv in allergen.get("hidden_derivatives", []):
                term_norm = normalize_text(deriv["term"])
                match = _term_pattern(term_norm).search(norm_clause_for_match)
                if match:
                    category = "traza" if is_trace_clause else "derivado_oculto"
                    key = (code, category, term_norm)
                    if key not in seen_finding_keys:
                        seen_finding_keys.add(key)
                        findings.append(
                            AllergenFinding(
                                allergen_code=code,
                                allergen_name_es=name_es,
                                category=category,
                                matched_term=deriv["term"],
                                evidence_snippet=_extract_snippet(clause, match.start(), match.end()),
                                confidence=0.93,
                                matches_user_profile=code in user_allergen_codes,
                                explanation_es=(
                                    f"Posible contaminación cruzada ({deriv['term']}): {deriv['explanation_es']}"
                                    if category == "traza"
                                    else deriv["explanation_es"]
                                ),
                            )
                        )

            # 3) Buscar términos directos
            for term in allergen.get("direct_terms", []):
                term_norm = normalize_text(term)
                match = _term_pattern(term_norm).search(norm_clause_for_match)
                if match:
                    category = "traza" if is_trace_clause else "directo"
                    key = (code, category, term_norm)
                    if key not in seen_finding_keys:
                        seen_finding_keys.add(key)
                        findings.append(
                            AllergenFinding(
                                allergen_code=code,
                                allergen_name_es=name_es,
                                category=category,
                                matched_term=term,
                                evidence_snippet=_extract_snippet(clause, match.start(), match.end()),
                                confidence=0.95,
                                matches_user_profile=code in user_allergen_codes,
                                explanation_es=(
                                    f"Declaración precautoria de trazas de {name_es.lower()}."
                                    if category == "traza"
                                    else f"Ingrediente directo identificado en la etiqueta ({name_es})."
                                ),
                            )
                        )
                    break  # Evitar duplicar múltiples sinónimos directos en la misma cláusula

    return findings, negations


def merge_llm_and_taxonomy_findings(
    raw_text: str,
    llm_findings: list[LLMFinding],
    llm_negations: list[LLMNegation],
    user_allergen_codes: set[str],
) -> tuple[list[AllergenFinding], list[NegationDetected]]:
    """
    Combina los hallazgos semánticos del LLM con el chequeo determinista de la taxonomía MINSAL.
    Esto maximiza Recall (evita falsos negativos en derivados químicos) y mantiene trazabilidad.
    """
    name_map = get_allergen_name_map()
    valid_codes = set(name_map.keys())

    tax_findings, tax_negations = analyze_text_with_taxonomy(raw_text, user_allergen_codes)

    merged_findings: list[AllergenFinding] = []
    seen_keys: set[tuple[str, str, str]] = set()

    # Priorizamos hallazgos del LLM válidos y normalizados
    for item in llm_findings:
        code = item.allergen_code.strip().lower()
        if code not in valid_codes:
            continue
        norm_term = normalize_text(item.matched_term)
        key = (code, item.category, norm_term)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        merged_findings.append(
            AllergenFinding(
                allergen_code=code,
                allergen_name_es=name_map[code],
                category=item.category,
                matched_term=item.matched_term,
                evidence_snippet=item.evidence_snippet,
                confidence=round(item.confidence, 3),
                matches_user_profile=code in user_allergen_codes,
                explanation_es=item.explanation_es,
            )
        )

    # Agregamos cualquier hallazgo determinista de la taxonomía que el LLM haya omitido
    existing_code_cat = {(f.allergen_code, f.category) for f in merged_findings}
    for tf in tax_findings:
        key = (tf.allergen_code, tf.category, normalize_text(tf.matched_term))
        if key in seen_keys:
            continue
        # Si el LLM ya detectó el mismo alérgeno y categoría con otro sinónimo, no duplicar ruido
        if (tf.allergen_code, tf.category) in existing_code_cat and tf.category == "directo":
            continue
        seen_keys.add(key)
        merged_findings.append(tf)

    # Combinar negaciones
    merged_negations: list[NegationDetected] = []
    seen_neg: set[tuple[str, str]] = set()
    for n in llm_negations:
        code = n.allergen_code.strip().lower()
        if code in valid_codes:
            k = (code, normalize_text(n.matched_phrase))
            if k not in seen_neg:
                seen_neg.add(k)
                merged_negations.append(NegationDetected(allergen_code=code, matched_phrase=n.matched_phrase))
    for tn in tax_negations:
        k = (tn.allergen_code, normalize_text(tn.matched_phrase))
        if k not in seen_neg:
            seen_neg.add(k)
            merged_negations.append(tn)

    # Ordenar: primero los que coinciden con el perfil del usuario, luego por severidad (directo/derivado > traza)
    category_rank = {"directo": 0, "derivado_oculto": 1, "traza": 2}
    merged_findings.sort(
        key=lambda f: (0 if f.matches_user_profile else 1, category_rank.get(f.category, 3), -f.confidence)
    )

    return merged_findings, merged_negations

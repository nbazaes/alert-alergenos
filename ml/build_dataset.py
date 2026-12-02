#!/usr/bin/env python3
"""
Generador de dataset multi-etiqueta (28 salidas: 14 directos/ocultos + 14 trazas)
para entrenar BETO (dccuchile/bert-base-spanish-wwm-cased) en AllerScan AI.

Combina:
  1. Taxonomía curada MINSAL (14 alérgenos + derivados químicos ocultos + negaciones + trazas).
  2. Variaciones realistas de etiquetas de supermercados chilenos (con ruido OCR opcional).
  3. Opcional: extracción desde la BD SQLite local (`scans`) para aprendizaje continuo MLOps.

Salida:
  - ml/data/train.jsonl
  - ml/data/val.jsonl
  - ml/data/labels.json
"""

import argparse
import json
import random
import re
import sqlite3
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
TAXONOMY_PATH = ROOT_DIR / "backend" / "app" / "data" / "taxonomy_minsal_v1.json"
OUT_DIR = ROOT_DIR / "ml" / "data"


def _norm(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower())
    without_accents = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", without_accents).strip()


def _match_taxonomy_standalone(raw_text: str, taxonomy: dict) -> tuple[set[str], set[str]]:
    """Matching determinista autocontenido (sin dependencias externas) sobre taxonomy_minsal_v1.json."""
    trace_phrases = [_norm(p) for p in taxonomy.get("trace_phrases", [])]
    neg_phrases = [_norm(p) for p in taxonomy.get("negation_phrases", [])]
    clauses = [c.strip() for c in re.split(r"[\n\r\.;]+", raw_text) if c.strip()]

    direct_codes: set[str] = set()
    trace_codes: set[str] = set()

    for clause in clauses:
        nc = _norm(clause)
        is_trace = any(tp in nc for tp in trace_phrases)
        for al in taxonomy["allergens"]:
            code = al["code"]
            if any(
                re.search(rf"{re.escape(neg)}\s*(?:de\s+)?{re.escape(_norm(t))}(?![a-z0-9])", nc)
                for neg in neg_phrases
                for t in al["direct_terms"]
            ):
                continue
            terms = [d["term"] for d in al.get("hidden_derivatives", [])] + al.get("direct_terms", [])
            if any(re.search(rf"(?<![a-z0-9]){re.escape(_norm(t))}(?![a-z0-9])", nc) for t in terms):
                if is_trace:
                    trace_codes.add(code)
                else:
                    direct_codes.add(code)

    trace_codes -= direct_codes
    return direct_codes, trace_codes

OFF_TAG_TO_MINSAL: dict[str, str] = {
    "en:gluten": "gluten",
    "es:gluten": "gluten",
    "en:milk": "leche",
    "es:leche": "leche",
    "en:eggs": "huevo",
    "es:huevo": "huevo",
    "en:peanuts": "mani",
    "es:cacahuetes": "mani",
    "en:nuts": "frutos_secos",
    "es:frutos-de-cascara": "frutos_secos",
    "en:soybeans": "soya",
    "es:soja": "soya",
    "en:fish": "pescado",
    "es:pescado": "pescado",
    "en:crustaceans": "crustaceos",
    "es:crustaceos": "crustaceos",
    "en:molluscs": "moluscos",
    "es:moluscos": "moluscos",
    "en:sulphur-dioxide-and-sulphites": "sulfitos",
    "es:dioxido-de-azufre-y-sulfitos": "sulfitos",
    "en:sesame-seeds": "sesamo",
    "es:granos-de-sesamo": "sesamo",
    "en:mustard": "mostaza",
    "es:mostaza": "mostaza",
    "en:celery": "apio",
    "es:apio": "apio",
    "en:lupin": "lupino",
    "es:altramuces": "lupino",
}

BASE_NEUTRAL_INGREDIENTS = [
    "agua purificada",
    "azúcar",
    "sal de mar",
    "aceite de maravilla",
    "aceite de canola",
    "harina de arroz",
    "almidón de maíz",
    "almidón modificado de maíz",
    "almidón de papa",
    "maíz molido",
    "pulpa de manzana",
    "pulpa de pera",
    "jugo de limón",
    "ácido cítrico",
    "ácido ascórbico (vitamina C)",
    "cacao en polvo",
    "vainilla natural",
    "canela molida",
    "bicarbonato de sodio",
    "goma xantana",
    "zanahoria deshidratada",
    "cebolla en polvo",
    "ajo en polvo",
    "tomate concentrado",
    "arroz integral inflado",
    "miel de abeja",
    "jarabe de glucosa",
    "aceite de oliva extra virgen",
    "garbanzos cocidos",
    "papas seleccionadas",
]

TRACE_TEMPLATES = [
    "Puede contener trazas de {items}.",
    "Elaborado en líneas que también procesan {items}.",
    "Fabricado en equipos que procesan {items}.",
    "Puede contener {items}.",
    "Contiene trazas de {items}.",
]

NEGATION_TEMPLATES = [
    "Libre de {item}.",
    "Sin {item}.",
    "No contiene {item}.",
    "0% {item}.",
]

HEADERS = [
    "Ingredientes: ",
    "INGREDIENTES: ",
    "Composición: ",
    "",
]


def load_taxonomy() -> dict:
    return json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))


def build_label_list(taxonomy: dict) -> list[str]:
    codes = [a["code"] for a in taxonomy["allergens"]]
    return [f"direct:{c}" for c in codes] + [f"trace:{c}" for c in codes]


def inject_ocr_noise(text: str, rng: random.Random) -> str:
    """Simula ruido leve de OCR real (pérdida de tildes, espacios dobles, mayúsculas)."""
    if rng.random() < 0.35:
        replacements = str.maketrans("áéíóúÁÉÍÓÚ", "aeiouAEIOU")
        text = text.translate(replacements)
    if rng.random() < 0.2:
        text = text.replace(", ", " , ")
    if rng.random() < 0.15:
        text = text.upper()
    return text


def generate_synthetic_examples(taxonomy: dict, num_samples: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    allergens = taxonomy["allergens"]
    label_list = build_label_list(taxonomy)
    label_to_idx = {lbl: i for i, lbl in enumerate(label_list)}

    samples: list[dict] = []

    for _ in range(num_samples):
        # Elegir ingredientes base neutros
        ingredients = rng.sample(BASE_NEUTRAL_INGREDIENTS, k=rng.randint(3, 7))
        direct_codes: set[str] = set()
        trace_codes: set[str] = set()
        negated_phrases: list[str] = []

        # 0 a 3 alérgenos directos o derivados ocultos
        n_direct = rng.choices([0, 1, 2, 3], weights=[0.25, 0.42, 0.23, 0.10])[0]
        chosen_direct = rng.sample(allergens, k=n_direct)

        for al in chosen_direct:
            code = al["code"]
            direct_codes.add(code)
            # 55% derivado oculto (para forzar al Transformer a aprender derivados químicos!)
            if al.get("hidden_derivatives") and rng.random() < 0.55:
                term = rng.choice(al["hidden_derivatives"])["term"]
            else:
                term = rng.choice(al["direct_terms"])
            ingredients.append(term)

        rng.shuffle(ingredients)
        text = rng.choice(HEADERS) + ", ".join(ingredients) + "."

        # 0 a 2 negaciones explícitas (solo sobre alérgenos NO presentes como directos)
        remaining = [a for a in allergens if a["code"] not in direct_codes]
        if remaining and rng.random() < 0.45:
            n_neg = rng.randint(1, min(2, len(remaining)))
            for al in rng.sample(remaining, k=n_neg):
                term = rng.choice(al["direct_terms"][:3])
                negated_phrases.append(rng.choice(NEGATION_TEMPLATES).format(item=term))

        # 0 a 2 trazas (solo sobre alérgenos NO presentes como directos ni negados)
        trace_pool = [a for a in remaining if not any(a["code"] in p for p in negated_phrases)]
        trace_sentence = ""
        if trace_pool and rng.random() < 0.42:
            n_tr = rng.randint(1, min(2, len(trace_pool)))
            chosen_tr = rng.sample(trace_pool, k=n_tr)
            terms = []
            for al in chosen_tr:
                trace_codes.add(al["code"])
                terms.append(rng.choice(al["direct_terms"][:4]))
            joined = " y ".join(terms)
            trace_sentence = rng.choice(TRACE_TEMPLATES).format(items=joined)

        parts = [text]
        if negated_phrases:
            parts.extend(negated_phrases)
        if trace_sentence:
            parts.append(trace_sentence)

        full_text = " ".join(parts)
        full_text = inject_ocr_noise(full_text, rng)

        y = [0] * len(label_list)
        for c in direct_codes:
            y[label_to_idx[f"direct:{c}"]] = 1
        for c in trace_codes:
            y[label_to_idx[f"trace:{c}"]] = 1

        samples.append(
            {
                "text": full_text,
                "labels": y,
                "direct_codes": sorted(direct_codes),
                "trace_codes": sorted(trace_codes),
                "source": "synthetic_minsal",
            }
        )

    return samples


def load_sqlite_scans(db_path: Path, label_list: list[str]) -> list[dict]:
    """Incorpora escaneos reales exitosos desde SQLite (ciclo MLOps de destilación)."""
    if not db_path.exists():
        return []
    label_to_idx = {lbl: i for i, lbl in enumerate(label_list)}
    conn = sqlite3.connect(str(db_path))
    rows = conn.execute(
        """
        SELECT extracted_text, detected_findings_json
        FROM scans
        WHERE status = 'completed' AND length(extracted_text) >= 15
        """
    ).fetchall()
    conn.close()

    out: list[dict] = []
    for raw_text, findings_json in rows:
        try:
            findings = json.loads(findings_json or "[]")
        except Exception:
            continue
        y = [0] * len(label_list)
        direct_codes = set()
        trace_codes = set()
        for f in findings:
            code = f.get("allergen_code")
            cat = f.get("category")
            if cat in ("directo", "derivado_oculto") and f"direct:{code}" in label_to_idx:
                y[label_to_idx[f"direct:{code}"]] = 1
                direct_codes.add(code)
            elif cat == "traza" and f"trace:{code}" in label_to_idx:
                y[label_to_idx[f"trace:{code}"]] = 1
                trace_codes.add(code)
        out.append(
            {
                "text": raw_text.strip(),
                "labels": y,
                "direct_codes": sorted(direct_codes),
                "trace_codes": sorted(trace_codes),
                "source": "sqlite_distilled",
            }
        )
    return out


def fetch_openfoodfacts_chile(limit: int, label_list: list[str], taxonomy: dict) -> list[dict]:
    """
    Descarga listas reales de ingredientes de productos en Chile desde Open Food Facts
    y combina las etiquetas oficiales de OFF con nuestra taxonomía curada MINSAL.
    """
    if limit <= 0:
        return []

    label_to_idx = {lbl: i for i, lbl in enumerate(label_list)}
    collected: list[dict] = []
    seen_texts: set[str] = set()
    page = 1
    max_pages = max(1, (limit // 50) + 5)

    while len(collected) < limit and page <= max_pages:
        params = urllib.parse.urlencode(
            {
                "countries_tags_en": "chile",
                "fields": "ingredients_text_es,ingredients_text,allergens_tags,traces_tags",
                "page_size": 100,
                "page": page,
            }
        )
        url = f"https://cl.openfoodfacts.org/api/v2/search?{params}"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "AllerScanAI/1.0 (TI2082 Academic Project - Chile)"},
        )
        payload = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=25) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                break
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                wait_s = 2.0 * (attempt + 1)
                print(f"[OpenFoodFacts] Aviso en página {page} (intento {attempt + 1}/3): {exc}")
                if attempt < 2:
                    time.sleep(wait_s)
        if payload is None:
            break

        products = payload.get("products") or []
        if not products:
            break

        for prod in products:
            raw_text = (prod.get("ingredients_text_es") or prod.get("ingredients_text") or "").strip()
            if len(raw_text) < 20 or len(raw_text) > 1500:
                continue
            norm_key = raw_text.lower()
            if norm_key in seen_texts:
                continue
            seen_texts.add(norm_key)

            direct_codes: set[str] = set()
            trace_codes: set[str] = set()

            for tag in prod.get("allergens_tags") or []:
                mapped = OFF_TAG_TO_MINSAL.get(str(tag).lower())
                if mapped:
                    direct_codes.add(mapped)
            for tag in prod.get("traces_tags") or []:
                mapped = OFF_TAG_TO_MINSAL.get(str(tag).lower())
                if mapped and mapped not in direct_codes:
                    trace_codes.add(mapped)

            # Enriquecer con la taxonomía curada MINSAL (captura derivados ocultos no etiquetados en OFF)
            tax_direct, tax_trace = _match_taxonomy_standalone(raw_text, taxonomy)
            direct_codes |= tax_direct
            trace_codes = (trace_codes | tax_trace) - direct_codes

            y = [0] * len(label_list)
            for c in direct_codes:
                if f"direct:{c}" in label_to_idx:
                    y[label_to_idx[f"direct:{c}"]] = 1
            for c in trace_codes:
                if f"trace:{c}" in label_to_idx:
                    y[label_to_idx[f"trace:{c}"]] = 1

            collected.append(
                {
                    "text": raw_text,
                    "labels": y,
                    "direct_codes": sorted(direct_codes),
                    "trace_codes": sorted(trace_codes),
                    "source": "openfoodfacts_chile",
                }
            )
            if len(collected) >= limit:
                break

        page += 1
        time.sleep(1.5)

    return collected


def load_cached_openfoodfacts(cache_path: Path) -> list[dict]:
    if not cache_path.exists():
        return []
    return [
        json.loads(line)
        for line in cache_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Construir dataset multi-etiqueta para BETO")
    parser.add_argument("--samples", type=int, default=1600, help="Cantidad de ejemplos sintéticos curados")
    parser.add_argument(
        "--openfoodfacts",
        type=int,
        default=0,
        help="Cantidad de etiquetas reales de productos chilenos a descargar desde Open Food Facts",
    )
    parser.add_argument(
        "--off-cache",
        type=Path,
        default=OUT_DIR / "openfoodfacts_chile.jsonl",
        help="Archivo JSONL predescargado de Open Food Facts Chile (se reutiliza automáticamente si existe)",
    )
    parser.add_argument(
        "--refresh-off",
        action="store_true",
        help="Forzar descarga nueva desde Open Food Facts y sobrescribir el caché",
    )
    parser.add_argument("--val-ratio", type=float, default=0.15, help="Fracción de validación")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--sqlite-db",
        type=Path,
        default=ROOT_DIR / "backend" / "data" / "allerscan.db",
        help="Ruta opcional a SQLite para sumar escaneos reales destilados",
    )
    args = parser.parse_args()

    taxonomy = load_taxonomy()
    label_list = build_label_list(taxonomy)

    data = generate_synthetic_examples(taxonomy, args.samples, args.seed)
    off_rows: list[dict] = []
    if args.off_cache.exists() and not args.refresh_off:
        off_rows = load_cached_openfoodfacts(args.off_cache)
        if args.openfoodfacts > 0:
            off_rows = off_rows[: args.openfoodfacts]
    elif args.openfoodfacts > 0:
        off_rows = fetch_openfoodfacts_chile(args.openfoodfacts, label_list, taxonomy)
        if off_rows:
            args.off_cache.parent.mkdir(parents=True, exist_ok=True)
            with open(args.off_cache, "w", encoding="utf-8") as f:
                for row in off_rows:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"Caché OpenFoodFacts guardado en: {args.off_cache} ({len(off_rows)} productos)")
    real_rows = load_sqlite_scans(args.sqlite_db, label_list)
    data.extend(off_rows)
    data.extend(real_rows)

    rng = random.Random(args.seed)
    rng.shuffle(data)

    split_idx = max(1, int(len(data) * (1.0 - args.val_ratio)))
    train_data = data[:split_idx]
    val_data = data[split_idx:]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "labels.json").write_text(
        json.dumps(
            {
                "taxonomy_version": taxonomy.get("taxonomy_version", "1.0.0"),
                "labels": label_list,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    with open(OUT_DIR / "train.jsonl", "w", encoding="utf-8") as f:
        for row in train_data:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    with open(OUT_DIR / "val.jsonl", "w", encoding="utf-8") as f:
        for row in val_data:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Dataset generado en {OUT_DIR}")
    print(
        f"  Total ejemplos : {len(data)} "
        f"(sintéticos: {args.samples}, OpenFoodFacts Chile: {len(off_rows)}, SQLite reales: {len(real_rows)})"
    )
    print(f"  Train / Val    : {len(train_data)} / {len(val_data)}")
    print(f"  Etiquetas      : {len(label_list)} (14 direct/hidden + 14 trace)")


if __name__ == "__main__":
    main()

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..config import ROOT_DIR
from ..schemas import LLMExtractionOutput, LLMFinding, LLMNegation
from .taxonomy_matcher import analyze_text_with_taxonomy, get_allergen_name_map

DEFAULT_BETO_DIR = ROOT_DIR / "ml" / "artifacts" / "beto_allergens"


def is_beto_available(model_dir: Path | None = None) -> bool:
    target = model_dir or DEFAULT_BETO_DIR
    return (
        (target / "model.onnx").exists()
        and (target / "tokenizer.json").exists()
        and (target / "labels.json").exists()
    )


@lru_cache(maxsize=2)
def _load_beto_bundle(model_dir_str: str):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    target = Path(model_dir_str)
    meta = json.loads((target / "labels.json").read_text(encoding="utf-8"))
    tokenizer = Tokenizer.from_file(str(target / "tokenizer.json"))
    max_len = int(meta.get("max_length", 256))
    pad_id = tokenizer.token_to_id("[PAD]")
    if pad_id is None:
        pad_id = 0
    tokenizer.enable_truncation(max_length=max_len)
    tokenizer.enable_padding(length=max_len, pad_id=pad_id, pad_token="[PAD]")

    session = ort.InferenceSession(
        str(target / "model.onnx"),
        providers=["CPUExecutionProvider"],
    )
    return session, tokenizer, meta


def classify_with_beto_onnx(
    raw_text: str,
    ocr_confidence: float,
    model_dir: Path | None = None,
) -> LLMExtractionOutput:
    """
    Ejecuta inferencia local en CPU con BETO exportado a ONNX (Nivel 2)
    y enriquece los hallazgos con evidencia exacta de la taxonomía MINSAL.
    """
    target = model_dir or DEFAULT_BETO_DIR
    session, tokenizer, meta = _load_beto_bundle(str(target))

    encoded = tokenizer.encode(raw_text)
    input_ids = np.array([encoded.ids], dtype=np.int64)
    attention_mask = np.array([encoded.attention_mask], dtype=np.int64)

    logits = session.run(
        None,
        {"input_ids": input_ids, "attention_mask": attention_mask},
    )[0][0]
    probs = 1.0 / (1.0 + np.exp(-logits))

    threshold = float(meta.get("threshold", 0.40))
    labels: list[str] = meta["labels"]
    name_map = get_allergen_name_map()

    # Evidencia exacta de términos y negaciones desde la taxonomía MINSAL
    tax_findings, tax_negations = analyze_text_with_taxonomy(raw_text, user_allergen_codes=set())
    tax_by_key = {(f.allergen_code, f.category): f for f in tax_findings}

    findings: list[LLMFinding] = []
    for label, prob in zip(labels, probs):
        score = float(prob)
        if score < threshold:
            continue
        prefix, _, code = label.partition(":")
        if code not in name_map:
            continue

        if prefix == "trace":
            cat = "traza"
            tax_match = tax_by_key.get((code, "traza"))
            findings.append(
                LLMFinding(
                    allergen_code=code,
                    category="traza",
                    matched_term=tax_match.matched_term if tax_match else f"trazas de {name_map[code].lower()}",
                    evidence_snippet=tax_match.evidence_snippet if tax_match else raw_text[:90],
                    confidence=round(score, 3),
                    explanation_es=(
                        tax_match.explanation_es
                        if tax_match
                        else f"BETO detectó advertencia de contaminación cruzada ({name_map[code]})."
                    ),
                )
            )
        else:
            # Preferir explicación de derivado oculto si la taxonomía lo identificó así
            tax_match = tax_by_key.get((code, "derivado_oculto")) or tax_by_key.get((code, "directo"))
            cat = tax_match.category if tax_match else "directo"
            findings.append(
                LLMFinding(
                    allergen_code=code,
                    category=cat,
                    matched_term=tax_match.matched_term if tax_match else name_map[code].lower(),
                    evidence_snippet=tax_match.evidence_snippet if tax_match else raw_text[:90],
                    confidence=round(score, 3),
                    explanation_es=(
                        tax_match.explanation_es
                        if tax_match
                        else f"BETO detectó presencia de {name_map[code]} en la lista de ingredientes."
                    ),
                )
            )

    return LLMExtractionOutput(
        is_readable_ingredients_label=True,
        unreadable_reason=None,
        ocr_confidence=ocr_confidence,
        raw_ingredients_text=raw_text,
        findings=findings,
        negations_detected=[
            LLMNegation(allergen_code=n.allergen_code, matched_phrase=n.matched_phrase)
            for n in tax_negations
        ],
    )

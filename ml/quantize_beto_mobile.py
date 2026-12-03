#!/usr/bin/env python3
"""
Cuantiza el modelo BETO ONNX (FP32, ~420 MB) a INT8 (~110 MB) para ejecución
100% offline en Android con ONNX Runtime Mobile, extrae vocab.txt desde
tokenizer.json y copia todos los assets necesarios a android/app/src/main/assets/.
"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
from onnxruntime.quantization import QuantType, quantize_dynamic
from tokenizers import Tokenizer

ROOT_DIR = Path(__file__).resolve().parents[1]
BETO_DIR = ROOT_DIR / "ml" / "artifacts" / "beto_allergens"
TAXONOMY_SRC = ROOT_DIR / "backend" / "app" / "data" / "taxonomy_minsal_v1.json"
ANDROID_ASSETS_DIR = ROOT_DIR / "android" / "app" / "src" / "main" / "assets"
ANDROID_BETO_DIR = ANDROID_ASSETS_DIR / "beto"

SAMPLE_CASES = [
    "Ingredientes: harina de trigo fortificada, azúcar, suero de leche en polvo, aceite vegetal, lecitina de soya, sal.",
    "Ingredientes: agua, avena integral, aceite de maravilla. Puede contener trazas de maní y frutos secos.",
    "Ingredientes: arroz integral, sal de mar. Producto libre de gluten y sin leche.",
    "Ingredientes: crema vegetal, caseinato de sodio, huevo líquido pasteurizado, mostaza en polvo.",
    "Ingredientes: filete de salmón, sal, especias. Elaborado en líneas que también procesan crustáceos y moluscos.",
]


def extract_vocab_txt(tokenizer_json_path: Path, out_vocab_path: Path) -> int:
    data = json.loads(tokenizer_json_path.read_text(encoding="utf-8"))
    vocab: dict[str, int] = data["model"]["vocab"]
    max_id = max(vocab.values())
    ordered = [""] * (max_id + 1)
    for token, idx in vocab.items():
        ordered[idx] = token
    out_vocab_path.write_text("\n".join(ordered) + "\n", encoding="utf-8")
    return len(ordered)


def verify_parity(fp32_path: Path, int8_path: Path, tokenizer_path: Path, labels_path: Path) -> None:
    meta = json.loads(labels_path.read_text(encoding="utf-8"))
    labels: list[str] = meta["labels"]
    max_len = int(meta.get("max_length", 256))
    threshold = float(meta.get("threshold", 0.5))

    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    pad_id = tokenizer.token_to_id("[PAD]")
    if pad_id is None:
        pad_id = 1
    tokenizer.enable_truncation(max_length=max_len)
    tokenizer.enable_padding(length=max_len, pad_id=pad_id, pad_token="[PAD]")

    sess_fp32 = ort.InferenceSession(str(fp32_path), providers=["CPUExecutionProvider"])
    sess_int8 = ort.InferenceSession(str(int8_path), providers=["CPUExecutionProvider"])

    matches = 0
    total_labels = 0
    max_prob_diff = 0.0
    fp32_ms = []
    int8_ms = []

    for text in SAMPLE_CASES:
        enc = tokenizer.encode(text)
        inputs = {
            "input_ids": np.array([enc.ids], dtype=np.int64),
            "attention_mask": np.array([enc.attention_mask], dtype=np.int64),
        }

        t0 = time.perf_counter()
        logits_fp32 = sess_fp32.run(None, inputs)[0][0]
        fp32_ms.append((time.perf_counter() - t0) * 1000)

        t1 = time.perf_counter()
        logits_int8 = sess_int8.run(None, inputs)[0][0]
        int8_ms.append((time.perf_counter() - t1) * 1000)

        probs_fp32 = 1.0 / (1.0 + np.exp(-logits_fp32))
        probs_int8 = 1.0 / (1.0 + np.exp(-logits_int8))

        diff = float(np.max(np.abs(probs_fp32 - probs_int8)))
        max_prob_diff = max(max_prob_diff, diff)

        preds_fp32 = probs_fp32 >= threshold
        preds_int8 = probs_int8 >= threshold
        matches += int(np.sum(preds_fp32 == preds_int8))
        total_labels += len(labels)

        detected_fp32 = [lbl for lbl, ok in zip(labels, preds_fp32) if ok]
        detected_int8 = [lbl for lbl, ok in zip(labels, preds_int8) if ok]
        print(f"  Caso: {text[:68]}...")
        print(f"    FP32: {detected_fp32}")
        print(f"    INT8: {detected_int8}")

    agreement = (matches / total_labels) * 100.0
    print(f"\nParidad binaria FP32 vs INT8: {agreement:.2f}% ({matches}/{total_labels})")
    print(f"Diferencia máxima de probabilidad: {max_prob_diff:.4f}")
    print(
        f"Latencia promedio CPU -> FP32: {np.mean(fp32_ms):.1f} ms | INT8: {np.mean(int8_ms):.1f} ms"
    )


def main() -> None:
    fp32_model = BETO_DIR / "model.onnx"
    tokenizer_json = BETO_DIR / "tokenizer.json"
    labels_json = BETO_DIR / "labels.json"

    for required in (fp32_model, tokenizer_json, labels_json, TAXONOMY_SRC):
        if not required.exists():
            raise FileNotFoundError(f"Archivo requerido no encontrado: {required}")

    int8_model = BETO_DIR / "model_int8.onnx"
    print(f"Cuantizando {fp32_model} -> {int8_model} (INT8 dinámico)...")
    t0 = time.perf_counter()
    quantize_dynamic(
        model_input=str(fp32_model),
        model_output=str(int8_model),
        weight_type=QuantType.QInt8,
        op_types_to_quantize=["MatMul", "Gemm"],
    )
    elapsed = time.perf_counter() - t0
    fp32_mb = fp32_model.stat().st_size / (1024 * 1024)
    int8_mb = int8_model.stat().st_size / (1024 * 1024)
    print(f"Listo en {elapsed:.1f}s: {fp32_mb:.1f} MB -> {int8_mb:.1f} MB ({int8_mb / fp32_mb * 100:.1f}%)")

    print("\nVerificando paridad de predicciones FP32 vs INT8...")
    verify_parity(fp32_model, int8_model, tokenizer_json, labels_json)

    ANDROID_BETO_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(int8_model, ANDROID_BETO_DIR / "model_int8.onnx")
    shutil.copy2(labels_json, ANDROID_BETO_DIR / "labels.json")
    vocab_size = extract_vocab_txt(tokenizer_json, ANDROID_BETO_DIR / "vocab.txt")
    shutil.copy2(TAXONOMY_SRC, ANDROID_ASSETS_DIR / "taxonomy_minsal_v1.json")

    print(f"\nAssets móviles copiados a {ANDROID_ASSETS_DIR}:")
    print(f"  - beto/model_int8.onnx ({int8_mb:.1f} MB)")
    print(f"  - beto/labels.json")
    print(f"  - beto/vocab.txt ({vocab_size} tokens)")
    print(f"  - taxonomy_minsal_v1.json")


if __name__ == "__main__":
    main()

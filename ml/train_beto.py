#!/usr/bin/env python3
"""
Fine-tuning de BETO (dccuchile/bert-base-spanish-wwm-cased) para detección multi-etiqueta
de los 14 alérgenos MINSAL (directos/derivados ocultos y trazas) + exportación a ONNX.

Ejecución recomendada:
  - En Google Colab (GPU T4 gratis, ~2 minutos): usa `ml/AllerScan_BETO_Colab.ipynb`.
  - En local (Python 3.11 + ml/requirements-train.txt):
      python3.11 ml/train_beto.py --epochs 4 --batch-size 16
"""

import argparse
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import f1_score, precision_score, recall_score
from torch.utils.data import Dataset
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
)

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "ml" / "data"
ARTIFACT_DIR = ROOT_DIR / "ml" / "artifacts" / "beto_allergens"
DEFAULT_MODEL = "dccuchile/bert-base-spanish-wwm-cased"


class AllergenDataset(Dataset):
    def __init__(self, jsonl_path: Path, tokenizer, max_length: int = 256):
        self.rows = [
            json.loads(line)
            for line in jsonl_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, idx: int) -> dict:
        row = self.rows[idx]
        enc = self.tokenizer(
            row["text"],
            truncation=True,
            max_length=self.max_length,
            padding="max_length",
            return_tensors="pt",
        )
        item = {k: v.squeeze(0) for k, v in enc.items()}
        item["labels"] = torch.tensor(row["labels"], dtype=torch.float32)
        return item


def compute_metrics_fn(threshold: float = 0.40):
    def compute_metrics(eval_pred):
        logits, labels = eval_pred
        probs = 1.0 / (1.0 + np.exp(-logits))
        preds = (probs >= threshold).astype(int)
        labels_int = labels.astype(int)
        return {
            "micro_recall": float(recall_score(labels_int, preds, average="micro", zero_division=0)),
            "micro_precision": float(precision_score(labels_int, preds, average="micro", zero_division=0)),
            "micro_f1": float(f1_score(labels_int, preds, average="micro", zero_division=0)),
            "macro_recall": float(recall_score(labels_int, preds, average="macro", zero_division=0)),
        }

    return compute_metrics


def export_to_onnx(model, tokenizer, output_dir: Path, max_length: int = 256) -> Path:
    model.eval()
    model.to("cpu")

    dummy = tokenizer(
        "Ingredientes: harina de trigo, caseinato de sodio. Puede contener trazas de maní.",
        truncation=True,
        max_length=max_length,
        padding="max_length",
        return_tensors="pt",
    )

    onnx_path = output_dir / "model.onnx"
    torch.onnx.export(
        model,
        (dummy["input_ids"], dummy["attention_mask"]),
        str(onnx_path),
        input_names=["input_ids", "attention_mask"],
        output_names=["logits"],
        dynamic_axes={
            "input_ids": {0: "batch_size", 1: "seq_len"},
            "attention_mask": {0: "batch_size", 1: "seq_len"},
            "logits": {0: "batch_size"},
        },
        opset_version=17,
        dynamo=False,
    )
    return onnx_path


class WeightedMultiLabelTrainer(Trainer):
    """Compensa el desbalance entre las 28 clases (cada alérgeno aparece en ~7% de las etiquetas)."""

    def __init__(self, *args, pos_weight: torch.Tensor | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.pos_weight = pos_weight

    def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
        labels = inputs.pop("labels")
        outputs = model(**inputs)
        logits = outputs.logits
        loss_fn = nn.BCEWithLogitsLoss(
            pos_weight=self.pos_weight.to(logits.device) if self.pos_weight is not None else None
        )
        loss = loss_fn(logits, labels)
        return (loss, outputs) if return_outputs else loss


def compute_pos_weights(train_ds: AllergenDataset, cap: float = 10.0) -> torch.Tensor:
    matrix = np.array([r["labels"] for r in train_ds.rows], dtype=np.float32)
    pos_counts = np.maximum(matrix.sum(axis=0), 1.0)
    neg_counts = np.maximum(len(matrix) - pos_counts, 1.0)
    weights = np.clip(neg_counts / pos_counts, 1.0, cap)
    return torch.tensor(weights, dtype=torch.float32)


def main() -> None:
    parser = argparse.ArgumentParser(description="Entrenar BETO multi-etiqueta y exportar a ONNX")
    parser.add_argument("--model-name", type=str, default=DEFAULT_MODEL)
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=5e-5)
    parser.add_argument("--max-length", type=int, default=256)
    parser.add_argument("--threshold", type=float, default=0.50, help="Umbral calibrado con pos_weight para alto Recall")
    parser.add_argument("--output-dir", type=Path, default=ARTIFACT_DIR)
    args = parser.parse_args()

    labels_meta = json.loads((DATA_DIR / "labels.json").read_text(encoding="utf-8"))
    labels = labels_meta["labels"]
    num_labels = len(labels)

    print(f"Cargando modelo base: {args.model_name} ({num_labels} etiquetas)")
    tokenizer = AutoTokenizer.from_pretrained(args.model_name)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.model_name,
        num_labels=num_labels,
        problem_type="multi_label_classification",
    )

    train_ds = AllergenDataset(DATA_DIR / "train.jsonl", tokenizer, max_length=args.max_length)
    val_ds = AllergenDataset(DATA_DIR / "val.jsonl", tokenizer, max_length=args.max_length)
    pos_weight = compute_pos_weights(train_ds, cap=10.0)
    print(f"pos_weight promedio por desbalance de clases: {pos_weight.mean().item():.2f}x")

    ckpt_dir = ROOT_DIR / "ml" / "checkpoints"
    training_args = TrainingArguments(
        output_dir=str(ckpt_dir),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        learning_rate=args.lr,
        warmup_ratio=0.1,
        weight_decay=0.01,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="micro_f1",
        greater_is_better=True,
        logging_steps=25,
        fp16=torch.cuda.is_available(),
        report_to="none",
    )

    trainer = WeightedMultiLabelTrainer(
        model=model,
        args=training_args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        compute_metrics=compute_metrics_fn(args.threshold),
        pos_weight=pos_weight,
    )

    trainer.train()
    metrics = trainer.evaluate()
    print("Métricas finales en validación:", json.dumps(metrics, indent=2))

    args.output_dir.mkdir(parents=True, exist_ok=True)
    tokenizer.save_pretrained(str(args.output_dir))
    onnx_path = export_to_onnx(trainer.model, tokenizer, args.output_dir, max_length=args.max_length)

    meta_out = {
        "base_model": args.model_name,
        "taxonomy_version": labels_meta.get("taxonomy_version", "1.0.0"),
        "max_length": args.max_length,
        "threshold": args.threshold,
        "labels": labels,
        "validation_metrics": metrics,
    }
    (args.output_dir / "labels.json").write_text(
        json.dumps(meta_out, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Modelo ONNX exportado en: {onnx_path}")
    print("Copia la carpeta `ml/artifacts/beto_allergens/` a tu proyecto y activa AI_ENGINE_MODE=hybrid en .env.")


if __name__ == "__main__":
    main()

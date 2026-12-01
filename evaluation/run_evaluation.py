#!/usr/bin/env python3
"""
Script de evaluación cuantitativa para AllerScan AI (Criterios 3.1.3 y 3.1.4).

Soporta dos modos:
  - text-only: Evalúa la taxonomía MINSAL, detección de derivados/trazas/negaciones y
               el cálculo del semáforo sobre el campo `reference_text` del golden dataset.
  - image-pipeline: Ejecuta el pipeline completo (OpenCV + Guardrail + Gemini/Demo + Taxonomía)
                    sobre las fotografías reales indicadas en `image_path`.

Calcula y guarda en `evaluation/reports/`:
  - Recall en alérgenos (meta >= 90%)
  - Accuracy global del semáforo (meta >= 85%)
  - Matriz de confusión (APTO / PRECAUCION_TRAZAS / NO_APTO / BLOQUEADO)
  - Tiempo promedio de respuesta en ms (meta < 10.000 ms)
"""

import argparse
import csv
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.pipeline.orchestrator import compute_traffic_light_verdict, run_allerscan_pipeline
from app.pipeline.prompts import PROMPT_VERSION
from app.pipeline.taxonomy_matcher import analyze_text_with_taxonomy, get_taxonomy_version

VERDICT_LABELS = ["APTO", "PRECAUCION_TRAZAS", "NO_APTO", "BLOQUEADO"]


def load_dataset(path: Path) -> list[dict]:
    if path.suffix.lower() == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    if path.suffix.lower() == ".csv":
        rows = []
        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(
                    {
                        "case_id": row["case_id"],
                        "product_name": row["product_name"],
                        "image_path": row["image_path"],
                        "user_profile": [x for x in row["user_profile"].split("|") if x],
                        "strict_traces": row["strict_traces"].strip().lower() == "true",
                        "reference_text": row["reference_text"],
                        "expected_allergens": [x for x in row["expected_allergens"].split("|") if x],
                        "expected_traces": [x for x in row["expected_traces"].split("|") if x],
                        "expected_verdict": row["expected_verdict"].strip(),
                    }
                )
        return rows
    raise ValueError("El dataset debe ser .json o .csv")


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluación cuantitativa AllerScan AI")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=ROOT_DIR / "evaluation" / "golden_dataset.template.json",
        help="Ruta al golden dataset (.json o .csv)",
    )
    parser.add_argument(
        "--mode",
        choices=["text-only", "image-pipeline"],
        default="text-only",
        help="text-only evalúa taxonomía+semáforo; image-pipeline evalúa fotos reales end-to-end",
    )
    args = parser.parse_args()

    cases = load_dataset(args.dataset)
    if not cases:
        print("El dataset está vacío.")
        sys.exit(1)

    confusion = {real: {pred: 0 for pred in VERDICT_LABELS} for real in VERDICT_LABELS}
    verdict_hits = 0
    tp_allergens = 0
    fn_allergens = 0
    fp_allergens = 0
    latencies_ms: list[int] = []
    detailed_cases = []

    for case in cases:
        user_profile = set(case.get("user_profile", []))
        strict_traces = bool(case.get("strict_traces", False))
        expected_verdict = case["expected_verdict"]
        expected_direct = set(case.get("expected_allergens", []))
        expected_traces = set(case.get("expected_traces", []))
        expected_all = expected_direct | expected_traces

        if args.mode == "text-only":
            t0 = time.perf_counter()
            findings, _ = analyze_text_with_taxonomy(case["reference_text"], user_profile)
            pred_verdict, summary = compute_traffic_light_verdict(findings, user_profile, strict_traces)
            latency_ms = max(1, int((time.perf_counter() - t0) * 1000))
            predicted_all = {f.allergen_code for f in findings}
        else:
            img_path = ROOT_DIR / case["image_path"]
            if not img_path.exists():
                raise FileNotFoundError(
                    f"No se encontró la foto {img_path} para {case['case_id']}. "
                    "Coloca tus fotos reales en evaluation/images/ o usa --mode text-only."
                )
            output = run_allerscan_pipeline(
                image_bytes=img_path.read_bytes(),
                user_allergen_codes=user_profile,
                strict_traces=strict_traces,
                filename_hint=case["product_name"],
            )
            pred_verdict = output.verdict
            summary = output.summary_es
            latency_ms = output.metadata.latency_ms
            predicted_all = {f.allergen_code for f in output.findings}

        latencies_ms.append(latency_ms)

        if expected_verdict in confusion and pred_verdict in confusion[expected_verdict]:
            confusion[expected_verdict][pred_verdict] += 1
        if pred_verdict == expected_verdict:
            verdict_hits += 1

        tp = len(expected_all & predicted_all)
        fn = len(expected_all - predicted_all)
        fp = len(predicted_all - expected_all)
        tp_allergens += tp
        fn_allergens += fn
        fp_allergens += fp

        detailed_cases.append(
            {
                "case_id": case["case_id"],
                "product_name": case["product_name"],
                "expected_verdict": expected_verdict,
                "predicted_verdict": pred_verdict,
                "match": pred_verdict == expected_verdict,
                "expected_allergens_all": sorted(expected_all),
                "predicted_allergens_all": sorted(predicted_all),
                "latency_ms": latency_ms,
                "summary_es": summary,
            }
        )

    recall = tp_allergens / (tp_allergens + fn_allergens) if (tp_allergens + fn_allergens) else 1.0
    precision = tp_allergens / (tp_allergens + fp_allergens) if (tp_allergens + fp_allergens) else 1.0
    accuracy = verdict_hits / len(cases)
    avg_latency_ms = sum(latencies_ms) / len(latencies_ms)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": str(args.dataset.name),
        "evaluation_mode": args.mode,
        "taxonomy_version": get_taxonomy_version(),
        "prompt_version": PROMPT_VERSION,
        "total_cases": len(cases),
        "metrics": {
            "allergen_recall": round(recall, 4),
            "allergen_precision": round(precision, 4),
            "verdict_accuracy": round(accuracy, 4),
            "avg_latency_ms": round(avg_latency_ms, 2),
            "tp_allergens": tp_allergens,
            "fn_allergens": fn_allergens,
            "fp_allergens": fp_allergens,
            "meets_recall_target_90": recall >= 0.90,
            "meets_accuracy_target_85": accuracy >= 0.85,
            "meets_latency_target_10s": avg_latency_ms < 10000.0,
        },
        "confusion_matrix": confusion,
        "cases": detailed_cases,
    }

    reports_dir = ROOT_DIR / "evaluation" / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    out_json = reports_dir / f"eval_{args.mode}_latest.json"
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=" * 60)
    print(f"AllerScan AI — Reporte de Evaluación ({args.mode})")
    print(f"Casos evaluados : {len(cases)}")
    print(f"Recall alérgenos: {recall * 100:.1f}%  (Meta >= 90%)")
    print(f"Precisión       : {precision * 100:.1f}%")
    print(f"Accuracy global : {accuracy * 100:.1f}%  (Meta >= 85%)")
    print(f"Latencia media  : {avg_latency_ms:.1f} ms (Meta < 10.000 ms)")
    print(f"Reporte guardado: {out_json}")
    print("=" * 60)


if __name__ == "__main__":
    main()

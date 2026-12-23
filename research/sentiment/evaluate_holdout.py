#!/usr/bin/env python3
"""Evaluate the preselected DeepSeek v1 instrument on the sealed holdout."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from research.sentiment.evaluate_development import (
    evaluate_deepseek,
    prepare_reference,
    read_jsonl,
)


def evaluate(reference_path: Path, input_path: Path, output_path: Path) -> dict:
    read = lambda path: pd.read_csv(path, dtype=str, keep_default_na=False)
    reference = prepare_reference(read(reference_path), read(input_path))
    if len(reference) != 120:
        raise ValueError(f"Expected exactly 120 holdout rows, got {len(reference)}")
    metrics = evaluate_deepseek(reference, read_jsonl(output_path))
    truth = reference.reference_sentiment
    predicted = read_jsonl(output_path).loc[reference.index, "equity_sentiment"]
    always_u_accuracy = float(truth.eq("U").mean())
    metrics["always_u_accuracy"] = always_u_accuracy
    metrics["accuracy_gain_over_always_u"] = metrics["exact_accuracy"] - always_u_accuracy
    metrics["non_u_exact_accuracy"] = float(predicted[truth.ne("U")].eq(truth[truth.ne("U")]).mean()) if truth.ne("U").any() else None
    checks = {
        "exact_accuracy_at_least_0_60": metrics["exact_accuracy"] >= 0.60,
        "accuracy_gain_over_always_u_at_least_0_05": metrics["accuracy_gain_over_always_u"] >= 0.05,
        "nominal_kappa_at_least_0_40": metrics["nominal_kappa"] >= 0.40,
        "u_recall_at_least_0_50": metrics["u_recall"] is not None and metrics["u_recall"] >= 0.50,
        "u_precision_at_least_0_80": metrics["u_precision"] is not None and metrics["u_precision"] >= 0.80,
    }
    return {"metrics": metrics, "predeclared_checks": checks, "passes_all": all(checks.values())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=Path("data/general_sentiment_v1_reference.csv"))
    parser.add_argument("--holdout-input", type=Path, default=Path("data/general_sentiment_v1_holdout_input.csv"))
    parser.add_argument("--deepseek", type=Path, default=Path("data/general_sentiment_v1_holdout_deepseek.jsonl"))
    args = parser.parse_args()
    print(json.dumps(evaluate(args.reference, args.holdout_input, args.deepseek), indent=2))


if __name__ == "__main__":
    main()

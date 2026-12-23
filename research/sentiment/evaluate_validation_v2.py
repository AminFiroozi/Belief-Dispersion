#!/usr/bin/env python3
"""Evaluate the frozen DeepSeek v3 candidate against the v2 reference."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.metrics import cohen_kappa_score, confusion_matrix

from research.sentiment.evaluate_development import read_jsonl


LABELS = list("ABCDEU")
MODEL_LABELS = LABELS + ["N"]


def wilson(successes: int, n: int) -> list[float] | None:
    if not n:
        return None
    interval = binomtest(successes, n).proportion_ci(confidence_level=0.95, method="wilson")
    return [float(interval.low), float(interval.high)]


def bootstrap_interval(truth: pd.Series, predicted: pd.Series, statistic, seed: int = 20261120) -> list[float]:
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(5000):
        index = rng.integers(0, len(truth), len(truth))
        value = statistic(truth.iloc[index], predicted.iloc[index])
        if np.isfinite(value):
            values.append(value)
    return [float(x) for x in np.quantile(values, [0.025, 0.975])]


def c_balanced_accuracy(truth: pd.Series, predicted: pd.Series) -> float:
    actual_c = truth.eq("C")
    sensitivity = predicted[actual_c].eq("C").mean()
    specificity = predicted[~actual_c].isin(["A", "B", "D", "E", "U"]).mean()
    return float((sensitivity + specificity) / 2)


def evaluate(reference_path: Path, input_path: Path, output_path: Path) -> dict:
    read = lambda path: pd.read_csv(path, dtype=str, keep_default_na=False)
    reference = read(reference_path).set_index("sample_id")
    blinded = read(input_path).set_index("sample_id")
    model = read_jsonl(output_path)
    if len(reference) != 120 or set(reference.index) != set(blinded.index) or set(reference.index) != set(model.index):
        raise ValueError("Reference, blinded input, and model output must contain exactly the same 120 IDs")
    if not reference.headline.equals(blinded.reindex(reference.index).headline):
        raise ValueError("Blinded input headlines differ from the frozen reference")
    required = {"headline_usable", "market_relevance", "equity_sentiment"}
    if not required <= set(model.columns):
        raise ValueError("Model output lacks v2 fields")

    model = model.reindex(reference.index)
    usability_correct = reference.reference_usable.eq(model.headline_usable)
    reference_usable = reference.reference_usable.eq("Y")
    truth = reference.loc[reference_usable, "reference_sentiment"]
    predicted = model.loc[reference_usable, "equity_sentiment"].where(model.loc[reference_usable, "headline_usable"].eq("Y"), "N")
    exact = truth.eq(predicted)
    always_c = truth.eq("C").mean()
    kappa = float(cohen_kappa_score(truth, predicted, labels=MODEL_LABELS))
    balanced = c_balanced_accuracy(truth, predicted)
    ref_u = truth.eq("U")
    pred_u = predicted.eq("U")
    u_recall = float(pred_u[ref_u].mean()) if ref_u.any() else None
    u_precision = float(ref_u[pred_u].mean()) if pred_u.any() else None
    relevance_joint = reference_usable & model.headline_usable.eq("Y")
    relevance_correct = reference.loc[relevance_joint, "reference_relevance"].eq(model.loc[relevance_joint, "market_relevance"])
    direction = {"A": "negative", "B": "negative", "C": "neutral", "D": "positive", "E": "positive"}
    both_determinate = truth.isin(direction) & predicted.isin(direction)
    direction_correct = truth[both_determinate].map(direction).eq(predicted[both_determinate].map(direction))

    unusable_reference_n = int(reference.reference_usable.eq("N").sum())
    usability_gate_applicable = unusable_reference_n >= 5
    u_gate_applicable = int(ref_u.sum()) >= 10 and int(pred_u.sum()) >= 10
    checks = {
        "all_120_schema_valid": True,
        "usability_accuracy_at_least_0_95": bool(usability_correct.mean() >= 0.95) if usability_gate_applicable else None,
        "exact_sentiment_at_least_0_65": bool(exact.mean() >= 0.65),
        "gain_over_always_c_at_least_0_05": bool(exact.mean() - always_c >= 0.05),
        "nominal_kappa_at_least_0_40": bool(kappa >= 0.40),
        "c_vs_non_c_balanced_accuracy_at_least_0_65": bool(balanced >= 0.65),
        "u_precision_and_recall_at_least_0_60": bool(u_precision >= 0.60 and u_recall >= 0.60) if u_gate_applicable else None,
    }
    applicable = [value for value in checks.values() if value is not None]
    return {
        "metrics": {
            "n": len(reference),
            "reference_unusable_n": unusable_reference_n,
            "usability_accuracy": float(usability_correct.mean()),
            "usability_accuracy_95_wilson": wilson(int(usability_correct.sum()), len(usability_correct)),
            "jointly_usable_n": int(relevance_joint.sum()),
            "relevance_accuracy_jointly_usable": float(relevance_correct.mean()),
            "relevance_accuracy_95_wilson": wilson(int(relevance_correct.sum()), len(relevance_correct)),
            "reference_sentiment_counts": truth.value_counts().to_dict(),
            "prediction_sentiment_counts": predicted.value_counts().to_dict(),
            "exact_sentiment_accuracy": float(exact.mean()),
            "exact_sentiment_accuracy_95_wilson": wilson(int(exact.sum()), len(exact)),
            "always_c_accuracy": float(always_c),
            "always_c_accuracy_95_wilson": wilson(int(truth.eq("C").sum()), len(truth)),
            "gain_over_always_c": float(exact.mean() - always_c),
            "nominal_kappa": kappa,
            "nominal_kappa_95_bootstrap": bootstrap_interval(truth, predicted, lambda a, b: cohen_kappa_score(a, b, labels=MODEL_LABELS)),
            "c_vs_non_c_balanced_accuracy": balanced,
            "c_vs_non_c_balanced_accuracy_95_bootstrap": bootstrap_interval(truth, predicted, c_balanced_accuracy),
            "reference_u_n": int(ref_u.sum()),
            "prediction_u_n": int(pred_u.sum()),
            "u_recall": u_recall,
            "u_recall_95_wilson": wilson(int((pred_u & ref_u).sum()), int(ref_u.sum())),
            "u_precision": u_precision,
            "u_precision_95_wilson": wilson(int((pred_u & ref_u).sum()), int(pred_u.sum())),
            "directional_accuracy_when_both_determinate": float(direction_correct.mean()) if len(direction_correct) else None,
            "directional_accuracy_95_wilson": wilson(int(direction_correct.sum()), len(direction_correct)),
            "n_both_determinate": int(both_determinate.sum()),
            "usability_confusion_labels": ["Y", "N"],
            "usability_confusion_rows_reference_columns_prediction": confusion_matrix(reference.reference_usable, model.headline_usable, labels=["Y", "N"]).tolist(),
            "sentiment_confusion_labels": MODEL_LABELS,
            "sentiment_confusion_rows_reference_columns_prediction": confusion_matrix(truth, predicted, labels=MODEL_LABELS).tolist(),
        },
        "predeclared_checks": checks,
        "passes_all_applicable_checks": all(applicable),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=Path("data/general_sentiment_v2_validation_reference.csv"))
    parser.add_argument("--input", type=Path, default=Path("data/general_sentiment_v2_validation_model_input.csv"))
    parser.add_argument("--deepseek", type=Path, default=Path("data/general_sentiment_v2_validation_deepseek.jsonl"))
    args = parser.parse_args()
    print(json.dumps(evaluate(args.reference, args.input, args.deepseek), indent=2))


if __name__ == "__main__":
    main()

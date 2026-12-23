#!/usr/bin/env python3
"""Evaluate development-only machine ratings against the working reference."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
from scipy.stats import binomtest
from sklearn.metrics import cohen_kappa_score, confusion_matrix


LABELS = list("ABCDEU")


def read_jsonl(path: Path) -> pd.DataFrame:
    with path.open(encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    frame = pd.DataFrame(rows)
    if frame.empty or "sample_id" not in frame or frame.sample_id.duplicated().any():
        raise ValueError(f"Empty, malformed, or duplicate model output: {path}")
    return frame.set_index("sample_id")


def prepare_reference(reference: pd.DataFrame, development_input: pd.DataFrame) -> pd.DataFrame:
    if not {"sample_id", "reference_sentiment"} <= set(reference.columns):
        raise ValueError("Reference lacks required columns")
    if development_input.columns.tolist() != ["sample_id", "headline"]:
        raise ValueError("Development input must be blinded")
    if reference.sample_id.duplicated().any() or development_input.sample_id.duplicated().any():
        raise ValueError("Duplicate sample ID")
    if not development_input.sample_id.isin(reference.sample_id).all():
        raise ValueError("Development ID missing from reference")
    selected = reference.set_index("sample_id").loc[development_input.sample_id]
    if not selected.headline.reset_index(drop=True).equals(development_input.headline.reset_index(drop=True)):
        raise ValueError("Development headline differs from reference")
    if not selected.reference_sentiment.isin(LABELS).all():
        raise ValueError("Invalid reference label")
    return selected


def evaluate_deepseek(reference: pd.DataFrame, output: pd.DataFrame) -> dict:
    if not {"equity_sentiment", "label_confidence", "ambiguity_flag"} <= set(output.columns):
        raise ValueError("LLM output lacks rating fields")
    if not output.equity_sentiment.isin(LABELS).all():
        raise ValueError("Invalid LLM label")
    if set(output.index) != set(reference.index):
        raise ValueError("LLM output must cover exactly the development IDs")
    truth = reference.loc[output.index, "reference_sentiment"]
    predicted = output.equity_sentiment
    determinate = truth.ne("U")
    model_determinate = predicted.ne("U")
    binary_direction = lambda s: s.map({"A": "negative", "B": "negative", "C": "neutral", "D": "positive", "E": "positive", "U": "unknown"})
    valid_direction = determinate & model_determinate
    return {
        "n": len(output),
        "reference_counts": truth.value_counts().to_dict(),
        "prediction_counts": predicted.value_counts().to_dict(),
        "exact_accuracy": float(truth.eq(predicted).mean()),
        "nominal_kappa": float(cohen_kappa_score(truth, predicted, labels=LABELS)),
        "u_recall": float(predicted[~determinate].eq("U").mean()) if (~determinate).any() else None,
        "u_precision": float(truth[~model_determinate].eq("U").mean()) if (~model_determinate).any() else None,
        "determinate_coverage": float(model_determinate[determinate].mean()) if determinate.any() else None,
        "direction_accuracy_when_both_determinate": float(binary_direction(truth[valid_direction]).eq(binary_direction(predicted[valid_direction])).mean()) if valid_direction.any() else None,
        "n_both_determinate": int(valid_direction.sum()),
        "confusion_labels": LABELS,
        "confusion_rows_reference_columns_prediction": confusion_matrix(truth, predicted, labels=LABELS).tolist(),
    }


def evaluate_finbert(reference: pd.DataFrame, output: pd.DataFrame) -> dict:
    probability_columns = ["p_negative", "p_neutral", "p_positive"]
    if not set(probability_columns) <= set(output.columns):
        raise ValueError("FinBERT output lacks probability fields")
    if set(output.index) != set(reference.index):
        raise ValueError("FinBERT output must cover exactly the development IDs")
    probabilities = output[probability_columns].astype(float)
    if not probabilities.ge(0).all().all() or not probabilities.le(1).all().all():
        raise ValueError("Invalid FinBERT probability")
    predicted = probabilities.idxmax(axis=1).map({"p_negative": "B", "p_neutral": "C", "p_positive": "D"})
    truth = reference.loc[output.index, "reference_sentiment"]
    determinate = truth.ne("U")
    sign = lambda s: s.map({"A": "negative", "B": "negative", "C": "neutral", "D": "positive", "E": "positive"})
    return {
        "n": len(output),
        "reference_counts": truth.value_counts().to_dict(),
        "prediction_counts_argmax_mapped_to_BCD": predicted.value_counts().to_dict(),
        "argmax_accuracy_on_determinate_reference_only": float(sign(truth[determinate]).eq(sign(predicted[determinate])).mean()) if determinate.any() else None,
        "n_determinate_reference": int(determinate.sum()),
        "n_reference_U_for_which_finbert_has_no_abstention": int((~determinate).sum()),
        "mean_max_probability_on_reference_U": float(probabilities[~determinate].max(axis=1).mean()) if (~determinate).any() else None,
        "interpretation": "FinBERT is a text-tone baseline; B/C/D mapping is diagnostic and cannot assess A/E intensity or U abstention.",
    }


def compare_llms(reference: pd.DataFrame, first: pd.DataFrame, second: pd.DataFrame) -> dict:
    if set(first.index) != set(reference.index) or set(second.index) != set(reference.index):
        raise ValueError("Paired outputs must cover exactly the development IDs")
    truth = reference.reference_sentiment
    first_correct = first.loc[reference.index, "equity_sentiment"].eq(truth)
    second_correct = second.loc[reference.index, "equity_sentiment"].eq(truth)
    first_only = int((first_correct & ~second_correct).sum())
    second_only = int((second_correct & ~first_correct).sum())
    discordant = first_only + second_only
    return {
        "deepseek_only_correct": first_only,
        "frontier_only_correct": second_only,
        "both_correct": int((first_correct & second_correct).sum()),
        "neither_correct": int((~first_correct & ~second_correct).sum()),
        "exploratory_exact_p": float(binomtest(first_only, discordant, 0.5).pvalue) if discordant else 1.0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=Path("data/general_sentiment_v1_reference.csv"))
    parser.add_argument("--development-input", type=Path, default=Path("data/general_sentiment_v1_development_input.csv"))
    parser.add_argument("--deepseek", type=Path, default=Path("data/general_sentiment_v1_development_deepseek.jsonl"))
    parser.add_argument("--frontier", type=Path, default=Path("data/general_sentiment_v1_development_frontier.jsonl"))
    parser.add_argument("--finbert", type=Path, default=Path("data/general_sentiment_v1_development_finbert.jsonl"))
    args = parser.parse_args()
    read = lambda path: pd.read_csv(path, dtype=str, keep_default_na=False)
    reference = prepare_reference(read(args.reference), read(args.development_input))
    result = {"development_rows": len(reference)}
    for name, path, evaluate in (
        ("deepseek", args.deepseek, evaluate_deepseek),
        ("frontier", args.frontier, evaluate_deepseek),
        ("finbert", args.finbert, evaluate_finbert),
    ):
        if path.exists():
            result[name] = evaluate(reference, read_jsonl(path))
    if args.deepseek.exists() and args.frontier.exists():
        deepseek = read_jsonl(args.deepseek)
        frontier = read_jsonl(args.frontier)
        result["paired_deepseek_vs_frontier"] = compare_llms(reference, deepseek, frontier)
        cascade = frontier.copy()
        cascade.loc[deepseek.equity_sentiment.eq("U"), "equity_sentiment"] = "U"
        result["exploratory_deepseek_U_else_frontier"] = evaluate_deepseek(reference, cascade)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

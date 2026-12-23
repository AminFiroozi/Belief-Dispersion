#!/usr/bin/env python3
"""Synthetic unit-of-observation counterexamples, not a sentiment estimator."""

import argparse
import json
from pathlib import Path

import numpy as np

from research.sentiment.offline_labeler.label_offline import sha256_file


def summarize_packaging(groups):
    if not groups or any(not group for group in groups):
        raise ValueError("Every packaging must contain nonempty articles")
    arrays = [np.asarray(group, dtype=float) for group in groups]
    if any(not np.isfinite(group).all() for group in arrays):
        raise ValueError("Synthetic scores must be finite")
    values = np.concatenate(arrays)
    means = np.array([group.mean() for group in arrays])
    weights = np.array([len(group) for group in arrays], dtype=float) / len(values)
    pooled_mean = float(values.mean())
    between = float(np.sum(weights * (means - pooled_mean) ** 2))
    within = float(sum(weight * group.var() for weight, group in zip(weights, arrays)))
    total = float(values.var())
    if not np.isclose(total, between + within, atol=1e-12):
        raise AssertionError("Variance decomposition failed")
    return {
        "articles": len(arrays), "synthetic_claims": len(values),
        "article_mean_scores": means.tolist(),
        "equal_article_mean": float(means.mean()),
        "equal_article_variance": float(means.var()),
        "claim_weighted_mean": pooled_mean,
        "claim_weighted_between_article_variance": between,
        "claim_weighted_within_article_variance": within,
        "total_synthetic_claim_variance": total,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "artifacts/packaging_invariance_v1")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Use a new directory to preserve the counterexample")
    cases = {
        "opposing_claims_separate": [[-0.5], [0.5]],
        "opposing_claims_combined": [[-0.5, 0.5]],
        "three_claims_separate": [[-0.5], [0.5], [0.5]],
        "favorable_claims_combined": [[-0.5], [0.5, 0.5]],
    }
    result = {
        "status": "analytic synthetic counterexamples; no empirical headlines or outcomes",
        "assumption": "Each article score is the arithmetic mean of hypothetical claim scores.",
        "limitations": [
            "Actual A-E/U ratings are not known to average claim implications.",
            "Claims need not be independent, equally important, or additively interpretable.",
            "This does not validate automatic clause splitting or a replacement sentiment scale.",
        ],
        "script_sha256": sha256_file(Path(__file__)),
        "cases": {name: summarize_packaging(groups) for name, groups in cases.items()},
    }
    args.output.mkdir(parents=True)
    (args.output / "counterexamples.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps(result["cases"], indent=2))


if __name__ == "__main__":
    main()

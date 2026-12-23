#!/usr/bin/env python3
"""Build the blinded reference labels from two ratings and explicit adjudications."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


REFERENCE_COLUMNS = (
    "sample_id", "headline", "rater_1", "rater_2", "reference_sentiment",
    "decision_source", "rationale",
)


def build_reference(rater_1: pd.DataFrame, rater_2: pd.DataFrame, adjudication: pd.DataFrame) -> pd.DataFrame:
    required_rater = {"sample_id", "headline", "equity_sentiment"}
    required_adjudication = {"sample_id", "adjudicated_sentiment", "rationale"}
    for sheet in (rater_1, rater_2):
        if not required_rater <= set(sheet.columns):
            raise ValueError("Rater sheet is missing required columns")
        if sheet.sample_id.duplicated().any():
            raise ValueError("Rater sheet contains duplicate sample IDs")
    if not required_adjudication <= set(adjudication.columns):
        raise ValueError("Adjudication is missing required columns")
    if adjudication.sample_id.duplicated().any():
        raise ValueError("Adjudication contains duplicate sample IDs")

    left = rater_1.set_index("sample_id")
    right = rater_2.set_index("sample_id")
    decisions = adjudication.set_index("sample_id")
    if set(left.index) != set(right.index) or not left.headline.equals(right.reindex(left.index).headline):
        raise ValueError("Rater sheets have different sample IDs or headlines")
    if not left.equity_sentiment.isin(list("ABCDEU")).all() or not right.equity_sentiment.isin(list("ABCDEU")).all():
        raise ValueError("Rater sheet contains an invalid label")

    disagreements = left.index[left.equity_sentiment.ne(right.reindex(left.index).equity_sentiment)]
    if set(decisions.index) != set(disagreements):
        raise ValueError("Adjudications must cover all and only rater disagreements")
    if not decisions.adjudicated_sentiment.isin(list("ABCDEU")).all() or decisions.rationale.str.strip().eq("").any():
        raise ValueError("Adjudications need valid labels and nonempty rationales")

    rows = []
    for sample_id, first in left.iterrows():
        second = right.loc[sample_id]
        disputed = sample_id in decisions.index
        rows.append({
            "sample_id": sample_id,
            "headline": first.headline,
            "rater_1": first.equity_sentiment,
            "rater_2": second.equity_sentiment,
            "reference_sentiment": decisions.loc[sample_id, "adjudicated_sentiment"] if disputed else first.equity_sentiment,
            "decision_source": "agent_adjudication" if disputed else "rater_agreement",
            "rationale": decisions.loc[sample_id, "rationale"] if disputed else "",
        })
    return pd.DataFrame(rows, columns=REFERENCE_COLUMNS)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rater-1", type=Path, default=Path("data/general_sentiment_v1_rater_1.csv"))
    parser.add_argument("--rater-2", type=Path, default=Path("data/general_sentiment_v1_rater_2.csv"))
    parser.add_argument("--adjudication", type=Path, default=Path("data/general_sentiment_v1_agent_adjudication.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/general_sentiment_v1_reference.csv"))
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"Refusing to overwrite {args.output}")
    read = lambda path: pd.read_csv(path, dtype=str, keep_default_na=False)
    reference = build_reference(read(args.rater_1), read(args.rater_2), read(args.adjudication))
    reference.to_csv(args.output, index=False)
    print(f"Wrote {len(reference)} reference labels to {args.output}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Validate completed v2 ratings against the hidden validation key."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from research.sentiment.build_validation_sample_v2 import RATER_COLUMNS_V2
from research.topic_discovery.build_corpus import sha256_file


def validate_sheet_v2(completed: pd.DataFrame, key: pd.DataFrame) -> None:
    if completed.columns.tolist() != list(RATER_COLUMNS_V2):
        raise ValueError("Completed sheet has a changed v2 schema")
    if not {"sample_id", "headline"} <= set(key.columns):
        raise ValueError("Validation key lacks sample ID or headline")
    if len(completed) != len(key) or completed.sample_id.duplicated().any():
        raise ValueError("Completed sheet has a changed row count or duplicate ID")
    expected = key.set_index("sample_id").headline
    if set(completed.sample_id) != set(expected.index):
        raise ValueError("Completed sheet IDs differ from the validation key")
    observed = completed.set_index("sample_id").headline
    if not observed.equals(expected.reindex(observed.index)):
        raise ValueError("One or more blinded headlines changed")
    for column, codes in {
        "headline_usable": {"Y", "N"},
        "label_confidence": {"H", "M", "L"},
        "ambiguity_flag": {"Y", "N"},
    }.items():
        invalid = set(completed[column]) - codes
        if invalid:
            raise ValueError(f"Invalid or blank {column}: {sorted(invalid)}")

    usable = completed.headline_usable.eq("Y")
    if not completed.loc[usable, "market_relevance"].isin(["R", "I"]).all():
        raise ValueError("Usable rows require market_relevance R or I")
    if not completed.loc[usable, "equity_sentiment"].isin(list("ABCDEU")).all():
        raise ValueError("Usable rows require an A-E/U sentiment")
    if not completed.loc[~usable, ["market_relevance", "equity_sentiment"]].eq("").all().all():
        raise ValueError("Unusable rows must leave relevance and sentiment blank")
    if not completed.loc[usable & completed.market_relevance.eq("I"), "equity_sentiment"].eq("C").all():
        raise ValueError("Irrelevant usable rows must receive sentiment C")
    if completed.loc[usable & completed.equity_sentiment.eq("U"), "market_relevance"].ne("R").any():
        raise ValueError("Sentiment U is reserved for market-relevant rows")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("completed", type=Path)
    parser.add_argument(
        "--key", type=Path,
        default=Path("data/general_sentiment_v2_validation_key.csv"),
    )
    args = parser.parse_args()
    read = lambda path: pd.read_csv(path, dtype=str, keep_default_na=False)
    validate_sheet_v2(read(args.completed), read(args.key))
    print(f"Valid: {len(read(args.completed))} rows; SHA-256 {sha256_file(args.completed)}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Create a blinded development-only model input without exposing key metadata."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def select_split(input_sheet: pd.DataFrame, key: pd.DataFrame, split: str) -> pd.DataFrame:
    if split not in {"development", "holdout"}:
        raise ValueError(f"Unexpected requested split: {split}")
    if not {"sample_id", "headline"} <= set(input_sheet.columns):
        raise ValueError("Model input lacks sample_id or headline")
    extra = input_sheet.drop(columns=["sample_id", "headline"])
    if not extra.eq("").all().all():
        raise ValueError("Model input contains nonblank rating or metadata fields")
    if not {"sample_id", "split"} <= set(key.columns):
        raise ValueError("Key lacks sample_id or split")
    if input_sheet.sample_id.duplicated().any() or key.sample_id.duplicated().any():
        raise ValueError("Duplicate sample ID")
    if set(input_sheet.sample_id) != set(key.sample_id):
        raise ValueError("Input and key sample IDs differ")
    if not key.split.isin(["development", "holdout"]).all():
        raise ValueError("Unexpected split value")
    selected_ids = set(key.loc[key.split.eq(split), "sample_id"])
    if not selected_ids or len(selected_ids) == len(input_sheet):
        raise ValueError("Development/holdout split is empty")
    return input_sheet.loc[input_sheet.sample_id.isin(selected_ids), ["sample_id", "headline"]].reset_index(drop=True)


def select_development(input_sheet: pd.DataFrame, key: pd.DataFrame) -> pd.DataFrame:
    return select_split(input_sheet, key, "development")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/general_sentiment_v1_frontier_input.csv"))
    parser.add_argument("--key", type=Path, default=Path("data/general_sentiment_v1_key.csv"))
    parser.add_argument("--split", choices=["development", "holdout"], default="development")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    args.output = args.output or Path(f"data/general_sentiment_v1_{args.split}_input.csv")
    if args.output.exists():
        raise FileExistsError(f"Refusing to overwrite {args.output}")
    read = lambda path: pd.read_csv(path, dtype=str, keep_default_na=False)
    frame = select_split(read(args.input), read(args.key), args.split)
    frame.to_csv(args.output, index=False)
    print(f"Wrote {len(frame)} blinded {args.split} headlines to {args.output}")


if __name__ == "__main__":
    main()

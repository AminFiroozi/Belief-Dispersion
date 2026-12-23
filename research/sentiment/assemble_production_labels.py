#!/usr/bin/env python3
"""Validate complete production ratings and join them to corpus records."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from research.sentiment.evaluate_development import read_jsonl
from research.sentiment.run_benchmarks import RATING_KEYS_V2, validate_v2_response
from research.topic_discovery.build_corpus import sha256_file


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
DEFAULT_CORPUS = ROOT / "data/topic_family_v2_selective_assignments.parquet"
DEFAULT_INPUT = ROOT / "data/general_sentiment_production_input.csv"
DEFAULT_RATINGS = ROOT / "data/general_sentiment_production_deepseek.jsonl"
DEFAULT_OUTPUT = ROOT / "data/general_sentiment_production_labels.parquet"
DEFAULT_MANIFEST = HERE / "artifacts/general_sentiment_production_labels_manifest.json"


def validate_complete(input_frame: pd.DataFrame, ratings: pd.DataFrame) -> None:
    if set(input_frame.sample_id) != set(ratings.index):
        missing = len(set(input_frame.sample_id) - set(ratings.index))
        extra = len(set(ratings.index) - set(input_frame.sample_id))
        raise ValueError(f"Production ratings incomplete; missing={missing}, extra={extra}")
    for sample_id, row in ratings.iterrows():
        payload = {key: str(row[key]) for key in RATING_KEYS_V2}
        validate_v2_response({"items": [payload]}, [sample_id])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--ratings", type=Path, default=DEFAULT_RATINGS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()
    corpus = pd.read_parquet(args.corpus)
    blinded = pd.read_csv(args.input, dtype=str, keep_default_na=False)
    ratings = read_jsonl(args.ratings)
    validate_complete(blinded, ratings)
    ratings = ratings.reset_index().rename(columns={"sample_id": "duplicate_group_id"})
    output = corpus.merge(ratings, on="duplicate_group_id", how="left", validate="many_to_one")
    if output.headline_usable.eq("").any() or len(output) != len(corpus):
        raise ValueError("Record-level sentiment join is incomplete")
    if args.output.exists() or args.manifest.exists():
        raise FileExistsError("Refusing to overwrite frozen production labels or manifest")
    temporary = args.output.with_suffix(".tmp.parquet")
    output.to_parquet(temporary, index=False)
    temporary.replace(args.output)
    manifest = {
        "schema_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "frozen production sentiment labels",
        "inputs": {
            str(args.corpus.relative_to(ROOT)): sha256_file(args.corpus),
            str(args.input.relative_to(ROOT)): sha256_file(args.input),
            str(args.ratings.relative_to(ROOT)): sha256_file(args.ratings),
        },
        "output": str(args.output.relative_to(ROOT)),
        "output_sha256": sha256_file(args.output),
        "records": len(output),
        "unique_ratings": len(ratings),
        "usability_counts": Counter(output.headline_usable),
        "relevance_counts": Counter(output.market_relevance),
        "sentiment_counts": Counter(output.equity_sentiment),
        "confidence_counts": Counter(output.label_confidence),
        "ambiguity_counts": Counter(output.ambiguity_flag),
        "market_outcomes_used": False,
    }
    args.manifest.write_text(json.dumps(manifest, indent=2, default=dict) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2, default=dict))


if __name__ == "__main__":
    main()

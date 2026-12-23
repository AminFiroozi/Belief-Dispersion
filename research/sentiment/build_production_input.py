#!/usr/bin/env python3
"""Build the frozen, deduplicated input for production sentiment labeling."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from research.topic_discovery.build_corpus import sha256_file


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
DEFAULT_CORPUS = ROOT / "data/topic_family_v2_selective_assignments.parquet"
DEFAULT_PROMPT = ROOT / "research/prompts/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md"
DEFAULT_OUTPUT = ROOT / "data/general_sentiment_production_input.csv"
DEFAULT_MANIFEST = HERE / "artifacts/general_sentiment_production_manifest.json"
ROUTE_PRIORITY = {"auto_accept": 0, "model_review": 1, "retain_other_unclear": 2}


def build_input(corpus: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    required = {
        "record_id", "headline", "headline_key", "duplicate_group_id",
        "published_utc", "selective_route",
    }
    missing = required.difference(corpus.columns)
    if missing or corpus.record_id.duplicated().any():
        raise ValueError(f"Invalid production corpus; missing={sorted(missing)}")
    if not corpus.selective_route.isin(ROUTE_PRIORITY).all():
        raise ValueError("Production corpus contains an unknown selective route")

    work = corpus.copy()
    work["route_priority"] = work.selective_route.map(ROUTE_PRIORITY)
    work = work.sort_values(
        ["duplicate_group_id", "route_priority", "published_utc", "record_id"]
    )
    representatives = work.drop_duplicates("duplicate_group_id", keep="first").copy()
    representatives["sample_id"] = representatives.duplicate_group_id
    representatives = representatives.sort_values(
        ["route_priority", "published_utc", "sample_id"]
    )
    blinded = representatives[["sample_id", "headline"]].reset_index(drop=True)
    if blinded.sample_id.duplicated().any() or blinded.eq("").any().any():
        raise ValueError("Production input has duplicate IDs or blank values")

    group_routes = work.groupby("duplicate_group_id").selective_route.agg(set)
    headline_variants = work.groupby("duplicate_group_id").headline.nunique()
    diagnostics = {
        "records": len(corpus),
        "unique_normalized_headlines": len(blinded),
        "records_saved_by_deduplication": len(corpus) - len(blinded),
        "representative_route_counts": Counter(representatives.selective_route),
        "groups_spanning_multiple_routes": int(group_routes.map(len).gt(1).sum()),
        "groups_with_multiple_headline_strings": int(headline_variants.gt(1).sum()),
        "ordering": "auto_accept, model_review, retain_other_unclear; then publication time and stable ID",
    }
    return blinded, diagnostics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--prompt", type=Path, default=DEFAULT_PROMPT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = parser.parse_args()
    corpus = pd.read_parquet(args.corpus)
    blinded, diagnostics = build_input(corpus)
    if args.output.exists() or args.manifest.exists():
        raise FileExistsError("Refusing to overwrite frozen production input or manifest")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    blinded.to_csv(args.output, index=False)
    manifest = {
        "schema_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "frozen outcome-blind production sentiment input",
        "model": "deepseek-v4.1-flash",
        "rating_schema": "v2",
        "inputs": {
            str(args.corpus.relative_to(ROOT)): sha256_file(args.corpus),
            str(args.prompt.relative_to(ROOT)): sha256_file(args.prompt),
        },
        "output": str(args.output.relative_to(ROOT)),
        "output_sha256": sha256_file(args.output),
        **diagnostics,
        "model_visible_columns": blinded.columns.tolist(),
        "market_outcomes_used": False,
    }
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(manifest, indent=2, default=dict) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2, default=dict))


if __name__ == "__main__":
    main()

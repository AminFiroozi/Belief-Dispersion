#!/usr/bin/env python3
"""Build a deterministic, outcome-blind teacher sample for budgeted labeling."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from research.sentiment.build_production_input import ROUTE_PRIORITY
from research.sentiment.run_benchmarks import completed_ids
from research.topic_discovery.build_corpus import sha256_file


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CORPUS = ROOT / "data/topic_family_v2_selective_assignments.parquet"
DEFAULT_COMPLETED = ROOT / "data/general_sentiment_production_deepseek.jsonl"
DEFAULT_OUTPUT = ROOT / "data/general_sentiment_budgeted_teacher_input.csv"
DEFAULT_KEY = ROOT / "data/general_sentiment_budgeted_teacher_key.csv"
DEFAULT_PROMPT = ROOT / "research/prompts/GENERAL_NEWS_DEEPSEEK_COMPACT_TEACHER_PROMPT_V2.md"
DEFAULT_MANIFEST = Path(__file__).parent / "artifacts/general_sentiment_budgeted_teacher_manifest.json"


def stable_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def representative_pool(corpus: pd.DataFrame, excluded: set[str]) -> pd.DataFrame:
    required = {
        "record_id", "headline", "duplicate_group_id", "published_utc",
        "selective_route", "selective_primary_topic", "year", "origin",
    }
    missing = required.difference(corpus.columns)
    if missing:
        raise ValueError(f"Corpus lacks required columns: {sorted(missing)}")
    work = corpus.copy()
    work["route_priority"] = work.selective_route.map(ROUTE_PRIORITY)
    if work.route_priority.isna().any():
        raise ValueError("Corpus contains an unknown selective route")
    work = work.sort_values(
        ["duplicate_group_id", "route_priority", "published_utc", "record_id"]
    )
    pool = work.drop_duplicates("duplicate_group_id", keep="first").copy()
    pool["sample_id"] = pool.duplicate_group_id
    pool = pool.loc[~pool.sample_id.isin(excluded)].copy()
    pool["topic_stratum"] = pool.selective_primary_topic.fillna("").replace("", "other_unclear")
    pool["year_stratum"] = pool.year.fillna("unknown").astype(str)
    pool["origin_stratum"] = pool.origin.fillna("unknown").replace("", "unknown")
    return pool


def select_budgeted_sample(pool: pd.DataFrame, per_route: int) -> pd.DataFrame:
    selected = []
    for route in ROUTE_PRIORITY:
        candidates = pool.loc[pool.selective_route.eq(route)].copy()
        if len(candidates) < per_route:
            raise ValueError(f"Only {len(candidates)} candidates available for {route}")
        candidates["selection_hash"] = candidates.sample_id.map(stable_hash)
        strata = ["year_stratum", "origin_stratum"]
        if route != "retain_other_unclear":
            strata.insert(0, "topic_stratum")
        candidates = candidates.sort_values(strata + ["selection_hash"])
        candidates["stratum_rank"] = candidates.groupby(strata, dropna=False).cumcount()
        candidates = candidates.sort_values(["stratum_rank"] + strata + ["selection_hash"])
        selected.append(candidates.head(per_route))
    sample = pd.concat(selected, ignore_index=True)
    sample["split"] = sample.sample_id.map(
        lambda value: "holdout" if int(stable_hash("split:" + value)[:8], 16) % 5 == 0 else "development"
    )
    sample["route_order"] = sample.selective_route.map(ROUTE_PRIORITY)
    sample["purchase_round"] = sample.groupby("selective_route").cumcount()
    return sample.sort_values(
        ["purchase_round", "route_order", "selection_hash"]
    ).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--completed", type=Path, default=DEFAULT_COMPLETED)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--key", type=Path, default=DEFAULT_KEY)
    parser.add_argument("--prompt", type=Path, default=DEFAULT_PROMPT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--per-route", type=int, default=1000)
    args = parser.parse_args()
    if args.per_route < 1:
        raise ValueError("per-route must be positive")
    if any(path.exists() for path in (args.output, args.key, args.manifest)):
        raise FileExistsError("Refusing to overwrite a frozen budgeted sample")

    excluded = completed_ids(args.completed)
    pool = representative_pool(pd.read_parquet(args.corpus), excluded)
    sample = select_budgeted_sample(pool, args.per_route)
    blinded = sample[["sample_id", "headline"]]
    key = sample[[
        "sample_id", "selective_route", "selective_primary_topic", "year", "origin", "split"
    ]]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    blinded.to_csv(args.output, index=False)
    key.to_csv(args.key, index=False)
    manifest = {
        "schema_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "frozen outcome-blind budgeted teacher sample",
        "selection": "deterministic round-robin over route/topic/year/origin strata",
        "per_route": args.per_route,
        "rows": len(sample),
        "excluded_completed_labels": len(excluded),
        "route_counts": dict(Counter(sample.selective_route)),
        "split_counts": dict(Counter(sample.split)),
        "market_outcomes_used": False,
        "inputs": {
            str(args.corpus.relative_to(ROOT)): sha256_file(args.corpus),
            str(args.completed.relative_to(ROOT)): sha256_file(args.completed),
            str(args.prompt.relative_to(ROOT)): sha256_file(args.prompt),
        },
        "outputs": {
            str(args.output.relative_to(ROOT)): sha256_file(args.output),
            str(args.key.relative_to(ROOT)): sha256_file(args.key),
        },
        "model_visible_columns": blinded.columns.tolist(),
    }
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()

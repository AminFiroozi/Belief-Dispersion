#!/usr/bin/env python3
"""Select outcome-blind headline blocks with usable topic-window coverage."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from research.sentiment.build_budgeted_teacher_sample import representative_pool, stable_hash
from research.sentiment.run_benchmarks import completed_ids
from research.topic_discovery.build_corpus import sha256_file
from research.topic_discovery.topic_window_coverage import map_to_next_session


ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/topic_family_v2_selective_assignments.parquet"
COMPLETED = ROOT / "data/general_sentiment_production_deepseek.jsonl"
MARKET = ROOT / "data/market_panel.csv"
PROMPT = ROOT / "research/prompts/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md"
OUTPUT = ROOT / "data/general_sentiment_budgeted_event_input.csv"
KEY = ROOT / "data/general_sentiment_budgeted_event_key.csv"
MANIFEST = Path(__file__).parent / "artifacts/general_sentiment_budgeted_event_manifest.json"
TOPIC_TARGETS = {
    "russia_ukraine": 900,
    "iran_israel": 900,
    "red_sea_houthi": 150,
    "israel_gaza": 50,
}
CONTEXT_TARGETS = {"model_review": 500, "retain_other_unclear": 500}


def choose_sample(corpus: pd.DataFrame, completed: set[str], sessions: pd.DatetimeIndex) -> pd.DataFrame:
    pool = representative_pool(corpus, completed)
    mapped, valid = map_to_next_session(pool.published_utc, sessions)
    pool = pool.loc[valid].copy()
    positions = np.searchsorted(sessions.values.astype("datetime64[D]"), mapped[valid])
    pool["block"] = positions // 3
    pool["year"] = pd.to_datetime(pool.published_utc, utc=True).dt.year
    accepted = pool.loc[pool.selective_route.eq("auto_accept")].copy()
    accepted["topic"] = accepted.selective_primary_topic
    accepted["rank_hash"] = accepted.sample_id.map(stable_hash)

    selected: list[pd.DataFrame] = []
    chosen_blocks: set[int] = set()
    used: set[str] = set()
    for topic, target in TOPIC_TARGETS.items():
        rows = accepted.loc[accepted.topic.eq(topic)].copy()
        groups = rows.groupby(["year", "block"]).agg(
            n=("sample_id", "size"), sources=("source", "nunique")
        ).reset_index()
        groups = groups.loc[groups.n.ge(12) & groups.sources.ge(4)].copy()
        groups["rank_hash"] = groups.block.map(lambda b: stable_hash(f"{topic}:{b}"))
        groups = groups.sort_values(["year", "rank_hash"])
        groups["year_rank"] = groups.groupby("year").cumcount()
        groups = groups.sort_values(["year_rank", "year", "rank_hash"])
        picked = 0
        for group in groups.itertuples():
            if picked >= target:
                break
            candidates = rows.loc[rows.block.eq(group.block) & ~rows.sample_id.isin(used)]
            take = min(20, target - picked, len(candidates))
            block_rows = candidates.sort_values("rank_hash").head(take)
            if len(block_rows) < min(8, target - picked) or block_rows.source.nunique() < min(3, take):
                continue
            selected.append(block_rows)
            used.update(block_rows.sample_id)
            chosen_blocks.add(group.block)
            picked += len(block_rows)
        if picked != target:
            raise ValueError(f"Insufficient outcome-blind topic coverage for {topic}: {picked}/{target}")

    for route, target in CONTEXT_TARGETS.items():
        candidates = pool.loc[pool.selective_route.eq(route) & ~pool.sample_id.isin(used)].copy()
        candidates["matched_block"] = candidates.block.isin(chosen_blocks)
        candidates["rank_hash"] = candidates.sample_id.map(stable_hash)
        candidates = candidates.sort_values(["matched_block", "block", "rank_hash"], ascending=[False, True, True])
        matched = candidates.loc[candidates.matched_block].copy()
        matched["block_rank"] = matched.groupby("block").cumcount()
        matched = matched.sort_values(["block_rank", "block", "rank_hash"])
        context = pd.concat([matched, candidates.loc[~candidates.matched_block]], ignore_index=True)
        if len(context) < target:
            raise ValueError(f"Insufficient context candidates for {route}")
        selected.append(context.head(target))

    sample = pd.concat(selected, ignore_index=True)
    if len(sample) != 3000 or sample.sample_id.duplicated().any():
        raise AssertionError("Budgeted event sample must contain 3,000 unique headlines")
    sample["split"] = sample.sample_id.map(
        lambda sid: "holdout" if int(stable_hash("split:" + sid)[:8], 16) % 5 == 0 else "development"
    )
    sample["order_hash"] = sample.sample_id.map(lambda sid: stable_hash("order:" + sid))
    return sample.sort_values(["order_hash", "sample_id"]).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--completed", type=Path, default=COMPLETED)
    parser.add_argument("--market-calendar", type=Path, default=MARKET)
    parser.add_argument("--prompt", type=Path, default=PROMPT)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--key", type=Path, default=KEY)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    args = parser.parse_args()
    if any(path.exists() for path in (args.output, args.key, args.manifest)):
        raise FileExistsError("Refusing to overwrite a frozen sample")
    sessions = pd.DatetimeIndex(pd.to_datetime(
        pd.read_csv(args.market_calendar, usecols=["Date"])["Date"]
    ).sort_values().unique())
    sample = choose_sample(pd.read_parquet(args.corpus), completed_ids(args.completed), sessions)
    blinded = sample[["sample_id", "headline"]]
    key = sample[["sample_id", "selective_route", "selective_primary_topic", "year", "origin", "block", "split"]]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    blinded.to_csv(args.output, index=False)
    key.to_csv(args.key, index=False)
    manifest = {
        "schema_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "frozen outcome-blind event-window teacher sample",
        "selection": "3-session disjoint blocks selected by topic/year/source coverage, then hashed headlines; context sampled in matched blocks first",
        "topic_targets": TOPIC_TARGETS,
        "context_targets": CONTEXT_TARGETS,
        "rows": len(sample),
        "route_counts": dict(Counter(sample.selective_route)),
        "split_counts": dict(Counter(sample.split)),
        "market_outcomes_used": False,
        "inputs": {str(path.relative_to(ROOT)): sha256_file(path) for path in (
            args.corpus, args.completed, args.market_calendar, args.prompt
        )},
        "outputs": {str(path.relative_to(ROOT)): sha256_file(path) for path in (args.output, args.key)},
        "model_visible_columns": blinded.columns.tolist(),
    }
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()

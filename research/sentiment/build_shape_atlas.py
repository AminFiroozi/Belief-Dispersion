#!/usr/bin/env python3
"""Build an outcome-blind atlas of relevant-news sentiment distributions."""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from research.sentiment.build_distribution_features import SCORES, expand_windows
from research.sentiment.evaluate_development import read_jsonl
from research.topic_discovery.build_corpus import sha256_file


ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/topic_family_v2_selective_assignments.parquet"
NEW_LABELS = ROOT / "data/general_sentiment_budgeted_event_full_v3.jsonl"
OLD_LABELS = ROOT / "data/general_sentiment_production_deepseek.jsonl"
CALENDAR = ROOT / "data/market_panel.csv"
OUTPUT = ROOT / "data/distributional_sentiment_shape_atlas_v1.parquet"
MANIFEST = Path(__file__).parent / "artifacts/distributional_sentiment_shape_atlas_v1_manifest.json"
CLASSES = tuple("ABCDE")


def shape_regime(p_negative: float, p_neutral: float, p_positive: float) -> str:
    """Descriptive, mutually exclusive labels; continuous shares remain primary."""
    if p_negative >= 0.8:
        return "negative_consensus"
    if p_positive >= 0.8:
        return "positive_consensus"
    if p_negative >= 0.25 and p_positive >= 0.25:
        return "two_sided"
    if p_negative >= 0.2 and p_positive < 0.2 and p_neutral >= 0.5:
        return "downside_warning"
    if p_positive >= 0.2 and p_negative < 0.2 and p_neutral >= 0.5:
        return "upside_warning"
    if p_neutral >= 0.8:
        return "neutral_consensus"
    return "other_mixed"


def cell_shape(group: pd.DataFrame) -> dict:
    deduped = group.sort_values(["source", "duplicate_group_id", "record_id"]).drop_duplicates(
        ["source", "duplicate_group_id"], keep="first"
    )
    usable = deduped.loc[deduped.headline_usable.eq("Y")]
    relevant = usable.loc[usable.market_relevance.eq("R")]
    resolved = relevant.loc[relevant.equity_sentiment.isin(CLASSES)]
    counts = resolved.equity_sentiment.value_counts().reindex(CLASSES, fill_value=0)
    n = len(resolved)
    shares = counts.div(n) if n else counts.astype(float) * math.nan
    negative = float(shares["A"] + shares["B"])
    neutral = float(shares["C"])
    positive = float(shares["D"] + shares["E"])
    scores = resolved.equity_sentiment.map(SCORES).astype(float)
    source_count = int(resolved.source.nunique())
    eligible = n >= 5 and source_count >= 3
    source_shares = resolved.groupby("source").equity_sentiment.value_counts(normalize=True).unstack(fill_value=0)
    source_shares = source_shares.reindex(columns=CLASSES, fill_value=0)
    balanced = source_shares.mean(axis=0) if source_count else pd.Series(math.nan, index=CLASSES)
    return {
        "headline_count_raw": len(group),
        "headline_count_deduped": len(deduped),
        "usable_count": len(usable),
        "irrelevant_count": int(usable.market_relevance.eq("I").sum()),
        "relevant_count": len(relevant),
        "unresolved_count": int(relevant.equity_sentiment.eq("U").sum()),
        "unresolved_share_relevant": float(relevant.equity_sentiment.eq("U").mean()) if len(relevant) else math.nan,
        "resolved_count": n,
        "resolved_source_count": source_count,
        "resolved_story_count_exact": int(resolved.duplicate_group_id.nunique()),
        "eligible_h5_s3_relevant": int(eligible),
        "eligible_h8_s4_relevant": int(n >= 8 and source_count >= 4),
        "eligible_h5_s3_story": int(eligible and resolved.duplicate_group_id.nunique() >= 5),
        **{f"n_{label}": int(counts[label]) for label in CLASSES},
        **{f"p_{label}": float(shares[label]) for label in CLASSES},
        "p_negative": negative,
        "p_neutral": neutral,
        "p_positive": positive,
        "mean_score": float(scores.mean()) if n else math.nan,
        "variance_score": float(scores.var(ddof=0)) if n else math.nan,
        "polarization": float(4 * negative * positive),
        "source_balanced_p_negative": float(balanced["A"] + balanced["B"]),
        "source_balanced_p_neutral": float(balanced["C"]),
        "source_balanced_p_positive": float(balanced["D"] + balanced["E"]),
        "regime": shape_regime(negative, neutral, positive) if eligible else "insufficient_coverage",
    }


def build_atlas(records: pd.DataFrame, sessions: pd.DatetimeIndex, lookback: int = 3) -> pd.DataFrame:
    expanded = expand_windows(records, sessions, lookback)
    rows = []
    for window_end, group in expanded.groupby("window_end", sort=True):
        rows.append({"window_end": window_end, "scope": "sampled_news", "topic_family": "__all__", **cell_shape(group)})
    accepted = expanded.loc[expanded.selective_route.eq("auto_accept")]
    for (window_end, topic), group in accepted.groupby(["window_end", "selective_primary_topic"], sort=True):
        rows.append({"window_end": window_end, "scope": "accepted_topic", "topic_family": topic, **cell_shape(group)})
    return pd.DataFrame(rows).sort_values(["window_end", "scope", "topic_family"]).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--new-labels", type=Path, default=NEW_LABELS)
    parser.add_argument("--old-labels", type=Path, default=OLD_LABELS)
    parser.add_argument("--calendar", type=Path, default=CALENDAR)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    args = parser.parse_args()
    if args.output.exists() or args.manifest.exists():
        raise FileExistsError("Refusing to overwrite the shape atlas or manifest")
    fresh = read_jsonl(args.new_labels)
    previous = read_jsonl(args.old_labels)
    if len(fresh) != 3000 or len(previous) != 1872 or set(fresh.index) & set(previous.index):
        raise ValueError("Expected 3,000 new and 1,872 nonoverlapping existing labels")
    labels = pd.concat([previous, fresh]).reset_index().rename(columns={"sample_id": "duplicate_group_id"})
    records = pd.read_parquet(args.corpus).merge(labels, on="duplicate_group_id", how="inner", validate="many_to_one")
    sessions = pd.DatetimeIndex(pd.to_datetime(pd.read_csv(args.calendar, usecols=["Date"]).Date).sort_values().unique())
    atlas = build_atlas(records, sessions)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    atlas.to_parquet(args.output, index=False)
    eligible = atlas.loc[atlas.eligible_h5_s3_relevant.eq(1)]
    manifest = {
        "schema_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "outcome-blind descriptive atlas; not a market test",
        "lookback_sessions": 3,
        "market_data_used": "Date calendar only",
        "input_sha256": {str(p.relative_to(ROOT)): sha256_file(p) for p in (args.corpus, args.new_labels, args.old_labels, args.calendar)},
        "output": str(args.output.relative_to(ROOT)),
        "output_sha256": sha256_file(args.output),
        "rows": len(atlas),
        "eligible_by_scope": dict(Counter(eligible.scope)),
        "eligible_by_topic": dict(Counter(eligible.loc[eligible.scope.eq("accepted_topic"), "topic_family"])),
        "regimes_by_scope": {
            scope: dict(Counter(group.regime)) for scope, group in eligible.groupby("scope")
        },
        "story_gate_eligible_by_scope": dict(Counter(atlas.loc[atlas.eligible_h5_s3_story.eq(1), "scope"])),
    }
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()

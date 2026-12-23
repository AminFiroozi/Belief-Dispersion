#!/usr/bin/env python3
"""Build pre-registered broad and topic-conditioned sentiment features."""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kurtosis, skew

from research.topic_discovery.build_corpus import sha256_file
from research.topic_discovery.topic_window_coverage import map_to_next_session


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
DEFAULT_INPUT = ROOT / "data/general_sentiment_production_labels.parquet"
DEFAULT_CALENDAR = ROOT / "data/market_panel.csv"
DEFAULT_OUTPUT = ROOT / "data/distributional_sentiment_features.parquet"
DEFAULT_MANIFEST = HERE / "artifacts/distributional_sentiment_features_manifest.json"
SCORES = {"A": -1.0, "B": -0.5, "C": 0.0, "D": 0.5, "E": 1.0}
CLASSES = list("ABCDE")


def expand_windows(frame: pd.DataFrame, sessions: pd.DatetimeIndex, lookback: int) -> pd.DataFrame:
    mapped, valid = map_to_next_session(frame.published_utc, sessions)
    work = frame.loc[valid].copy()
    session_values = sessions.values.astype("datetime64[D]")
    positions = np.searchsorted(session_values, mapped[valid])
    pieces = []
    for offset in range(lookback):
        keep = positions + offset < len(session_values)
        piece = work.loc[keep].copy()
        piece["window_end"] = session_values[positions[keep] + offset].astype(str)
        pieces.append(piece)
    return pd.concat(pieces, ignore_index=True)


def cell_features(group: pd.DataFrame) -> dict[str, float | int]:
    raw_count = len(group)
    deduped = group.sort_values(["source", "duplicate_group_id", "record_id"]).drop_duplicates(
        ["source", "duplicate_group_id"], keep="first"
    )
    usable = deduped.loc[deduped.headline_usable.eq("Y")].copy()
    directional = usable.loc[usable.equity_sentiment.isin(SCORES)].copy()
    values = directional.equity_sentiment.map(SCORES).astype(float)
    counts = directional.equity_sentiment.value_counts().reindex(CLASSES, fill_value=0)
    n_directional = len(directional)
    probabilities = counts / n_directional if n_directional else counts.astype(float)
    negative = float(probabilities[["A", "B"]].sum()) if n_directional else math.nan
    positive = float(probabilities[["D", "E"]].sum()) if n_directional else math.nan
    nonzero = probabilities[probabilities.gt(0)]
    entropy = float(-(nonzero * np.log(nonzero)).sum() / math.log(5)) if n_directional else math.nan

    source_usable_counts = usable.groupby("source").size()
    source_count = len(source_usable_counts)
    if len(usable):
        shares = source_usable_counts / len(usable)
        effective_n_source = float(1 / np.square(shares).sum())
    else:
        effective_n_source = math.nan

    source_stats = []
    for source, source_group in directional.groupby("source"):
        source_values = source_group.equity_sentiment.map(SCORES).astype(float)
        source_stats.append((source, len(source_values), source_values.mean(), source_values.var(ddof=0)))
    if source_stats:
        stats = pd.DataFrame(source_stats, columns=["source", "n", "mean", "variance"])
        weights = stats.n / stats.n.sum()
        overall_mean = float(values.mean())
        within = float((weights * stats.variance).sum())
        between = float((weights * np.square(stats["mean"] - overall_mean)).sum())
        total = float(values.var(ddof=0))
        if not math.isclose(total, within + between, rel_tol=1e-10, abs_tol=1e-12):
            raise AssertionError("Source variance decomposition failed")
        equal_source_mean = float(stats["mean"].mean())
    else:
        overall_mean = within = between = total = equal_source_mean = math.nan

    usable_n = len(usable)
    uncertain_n = int(usable.equity_sentiment.eq("U").sum())
    return {
        "headline_count_raw": raw_count,
        "headline_count_usable": usable_n,
        "directional_count": n_directional,
        "source_count": source_count,
        "effective_n_source": effective_n_source,
        "mean_score": overall_mean,
        "equal_source_mean_score": equal_source_mean,
        "variance_score": total,
        "within_source_variance": within,
        "between_source_variance": between,
        "negative_tail_mass": negative,
        "neutral_mass": float(probabilities["C"]) if n_directional else math.nan,
        "positive_tail_mass": positive,
        "extreme_mass": float(probabilities[["A", "E"]].sum()) if n_directional else math.nan,
        "uncertain_mass": uncertain_n / usable_n if usable_n else math.nan,
        "entropy_abcde": entropy,
        "bipolarity": 4 * negative * positive if n_directional else math.nan,
        "skewness_score": float(skew(values, bias=False)) if n_directional >= 8 else math.nan,
        "kurtosis_score": float(kurtosis(values, fisher=True, bias=False)) if n_directional >= 15 else math.nan,
        "eligible_h3_s2": int(n_directional >= 3 and source_count >= 2),
        "eligible_h5_s3": int(n_directional >= 5 and source_count >= 3),
        "eligible_h8_s4": int(n_directional >= 8 and source_count >= 4),
    }


def summarize_scope(frame: pd.DataFrame, keys: list[str], scope: str) -> pd.DataFrame:
    rows = []
    for group_key, group in frame.groupby(keys, sort=True):
        values = group_key if isinstance(group_key, tuple) else (group_key,)
        row = dict(zip(keys, values))
        row.update({"scope": scope, **cell_features(group)})
        rows.append(row)
    return pd.DataFrame(rows)


def build_features(frame: pd.DataFrame, sessions: pd.DatetimeIndex, lookback: int) -> pd.DataFrame:
    required = {
        "record_id", "duplicate_group_id", "published_utc", "source",
        "selective_route", "selective_primary_topic", "headline_usable",
        "equity_sentiment",
    }
    missing = required.difference(frame.columns)
    if missing or frame.record_id.duplicated().any():
        raise ValueError(f"Invalid labeled corpus; missing={sorted(missing)}")
    expanded = expand_windows(frame, sessions, lookback)
    total = summarize_scope(expanded, ["window_end"], "all_news")
    total["topic_family"] = "__all_news__"
    accepted = expanded.loc[expanded.selective_route.eq("auto_accept")].copy()
    accepted["topic_family"] = accepted.selective_primary_topic
    topic = summarize_scope(accepted, ["window_end", "topic_family"], "accepted_topic")
    columns = ["window_end", "topic_family", "scope"] + [
        column for column in total.columns if column not in {"window_end", "topic_family", "scope"}
    ]
    return pd.concat([total[columns], topic[columns]], ignore_index=True).sort_values(
        ["window_end", "scope", "topic_family"]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--market-calendar", type=Path, default=DEFAULT_CALENDAR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--lookback", type=int, default=3)
    args = parser.parse_args()
    if args.lookback not in {1, 3, 5}:
        raise ValueError("Lookback must be one of the predeclared 1, 3, or 5 sessions")
    labels = pd.read_parquet(args.input)
    sessions = pd.DatetimeIndex(pd.to_datetime(
        pd.read_csv(args.market_calendar, usecols=["Date"])["Date"], errors="raise"
    ).sort_values().unique())
    features = build_features(labels, sessions, args.lookback)
    if args.output.exists() or args.manifest.exists():
        raise FileExistsError("Refusing to overwrite frozen feature output or manifest")
    temporary = args.output.with_suffix(".tmp.parquet")
    features.to_parquet(temporary, index=False)
    temporary.replace(args.output)
    manifest = {
        "schema_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "frozen pre-outcome distribution features",
        "inputs": {
            str(args.input.relative_to(ROOT)): sha256_file(args.input),
            str(args.market_calendar.relative_to(ROOT)): sha256_file(args.market_calendar),
        },
        "output": str(args.output.relative_to(ROOT)),
        "output_sha256": sha256_file(args.output),
        "lookback_sessions": args.lookback,
        "rows": len(features),
        "scope_counts": Counter(features.scope),
        "eligible_h5_s3_counts": Counter(features.loc[features.eligible_h5_s3.eq(1), "scope"]),
        "market_outcomes_used": False,
    }
    args.manifest.write_text(json.dumps(manifest, indent=2, default=dict) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2, default=dict))


if __name__ == "__main__":
    main()

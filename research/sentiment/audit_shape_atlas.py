#!/usr/bin/env python3
"""Outcome-blind duplicate and exemplar audit of the frozen shape atlas."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

from research.sentiment.build_distribution_features import expand_windows
from research.sentiment.build_shape_atlas import CLASSES, CORPUS, NEW_LABELS, OLD_LABELS, CALENDAR, OUTPUT as ATLAS
from research.sentiment.evaluate_development import read_jsonl
from research.sentiment.provenance import record_path
from research.topic_discovery.build_corpus import sha256_file


HERE = Path(__file__).parent
SUMMARY = HERE / "artifacts/shape_atlas_audit_v1_summary.json"
EXAMPLES = HERE / "artifacts/shape_atlas_audit_v1_examples.jsonl"
PAIRS = HERE / "artifacts/shape_atlas_audit_v1_near_duplicate_candidates.jsonl"
BLIND = HERE.parents[1] / "data/shape_atlas_v1_blind_review.csv"
STORY_REVIEW = HERE.parents[1] / "data/shape_atlas_v1_story_review.csv"
WINDOW_KEY = HERE / "artifacts/shape_atlas_v1_blind_window_key.json"


def pair_similarity(first: str, second: str) -> tuple[float, float]:
    a = re.findall(r"[a-z0-9]+", first.lower())
    b = re.findall(r"[a-z0-9]+", second.lower())
    if min(len(a), len(b)) < 5:
        return 0.0, 0.0
    jaccard = len(set(a) & set(b)) / len(set(a) | set(b))
    sequence = SequenceMatcher(None, " ".join(a), " ".join(b)).ratio()
    return jaccard, sequence


def near_duplicate_candidates(resolved: pd.DataFrame) -> list[dict]:
    rows = resolved[["duplicate_group_id", "headline", "source"]].to_dict("records")
    candidates = []
    for index, first in enumerate(rows):
        for second in rows[index + 1:]:
            if first["duplicate_group_id"] == second["duplicate_group_id"]:
                continue
            jaccard, sequence = pair_similarity(first["headline"], second["headline"])
            if (jaccard >= 0.8 and sequence >= 0.75) or sequence >= 0.9:
                candidates.append({
                    "sample_id_a": first["duplicate_group_id"], "sample_id_b": second["duplicate_group_id"],
                    "headline_a": first["headline"], "headline_b": second["headline"],
                    "source_a": first["source"], "source_b": second["source"],
                    "token_jaccard": round(jaccard, 3), "sequence_ratio": round(sequence, 3),
                })
    return candidates


def choose_examples(atlas: pd.DataFrame) -> pd.DataFrame:
    eligible = atlas.loc[atlas.eligible_h5_s3_relevant.eq(1)].copy()
    eligible["rank"] = eligible.apply(
        lambda r: hashlib.sha256(f"{r.scope}:{r.topic_family}:{r.regime}:{r.window_end}".encode()).hexdigest(), axis=1
    )
    eligible["manageable"] = eligible.headline_count_deduped.le(25)
    eligible = eligible.sort_values(["manageable", "rank"], ascending=[False, True])
    return eligible.drop_duplicates(["scope", "topic_family", "regime"], keep="first")


def review_packages(examples: list[dict], pairs: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame, list[dict]]:
    targets = {(topic, regime) for topic in ("iran_israel", "russia_ukraine")
               for regime in ("two_sided", "neutral_consensus", "downside_warning")}
    chosen = sorted((p for p in examples if (p["topic_family"], p["regime"]) in targets),
                    key=lambda p: (p["topic_family"], p["regime"]))
    if len(chosen) != len(targets):
        raise ValueError("The six targeted complete windows are not available")
    unique: dict[str, str] = {}
    key = []
    for number, packet in enumerate(chosen, start=1):
        ids = []
        for row in packet["headlines"]:
            sample_id = row["duplicate_group_id"]
            unique.setdefault(sample_id, row["headline"])
            ids.append(sample_id)
        key.append({"window_id": f"W{number:02d}", "window_end": packet["window_end"],
                    "topic_family": packet["topic_family"], "regime": packet["regime"],
                    "sample_ids": ids})
    blind = pd.DataFrame([{"sample_id": sid, "headline": headline,
                           "human_headline_usable": "", "human_market_relevance": "",
                           "human_equity_sentiment": "", "human_confidence": "",
                           "human_ambiguity_flag": "", "human_notes": ""}
                          for sid, headline in unique.items()])
    blind["order"] = blind.sample_id.map(lambda value: hashlib.sha256(("blind:" + value).encode()).hexdigest())
    blind = blind.sort_values("order").drop(columns="order").reset_index(drop=True)
    story = pd.DataFrame([{**pair, "same_underlying_story": "", "reviewer_notes": ""} for pair in pairs])
    return blind, story, key


def audit(atlas: pd.DataFrame, records: pd.DataFrame, sessions: pd.DatetimeIndex) -> tuple[dict, list[dict], list[dict]]:
    expanded = expand_windows(records, sessions, 3)
    examples = choose_examples(atlas)
    wanted = set(zip(examples.scope, examples.topic_family, examples.window_end))
    packets = []
    candidates: dict[tuple[str, str, str], dict] = {}
    affected_cells = 0
    exact_repeat_cells = 0
    for (window, topic), group in expanded.loc[expanded.selective_route.eq("auto_accept")].groupby(
        ["window_end", "selective_primary_topic"], sort=True
    ):
        key = ("accepted_topic", topic, window)
        atlas_row = atlas.loc[(atlas.scope == key[0]) & (atlas.topic_family == topic) & (atlas.window_end == window)]
        if atlas_row.empty or not bool(atlas_row.eligible_h5_s3_relevant.iloc[0]):
            continue
        deduped = group.sort_values(["source", "duplicate_group_id", "record_id"]).drop_duplicates(
            ["source", "duplicate_group_id"], keep="first"
        )
        resolved = deduped.loc[deduped.headline_usable.eq("Y") & deduped.market_relevance.eq("R") &
                               deduped.equity_sentiment.isin(CLASSES)]
        if resolved.duplicate_group_id.duplicated().any():
            exact_repeat_cells += 1
        found = near_duplicate_candidates(resolved)
        if found:
            affected_cells += 1
        for pair in found:
            pair_key = (topic, *sorted((pair["sample_id_a"], pair["sample_id_b"])))
            candidates.setdefault(pair_key, {"topic_family": topic, **pair})
        if key in wanted:
            packets.append({"scope": key[0], "topic_family": topic, "window_end": window,
                            "regime": atlas_row.regime.iloc[0], "mean_score": float(atlas_row.mean_score.iloc[0]),
                            "polarization": float(atlas_row.polarization.iloc[0]),
                            "headlines": deduped[["duplicate_group_id", "headline", "source", "published_utc",
                                                   "headline_usable", "market_relevance", "equity_sentiment"]].to_dict("records")})
    for window, group in expanded.groupby("window_end", sort=True):
        key = ("sampled_news", "__all__", window)
        if key not in wanted:
            continue
        atlas_row = atlas.loc[(atlas.scope == key[0]) & (atlas.window_end == window)].iloc[0]
        deduped = group.sort_values(["source", "duplicate_group_id", "record_id"]).drop_duplicates(
            ["source", "duplicate_group_id"], keep="first"
        )
        packets.append({"scope": key[0], "topic_family": key[1], "window_end": window,
                        "regime": atlas_row.regime, "mean_score": float(atlas_row.mean_score),
                        "polarization": float(atlas_row.polarization),
                        "headlines": deduped[["duplicate_group_id", "headline", "source", "published_utc",
                                               "headline_usable", "market_relevance", "equity_sentiment"]].to_dict("records")})
    eligible_topic = atlas.loc[atlas.scope.eq("accepted_topic") & atlas.eligible_h5_s3_relevant.eq(1)].copy()
    balanced_pol = 4 * eligible_topic.source_balanced_p_negative * eligible_topic.source_balanced_p_positive
    summary = {
        "status": "diagnostic candidates only; no independent human label audit or market test",
        "eligible_topic_cells": len(eligible_topic),
        "near_duplicate_candidate_pairs_unique_by_topic": len(candidates),
        "topic_cells_with_near_duplicate_candidate": affected_cells,
        "topic_cells_with_exact_cross_source_repetition": exact_repeat_cells,
        "cells_with_polarization_source_balance_gap_gt_0_2": int((eligible_topic.polarization - balanced_pol).abs().gt(0.2).sum()),
        "example_windows": len(packets),
        "example_headlines_total_with_window_repetition": sum(len(p["headlines"]) for p in packets),
        "example_regimes": dict(Counter(p["regime"] for p in packets)),
        "note": "Three-session windows overlap; candidate pairs need manual story adjudication.",
    }
    return summary, packets, sorted(candidates.values(), key=lambda p: (-p["sequence_ratio"], -p["token_jaccard"]))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--atlas", type=Path, default=ATLAS)
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--new-labels", type=Path, default=NEW_LABELS)
    parser.add_argument("--old-labels", type=Path, default=OLD_LABELS)
    parser.add_argument("--calendar", type=Path, default=CALENDAR)
    parser.add_argument("--summary", type=Path, default=SUMMARY)
    parser.add_argument("--examples", type=Path, default=EXAMPLES)
    parser.add_argument("--pairs", type=Path, default=PAIRS)
    parser.add_argument("--blind-review", type=Path, default=BLIND)
    parser.add_argument("--story-review", type=Path, default=STORY_REVIEW)
    parser.add_argument("--window-key", type=Path, default=WINDOW_KEY)
    args = parser.parse_args()
    if any(path.exists() for path in (args.summary, args.examples, args.pairs,
                                     args.blind_review, args.story_review, args.window_key)):
        raise FileExistsError("Refusing to overwrite an atlas audit artifact")
    labels = pd.concat([read_jsonl(args.old_labels), read_jsonl(args.new_labels)]).reset_index().rename(
        columns={"sample_id": "duplicate_group_id"}
    )
    records = pd.read_parquet(args.corpus).merge(labels, on="duplicate_group_id", how="inner", validate="many_to_one")
    sessions = pd.DatetimeIndex(pd.to_datetime(pd.read_csv(args.calendar, usecols=["Date"]).Date).sort_values().unique())
    summary, examples, pairs = audit(pd.read_parquet(args.atlas), records, sessions)
    blind, story, window_key = review_packages(examples, pairs)
    summary["blind_review_headlines"] = len(blind)
    summary["blind_review_complete_windows"] = len(window_key)
    summary["inputs_sha256"] = {record_path(p): sha256_file(p) for p in (args.atlas, args.corpus, args.new_labels, args.old_labels, args.calendar)}
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    for path, rows in ((args.examples, examples), (args.pairs, pairs)):
        path.write_text("".join(json.dumps(row, ensure_ascii=False, default=str) + "\n" for row in rows), encoding="utf-8")
    args.blind_review.parent.mkdir(parents=True, exist_ok=True)
    blind.to_csv(args.blind_review, index=False)
    story.to_csv(args.story_review, index=False)
    args.window_key.write_text(json.dumps(window_key, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

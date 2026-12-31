#!/usr/bin/env python3
"""Validate an offline ZIP or output directory and report measurement coverage."""

import argparse
import hashlib
import json
import zipfile
from collections import Counter
from pathlib import Path

import pandas as pd

from research.sentiment.build_production_input import ROUTE_PRIORITY
from research.sentiment.build_shape_atlas import build_atlas
from research.sentiment.evaluate_development import read_jsonl as read_indexed_labels
from research.sentiment.offline_labeler.label_offline import read_input, sha256_file
from research.sentiment.provenance import record_path
from research.sentiment.validate_offline_labels import read_jsonl, validate_run

ROOT = Path(__file__).resolve().parents[2]


def counts(values):
    return {str(key): int(value) for key, value in Counter(values).items()}


def model_comparison(local, paths):
    comparisons = {}
    local = local.set_index("sample_id")
    for path in paths:
        other = read_indexed_labels(path)
        common = local.index.intersection(other.index)
        first, second = local.loc[common], other.loc[common]
        result = {
            "overlap": len(common),
            "field_agreement": {
                key: float(first[key].eq(second[key]).mean()) if len(common) else None
                for key in ("headline_usable", "market_relevance", "equity_sentiment")
            },
            "local_sentiment_counts": counts(first.equity_sentiment),
            "hosted_sentiment_counts": counts(second.equity_sentiment),
            "sentiment_confusion": pd.crosstab(
                first.equity_sentiment, second.equity_sentiment
            ).to_dict(),
        }
        comparisons[path.name] = result
    return comparisons


def human_reference_comparison(labels, input_frame):
    path = ROOT / "data/general_sentiment_v2_validation_reference.csv"
    reference = pd.read_csv(path, dtype=str, keep_default_na=False)
    rated = input_frame.merge(labels, on="sample_id", validate="one_to_one")
    overlap = reference.merge(rated, on="headline", validate="many_to_one")
    usable = overlap.reference_usable.eq("Y")
    return {
        "reference_file": str(path.relative_to(ROOT)),
        "matched_by": "exact headline text",
        "overlap": len(overlap),
        "usability_agreement": float(
            overlap.reference_usable.eq(overlap.headline_usable).mean()
        ) if len(overlap) else None,
        "reference_usable_overlap": int(usable.sum()),
        "sentiment_agreement_reference_usable": float(
            overlap.loc[usable].reference_sentiment.eq(
                overlap.loc[usable].equity_sentiment
            ).mean()
        ) if usable.any() else None,
        "reference_relevant_overlap": int(overlap.reference_relevance.eq("R").sum()),
        "note": "Historical validation overlap; small selected subset, not a fresh validation.",
    }


def copy_snapshot_source(source_path, output_dir):
    """Copy only the fixed export files, never archive-controlled paths."""
    required = ("labels.jsonl", "audit.jsonl", "run_manifest.json", "progress.json")
    if source_path.is_dir():
        for name in required:
            if not (source_path / name).is_file():
                raise ValueError("Missing export file: " + name)
        payloads = {name: (source_path / name).read_bytes() for name in required}
    else:
        with zipfile.ZipFile(source_path) as archive:
            names = archive.namelist()
            for name in required:
                member = "output/" + name
                if names.count(member) != 1:
                    raise ValueError("Missing or repeated archive member: " + member)
            payloads = {name: archive.read("output/" + name) for name in required}
    if output_dir.exists():
        raise FileExistsError("Use a new output directory to preserve previous snapshots")
    output_dir.mkdir(parents=True)
    for name, payload in payloads.items():
        (output_dir / name).write_bytes(payload)


def inspect(source_path, output_dir):
    copy_snapshot_source(source_path, output_dir)
    input_path = ROOT / "data/general_sentiment_production_input.csv"
    prompt_path = ROOT / "research/prompts/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md"
    validation = validate_run(
        input_path, prompt_path, output_dir / "labels.jsonl",
        output_dir / "audit.jsonl", output_dir / "run_manifest.json",
        allow_partial=True,
    )
    inputs = read_input(input_path)
    input_frame = pd.DataFrame(inputs)
    by_id = {row["sample_id"]: row for row in inputs}
    labels = pd.DataFrame(read_jsonl(output_dir / "labels.jsonl"))
    audits = read_jsonl(output_dir / "audit.jsonl")
    progress = json.loads((output_dir / "progress.json").read_text())
    labeled_ids = set(labels.sample_id)
    if progress["completed_rows"] != len(labels):
        raise ValueError("Progress count differs from actual saved labels")
    for entry in audits:
        if any(sample_id not in by_id for sample_id in entry["sample_ids"]):
            raise ValueError("Audit contains IDs outside the frozen input")
        requested = [by_id[sample_id] for sample_id in entry["sample_ids"]]
        digest = hashlib.sha256(
            json.dumps(requested, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest()
        if digest != entry["request_sha256"]:
            raise ValueError("Audit request hash differs from the frozen headline batch")
    failed_ids = {
        sample_id for entry in audits if entry["status"] == "error"
        for sample_id in entry["sample_ids"]
    }
    prefix_size = 0
    for row in inputs:
        if row["sample_id"] not in labeled_ids:
            break
        prefix_size += 1
    positions = input_frame.index[input_frame.sample_id.isin(labeled_ids)]
    last_position = int(positions.max())
    gaps = input_frame.iloc[:last_position + 1]
    gaps = gaps.loc[~gaps.sample_id.isin(labeled_ids)]

    corpus_path = ROOT / "data/topic_family_v2_selective_assignments.parquet"
    corpus = pd.read_parquet(corpus_path)
    source_manifest = json.loads((
        ROOT / "research/sentiment/artifacts/general_sentiment_production_manifest.json"
    ).read_text())
    expected_corpus_hash = source_manifest["inputs"][str(corpus_path.relative_to(ROOT))]
    if sha256_file(corpus_path) != expected_corpus_hash:
        raise ValueError("Topic corpus differs from frozen production manifest")
    representatives = (
        corpus.assign(route_priority=corpus.selective_route.map(ROUTE_PRIORITY))
        .sort_values(["duplicate_group_id", "route_priority", "published_utc", "record_id"])
        .drop_duplicates("duplicate_group_id")
    )
    unique = representatives.merge(
        labels, left_on="duplicate_group_id", right_on="sample_id",
        validate="one_to_one",
    )
    records = corpus.merge(
        labels, left_on="duplicate_group_id", right_on="sample_id",
        validate="many_to_one",
    )
    usable = unique.headline_usable.eq("Y")
    relevant = usable & unique.market_relevance.eq("R")
    resolved = relevant & unique.equity_sentiment.isin(list("ABCDE"))
    dates = pd.to_datetime(unique.published_utc, utc=True)
    per_topic = []
    for topic, group in unique.groupby("selective_primary_topic"):
        is_resolved = (
            group.headline_usable.eq("Y") & group.market_relevance.eq("R")
            & group.equity_sentiment.isin(list("ABCDE"))
        )
        per_topic.append({
            "topic": topic, "headlines": len(group),
            "relevant_resolved": int(is_resolved.sum()),
            "resolved_sources": int(group.loc[is_resolved].source.nunique()),
        })
    per_topic.sort(key=lambda row: row["headlines"], reverse=True)

    # Market data supply a session calendar only. No outcomes enter this review.
    calendar = ROOT / "data/market_panel.csv"
    sessions = pd.DatetimeIndex(pd.to_datetime(
        pd.read_csv(calendar, usecols=["Date"]).Date
    ).sort_values().unique())
    atlas = build_atlas(records, sessions)
    eligible = atlas.loc[atlas.eligible_h5_s3_relevant.eq(1)]
    topic_cells = eligible.loc[eligible.scope.eq("accepted_topic")]
    atlas.to_parquet(output_dir / "shape_atlas.parquet", index=False)
    comparison = model_comparison(labels, [
        ROOT / "data/general_sentiment_production_deepseek.jsonl",
        ROOT / "data/general_sentiment_budgeted_event_full_v3.jsonl",
    ])
    topic_window_counts = counts(topic_cells.topic_family)
    result = {
        "source": record_path(source_path),
        "archive": record_path(source_path) if source_path.is_file() else None,
        "archive_sha256": sha256_file(source_path) if source_path.is_file() else None,
        "source_files_sha256": {
            name: sha256_file(output_dir / name)
            for name in ("labels.jsonl", "audit.jsonl", "run_manifest.json", "progress.json")
        },
        "validation": validation,
        "progress_matches_saved_count": True,
        "audit_request_hashes_verified": len(audits),
        "failures": {
            "failed_batch_records": validation["audit_batches_error"],
            "error_messages": counts(
                entry.get("error", "") for entry in audits if entry["status"] == "error"
            ),
            "unique_ids_previously_failed": len(failed_ids),
            "failed_ids_now_saved": len(failed_ids & labeled_ids),
            "failed_ids_still_missing": sorted(failed_ids - labeled_ids),
        },
        "input_order": {
            "contiguous_labeled_prefix": prefix_size,
            "last_labeled_input_position_one_based": last_position + 1,
            "missing_ids_before_last_labeled": gaps.sample_id.tolist(),
        },
        "unique_headline_coverage": {
            "start": str(dates.min()), "end": str(dates.max()),
            "calendar_dates": int(dates.dt.date.nunique()),
            "sources": int(unique.source.nunique()),
            "years": counts(dates.dt.year),
            "routes": counts(unique.selective_route),
            "usable": int(usable.sum()),
            "irrelevant": int((usable & unique.market_relevance.eq("I")).sum()),
            "relevant": int(relevant.sum()),
            "relevant_unresolved": int((relevant & unique.equity_sentiment.eq("U")).sum()),
            "relevant_resolved": int(resolved.sum()),
            "top_sources": unique.source.value_counts().head(10).to_dict(),
            "topics": per_topic,
        },
        "shape_coverage": {
            "lookback_sessions": 3,
            "gate": "at least 5 resolved relevant headlines from at least 3 such sources",
            "eligible_by_scope": counts(eligible.scope),
            "eligible_topic_cells": topic_window_counts,
            "eligible_topic_distinct_market_dates": int(topic_cells.window_end.nunique()),
            "regimes_topic": counts(topic_cells.regime),
            "regimes_by_topic": {
                topic: counts(group.regime) for topic, group in topic_cells.groupby("topic_family")
            },
            "higher_coverage_by_scope": counts(
                atlas.loc[atlas.eligible_h8_s4_relevant.eq(1)].scope
            ),
            "note": (
                "Overlapping windows share headlines; topics share market outcomes. "
                "Cell counts are not independent sample sizes. The scope sampled_news "
                "here contains accepted-topic input only. Coverage at the unfinished "
                "snapshot boundary can be incomplete."
            ),
        },
        "hosted_model_comparison": comparison,
        "historical_human_reference_comparison": human_reference_comparison(
            labels, input_frame
        ),
        "session_calendar_sha256": sha256_file(calendar),
        "topic_corpus_sha256": expected_corpus_hash,
        "market_outcomes_inspected": False,
    }
    (output_dir / "summary.json").write_text(
        json.dumps(result, indent=2, default=int) + "\n", encoding="utf-8"
    )
    lines = [
        "# Offline Sentiment Snapshot Review",
        "",
        "The saved rows pass schema, ID uniqueness, input/prompt provenance,",
        "successful-audit coverage, and original batch request-hash checks.",
        "This is a partial run; no market outcomes were inspected.",
        "",
        f"- Saved labels: {len(labels):,} of {len(inputs):,}.",
        f"- Relevant resolved A-E labels: {int(resolved.sum()):,}.",
        f"- Usable irrelevant C labels: {int((usable & unique.market_relevance.eq('I')).sum()):,}.",
        f"- Relevant unresolved U labels: {int((relevant & unique.equity_sentiment.eq('U')).sum()):,}.",
        f"- Unusable labels: {int((~usable).sum()):,}.",
        f"- Date range: {dates.min().date()} through {dates.max().date()}.",
        f"- Failed IDs still missing: {len(failed_ids - labeled_ids)}.",
        "",
        "## Topic Coverage",
        "",
        "| Topic | Unique headlines | Relevant resolved | Eligible rolling cells |",
        "|---|---:|---:|---:|",
    ]
    for row in per_topic:
        lines.append(
            f"| {row['topic']} | {row['headlines']} | {row['relevant_resolved']} | "
            f"{topic_window_counts.get(row['topic'], 0)} |"
        )
    lines.extend([
        "",
        "Eligible cells require five relevant resolved headlines from three sources.",
        "Cells overlap in time and share outcomes across topics. They are coverage",
        "diagnostics, not independent observations. This input prefix prioritizes",
        "accepted topics and cannot represent general-news sentiment.",
        "",
        "## Hosted-model Agreement",
        "",
        "| Earlier file | Overlapping IDs | Sentiment agreement | Relevance agreement |",
        "|---|---:|---:|---:|",
    ])
    for name, row in comparison.items():
        agreement = row["field_agreement"]
        if row["overlap"]:
            lines.append(
                f"| {name} | {row['overlap']} | "
                f"{agreement['equity_sentiment']:.1%} | {agreement['market_relevance']:.1%} |"
            )
    lines.extend([
        "",
        "Agreement compares two model runs; it does not establish accuracy. The local",
        "served model identifier differs from the hosted identifier. Keep their labels",
        "as separate measurement versions until differences have been assessed.",
        "",
        "Full counts, class confusion tables, failure messages, input-prefix gaps,",
        "and historical human-reference overlap are recorded in summary.json.",
        "",
    ])
    (output_dir / "REVIEW.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(result, indent=2, default=int))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--archive", type=Path)
    source.add_argument("--source-dir", type=Path, help="Directory containing the four output files")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "tmp/sentiment_labels_review")
    args = parser.parse_args()
    inspect(args.source_dir or args.archive or ROOT / "tmp/sentiment_labels.zip", args.output_dir)


if __name__ == "__main__":
    main()

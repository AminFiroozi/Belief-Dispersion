#!/usr/bin/env python3
"""Build a fresh blinded validation sample for the approved v2 rubric."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from research.sentiment.build_validation_sample import write_csv
from research.topic_discovery.build_corpus import sha256_file


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
INPUT = ROOT / "data/topic_family_v2_selective_assignments.parquet"
PRIOR_AUDIT = ROOT / "data/topic_family_v2_adjudicated_headlines.csv"
V1_KEY = ROOT / "data/general_sentiment_v1_key.csv"
PREFIX = ROOT / "data/general_sentiment_v2_validation"
MANIFEST = HERE / "artifacts/general_sentiment_v2_validation_manifest.json"
ROUTES = ("auto_accept", "model_review", "retain_other_unclear")
RATER_COLUMNS_V2 = (
    "sample_id", "headline", "headline_usable", "market_relevance",
    "equity_sentiment", "label_confidence", "ambiguity_flag", "reviewer_notes",
)
SEED = "general-sentiment-v2-independent-test-20261120"


def stable_hash(*parts: object) -> str:
    payload = "|".join((SEED, *(str(part) for part in parts)))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def select_fresh_sample(
    frame: pd.DataFrame,
    excluded_record_ids: set[str],
    excluded_duplicate_groups: set[str],
    per_route: int,
) -> pd.DataFrame:
    required = {
        "record_id", "headline", "duplicate_group_id", "year", "source", "origin",
        "published_utc", "selective_route", "topic_family_primary",
    }
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"Missing sample fields: {sorted(missing)}")
    if frame.record_id.duplicated().any():
        raise ValueError("Duplicate record IDs in source corpus")
    eligible = frame.loc[
        ~frame.record_id.isin(excluded_record_ids)
        & ~frame.duplicate_group_id.astype(str).isin(excluded_duplicate_groups)
        & frame.headline.fillna("").str.strip().ne("")
    ].copy()
    eligible["selection_hash"] = eligible.record_id.map(lambda value: stable_hash("select", value))
    eligible["topic_stratum"] = eligible.topic_family_primary.where(
        eligible.selective_route.ne("retain_other_unclear"), "other_unclear"
    )

    selected: list[dict] = []
    used_groups: set[str] = set()
    for route in ROUTES:
        subset = eligible.loc[eligible.selective_route.eq(route)].copy()
        subset["stratum"] = (
            subset.topic_stratum.astype(str) + "|" + subset.year.astype(str)
            + "|" + subset.origin.astype(str)
        )
        strata = [
            group.sort_values("selection_hash").to_dict("records")
            for _, group in sorted(
                subset.groupby("stratum", sort=False),
                key=lambda item: stable_hash("stratum", route, item[0]),
            )
        ]
        picked = depth = 0
        while picked < per_route:
            added = False
            for stratum in strata:
                if depth >= len(stratum):
                    continue
                row = stratum[depth]
                duplicate_group = str(row["duplicate_group_id"])
                if duplicate_group in used_groups:
                    continue
                used_groups.add(duplicate_group)
                selected.append(row)
                picked += 1
                added = True
                if picked == per_route:
                    break
            if not added:
                raise ValueError(f"Could not obtain {per_route} fresh unique groups for {route}")
            depth += 1

    sample = pd.DataFrame(selected).drop(columns=["selection_hash", "stratum", "topic_stratum"])
    sample["sample_id"] = sample.record_id.map(
        lambda value: "GENSENTV2-" + stable_hash("id", value)[:16]
    )
    sample["evaluation_role"] = "independent_test"
    if len(sample) != per_route * len(ROUTES):
        raise AssertionError("Fresh sample has an unexpected size")
    if sample.sample_id.duplicated().any() or sample.duplicate_group_id.duplicated().any():
        raise AssertionError("Fresh sample IDs or duplicate groups are not unique")
    return sample


def rater_sheet(sample: pd.DataFrame, role: str) -> pd.DataFrame:
    result = sample[["sample_id", "headline"]].copy()
    result["order"] = result.sample_id.map(lambda value: stable_hash("order", role, value))
    result = result.sort_values("order").drop(columns="order").reset_index(drop=True)
    for column in RATER_COLUMNS_V2[2:]:
        result[column] = ""
    return result[list(RATER_COLUMNS_V2)]


def model_input(sample: pd.DataFrame) -> pd.DataFrame:
    result = sample[["sample_id", "headline"]].copy()
    result["order"] = result.sample_id.map(lambda value: stable_hash("order", "model", value))
    return result.sort_values("order").drop(columns="order").reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--prior-audit", type=Path, default=PRIOR_AUDIT)
    parser.add_argument("--v1-key", type=Path, default=V1_KEY)
    parser.add_argument("--output-prefix", type=Path, default=PREFIX)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--per-route", type=int, default=40)
    args = parser.parse_args()
    if args.per_route < 2:
        raise ValueError("--per-route must be at least 2")

    frame = pd.read_parquet(args.input)
    prior = pd.read_csv(args.prior_audit, usecols=["record_id"], dtype=str)
    v1_key = pd.read_csv(args.v1_key, dtype=str, keep_default_na=False)
    if not {"record_id", "duplicate_group_id"} <= set(v1_key.columns):
        raise ValueError("V1 key lacks exclusion fields")
    prior_ids = set(prior.record_id)
    prior_groups = set(
        frame.loc[frame.record_id.isin(prior_ids), "duplicate_group_id"].astype(str)
    )
    excluded_ids = prior_ids | set(v1_key.record_id)
    excluded_groups = prior_groups | set(v1_key.duplicate_group_id.astype(str))
    sample = select_fresh_sample(frame, excluded_ids, excluded_groups, args.per_route)

    outputs = {
        "rater_1": args.output_prefix.with_name(args.output_prefix.name + "_rater_1.csv"),
        "rater_2": args.output_prefix.with_name(args.output_prefix.name + "_rater_2.csv"),
        "model_input": args.output_prefix.with_name(args.output_prefix.name + "_model_input.csv"),
        "hidden_key": args.output_prefix.with_name(args.output_prefix.name + "_key.csv"),
    }
    write_csv(rater_sheet(sample, "rater_1"), outputs["rater_1"])
    write_csv(rater_sheet(sample, "rater_2"), outputs["rater_2"])
    write_csv(model_input(sample), outputs["model_input"])
    key_columns = [
        "sample_id", "headline", "record_id", "duplicate_group_id", "evaluation_role",
        "source", "origin", "published_utc", "year", "topic_family_primary",
        "topic_assignment_score", "topic_assignment_margin", "selective_route",
        "selective_primary_topic",
    ]
    write_csv(sample[key_columns].sort_values("sample_id"), outputs["hidden_key"])

    generated_at = datetime.now(timezone.utc).isoformat()
    if args.manifest.exists():
        existing_manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        generated_at = existing_manifest.get("generated_at_utc", generated_at)
    manifest = {
        "schema_version": 2,
        "generated_at_utc": generated_at,
        "sampling_seed": SEED,
        "sample_size": len(sample),
        "evaluation_role": "independent_test",
        "route_counts": sample.selective_route.value_counts().to_dict(),
        "year_counts": sample.year.value_counts().sort_index().to_dict(),
        "origin_counts": sample.origin.value_counts().to_dict(),
        "topic_counts": sample.topic_family_primary.value_counts().to_dict(),
        "unique_sources": int(sample.source.nunique()),
        "exclusions": {
            "prior_topic_audit_record_ids": len(prior_ids),
            "v1_sentiment_record_ids": len(v1_key),
            "record_ids_disjoint": not bool(set(sample.record_id) & excluded_ids),
            "duplicate_groups_disjoint": not bool(set(sample.duplicate_group_id.astype(str)) & excluded_groups),
        },
        "input_sha256": sha256_file(args.input),
        "prior_audit_sha256": sha256_file(args.prior_audit),
        "v1_key_sha256": sha256_file(args.v1_key),
        "outputs": {
            role: {
                "path": str(path.relative_to(ROOT)),
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
            }
            for role, path in outputs.items()
        },
        "blinding": "Humans and model see only blinded IDs, headlines, and rating fields; all metadata is confined to the key.",
        "market_outcomes_used": False,
    }
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest_content = json.dumps(manifest, indent=2) + "\n"
    if args.manifest.exists() and args.manifest.read_text(encoding="utf-8") != manifest_content:
        raise FileExistsError(f"Existing manifest differs; refusing to overwrite: {args.manifest}")
    if not args.manifest.exists():
        args.manifest.write_text(manifest_content, encoding="utf-8")
    print(f"Built {len(sample)} fresh independent-test rows; {args.per_route} per route")


if __name__ == "__main__":
    main()

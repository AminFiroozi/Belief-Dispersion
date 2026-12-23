#!/usr/bin/env python3
"""Verify completeness and provenance of a full offline sentiment run."""

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from research.sentiment.offline_labeler.label_offline import (
    read_input,
    sha256_file,
    validate_items,
)

ROOT = Path(__file__).resolve().parents[2]


def read_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError("Invalid JSON at %s line %d" % (path, line_number)) from error
    return rows


def validate_run(
    input_path, prompt_path, labels_path, audit_path, run_manifest_path,
    allow_partial=False,
):
    inputs = read_input(input_path)
    expected_ids = [row["sample_id"] for row in inputs]
    expected_set = set(expected_ids)
    prompt_hash = sha256_file(prompt_path)
    input_hash = sha256_file(input_path)
    run = json.loads(Path(run_manifest_path).read_text(encoding="utf-8"))
    if run.get("input_sha256") != input_hash or run.get("prompt_sha256") != prompt_hash:
        raise ValueError("Run manifest input or prompt hash differs from frozen files")
    if not run.get("model") or not run.get("base_url"):
        raise ValueError("Run manifest lacks model or endpoint provenance")

    labels = read_jsonl(labels_path)
    seen = set()
    for row in labels:
        if not isinstance(row, dict):
            raise ValueError("Label output contains a non-object row")
        sample_id = row.get("sample_id")
        if not sample_id or sample_id in seen:
            raise ValueError("Label output contains a blank or duplicate sample ID")
        if sample_id not in expected_set:
            raise ValueError("Label output contains an ID outside the frozen input")
        validate_items({"items": [row]}, [sample_id])
        seen.add(sample_id)
    missing = expected_set - seen
    if missing and not allow_partial:
        raise ValueError("Label output is incomplete: %d IDs missing" % len(missing))

    audits = read_jsonl(audit_path)
    successful_ids = []
    for audit in audits:
        if audit.get("status") not in ("ok", "error"):
            raise ValueError("Audit contains an unknown status")
        for key, expected in (
            ("input_sha256", input_hash),
            ("prompt_sha256", prompt_hash),
            ("model", run["model"]),
            ("base_url", run["base_url"]),
        ):
            if audit.get(key) != expected:
                raise ValueError("Audit entry has inconsistent %s" % key)
        if audit["status"] == "ok":
            ids = audit.get("sample_ids", [])
            if audit.get("item_count") != len(ids):
                raise ValueError("Successful batch count differs from its ID list")
            successful_ids.extend(ids)
    if len(successful_ids) != len(set(successful_ids)):
        raise ValueError("Successful audit batches contain repeated IDs")
    if set(successful_ids) != seen:
        raise ValueError("Successful audit IDs do not exactly match the label output")

    sentiment_counts = Counter(row["equity_sentiment"] for row in labels)
    usability_counts = Counter(row["headline_usable"] for row in labels)
    relevance_counts = Counter(row["market_relevance"] for row in labels)
    return {
        "status": (
            "partial; saved labels schema and audit provenance verified"
            if missing else "complete; schema and audit provenance verified"
        ),
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "input_rows": len(inputs),
        "labeled_rows": len(labels),
        "unique_ids": len(seen),
        "missing_rows": len(missing),
        "complete": not missing,
        "model": run["model"],
        "base_url": run["base_url"],
        "input_sha256": input_hash,
        "prompt_sha256": prompt_hash,
        "labels_sha256": sha256_file(labels_path),
        "audit_sha256": sha256_file(audit_path),
        "audit_batches_ok": sum(row["status"] == "ok" for row in audits),
        "audit_batches_error": sum(row["status"] == "error" for row in audits),
        "sentiment_counts": dict(sorted(sentiment_counts.items())),
        "usability_counts": dict(sorted(usability_counts.items())),
        "relevance_counts": dict(sorted(relevance_counts.items())),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/general_sentiment_production_input.csv")
    parser.add_argument(
        "--prompt",
        type=Path,
        default=ROOT / "research/prompts/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md",
    )
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--run-manifest", type=Path, required=True)
    parser.add_argument("--allow-partial", action="store_true")
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data/general_sentiment_local_full_validation.json",
    )
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Refusing to overwrite validation summary")
    result = validate_run(
        args.input, args.prompt, args.labels, args.audit, args.run_manifest,
        allow_partial=args.allow_partial,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

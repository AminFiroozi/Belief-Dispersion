#!/usr/bin/env python3
"""Bounded text-only sampling and EXPLORATORY authored whole-headline readings."""

import argparse
import hashlib
import html
import json
import platform
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from research.sentiment.provenance import record_path, recorded_version, resolve_recorded

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DEFAULT_INPUT = HERE / "artifacts/news_language_v1/headline_text_features.parquet"
DEFAULT_OUTPUT = HERE / "artifacts/hidden_cancellation_v1"
FEATURE_SHA256 = "5b5f1321253812682e5e4f3b8bdb013ccd7f080e414d38eb32d1e9fefae6527b"
SEED = 20261223
TOPICS = ("iran_israel", "red_sea_houthi", "russia_ukraine")
READ_COLUMNS = [
    "sample_id", "headline", "clean_text", "source", "published_utc",
    "news_session", "timestamp_precision", "selective_primary_topic",
    "headline_usable", "market_relevance", "equity_sentiment", "rating_group",
    "explicit_year_conflict",
]
LABEL_COLUMNS = ["sample_id", "headline_usable", "market_relevance", "equity_sentiment"]
CUES = {
    "contrast": r"\b(?:but|yet|while|despite|although|however|even as)\b",
    "roundup": r"\bat a glance\b|\bwhat we know\b|\bas it happened\b|\bwar briefing\b|\blive updates\b",
    "conflict": r"\b(?:attacks?|strikes?|missiles?|killed|bombing|invasion|military|disruptions?|ablaze)\b",
    "relief": r"\b(?:talks|negotiations?|ceasefire|truce|peace|rescues?|rescued|reopen(?:ing)?|withdrawal|protects?|protection|relief|deal|allows?|allowed)\b",
}
CATEGORIES = {
    "two_explicit_channels", "unresolved_attribution", "one_fact_restated",
    "nondirectional", "single_directional", "unconfirmed",
}


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    with Path(path).open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")


def write_jsonl(path, rows):
    with Path(path).open("x", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")


def normalized_text(text):
    text = unicodedata.normalize("NFKC", html.unescape(str(text)))
    text = re.sub(r"\(Published 20\d{2}\)", "", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip()


def rank_key(*parts):
    return hashlib.sha256("|".join(map(str, parts)).encode("utf-8")).hexdigest()


def prepare_frame(frame):
    missing = set(READ_COLUMNS) - set(frame.columns)
    if missing:
        raise ValueError("Missing allowlisted columns: " + str(sorted(missing)))
    work = frame[READ_COLUMNS].copy()
    if work.sample_id.isna().any() or work.sample_id.duplicated().any():
        raise ValueError("Sample IDs must be nonnull and unique")
    if work.headline.isna().any() or work.headline.astype(str).str.strip().eq("").any():
        raise ValueError("Missing headline")
    work["published_utc"] = pd.to_datetime(work.published_utc, utc=True, errors="raise")
    if work.published_utc.isna().any():
        raise ValueError("Missing UTC publication date")
    if work.explicit_year_conflict.isna().any() or not work.explicit_year_conflict.isin([True, False]).all():
        raise ValueError("Invalid publication-year flag")
    clean = work.headline.map(normalized_text)
    if not clean.eq(work.clean_text).all():
        raise ValueError("Stored clean_text differs from declared normalization")
    explicit = pd.to_numeric(work.headline.str.extract(r"\(Published (20\d{2})\)", flags=re.I, expand=False), errors="coerce")
    recomputed_conflict = explicit.notna() & explicit.ne(work.published_utc.dt.year)
    work = work.loc[~work.explicit_year_conflict & ~recomputed_conflict].copy()
    work["utc_year"] = work.published_utc.dt.year
    # Metadata is never part of retrieval; a missing session is preserved, not repaired.
    work["session_missing"] = work.news_session.isna()
    work["source_missing"] = work.source.isna() | work.source.astype(str).str.strip().eq("")
    for name, pattern in CUES.items():
        work["cue_" + name] = work.clean_text.str.contains(pattern, flags=re.I, regex=True)
    work["retrieval_candidate"] = (
        work.cue_contrast | work.cue_roundup | (work.cue_conflict & work.cue_relief)
    )
    return work


def group_mask(frame, group):
    letters = {"relevant_C": "C", "adverse": "AB", "favorable": "DE"}[group]
    return (
        frame.headline_usable.eq("Y") & frame.market_relevance.eq("R")
        & frame.rating_group.eq(group) & frame.equity_sentiment.isin(list(letters))
        & frame.selective_primary_topic.isin(TOPICS)
    )


def draw_stratified(pool, quota, arm, topic, seed=SEED):
    if len(pool) < quota:
        raise ValueError(f"Insufficient pool for {arm}/{topic}: {len(pool)} < {quota}")
    years = sorted(pool.utc_year.unique(), key=lambda y: (rank_key(seed, arm, topic, int(y)), int(y)))
    queues = {}
    for year in years:
        subset = pool.loc[pool.utc_year.eq(year)].copy()
        subset["selection_hash"] = subset.sample_id.map(lambda sid: rank_key(seed, arm, topic, int(year), sid))
        queues[year] = subset.sort_values(["selection_hash", "sample_id"]).index.tolist()
    picked, counts = [], {year: 0 for year in years}
    while len(picked) < quota:
        for year in years:
            if counts[year] < len(queues[year]) and len(picked) < quota:
                picked.append(queues[year][counts[year]])
                counts[year] += 1
    strata = [{"arm": arm, "topic": topic, "utc_year": int(year),
               "pool_n": len(queues[year]), "selected_n": counts[year],
               "year_order": position} for position, year in enumerate(years)]
    return pool.loc[picked].assign(arm=arm), strata


def sample_frame(frame, seed=SEED):
    work = prepare_frame(frame).reset_index(drop=True)
    selected, strata, used = [], [], set()
    for arm, group, quota in (("random_C", "relevant_C", 8), ("retrieved_C", "relevant_C", 4),
                              ("control_adverse", "adverse", 2), ("control_favorable", "favorable", 2)):
        for topic in TOPICS:
            keep = group_mask(work, group) & work.selective_primary_topic.eq(topic) & ~work.sample_id.isin(used)
            if arm == "retrieved_C":
                keep &= work.retrieval_candidate
            sample, allocation = draw_stratified(work.loc[keep], quota, arm, topic, seed)
            selected.append(sample)
            strata.extend(allocation)
            used.update(sample.sample_id)
    result = pd.concat(selected, ignore_index=True)
    if len(result) != 48 or result.sample_id.duplicated().any():
        raise ValueError("Incorrect sample size or repeated IDs")
    return result.sort_values("sample_id").reset_index(drop=True), strata, work


def blind_packet(sample):
    return sample[["sample_id", "headline", "clean_text"]].sort_values("sample_id").to_dict("records")


def check_hash(path, expected):
    actual = sha256_file(path)
    if actual != expected:
        raise ValueError("Input hash mismatch: " + str(path))
    return actual


def validate_provenance(feature_path, upstream, eda_path, snapshot_path):
    hashes = {record_path(feature_path): check_hash(feature_path, FEATURE_SHA256)}
    manifests = [upstream, eda_path, snapshot_path]
    docs = []
    for path in manifests:
        hashes[record_path(path)] = sha256_file(path)
        docs.append(json.loads(path.read_text()))
    # Only byte hashes of inherited market/calendar files are checked, never parsed.
    for document in docs[:2]:
        for relative, expected in document["input_sha256"].items():
            path = ROOT / relative
            hashes[record_path(path)] = check_hash(path, expected)
    labels_path = ROOT / "tmp/sentiment_labels_review_v2/labels.jsonl"
    check_hash(labels_path, docs[2]["validation"]["labels_sha256"])
    check_hash(ROOT / "data/topic_family_v2_selective_assignments.parquet", docs[2]["topic_corpus_sha256"])
    return hashes


def check_membership(frame):
    # Project frozen labels immediately; rationale values are neither retained nor emitted.
    rows = []
    with (ROOT / "tmp/sentiment_labels_review_v2/labels.jsonl").open() as handle:
        for line in handle:
            record = json.loads(line)
            rows.append({key: record[key] for key in LABEL_COLUMNS})
    labels = pd.DataFrame(rows).set_index("sample_id", verify_integrity=True)
    actual = frame.set_index("sample_id", verify_integrity=True)
    matched = labels.reindex(actual.index)
    if matched.isna().any().any() or not actual[LABEL_COLUMNS[1:]].eq(matched).all().all():
        raise ValueError("Frozen label membership mismatch")
    fields = ["record_id", "duplicate_group_id", "headline", "source", "published_utc",
              "selective_primary_topic", "selective_route", "timestamp_precision"]
    corpus = pd.read_parquet(ROOT / "data/topic_family_v2_selective_assignments.parquet", columns=fields)
    corpus["priority"] = corpus.selective_route.map({"auto_accept": 0, "model_review": 1, "retain_other_unclear": 2})
    if corpus.priority.isna().any():
        raise ValueError("Unknown representative route")
    representatives = corpus.sort_values(["duplicate_group_id", "priority", "published_utc", "record_id"]).drop_duplicates("duplicate_group_id")
    representatives = representatives.set_index("duplicate_group_id", verify_integrity=True).reindex(actual.index)
    for field in ["headline", "source", "published_utc", "selective_primary_topic", "timestamp_precision"]:
        if not actual[field].eq(representatives[field]).all():
            raise ValueError("Frozen representative metadata mismatch: " + field)
    return {"labels_checked": len(frame), "representative_metadata_checked": len(frame),
            "rationales_used_for_readings": False, "session_calendar_recomputed": False}


def serial_records(frame):
    return json.loads(frame.to_json(orient="records", date_format="iso", date_unit="ns"))


def preregistration_text(path):
    content = Path(path).read_text(encoding="utf-8")
    marker = "\n## Results\n"
    if marker not in content:
        raise ValueError("Missing frozen preregistration boundary")
    return content.split(marker, 1)[0] + "\n"


def run_sample(args):
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("Use a new output directory; existing version artifacts are immutable")
    feature = args.input.resolve()
    provenance = validate_provenance(feature, args.upstream, args.eda, args.snapshot)
    frame = pd.read_parquet(feature, columns=READ_COLUMNS)
    if len(frame) != 26475:
        raise ValueError("Expected the frozen 26,475-row feature artifact")
    membership = check_membership(frame)
    sample, strata, work = sample_frame(frame, args.seed)
    prereg = preregistration_text(args.protocol)
    output.mkdir(parents=True, exist_ok=False)
    (output / "PREREGISTERED_PROTOCOL.md").write_text(prereg, encoding="utf-8")
    write_jsonl(output / "sample_packet_blind.jsonl", blind_packet(sample))
    write_jsonl(output / "sample_key.jsonl", serial_records(sample))
    sample.to_parquet(output / "sample_key.parquet", index=False)
    write_json(output / "strata.json", strata)
    diagnostics = []
    for (topic, group), portion in work.groupby(["selective_primary_topic", "rating_group"], sort=True):
        diagnostics.append({"topic": topic, "rating_group": group, "n": len(portion),
                            **{name: int(portion["cue_" + name].sum()) for name in CUES},
                            "retrieval_candidates": int(portion.retrieval_candidate.sum())})
    write_json(output / "retrieval_diagnostics.json", diagnostics)
    coverage = sample.groupby(["arm", "selective_primary_topic", "utc_year"]).agg(
        n=("sample_id", "size"), sources=("source", "nunique")).reset_index()
    write_json(output / "sample_coverage.json", serial_records(coverage))
    for path in [Path(__file__), HERE / "test_hidden_cancellation.py", args.protocol]:
        provenance[record_path(path)] = sha256_file(path)
    repeated = sample.clean_text.str.casefold().duplicated(keep=False)
    manifest = {
        "status": "EXPLORATORY; immutable sample stage; no outcomes or model-rationale interpretation",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "input_sha256": provenance,
        "feature_hash_anchor": "parent-supplied; upstream manifest does not hash the derived parquet",
        "membership_validation": membership,
        "configuration": {"seed": args.seed, "topics": list(TOPICS), "cues": CUES,
                          "random_C_per_topic": 8, "retrieved_C_per_topic": 4,
                          "adverse_controls_per_topic": 2, "favorable_controls_per_topic": 2,
                          "read_columns": READ_COLUMNS, "sampling": "hash-ranked cyclic UTC-year strata",
                          "source_balancing": False, "max_headlines_read": 48},
        "preregistration_sha256": sha256_file(output / "PREREGISTERED_PROTOCOL.md"),
        "environment": {"python": sys.version, "executable": Path(sys.executable).name,
                        "pandas": pd.__version__, "platform": platform.platform()},
        "counts": {"input": len(frame), "after_year_screen": len(work),
                   "groups": {str(k): int(v) for k, v in work.rating_group.value_counts().items()},
                   "sample": len(sample), "sources": int(sample.source.nunique()),
                   "normalized_repeated_sample_rows": int(repeated.sum()),
                   "missing_sessions": int(sample.session_missing.sum()),
                   "missing_sources": int(sample.source_missing.sum())},
        "subagent_limitation": "No subagent-spawning tools exposed to this task; readings are single-agent exploratory annotations.",
        "output_sha256": {path.name: sha256_file(path) for path in sorted(output.iterdir())},
    }
    write_json(output / "manifest.json", manifest)
    print(json.dumps({"packet": str(output / "sample_packet_blind.jsonl"), "sample_n": len(sample),
                      "input_hash": provenance[record_path(feature)]}, indent=2))


def load_jsonl(path):
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def validate_readings(readings, packet):
    ids = [row["sample_id"] for row in readings]
    expected = {row["sample_id"]: row for row in packet}
    if len(ids) != len(set(ids)) or set(ids) != set(expected):
        raise ValueError("Readings must cover the exact packet, once per ID")
    for row in readings:
        if row.get("status") != "EXPLORATORY" or row.get("annotator") != "agent":
            raise ValueError("Readings are agent EXPLORATORY annotations, never human references")
        if row.get("category") not in CATEGORIES:
            raise ValueError("Unknown reading category")
        if not row.get("reading") or not row.get("caveat") or not row.get("attribution_note"):
            raise ValueError("Each reading needs evidence interpretation, caveat and attribution note")
        if not isinstance(row.get("packaging"), bool):
            raise ValueError("Packaging must be an authored boolean tag")
        evidence = row.get("evidence", [])
        text = expected[row["sample_id"]]["clean_text"]
        if not evidence or any(not item or item not in text for item in evidence):
            raise ValueError("Evidence must be verbatim clean-headline spans: " + row["sample_id"])
        if row["category"] == "two_explicit_channels":
            if len(evidence) < 2 or evidence[0] == evidence[1] or evidence[0] in evidence[1] or evidence[1] in evidence[0]:
                raise ValueError("Two-channel reading requires distinct non-nested evidence spans")
        forbidden = {"reviewer_notes", "equity_sentiment", "arm", "market_return", "human_reference"}
        if forbidden & set(row):
            raise ValueError("Masked reading contains forbidden interpretation fields")


def run_finalize(args):
    output = args.output.resolve()
    targets = [output / name for name in ["annotations_frozen.jsonl", "annotated_packet.jsonl", "READINGS.md", "reading_summary.json"]]
    if any(path.exists() for path in targets):
        raise FileExistsError("Finalized artifacts already exist; do not overwrite")
    manifest_path = output / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    for filename, expected in manifest["output_sha256"].items():
        check_hash(output / filename, expected)
    for filename, expected in manifest["input_sha256"].items():
        check_hash(recorded_version(resolve_recorded(filename), expected), expected)
    if preregistration_text(args.protocol) != (output / "PREREGISTERED_PROTOCOL.md").read_text():
        raise ValueError("Preregistered protocol changed")
    packet = load_jsonl(output / "sample_packet_blind.jsonl")
    readings = load_jsonl(args.annotations)
    validate_readings(readings, packet)
    # Freeze readings before exposing the selection key to the join/report stage.
    write_jsonl(output / "annotations_frozen.jsonl", sorted(readings, key=lambda row: row["sample_id"]))
    key = {row["sample_id"]: row for row in load_jsonl(output / "sample_key.jsonl")}
    joined = [{**key[row["sample_id"]], "annotation": row} for row in sorted(readings, key=lambda row: row["sample_id"])]
    write_jsonl(output / "annotated_packet.jsonl", joined)
    table = pd.DataFrame([{"arm": row["arm"], "category": row["annotation"]["category"],
                           "packaging": row["annotation"]["packaging"]} for row in joined])
    counts = table.groupby(["arm", "category"]).size().rename("n").reset_index()
    packaging = table.groupby("arm").agg(n=("packaging", "size"), packaging_n=("packaging", "sum")).reset_index()
    lines = ["# Whole-Headline Readings v1", "", "EXPLORATORY agent annotations, not human references or validated SPY mechanisms.",
             "Readings were authored from the masked packet; the following membership key was joined afterward.", ""]
    for row in joined:
        annotation = row["annotation"]
        lines += ["## " + row["sample_id"], "", row["headline"], "",
                  "Key: {arm}; {selective_primary_topic}; {published_utc}; {source}; frozen={equity_sentiment}.".format(**row),
                  "Category: " + annotation["category"] + "; packaging=" + str(annotation["packaging"]),
                  "Evidence: " + json.dumps(annotation["evidence"], ensure_ascii=False),
                  "Reading: " + annotation["reading"], "Attribution: " + annotation["attribution_note"],
                  "Limit: " + annotation["caveat"], ""]
    with (output / "READINGS.md").open("x", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    summary = {
        "status": "EXPLORATORY agent-authored semantic readings; no human validation",
        "sample_n": len(joined), "category_counts_by_arm": serial_records(counts),
        "packaging_counts_by_arm": serial_records(packaging),
        "annotation_sha256": sha256_file(args.annotations), "sample_manifest_sha256": sha256_file(manifest_path),
        "finalizer_sha256": sha256_file(__file__),
        "output_sha256": {path.name: sha256_file(path) for path in targets[:-1]},
        "limitations": ["No empirical SPY cancellation or causal explanation of C is established.",
                        "C arms are disjoint, year/topic balanced, not proportional or paired.",
                        "Whole headlines only; unseen article contents remain unknown.",
                        "Single-agent readings with design awareness, not independent human references.",
                        "Frozen labels select the groups but do not validate semantic readings."],
    }
    write_json(output / "reading_summary.json", summary)
    print(json.dumps(summary, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["sample", "finalize"])
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--protocol", type=Path, default=HERE / "HIDDEN_CANCELLATION_V1.md")
    parser.add_argument("--upstream", type=Path, default=HERE / "artifacts/news_language_v1/summary.json")
    parser.add_argument("--eda", type=Path, default=HERE / "artifacts/local_snapshot_eda_v2/summary.json")
    parser.add_argument("--snapshot", type=Path, default=ROOT / "tmp/sentiment_labels_review_v2/summary.json")
    parser.add_argument("--annotations", type=Path, default=DEFAULT_OUTPUT / "authored_annotations.jsonl")
    args = parser.parse_args()
    (run_sample if args.stage == "sample" else run_finalize)(args)


if __name__ == "__main__":
    main()

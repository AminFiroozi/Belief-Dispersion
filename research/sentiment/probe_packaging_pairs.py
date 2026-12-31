#!/usr/bin/env python3
"""Bounded, staged natural-title counterpart search; no new sentiment scores."""

import argparse
import hashlib
import importlib.metadata
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from research.sentiment.provenance import record_path


HERE = Path(__file__).resolve().parent
FEATURES = HERE / "artifacts/news_language_v1/headline_text_features.parquet"
OUTPUT = HERE / "artifacts/packaging_pairs_v1"
FEATURE_SHA256 = "5b5f1321253812682e5e4f3b8bdb013ccd7f080e414d38eb32d1e9fefae6527b"
TEXT_COLUMNS = ["sample_id", "headline", "clean_text", "published_utc",
                "selective_primary_topic", "source"]
LABEL_COLUMNS = ["sample_id", "headline_usable", "market_relevance", "equity_sentiment"]
ANCHORS = {
    "DUP-45b895eb56507376": {
        "components": ["troop withdrawal", "planned Rafah assault"],
        "queries": ["Israel Israeli troops withdrawal withdraw withdraws Gaza southern",
                    "Israel Israeli planned Rafah assault offensive invasion"]},
    "DUP-b27be3566f6c93e5": {
        "components": ["proxy attacks decline", "Red Sea escalation"],
        "queries": ["Iran Iranian proxy proxies attacks drop decline down Iraq Syria US",
                    "Red Sea Houthi Houthis attacks heats escalation ships shipping"]},
    "DUP-fafe67777f0e105f": {
        "components": ["warships targeted", "same attack causes no harm"],
        "queries": ["Houthi Houthis target targeted warships US Navy Red Sea attack",
                    "warships vessels personnel no harm damage injuries attack"]},
    "DUP-6275ff798ae13142": {
        "components": ["drones seized", "those drones subsequently released"],
        "queries": ["Iran Iranian Navy seizes seized drones US unmanned Red Sea",
                    "Iran Iranian releases released drones safe area US Navy"]},
}
CONFIG = {
    "version": 1, "anchors": ANCHORS, "max_candidates_per_anchor": 12,
    "max_absolute_stored_hours_from_anchor": 72,
    "input_sha256": FEATURE_SHA256, "input_rows": 26475,
    "read_columns": TEXT_COLUMNS,
    "eligibility": "same selective_primary_topic; other sample_id; abs stored UTC delta <=72h",
    "retrieval": "two component-query rankings, round-robin unique IDs; positive cosine only",
    "tie_break": "descending cosine, ascending absolute hours, ascending sample_id",
    "tfidf": {"ngram_range": [1, 2], "sublinear_tf": True, "stop_words": "english"},
    "fit_scope": "eligible local titles plus anchor clean_text; queries transform only",
    "text_field": "stored clean_text, unchanged; original headline also preserved",
    "selection_basis": "four IDs supplied by parent from masked text, not labels",
    "judgment_basis": "agent-authored title facts, same episode not lexical equivalence",
    "forbidden": "rationales, APIs, downloads, market outcomes, raw edits",
}


def now():
    return datetime.now(timezone.utc).isoformat()


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def check_hash(path, expected):
    actual = sha256(path)
    if actual != expected:
        raise ValueError(f"Hash mismatch: {path}")
    return actual


def prepare_text(frame):
    if set(frame.columns) != set(TEXT_COLUMNS):
        raise ValueError("Selection accepts exactly the text-only column allowlist")
    frame = frame.copy()
    if frame.sample_id.isna().any() or frame.sample_id.duplicated().any():
        raise ValueError("Sample IDs must be unique and nonnull")
    for column in ("headline", "clean_text", "selective_primary_topic"):
        if frame[column].isna().any() or frame[column].astype(str).str.strip().eq("").any():
            raise ValueError(f"Missing {column}")
    frame["_time"] = pd.to_datetime(frame.published_utc, utc=True, errors="raise")
    if frame._time.isna().any():
        raise ValueError("Missing stored UTC time")
    return frame


def text_record(row):
    result = {column: row[column] for column in TEXT_COLUMNS}
    result["published_utc"] = str(result["published_utc"])
    result["source"] = None if pd.isna(result["source"]) else result["source"]
    return result


def select_candidates(frame):
    work = prepare_text(frame)
    packets = []
    for anchor_id, spec in ANCHORS.items():
        selected = work.loc[work.sample_id.eq(anchor_id)]
        if len(selected) != 1:
            raise ValueError(f"Missing anchor: {anchor_id}")
        anchor = selected.iloc[0]
        hours = (work._time - anchor._time).dt.total_seconds().abs() / 3600
        pool = work.loc[work.selective_primary_topic.eq(anchor.selective_primary_topic)
                        & work.sample_id.ne(anchor_id) & hours.le(72)].copy()
        pool["_hours"] = hours.loc[pool.index]
        pool = pool.sort_values("sample_id").reset_index(drop=True)
        rankings, scores = [], []
        if not pool.empty:
            vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True,
                                         stop_words="english")
            try:
                matrix = vectorizer.fit_transform([anchor.clean_text] + pool.clean_text.tolist())
                query_matrix = vectorizer.transform(spec["queries"])
                scores = (matrix[1:] @ query_matrix.T).toarray()
                for component in range(2):
                    positions = [i for i in range(len(pool)) if scores[i, component] > 0]
                    rankings.append(sorted(positions, key=lambda i: (
                        -scores[i, component], pool.iloc[i]._hours, pool.iloc[i].sample_id)))
            except ValueError as error:
                if "empty vocabulary" not in str(error):
                    raise
        chosen = []
        while len(chosen) < 12 and any(rankings):
            for ranking in rankings:
                while ranking and ranking[0] in chosen:
                    ranking.pop(0)
                if ranking and len(chosen) < 12:
                    chosen.append(ranking.pop(0))
        candidates = []
        for i in chosen:
            row = pool.iloc[i]
            candidates.append({**text_record(row), "absolute_stored_hours": float(row._hours),
                               "component_query_cosines": [float(s) for s in scores[i]]})
        packets.append({"anchor": text_record(anchor), "components": spec["components"],
                        "eligible_pool_n": len(pool), "candidates": candidates})
    return packets


def make_packet(feature_path=FEATURES, output=OUTPUT):
    check_hash(feature_path, FEATURE_SHA256)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "selection_config.json", CONFIG)
    frame = pd.read_parquet(feature_path, columns=TEXT_COLUMNS)
    if len(frame) != CONFIG["input_rows"]:
        raise ValueError("Unexpected feature row count")
    packets = select_candidates(frame)
    with (output / "text_only_packet.jsonl").open("x", encoding="utf-8") as stream:
        for packet in packets:
            stream.write(json.dumps(packet, ensure_ascii=False, allow_nan=False) + "\n")
    write_json(output / "packet_manifest.json", {
        "created_utc": now(), "input_path": record_path(feature_path),
        "input_sha256": FEATURE_SHA256,
        "artifact_sha256": {name: sha256(output / name) for name in
                            ("selection_config.json", "text_only_packet.jsonl")},
        "parent_note_sha256": {name: sha256(HERE / name) for name in
                               ("ROUND_1_COUNTERCHECKS.md", "PACKAGING_INVARIANCE_NOTE.md")},
        "software": {name: importlib.metadata.version(name) for name in
                     ("pandas", "pyarrow", "scikit-learn")},
        "program_sha256_at_packet": sha256(Path(__file__)),
        "candidate_counts": {p["anchor"]["sample_id"]: len(p["candidates"]) for p in packets},
        "labels_read": False, "rationales_read": False})
    print(output / "text_only_packet.jsonl")


def verified_packet(output):
    output = Path(output)
    manifest = load_json(output / "packet_manifest.json")
    for name, expected in manifest["artifact_sha256"].items():
        check_hash(output / name, expected)
    if load_json(output / "selection_config.json") != CONFIG:
        raise ValueError("Selection configuration changed")
    return [json.loads(line) for line in
            (output / "text_only_packet.jsonl").read_text(encoding="utf-8").splitlines()]


def validate_judgments(judgments, packets):
    if judgments.get("authorship") != "agent-authored, not human validation":
        raise ValueError("Authorship must be explicit")
    if judgments.get("labels_seen") is not False or judgments.get("rationales_seen") is not False:
        raise ValueError("Judgments must precede labels and rationales")
    anchors = judgments.get("anchors", [])
    if [a["anchor_id"] for a in anchors] != list(ANCHORS):
        raise ValueError("Exactly four fixed anchors in fixed order required")
    for reading, packet in zip(anchors, packets):
        expected = [c["sample_id"] for c in packet["candidates"]]
        candidates = reading.get("candidates", [])
        if [c["sample_id"] for c in candidates] != expected:
            raise ValueError("Every candidate must be judged once in packet order")
        for candidate in candidates:
            if candidate.get("episode") not in {
                    "probable_title_match", "unresolved", "different_event", "unrelated"}:
                raise ValueError("Invalid episode judgment")
            if not set(candidate.get("explicit_components", [])) <= {"c1", "c2"}:
                raise ValueError("Unknown component")
            if candidate.get("role") not in {
                    "c1_focus", "c2_focus", "bundled", "outcome_proxy", "none"}:
                raise ValueError("Invalid reporting role")
            if not candidate.get("reason", "").strip():
                raise ValueError("A factual reason is required")
        if not reading.get("conclusion", "").strip():
            raise ValueError("Anchor conclusion required even for empty support")
        ids = {c["sample_id"]: c for c in candidates}
        for pair in reading.get("focus_pairs", []):
            if len(pair) != 2 or pair[0] == pair[1] or not set(pair) <= set(ids):
                raise ValueError("Focus pair must contain two distinct selected candidates")
            first, second = [ids[sid] for sid in pair]
            if (first["episode"] != "probable_title_match"
                    or second["episode"] != "probable_title_match"
                    or "c1" not in first["explicit_components"]
                    or "c2" not in second["explicit_components"]):
                raise ValueError("Unsupported component focus pair")
        strict = reading.get("strict_pairs", [])
        for pair in strict:
            if pair not in reading.get("focus_pairs", []):
                raise ValueError("Strict pair must first be a supported focus pair")
            if (ids[pair[0]]["explicit_components"] != ["c1"]
                    or ids[pair[1]]["explicit_components"] != ["c2"]):
                raise ValueError("Strict pair must separate the two explicit components")


def freeze_judgments(output=OUTPUT):
    output = Path(output)
    packets = verified_packet(output)
    path = output / "authored_judgments.json"
    judgments = load_json(path)
    validate_judgments(judgments, packets)
    write_json(output / "judgment_freeze.json", {
        "frozen_utc": now(), "authored_judgments_sha256": sha256(path),
        "packet_manifest_sha256": sha256(output / "packet_manifest.json"),
        "text_only_packet_sha256": sha256(output / "text_only_packet.jsonl"),
        "program_sha256_at_freeze": sha256(Path(__file__)),
        "labels_read": False, "rationales_read": False,
        "note": "Local hash checkpoint, not independent proof of blinding or human validation"})
    print(output / "judgment_freeze.json")


def comparison_summary(judgments, labels):
    indexed = {row["sample_id"]: row for row in labels}
    summaries = []
    for anchor in judgments["anchors"]:
        pairs = []
        for pair in anchor["focus_pairs"]:
            pairs.append({"sample_ids": pair,
                          "existing_equity_sentiments": [indexed[sid]["equity_sentiment"] for sid in pair],
                          "strict_component_split": pair in anchor["strict_pairs"]})
        summaries.append({"anchor_id": anchor["anchor_id"],
                          "anchor_existing_labels": indexed[anchor["anchor_id"]],
                          "strict_pairs_n": len(anchor["strict_pairs"]),
                          "focus_pairs": pairs,
                          "support": "no complete strict comparison" if not anchor["strict_pairs"]
                                     else "title-based observational comparison only"})
    return summaries


def reveal_labels(feature_path=FEATURES, output=OUTPUT):
    output = Path(output)
    packets = verified_packet(output)
    frozen = load_json(output / "judgment_freeze.json")
    check_hash(output / "authored_judgments.json", frozen["authored_judgments_sha256"])
    check_hash(output / "packet_manifest.json", frozen["packet_manifest_sha256"])
    check_hash(output / "text_only_packet.jsonl", frozen["text_only_packet_sha256"])
    judgments = load_json(output / "authored_judgments.json")
    validate_judgments(judgments, packets)
    check_hash(feature_path, FEATURE_SHA256)
    if (output / "revealed_labels.json").exists() or (output / "label_reveal_manifest.json").exists():
        raise FileExistsError("Label reveal already exists")
    ids = {sid for p in packets for sid in
           [p["anchor"]["sample_id"]] + [c["sample_id"] for c in p["candidates"]]}
    # This is the only parquet label read. Rationales are never loaded.
    labels = pd.read_parquet(feature_path, columns=LABEL_COLUMNS)
    labels = labels.loc[labels.sample_id.isin(ids)].sort_values("sample_id")
    if len(labels) != len(ids) or labels.sample_id.duplicated().any():
        raise ValueError("Missing or duplicate label join IDs")
    rows = labels.where(labels.notna(), None).to_dict("records")
    write_json(output / "revealed_labels.json", rows)
    write_json(output / "comparison_summary.json", comparison_summary(judgments, rows))
    write_json(output / "label_reveal_manifest.json", {
        "revealed_utc": now(), "input_sha256": sha256(feature_path),
        "judgment_freeze_sha256": sha256(output / "judgment_freeze.json"),
        "authored_judgments_sha256": sha256(output / "authored_judgments.json"),
        "labels_sha256": sha256(output / "revealed_labels.json"),
        "comparison_summary_sha256": sha256(output / "comparison_summary.json"),
        "program_sha256_at_reveal": sha256(Path(__file__)),
        "label_columns_read": LABEL_COLUMNS, "rationales_read": False,
        "joined_ids_n": len(rows), "no_causal_identification": True})
    print(json.dumps(load_json(output / "comparison_summary.json"), indent=2))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["packet", "freeze", "reveal"])
    args = parser.parse_args(argv)
    if args.stage == "packet":
        make_packet()
    elif args.stage == "freeze":
        freeze_judgments()
    else:
        reveal_labels()


if __name__ == "__main__":
    main()

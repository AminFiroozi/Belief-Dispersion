#!/usr/bin/env python3
"""Prepare a complete, outcome-free census of neutral-heavy news windows."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
ECHO = HERE / "artifacts/news_echo_v1"
OUTPUT = HERE / "artifacts/neutral_heavy_windows_v1"
CLASSES = list("ABCDE")
TOPICS = ("iran_israel", "russia_ukraine", "red_sea_houthi")
KEYS = ["window_end", "selective_primary_topic"]
CONFIG = {"threshold": 0.8, "secondary_threshold": 0.6,
          "population": "all complete eligible date-screened EDA three-topic windows",
          "masked_text": "all usable relevant A-E/U; no labels, sources, rationales",
          "exact_pair_rule": "same topic, all five raw shares and resolved count equal; no shared sample IDs; chronological greedy matching",
          "no_market_outcomes": True, "no_paid_api": True}


def sha256(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def scalar(value):
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(type(value).__name__)


def write_json(path, value):
    with Path(path).open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, allow_nan=False, ensure_ascii=False, default=scalar)
        handle.write("\n")


def write_jsonl(path, rows):
    with Path(path).open("x", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False, default=scalar) + "\n")


def resolved(frame):
    return frame.loc[frame.headline_usable.eq("Y") & frame.market_relevance.eq("R")
                     & frame.equity_sentiment.isin(CLASSES)].copy()


def select_windows(comparisons, threshold=0.8):
    work = comparisons.loc[comparisons["view"].eq("exact") & comparisons.year_screened].copy()
    if work.duplicated(["topic_family", "window_end"]).any():
        raise ValueError("Duplicate base windows")
    return work.loc[work.raw_p_C.ge(threshold)].sort_values(["topic_family", "window_end"]).reset_index(drop=True)


def window_id(topic, end):
    return "NW-" + hashlib.sha256((topic + "/" + end).encode()).hexdigest()[:16]


def build_census(selected, members):
    if members.duplicated(KEYS + ["source", "duplicate_group_id"]).any():
        raise ValueError("Source-by-ID window members are duplicated")
    grouped = dict(tuple(members.groupby(KEYS)))
    summaries, packets, reading_keys, unique = [], [], [], {}
    for row in selected.itertuples():
        key = (row.window_end, row.topic_family)
        if key not in grouped:
            raise ValueError("Missing window membership")
        whole = grouped[key]
        rated = resolved(whole)
        shares = rated.equity_sentiment.value_counts(normalize=True).reindex(CLASSES, fill_value=0)
        if len(rated) != row.resolved_members or rated.source.nunique() != row.resolved_sources:
            raise ValueError("Window count/source mismatch")
        if not np.allclose(shares.to_numpy(), [getattr(row, "raw_p_" + c) for c in CLASSES], atol=1e-12):
            raise ValueError("Window shares mismatch")
        if len(rated) < 5 or rated.source.nunique() < 3:
            raise ValueError("Window below frozen coverage gate")
        wid = window_id(row.topic_family, row.window_end)
        usable = whole.loc[whole.headline_usable.eq("Y")]
        relevant = usable.loc[usable.market_relevance.eq("R")]
        unknown = relevant.loc[relevant.equity_sentiment.eq("U")]
        summary = {"window_id": wid, "topic": row.topic_family, "window_end": row.window_end,
                   "n": len(rated), "sources": rated.source.nunique(),
                   "mean": row.raw_mean, "polarization": row.raw_polarization,
                   **{"p_" + c: float(shares[c]) for c in CLASSES},
                   "all_members": len(whole), "usable_members": len(usable),
                   "irrelevant_C": int(usable.market_relevance.eq("I").sum()),
                   "unusable": int(whole.headline_usable.eq("N").sum()),
                   "unresolved_U": len(unknown),
                   "unresolved_share_relevant": len(unknown) / len(relevant) if len(relevant) else None,
                   "largest_resolved_source_share": float(rated.source.value_counts(normalize=True).max()),
                   "sample_ids": sorted(set(rated.sample_id)),
                   "record_ids": sorted(set(rated.record_id))}
        summaries.append(summary)
        # A local chronological index is not a verified publication-order timestamp.
        dates = sorted(whole.news_session.unique())
        offsets = {date: i for i, date in enumerate(dates)}
        texts = []
        for item in relevant.sort_values(["news_session", "record_id"]).itertuples():
            text = {"record_id": item.record_id, "sample_id": item.sample_id,
                    "headline": item.headline, "session_offset": offsets[item.news_session]}
            texts.append(text)
            reading_keys.append({"window_id": wid, **text, "source": item.source,
                                 "news_session": item.news_session, "equity_sentiment": item.equity_sentiment,
                                 "market_relevance": item.market_relevance})
            existing = unique.get(item.record_id)
            identity = {"record_id": item.record_id, "sample_id": item.sample_id, "headline": item.headline}
            if existing is not None and existing != identity:
                raise ValueError("Source record text changes across windows")
            unique[item.record_id] = identity
        packets.append({"window_id": wid, "topic": row.topic_family, "headlines": texts})
    return summaries, packets, reading_keys, sorted(unique.values(), key=lambda x: x["record_id"])


def exact_pairs(summaries):
    pairs, used = [], set()
    ordered = sorted(summaries, key=lambda x: (x["topic"], x["window_end"]))
    for i, first in enumerate(ordered):
        if first["window_id"] in used:
            continue
        for second in ordered[i + 1:]:
            if second["window_id"] in used or first["topic"] != second["topic"] or first["n"] != second["n"]:
                continue
            if set(first["sample_ids"]) & set(second["sample_ids"]):
                continue
            if not np.allclose([first["p_" + c] for c in CLASSES], [second["p_" + c] for c in CLASSES], atol=1e-12):
                continue
            pairs.append({"first": first["window_id"], "second": second["window_id"],
                          "topic": first["topic"], "n": first["n"],
                          "end_dates": [first["window_end"], second["window_end"]]})
            used.update([first["window_id"], second["window_id"]])
            break
    return pairs


def make_casebook(summaries, packets, keys):
    info = {row["window_id"]: row for row in summaries}
    keyed = {(row["window_id"], row["record_id"]): row for row in keys}
    lines = ["# Neutral-Heavy Window Census", "",
             "All strict windows; original model labels are not independent semantic validation.",
             "Overlapping windows repeat headlines. C refers to SPY implication, not world calm.", ""]
    for packet in packets:
        row = info[packet["window_id"]]
        lines += ["## " + row["topic"] + " / " + row["window_end"], "",
                  "ID=%s; resolved n=%d; sources=%d; pC=%.3f; mean=%.3f; U=%d; irrelevant C=%d; unusable=%d." % (
                      row["window_id"], row["n"], row["sources"], row["p_C"], row["mean"],
                      row["unresolved_U"], row["irrelevant_C"], row["unusable"]), ""]
        for item in packet["headlines"]:
            full = keyed[(row["window_id"], item["record_id"])]
            lines.append("- [%s | %s | %s | %s] %s" % (
                full["equity_sentiment"], full["news_session"], full["source"], item["record_id"], item["headline"]))
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Use a new directory; census artifacts cannot be overwritten")
    artifact_manifest = json.loads((ECHO / "artifact_sha256.json").read_text())
    paths = [ECHO / name for name in ("window_comparisons.parquet", "original_window_members.parquet")]
    for path in paths:
        if sha256(path) != artifact_manifest[path.name]:
            raise ValueError("Prior echo artifact hash differs: " + path.name)
    comparisons, members = (pd.read_parquet(path) for path in paths)
    selected = select_windows(comparisons, CONFIG["threshold"])
    summaries, packets, reading_keys, unique = build_census(selected, members)
    args.output.mkdir(parents=True, exist_ok=False)
    write_json(args.output / "configuration.json", CONFIG)
    write_json(args.output / "window_summary.json", summaries)
    write_json(args.output / "exact_shape_pairs.json", exact_pairs(summaries))
    write_jsonl(args.output / "blind_windows.jsonl", packets)
    write_jsonl(args.output / "blind_unique_headlines.jsonl", unique)
    for topic in TOPICS:
        write_jsonl(args.output / ("blind_" + topic + ".jsonl"), [x for x in packets if x["topic"] == topic])
    write_jsonl(args.output / "reading_key.jsonl", reading_keys)
    (args.output / "CASEBOOK.md").write_text(make_casebook(summaries, packets, reading_keys), encoding="utf-8")
    protocol = HERE / "NEUTRAL_HEAVY_WINDOWS_V1.md"
    prefix = protocol.read_text().split("\n## Results\n", 1)[0] + "\n"
    (args.output / "PROTOCOL.md").write_text(prefix, encoding="utf-8")
    write_json(args.output / "manifest.json", {
        "status": "exploratory neutral-heavy census, no semantic annotations or market outcomes",
        "input_sha256": {str(path.relative_to(ROOT)): sha256(path) for path in [*paths, ECHO / "artifact_sha256.json"]},
        "script_sha256": sha256(Path(__file__)), "configuration": CONFIG,
        "strict_windows": len(summaries), "unique_relevant_record_ids_including_U": len(unique),
        "by_topic": selected.topic_family.value_counts().to_dict(),
        "output_sha256": {p.name: sha256(p) for p in sorted(args.output.iterdir()) if p.is_file()}})
    print(json.dumps({"windows": len(summaries), "unique_relevant_records_including_U": len(unique),
                      "exact_shape_pairs": len(exact_pairs(summaries)), "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()

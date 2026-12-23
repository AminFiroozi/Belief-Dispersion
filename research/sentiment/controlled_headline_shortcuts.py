#!/usr/bin/env python3
"""Audit surface-cue shortcuts in a frozen synthetic development benchmark."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re

from research.sentiment.controlled_headline_benchmark import OUTPUT, sha256, write_json


def word_bag(text):
    return Counter(re.findall(r"[a-z0-9]+", text.lower()))


def shortcut_scores(packet, key):
    if len(packet) != len(key) or len({p["pair_id"] for p in packet}) != len(packet) or {p["pair_id"] for p in packet} != {k["pair_id"] for k in key}:
        raise ValueError("Shortcut audit requires exactly matched pair IDs")
    expected = {k["pair_id"]: k for k in key}
    rows = []
    for pair in packet:
        case = expected[pair["pair_id"]]
        prediction = "same_explicit_information" if word_bag(pair["headline_a"]) == word_bag(pair["headline_b"]) else "different_explicit_information"
        rows.append({"pair_id": pair["pair_id"], "family": case["family"],
                     "expected": case["expected_relation"], "bag_prediction": prediction,
                     "bag_match": prediction == case["expected_relation"]})
    recalls = {}
    for label in ("same_explicit_information", "different_explicit_information"):
        group = [r for r in rows if r["expected"] == label]
        recalls[label + "_recall"] = sum(r["bag_match"] for r in group) / len(group) if group else None
    return {"total": len(rows), "word_bag_matches": sum(r["bag_match"] for r in rows),
            "always_different_matches": sum(r["expected"] == "different_explicit_information" for r in rows),
            "by_family": {f: {"total": sum(r["family"] == f for r in rows),
                              "word_bag_matches": sum(r["bag_match"] for r in rows if r["family"] == f)} for f in sorted({r["family"] for r in rows})},
            **recalls}, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, default=OUTPUT)
    parser.add_argument("--output", type=Path, default=OUTPUT / "shortcut_audit_v1")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Use a new shortcut-audit directory")
    manifest = json.loads((args.bundle / "manifest.json").read_text())
    for name, digest in manifest["output_sha256"].items():
        if sha256(args.bundle / name) != digest:
            raise ValueError("Frozen bundle changed")
    packet = json.loads((args.bundle / "reader_1_packet.json").read_text())
    key = json.loads((args.bundle / "author_key.json").read_text())
    summary, rows = shortcut_scores(packet, key)
    args.output.mkdir(parents=True, exist_ok=False)
    write_json(args.output / "summary.json", {**summary,
               "status": "supplementary surface-shortcut diagnostic, not semantic validation",
               "rule": "Same iff lowercase alphanumeric word multisets are identical; no training or threshold search.",
               "limit": "Not meaning-preserving generally; ignores order and pragmatic content. This designed pilot is easy to exploit.",
               "bundle_manifest_sha256": sha256(args.bundle / "manifest.json"), "code_sha256": sha256(__file__)})
    write_json(args.output / "predictions.json", rows)
    write_json(args.output / "output_sha256.json", {p.name: sha256(p) for p in sorted(args.output.iterdir()) if p.is_file()})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

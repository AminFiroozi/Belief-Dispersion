#!/usr/bin/env python3
"""Integrate frozen natural-text readings without semantic gold or sentiment scores."""

import argparse
from collections import Counter
import json
from pathlib import Path

from research.sentiment.controlled_headline_benchmark import sha256, write_json
from research.sentiment.controlled_headline_shortcuts import word_bag
from research.sentiment.natural_headline_transfer import (
    OUTPUT, ATTRIBUTIONS, CONTRASTS, EPISODES, RELATIONS, ROLES, STATUSES, USABILITY,
)

SINGLE_FIELDS = {"headline_id", "headline_assessment", "claims", "ambiguity_flag", "rationale", "text_limit"}
CLAIM_FIELDS = {"evidence", "status", "role", "attribution", "reading"}
PAIR_FIELDS = {"pair_id", "episode_relation", "information_relation", "contrast_types", "evidence_a", "evidence_b", "ambiguity_flag", "rationale", "text_limit"}


def nonempty_string(value):
    return isinstance(value, str) and bool(value.strip())


def check_coverage(rows, expected, field, fields):
    if not isinstance(rows, list) or len(rows) != len(expected):
        raise ValueError("Every masked item requires one answer")
    if any(not isinstance(r, dict) or set(r) != fields for r in rows):
        raise ValueError("Missing or forbidden answer fields")
    if any(not isinstance(r[field], str) for r in rows) or len({r[field] for r in rows}) != len(rows) or {r[field] for r in rows} != set(expected):
        raise ValueError("Duplicate, missing, or foreign IDs")
    for row in rows:
        if row["ambiguity_flag"] not in ("Y", "N") or not nonempty_string(row["rationale"]) or not nonempty_string(row["text_limit"]):
            raise ValueError("Ambiguity and interpretive limits required")


def code(value, domain):
    return isinstance(value, str) and value in domain


def validate_answers(answers, packet):
    if not isinstance(answers, dict) or set(answers) != {"singles", "pairs"}:
        raise ValueError("Require exactly singles and pairs")
    singles = {r["headline_id"]: r for r in packet["singles"]}
    pairs = {r["pair_id"]: r for r in packet["pairs"]}
    check_coverage(answers["singles"], singles, "headline_id", SINGLE_FIELDS)
    check_coverage(answers["pairs"], pairs, "pair_id", PAIR_FIELDS)
    for row in answers["singles"]:
        if not code(row["headline_assessment"], USABILITY) or not isinstance(row["claims"], list) or len(row["claims"]) > 3:
            raise ValueError("Invalid single-headline assessment or claim cap")
        if row["headline_assessment"] == "usable" and not row["claims"]:
            raise ValueError("Usable headline requires an explicit claim")
        for claim in row["claims"]:
            if not isinstance(claim, dict) or set(claim) != CLAIM_FIELDS:
                raise ValueError("Claim schema mismatch")
            text = singles[row["headline_id"]]["headline"]
            if not nonempty_string(claim["evidence"]) or claim["evidence"] not in text or not nonempty_string(claim["reading"]):
                raise ValueError("Claim must have verbatim evidence and a reading")
            if not code(claim["status"], STATUSES) or not code(claim["role"], ROLES) or not code(claim["attribution"], ATTRIBUTIONS):
                raise ValueError("Unknown claim code")
            if claim["role"] == "achieved_prevention_or_recovery" and claim["status"] != "asserted_event_or_state":
                raise ValueError("Prospective achievement is not achieved prevention")
    for row in answers["pairs"]:
        if not code(row["episode_relation"], EPISODES) or not code(row["information_relation"], RELATIONS):
            raise ValueError("Unknown pair code")
        tags = row["contrast_types"]
        if not isinstance(tags, list) or not tags or any(not code(t, CONTRASTS) for t in tags) or len(tags) != len(set(tags)):
            raise ValueError("Invalid contrast tags")
        for side in ("a", "b"):
            quotes = row["evidence_" + side]
            text = pairs[row["pair_id"]]["headline_" + side]
            if not isinstance(quotes, list) or not quotes or any(not nonempty_string(q) or q not in text for q in quotes):
                raise ValueError("Pair evidence must be verbatim and side-specific")


def claim_signature(row, attribution=False):
    return {(c["status"], c["role"], c["attribution"]) if attribution else (c["status"], c["role"]) for c in row["claims"]}


def compare_readers(first, second, packet, slots):
    validate_answers(first, packet)
    validate_answers(second, packet)
    a, b = [{r["headline_id"]: r for r in data["singles"]} for data in (first, second)]
    pa, pb = [{r["pair_id"]: r for r in data["pairs"]} for data in (first, second)]
    singles = {"total": len(a),
               "headline_assessment_agreement": sum(a[k]["headline_assessment"] == b[k]["headline_assessment"] for k in a),
               "status_role_set_agreement": sum(claim_signature(a[k]) == claim_signature(b[k]) for k in a),
               "status_role_attribution_set_agreement": sum(claim_signature(a[k], True) == claim_signature(b[k], True) for k in a),
               "both_empty_claim_sets": sum(not a[k]["claims"] and not b[k]["claims"] for k in a),
               "per_reader": {}, "per_role": {}}
    for name, rows in (("reader_1", a), ("reader_2", b)):
        singles["per_reader"][name] = {"assessments": dict(Counter(r["headline_assessment"] for r in rows.values())),
                                       "ambiguity_flags": sum(r["ambiguity_flag"] == "Y" for r in rows.values()),
                                       "claims": sum(len(r["claims"]) for r in rows.values()),
                                       "empty_claim_sets": sum(not r["claims"] for r in rows.values())}
    for role in sorted(ROLES):
        positive_a = {k for k in a if any(c["role"] == role for c in a[k]["claims"])}
        positive_b = {k for k in b if any(c["role"] == role for c in b[k]["claims"])}
        union, intersection = positive_a | positive_b, positive_a & positive_b
        singles["per_role"][role] = {"reader_1_positive": len(positive_a), "reader_2_positive": len(positive_b),
                                      "intersection": len(intersection), "union": len(union),
                                      "intersection_over_union": len(intersection) / len(union) if union else None}
    joint = {k for k in pa if pa[k]["episode_relation"] == pb[k]["episode_relation"] == "same_specific_development"}
    equivalent = {k for k in joint if pa[k]["information_relation"] == pb[k]["information_relation"] == "same_explicit_information"}
    unambiguous = {k for k in equivalent if pa[k]["ambiguity_flag"] == pb[k]["ambiguity_flag"] == "N"}
    pairs = {"unique_pairs": len(pa), "all_search_slots": len(slots),
             "episode_agreement_all_pairs": sum(pa[k]["episode_relation"] == pb[k]["episode_relation"] for k in pa),
             "information_agreement_all_pairs_diagnostic_only": sum(pa[k]["information_relation"] == pb[k]["information_relation"] for k in pa),
             "joint_same_development": len(joint),
             "information_agreement_given_joint_same_development": sum(pa[k]["information_relation"] == pb[k]["information_relation"] for k in joint),
             "joint_equivalent_information": len(equivalent), "joint_unambiguous_equivalent_information": len(unambiguous),
             "joint_equivalent_search_slots": sum(s.get("pair_id") in equivalent for s in slots),
             "per_reader": {}, "joint_same_development_pair_ids": sorted(joint), "joint_equivalent_pair_ids": sorted(equivalent)}
    if any(s.get("pair_id") and s["pair_id"] not in pa for s in slots):
        raise ValueError("Slot references an unread pair")
    for name, rows in (("reader_1", pa), ("reader_2", pb)):
        supported = [r for r in rows.values() if r["episode_relation"] == "same_specific_development"]
        pairs["per_reader"][name] = {"episode_counts": dict(Counter(r["episode_relation"] for r in rows.values())),
                                     "information_counts_all_pairs": dict(Counter(r["information_relation"] for r in rows.values())),
                                     "information_counts_given_same_development": dict(Counter(r["information_relation"] for r in supported)),
                                     "ambiguity_flags": sum(r["ambiguity_flag"] == "Y" for r in rows.values())}
    bag_rows = []
    for row in packet["pairs"]:
        pid = row["pair_id"]
        prediction = "same_explicit_information" if word_bag(row["headline_a"]) == word_bag(row["headline_b"]) else "different_explicit_information"
        bag_rows.append({"pair_id": pid, "prediction": prediction, "joint_same_development": pid in joint,
                         "reader_1": pa[pid]["information_relation"], "reader_2": pb[pid]["information_relation"]})
    bag = {"status": "agreement diagnostic, not accuracy or semantic gold", "predictions_all_pairs": dict(Counter(r["prediction"] for r in bag_rows)),
           "joint_same_development_denominator": len(joint),
           "reader_1_agreement_given_joint_same_development": sum(r["prediction"] == r["reader_1"] for r in bag_rows if r["joint_same_development"]),
           "reader_2_agreement_given_joint_same_development": sum(r["prediction"] == r["reader_2"] for r in bag_rows if r["joint_same_development"])}
    disagreements = {"singles": [k for k in a if claim_signature(a[k], True) != claim_signature(b[k], True) or a[k]["headline_assessment"] != b[k]["headline_assessment"] or a[k]["ambiguity_flag"] == "Y" or b[k]["ambiguity_flag"] == "Y"],
                     "pairs": [k for k in pa if any(pa[k][field] != pb[k][field] for field in ("episode_relation", "information_relation")) or set(pa[k]["contrast_types"]) != set(pb[k]["contrast_types"]) or pa[k]["ambiguity_flag"] == "Y" or pb[k]["ambiguity_flag"] == "Y"]}
    return {"singles": singles, "pairs": pairs, "word_bag": bag}, disagreements, bag_rows


def casebook(packet, batches, key, slots):
    singles = [{r["headline_id"]: r for r in data["singles"]} for data in batches]
    pairs = [{r["pair_id"]: r for r in data["pairs"]} for data in batches]
    single_key = {r["headline_id"]: r for r in key["singles"]}
    pair_key = {r["pair_id"]: r for r in key["pairs"]}
    lines = ["# Natural Headline Transfer: Complete Casebook", "",
             "Exploratory agent interpretations; no semantic gold, sentiment relabeling, or market test.",
             "Source/timing/arm metadata below were hidden from readers; stored times are not verified publication times.", ""]
    for row in packet["singles"]:
        hid, meta = row["headline_id"], single_key[row["headline_id"]]
        lines += ["## " + hid, "", row["headline"], "",
                  "Metadata: %s / %s / %s / %s" % (meta["selective_primary_topic"], meta["arm"], meta["source"], meta["published_utc"]), ""]
        for i, batch in enumerate(singles, 1):
            reading = batch[hid]
            lines += ["Reader %d: %s; ambiguity=%s." % (i, reading["headline_assessment"], reading["ambiguity_flag"]),
                      reading["rationale"], "Limit: " + reading["text_limit"]]
            for claim in reading["claims"]:
                lines += ["- [%s / %s / %s] %s" % (claim["status"], claim["role"], claim["attribution"], claim["evidence"]),
                          "  " + claim["reading"]]
            lines.append("")
    for row in packet["pairs"]:
        pid, meta = row["pair_id"], pair_key[row["pair_id"]]
        lines += ["## " + pid, "", "A: " + row["headline_a"], "B: " + row["headline_b"],
                  "Stored absolute time gap: %.2f hours; lexical cosine: %.4f (not semantic evidence)." % (meta["stored_gap_hours"], meta["cosine"]), ""]
        for i, batch in enumerate(pairs, 1):
            reading = batch[pid]
            lines += ["Reader %d: %s / %s; ambiguity=%s." % (i, reading["episode_relation"], reading["information_relation"], reading["ambiguity_flag"]),
                      "Contrast tags: " + ", ".join(reading["contrast_types"]), reading["rationale"],
                      "Limit: " + reading["text_limit"], ""]
    lines += ["## All Search Slots", ""]
    for slot in slots:
        lines.append("- %s: %s; candidates=%d; pair=%s" % (slot["anchor_sample_id"], slot["status"], slot["candidate_count"], slot.get("pair_id", "none")))
    return "\n".join(lines) + "\n"


def evaluate(bundle, directories, output):
    bundle, output = Path(bundle), Path(output)
    if output.exists():
        raise FileExistsError("Use a new natural-transfer analysis directory")
    if len(directories) != 2:
        raise ValueError("Two frozen readers required")
    manifest = json.loads((bundle / "manifest.json").read_text())
    for name, digest in manifest["output_sha256"].items():
        if sha256(bundle / name) != digest:
            raise ValueError("Frozen selection bundle changed: " + name)
    batches, packets, hashes = [], [], {}
    for i, directory in enumerate(directories, 1):
        directory = Path(directory)
        frozen = json.loads((directory / "manifest.json").read_text())
        if frozen.get("metadata_seen") is not False or frozen.get("other_reader_seen") is not False:
            raise ValueError("Masking declarations missing; not independent certification")
        paths = {"packet_sha256": bundle / ("reader_%d_packet.json" % i),
                 "guide_sha256": bundle / "READER_GUIDE.md", "answers_sha256": directory / "answers.json"}
        for field, path in paths.items():
            if sha256(path) != frozen.get(field):
                raise ValueError("Reader freeze hash mismatch: " + str(path))
            hashes["reader_%d/" % i + field] = sha256(path)
        hashes["reader_%d/manifest" % i] = sha256(directory / "manifest.json")
        packet = json.loads(paths["packet_sha256"].read_text())
        answers = json.loads(paths["answers_sha256"].read_text())
        validate_answers(answers, packet)
        packets.append(packet)
        batches.append(answers)
    # Metadata is opened only after both masked answer batches pass validation.
    key = json.loads((bundle / "reading_key.json").read_text())
    slots = json.loads((bundle / "retrieval_slots.json").read_text())
    for field, identifier in (("singles", "headline_id"), ("pairs", "pair_id")):
        if sorted(packets[0][field], key=lambda r: r[identifier]) != sorted(packets[1][field], key=lambda r: r[identifier]):
            raise ValueError("Readers received different item content, not just order")
    summary, disagreements, bags = compare_readers(*batches, packets[0], slots)
    summary.update({"status": "exploratory natural-text reproducibility, not validated semantic accuracy",
                    "selection": json.loads((bundle / "selection_summary.json").read_text()),
                    "input_sha256": hashes, "bundle_manifest_sha256": sha256(bundle / "manifest.json"), "evaluator_sha256": sha256(__file__),
                    "unique_title_IDs_across_all_tasks": len({s["sample_id"] for s in key["singles"]} | {p["candidate"]["sample_id"] for p in key["pairs"]}),
                    "no_original_sentiment_labels_read": True, "no_market_test": True})
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "summary.json", summary)
    write_json(output / "review_queue.json", disagreements)
    write_json(output / "word_bag_predictions.json", bags)
    (output / "CASEBOOK.md").write_text(casebook(packets[0], batches, key, slots), encoding="utf-8")
    write_json(output / "output_sha256.json", {p.name: sha256(p) for p in sorted(output.iterdir()) if p.is_file()})
    print(json.dumps({"singles": summary["singles"], "pairs": summary["pairs"], "word_bag": summary["word_bag"]}, indent=2))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, default=OUTPUT)
    parser.add_argument("--output", type=Path, default=OUTPUT / "analysis_v1")
    parser.add_argument("--reader-1", type=Path, default=OUTPUT / "reader_1")
    parser.add_argument("--reader-2", type=Path, default=OUTPUT / "reader_2")
    args = parser.parse_args()
    evaluate(args.bundle, [args.reader_1, args.reader_2], args.output)


if __name__ == "__main__":
    main()

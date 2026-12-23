#!/usr/bin/env python3
"""Build and evaluate a synthetic semantic-contrast development pilot, offline."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
CASES = HERE / "controlled_headline_cases_v1.json"
PROTOCOL = HERE / "CONTROLLED_HEADLINE_BENCHMARK_V1.md"
OUTPUT = HERE / "artifacts/controlled_headlines_v1"
RELATIONS = {"same_explicit_information", "different_explicit_information", "unclear"}
CONTRASTS = {"status_change", "outcome_limit_added", "fact_omitted", "emphasis_only", "paraphrase", "unclear"}
FAMILY_TARGETS = {
    "forecast_vs_event": ("different_explicit_information", "status_change"),
    "aim_vs_achievement": ("different_explicit_information", "status_change"),
    "outcome_limit": ("different_explicit_information", "outcome_limit_added"),
    "fact_omission": ("different_explicit_information", "fact_omitted"),
    "fact_preserving_emphasis": ("same_explicit_information", "emphasis_only"),
    "paraphrase_control": ("same_explicit_information", "paraphrase"),
}
ANSWER_FIELDS = {"pair_id", "information_relation", "contrast_type", "evidence_a",
                 "evidence_b", "rationale", "ambiguity_flag", "confound_note"}
GUIDE = """# Masked Synthetic Headline Pair Reading

These are hypothetical, designed development examples, not real news reports.
Read only this guide and your assigned packet; do not open source cases, the
author key, other readers' outputs, original labels, or market data. Do not
look up events. Infer nothing about SPY or investor beliefs.

Compare explicit information, not emotional tone or whether you believe a
speaker. Preserve attribution, temporal status, scope, beneficiary, numbers,
and qualifiers. A reported outcome is not independently verified truth.
A plan to prevent harm is not a report that prevention succeeded. Compatible
extra facts and omissions change information even without contradiction.
Clause order can change emphasis without changing explicit propositions.

Return a JSON list, one row per pair, with exactly these fields:
- pair_id: copy exactly.
- information_relation: same_explicit_information, different_explicit_information,
  or unclear. Same means the substantive explicit propositions agree.
- contrast_type: status_change (e.g. prospective vs asserted achievement),
  outcome_limit_added (an explicit limit on harm/impact), fact_omitted,
  emphasis_only (same propositions, foreground changed), paraphrase (same
  propositions, conservative restatement), or unclear.
- evidence_a and evidence_b: nonempty lists of exact substrings of the
  respective headline. Use quotes from BOTH versions even for an omission.
- rationale: concise explanation grounded in those words.
- ambiguity_flag: Y or N. Y if the distinction or family is contestable.
- confound_note: explain competing interpretations, or state none identified.

Diagnostic types are direction-independent: outcome_limit_added covers an
explicit limit added OR removed, whichever side contains it. Prefer it to
fact_omitted; that code covers other clause additions/removals. This is a
coding convention, not a claim of disjoint mechanisms. Status changes include
ongoing attempts versus claimed achievement, not just future versus past.
The diagnostic contrast classes can overlap. Select the most specific useful
description; flag genuine ambiguity instead of forcing an answer. These are
agent interpretations, not new human references or equity sentiment labels.
Do not assign A-E/U. Do not change the packet or consult another reader.

Save answers.json in your assigned directory, then freeze manifest.json with:
packet_sha256, guide_sha256, answers_sha256, author_key_seen:false,
other_reader_seen:false. All three SHA-256 values refer to actual file bytes.
"""


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    with Path(path).open("x", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, allow_nan=False)
        handle.write("\n")


def stable_order(value, salt):
    return hashlib.sha256((salt + value).encode()).hexdigest()


def validate_cases(cases):
    if not isinstance(cases, list) or len(cases) != 24:
        raise ValueError("The fixed pilot requires 24 cases")
    if len({c["case_id"] for c in cases}) != len(cases):
        raise ValueError("Duplicate case IDs")
    if Counter(c["family"] for c in cases) != Counter({f: 4 for f in FAMILY_TARGETS}):
        raise ValueError("Require four pairs per frozen family")
    texts = []
    for case in cases:
        relation, contrast = FAMILY_TARGETS[case["family"]]
        if (case["expected_relation"], case["expected_contrast"]) != (relation, contrast):
            raise ValueError("Inconsistent author target")
        for field in ("left", "right", "difference"):
            if not isinstance(case[field], str) or not case[field].strip():
                raise ValueError("Empty author field")
        if case["left"] == case["right"] or not case["shared_claims"]:
            raise ValueError("Distinct versions and shared-claim ledger required")
        for claim in case["shared_claims"]:
            if not claim["claim"] or any(not claim[s] or claim[s] not in case[s] for s in ("left", "right")):
                raise ValueError("Shared-claim evidence is not verbatim")
        texts.extend((case["left"], case["right"]))
    if len(texts) != len(set(texts)):
        raise ValueError("Headline text reused across pairs")


def mask_cases(cases):
    validate_cases(cases)
    key, packet = [], []
    # Exactly half reversed; hashing avoids a family-alternating side cue.
    reversed_ids = {c["case_id"] for c in sorted(cases, key=lambda c: stable_order(c["case_id"], "side-v1-"))[:12]}
    for case in cases:
        reverse = case["case_id"] in reversed_ids
        pair_id = "CH-" + stable_order(case["case_id"], "pair-v1-")[:16]
        a, b = (case["right"], case["left"]) if reverse else (case["left"], case["right"])
        packet.append({"pair_id": pair_id, "headline_a": a, "headline_b": b})
        key.append({**case, "pair_id": pair_id, "a_is_original_right": reverse})
    return packet, key


def build_bundle(output, cases_path=CASES, protocol_path=PROTOCOL):
    output = Path(output)
    if output.exists():
        raise FileExistsError("Use a new bundle directory")
    cases = json.loads(Path(cases_path).read_text())
    packet, key = mask_cases(cases)
    protocol = Path(protocol_path).read_text()
    output.mkdir(parents=True, exist_ok=False)
    for reader in (1, 2):
        rows = sorted(packet, key=lambda x: stable_order(x["pair_id"], "reader-%d-v1-" % reader))
        write_json(output / ("reader_%d_packet.json" % reader), rows)
    write_json(output / "author_key.json", key)
    (output / "READER_GUIDE.md").write_text(GUIDE, encoding="utf-8")
    (output / "PROTOCOL.md").write_text(protocol, encoding="utf-8")
    write_json(output / "manifest.json", {
        "status": "synthetic development-only construct pilot, not natural-news validation",
        "pairs": 24, "headlines": 48, "reversed_pairs": 12,
        "input_sha256": {"cases": sha256(cases_path), "protocol": sha256(protocol_path), "builder": sha256(__file__)},
        "output_sha256": {p.name: sha256(p) for p in sorted(output.iterdir()) if p.is_file()},
        "no_market_data": True, "no_api_calls": True,
    })
    return output


def validate_answers(answers, packet):
    expected = {p["pair_id"]: p for p in packet}
    if not isinstance(answers, list) or len(answers) != len(expected):
        raise ValueError("Answers must cover every pair exactly once")
    if any(not isinstance(a, dict) or set(a) != ANSWER_FIELDS for a in answers):
        raise ValueError("Answer schema mismatch, unexpected or missing fields")
    if len({a["pair_id"] for a in answers}) != len(answers) or {a["pair_id"] for a in answers} != set(expected):
        raise ValueError("Duplicate, missing, or foreign pair IDs")
    for answer in answers:
        if answer["information_relation"] not in RELATIONS or answer["contrast_type"] not in CONTRASTS:
            raise ValueError("Unknown answer code")
        if answer["ambiguity_flag"] not in ("Y", "N"):
            raise ValueError("Unknown ambiguity flag")
        for field in ("rationale", "confound_note"):
            if not isinstance(answer[field], str) or not answer[field].strip():
                raise ValueError("Missing interpretive note")
        for side in ("a", "b"):
            quotes = answer["evidence_" + side]
            text = expected[answer["pair_id"]]["headline_" + side]
            if not isinstance(quotes, list) or not quotes or any(not isinstance(q, str) or not q or q not in text for q in quotes):
                raise ValueError("Evidence must be verbatim and side-specific")


def score_answers(answers, key):
    expected = {k["pair_id"]: k for k in key}
    if len(answers) != len(expected) or {a["pair_id"] for a in answers} != set(expected):
        raise ValueError("Score coverage mismatch")
    rows = []
    for answer in answers:
        case = expected[answer["pair_id"]]
        rows.append({**answer, "family": case["family"],
                     "expected_relation": case["expected_relation"], "expected_contrast": case["expected_contrast"],
                     "primary_match": answer["information_relation"] == case["expected_relation"],
                     "secondary_match": answer["contrast_type"] == case["expected_contrast"]})

    def counts(group):
        recalls = {}
        for label in sorted(RELATIONS - {"unclear"}):
            subset = [r for r in group if r["expected_relation"] == label]
            recalls[label + "_recall"] = sum(r["primary_match"] for r in subset) / len(subset) if subset else None
        return {"total": len(group), "primary_matches": sum(r["primary_match"] for r in group),
                "secondary_matches": sum(r["secondary_match"] for r in group),
                "unclear_primary": sum(r["information_relation"] == "unclear" for r in group),
                "ambiguous": sum(r["ambiguity_flag"] == "Y" for r in group), **recalls}
    return {"overall": counts(rows), "by_family": {f: counts([r for r in rows if r["family"] == f]) for f in FAMILY_TARGETS}}, rows


def reader_agreement(first, second):
    a, b = ({r["pair_id"]: r for r in rows} for rows in (first, second))
    if set(a) != set(b) or len(a) != len(first) or len(b) != len(second):
        raise ValueError("Agreement coverage mismatch")
    return {"total": len(a), "primary_agreement": sum(a[k]["information_relation"] == b[k]["information_relation"] for k in a),
            "secondary_agreement": sum(a[k]["contrast_type"] == b[k]["contrast_type"] for k in a),
            "limit": "Shared model-family/design priors; agreement is not independent validity."}


def evaluate_bundle(bundle, output, readers):
    bundle, output = Path(bundle), Path(output)
    if output.exists():
        raise FileExistsError("Use a new results directory")
    if len(readers) != 2 or any(not re.fullmatch(r"[A-Za-z0-9_]+", name) for name, _ in readers) or len({n for n, _ in readers}) != 2:
        raise ValueError("Require two distinct safe reader names")
    manifest = json.loads((bundle / "manifest.json").read_text())
    for name, expected in manifest["output_sha256"].items():
        if sha256(bundle / name) != expected:
            raise ValueError("Frozen bundle changed: " + name)
    batches, input_hashes = {}, {}
    # Validate both freezes before opening the intended-answer key.
    for i, (name, directory) in enumerate(readers, start=1):
        directory = Path(directory)
        frozen = json.loads((directory / "manifest.json").read_text())
        if frozen.get("author_key_seen") is not False or frozen.get("other_reader_seen") is not False:
            raise ValueError("Masked reading declarations missing; not independent certification")
        paths = {"packet_sha256": bundle / ("reader_%d_packet.json" % i),
                 "guide_sha256": bundle / "READER_GUIDE.md", "answers_sha256": directory / "answers.json"}
        for field, path in paths.items():
            if sha256(path) != frozen.get(field):
                raise ValueError("Reader hash mismatch: " + str(path))
            input_hashes[name + "/" + field] = sha256(path)
        input_hashes[name + "/manifest"] = sha256(directory / "manifest.json")
        packet = json.loads(paths["packet_sha256"].read_text())
        answers = json.loads(paths["answers_sha256"].read_text())
        validate_answers(answers, packet)
        batches[name] = answers
    key = json.loads((bundle / "author_key.json").read_text())
    scores, scored, review = {}, {}, []
    lookup = {k["pair_id"]: k for k in key}
    for name, answers in batches.items():
        scores[name], scored[name] = score_answers(answers, key)
        for row in scored[name]:
            if not row["primary_match"] or not row["secondary_match"] or row["ambiguity_flag"] == "Y":
                review.append({"reader": name, **row, "author_case": lookup[row["pair_id"]]})
    agreement = reader_agreement(*batches.values())
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "summary.json", {"status": "development pilot; author-intent recovery, not validated accuracy",
               "scores": scores, "reader_agreement": agreement, "review_items": len(review),
               "input_sha256": input_hashes, "bundle_manifest_sha256": sha256(bundle / "manifest.json"),
               "evaluator_sha256": sha256(__file__), "no_corpus_relabeling": True, "no_market_test": True})
    write_json(output / "scored_answers.json", scored)
    write_json(output / "review_queue.json", review)
    lines = ["# Controlled Headline Pilot: Review Queue", "",
             "Author intent is not independent semantic ground truth. Do not overwrite any frozen input.", ""]
    for row in review:
        case = row["author_case"]
        lines += ["## " + row["reader"] + " / " + case["case_id"], "",
                  "Original left: " + case["left"], "Original right: " + case["right"],
                  "Reader: " + row["information_relation"] + " / " + row["contrast_type"],
                  "Intended: " + case["expected_relation"] + " / " + case["expected_contrast"],
                  "Ambiguity: " + row["ambiguity_flag"], "Rationale: " + row["rationale"],
                  "Confound: " + row["confound_note"], "Author note: " + case["difference"], ""]
    if not review:
        lines += ["No mismatches or ambiguity flags. This does not establish natural-news validity.", ""]
    (output / "REVIEW_QUEUE.md").write_text("\n".join(lines), encoding="utf-8")
    write_json(output / "output_sha256.json", {p.name: sha256(p) for p in sorted(output.iterdir()) if p.is_file()})
    return scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build")
    build.add_argument("--output", type=Path, default=OUTPUT)
    evaluate = commands.add_parser("evaluate")
    evaluate.add_argument("--bundle", type=Path, default=OUTPUT)
    evaluate.add_argument("--output", type=Path, default=OUTPUT / "results_v1")
    evaluate.add_argument("--reader", action="append", required=True, help="NAME=DIRECTORY in packet 1, packet 2 order")
    args = parser.parse_args()
    if args.command == "build":
        print(build_bundle(args.output))
    else:
        readers = []
        for item in args.reader:
            if "=" not in item:
                parser.error("--reader requires NAME=DIRECTORY")
            readers.append(tuple(item.split("=", 1)))
        print(json.dumps(evaluate_bundle(args.bundle, args.output, readers), indent=2))


if __name__ == "__main__":
    main()

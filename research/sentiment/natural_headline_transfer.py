#!/usr/bin/env python3
"""Prepare label-blind natural headline readings and bounded counterpart searches."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from research.sentiment.controlled_headline_benchmark import sha256, stable_order, write_json
from research.sentiment.probe_hidden_cancellation import normalized_text

HERE = Path(__file__).resolve().parent
ARTIFACTS = HERE / "artifacts"
FEATURES = ARTIFACTS / "news_language_v1/headline_text_features.parquet"
FEATURE_HASH = "5b5f1321253812682e5e4f3b8bdb013ccd7f080e414d38eb32d1e9fefae6527b"
OUTPUT = ARTIFACTS / "natural_headline_transfer_v1"
PROTOCOL = HERE / "NATURAL_HEADLINE_TRANSFER_V1.md"
TOPICS = ("iran_israel", "red_sea_houthi", "russia_ukraine")
TEXT_COLUMNS = ["sample_id", "record_id", "headline", "clean_text", "source",
                "published_utc", "selective_primary_topic"]
EXPOSURES = (
    "context_casebook_v1/cases.json",
    "hidden_cancellation_v1/sample_packet_blind.jsonl",
    "packaging_pairs_v1/text_only_packet.jsonl",
    "neutral_heavy_windows_v1/blind_unique_headlines.jsonl",
    "news_language_v1/casebook.jsonl",
    "news_language_v1/similar_opposite_pairs.json",
    "news_language_v1/normalized_text_repeats.json",
    "news_language_v1/text_components.json",
    "narrative_trajectories_v1/historical_examples.json",
    "narrative_trajectories_v1/example_review_v2/historical_examples.json",
)
CUE = (r"\b(?:could|might|may|whether|risk|vows?|pledges?|aims?|plans?|seeks?|"
       r"trying|working to|hopes?|confined|unharmed|no damage|no injuries|"
       r"without delay|not yet|for now)\b|\?")
STATUSES = {"asserted_event_or_state", "prospective_or_conditional", "unspecified"}
ROLES = {"harm_or_threat", "prevention_or_recovery_effort",
         "achieved_prevention_or_recovery", "explicit_impact_limit", "other"}
ATTRIBUTIONS = {"attributed", "unattributed", "unclear"}
USABILITY = {"usable", "insufficient_content", "unclear"}
EPISODES = {"same_specific_development", "related_topic_only", "unclear"}
RELATIONS = {"same_explicit_information", "different_explicit_information", "unclear"}
CONTRASTS = {"status_change", "outcome_limit", "fact_selection", "emphasis_only", "paraphrase", "other", "unclear"}
GUIDE = """# Natural Headline Reading: Masked Guide

Read only this guide and your assigned packet. Do not consult source metadata,
dates, labels, prior examples, other readers, market outcomes, or external
information. These are natural headlines, sometimes thin, rhetorical, or
compound. Historical recognition is not evidence in the title. No SPY/A-E/U,
emotional valence, source bias, or economic importance is requested.

Return answers.json as an object with exactly two lists: singles and pairs.
Cover every assigned ID once. Keep all uncertain/insufficient cases.

SINGLE ROW fields, exactly:
headline_id, headline_assessment, claims, ambiguity_flag, rationale, text_limit.
headline_assessment: usable / insufficient_content / unclear.
claims: zero to three objects, each with exactly evidence, status, role,
attribution, reading. Evidence is a nonempty exact substring of the headline.
Status: asserted_event_or_state / prospective_or_conditional / unspecified.
Role: harm_or_threat / prevention_or_recovery_effort /
achieved_prevention_or_recovery / explicit_impact_limit / other.
Attribution: attributed / unattributed / unclear.
Reading: short interpretation preserving actor, target/beneficiary and scope.
ambiguity_flag: Y / N. rationale and text_limit: nonempty strings.
No claims are required for an insufficient title; a usable title needs a claim.

Separate the status of the claim you extract from the event it refers to.
An announced plan is an asserted plan; its intended future outcome remains
prospective. An ongoing effort can be asserted without successful prevention.
Do not code prospective achievement as achieved_prevention_or_recovery.
An attributed completed outcome can be an asserted report, not verified truth.
Explicit limits can coexist with harm; their absence does not assert unlimited
harm. A sanctions waiver benefits its target, personal reassurance is not
solved food shortages, and military advantage is not automatically reduced
harm. Use other or explain ambiguity rather than inventing de-escalation.
Threat content need not assert an attack occurred. Preserve that distinction
in reading/status. Generic roundups do not reveal unseen article contents.
Roles are candidate coding aids, not disjoint natural kinds; choose the most
specific defensible role and explain overlap in the notes. One headline can
have several claims; do not force all content into one status.
Each extracted claim has ONE role. Distinct nested propositions may use the
same span with separate readings. Prefer explicit_impact_limit over a general
harm role for a proposition specifying the limit. Achieved prevention needs
a stated achieved outcome, not a goal or mere temporal association. Military
advantage or unspecified relief can be other. If there are over three claims,
keep the first three recoverable claims in headline order and mention the cap
in text_limit; absence of a role is not proof it is absent from the article.

PAIR ROW fields, exactly:
pair_id, episode_relation, information_relation, contrast_types, evidence_a,
evidence_b, ambiguity_flag, rationale, text_limit.
episode_relation: same_specific_development / related_topic_only / unclear.
First decide whether there is explicit support for the SAME specific event,
decision, proposal, or episode. Shared topics/actors alone do not suffice.
information_relation: same_explicit_information /
different_explicit_information / unclear.
Same preserves substantive claims, scope, attribution, qualifiers and status.
Different includes compatible additions/omissions, not just contradiction.
contrast_types: nonempty list drawn from status_change / outcome_limit /
fact_selection / emphasis_only / paraphrase / other / unclear; tags can overlap.
Use other/unclear for related-topic or unmatchable comparisons; do not force
them into the synthetic families. Outcome-limit and selection types are
direction-independent. A clean emphasis-only claim must retain the facts.
evidence_a and evidence_b: nonempty lists of exact spans from the correct side.
ambiguity_flag: Y / N. rationale and text_limit: nonempty strings.
Same development does not establish simultaneous publication or matched facts;
same explicit information does not establish identical effect on a reader.

Save only in your assigned output directory. Freeze manifest.json containing
packet_sha256, guide_sha256, answers_sha256, metadata_seen:false,
other_reader_seen:false. Hash actual file bytes with SHA-256. These are
exploratory agent interpretations, not independent human references.
"""


def exposure_fields(obj):
    ids, texts = set(), set()
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in {"sample_id", "record_id"} and isinstance(value, str):
                ids.add(value)
            elif key in {"headline", "clean_text"} and isinstance(value, str):
                texts.add(normalized_text(value).casefold())
            elif isinstance(value, (list, dict)):
                more_ids, more_texts = exposure_fields(value)
                ids.update(more_ids)
                texts.update(more_texts)
    elif isinstance(obj, list):
        for value in obj:
            more_ids, more_texts = exposure_fields(value)
            ids.update(more_ids)
            texts.update(more_texts)
    return ids, texts


def load_exposures(base=ARTIFACTS):
    ids, texts, hashes, inventory = set(), set(), {}, []
    for name in EXPOSURES:
        path = base / name
        if not path.exists():
            raise FileNotFoundError("Required previous-exposure ledger input missing: " + name)
        value = [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.suffix == ".jsonl" else json.loads(path.read_text())
        more_ids, more_texts = exposure_fields(value)
        if not more_ids and not more_texts:
            raise ValueError("Exposure artifact contains no supported identifier/text fields: " + name)
        ids.update(more_ids)
        texts.update(more_texts)
        hashes[name] = sha256(path)
        inventory.append({"path": name, "identifier_count": len(more_ids), "normalized_text_count": len(more_texts)})
    return ids, texts, hashes, inventory


def prepare_pool(frame, seen_ids, seen_texts):
    if set(frame.columns) != set(TEXT_COLUMNS):
        raise ValueError("Selection requires exactly the text/metadata allowlist")
    work = frame.copy()
    if work.sample_id.isna().any() or work.sample_id.duplicated().any():
        raise ValueError("Sample IDs must be unique and nonnull")
    for col in ("headline", "clean_text", "record_id", "selective_primary_topic"):
        if work[col].isna().any() or work[col].astype(str).str.strip().eq("").any():
            raise ValueError("Missing required text/ID")
    if not work.headline.map(normalized_text).eq(work.clean_text).all():
        raise ValueError("Stored normalization differs from declared normalization")
    work["_time"] = pd.to_datetime(work.published_utc, utc=True, errors="raise")
    if work._time.isna().any():
        raise ValueError("Missing stored UTC time")
    explicit = pd.to_numeric(work.headline.str.extract(r"\(Published (20\d{2})\)", flags=re.I, expand=False), errors="coerce")
    conflict = explicit.notna() & explicit.ne(work._time.dt.year)
    work["_norm"] = work.clean_text.map(str.casefold)
    id_exposed = work.sample_id.isin(seen_ids) | work.record_id.isin(seen_ids)
    text_exposed = work._norm.isin(seen_texts)
    exposed = id_exposed | text_exposed
    eligible = work.selective_primary_topic.isin(TOPICS) & ~conflict & ~exposed
    counts = {"input_rows": len(work), "explicit_year_conflict_rows": int(conflict.sum()),
              "previous_exposure_rows": int(exposed.sum()), "eligible_source_records_before_text_dedup": int(eligible.sum()),
              "previous_exposure_id_rows": int(id_exposed.sum()), "previous_exposure_text_rows": int(text_exposed.sum()),
              "previous_exposure_both_rows": int((id_exposed & text_exposed).sum()),
              "seen_identifiers": len(seen_ids), "seen_normalized_texts": len(seen_texts)}
    work = work.loc[eligible].sort_values("sample_id").drop_duplicates("_norm").reset_index(drop=True)
    work["_cue"] = work.clean_text.str.contains(CUE, flags=re.I, regex=True)
    counts["eligible_normalized_text_units"] = len(work)
    return work, counts


def select_singles(pool):
    selected = []
    for topic in TOPICS:
        available = pool.loc[pool.selective_primary_topic.eq(topic)].copy()
        available["_rank"] = available.sample_id.map(lambda x: stable_order(x, "natural-uniform-v1-20261223-"))
        uniform = available.sort_values(["_rank", "sample_id"]).head(4).copy()
        if len(uniform) != 4:
            raise ValueError("Insufficient uniform-arm support: " + topic)
        uniform["arm"] = "uniform"
        cues = available.loc[available._cue & ~available.sample_id.isin(uniform.sample_id)].copy()
        cues["_rank"] = cues.sample_id.map(lambda x: stable_order(x, "natural-cue-v1-20261223-"))
        cues = cues.sort_values(["_rank", "sample_id"]).head(4).copy()
        if len(cues) != 4:
            raise ValueError("Insufficient fixed-cue support: " + topic)
        cues["arm"] = "cue"
        selected.extend((uniform, cues))
    return pd.concat(selected, ignore_index=True)


def text_record(row):
    return {col: (str(row[col]) if col == "published_utc" else None if pd.isna(row[col]) else row[col]) for col in TEXT_COLUMNS}


def select_counterparts(pool, singles):
    slots, pairs = [], []
    used = set()
    excluded = set(singles.sample_id)
    for topic in TOPICS:
        topic_pool = pool.loc[pool.selective_primary_topic.eq(topic)].sort_values("sample_id").reset_index(drop=True)
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True, max_features=20000)
        try:
            matrix = vectorizer.fit_transform(topic_pool.clean_text)
        except ValueError as error:
            if "empty vocabulary" not in str(error):
                raise
            matrix = None
        positions = dict(zip(topic_pool.sample_id, topic_pool.index))
        anchors = singles.loc[singles.selective_primary_topic.eq(topic) & singles.arm.eq("cue")].sort_values("sample_id")
        for _, anchor in anchors.iterrows():
            slot = {"anchor_sample_id": anchor.sample_id, "topic": topic, "candidate_count": 0}
            source_missing = pd.isna(anchor.source) or not str(anchor.source).strip()
            if source_missing:
                slots.append({**slot, "status": "missing_anchor_source"})
                continue
            gap = (topic_pool._time - anchor._time).dt.total_seconds().abs() / 3600
            source_ok = topic_pool.source.notna() & topic_pool.source.astype(str).str.strip().ne("") & topic_pool.source.ne(anchor.source)
            candidates = topic_pool.loc[gap.le(72) & source_ok & ~topic_pool.sample_id.isin(excluded)].copy()
            slot["candidate_count"] = len(candidates)
            if candidates.empty or matrix is None:
                slots.append({**slot, "status": "no_eligible_candidate" if candidates.empty else "empty_vocabulary"})
                continue
            similarities = (matrix @ matrix[positions[anchor.sample_id]].T).toarray().ravel()
            candidates["_similarity"] = similarities[candidates.index]
            candidates["_hours"] = gap.loc[candidates.index]
            candidates = candidates.loc[candidates._similarity.gt(0)].sort_values(["_similarity", "_hours", "sample_id"], ascending=[False, True, True])
            if candidates.empty:
                slots.append({**slot, "status": "zero_lexical_overlap"})
                continue
            candidate = candidates.iloc[0]
            identity = "|".join(sorted([anchor.sample_id, candidate.sample_id]))
            pid = "NTP-" + stable_order(identity, "natural-pair-v1-")[:16]
            repeated = pid in used
            slots.append({**slot, "status": "duplicate_pair" if repeated else "retrieved",
                          "pair_id": pid, "candidate_sample_id": candidate.sample_id,
                          "cosine": float(candidate._similarity), "stored_gap_hours": float(candidate._hours)})
            if not repeated:
                pairs.append({"pair_id": pid, "anchor": text_record(anchor), "candidate": text_record(candidate),
                              "cosine": float(candidate._similarity), "stored_gap_hours": float(candidate._hours)})
                used.add(pid)
    return slots, pairs


def make_packets(singles, pairs):
    single_rows = [{"headline_id": "NTH-" + stable_order(row.sample_id, "natural-headline-v1-")[:16],
                    "headline": row.headline} for row in singles.itertuples()]
    reverse = {p["pair_id"] for p in sorted(pairs, key=lambda x: stable_order(x["pair_id"], "natural-side-v1-"))[:len(pairs) // 2]}
    pair_rows, pair_key = [], []
    for pair in pairs:
        flipped = pair["pair_id"] in reverse
        a, b = (pair["candidate"], pair["anchor"]) if flipped else (pair["anchor"], pair["candidate"])
        pair_rows.append({"pair_id": pair["pair_id"], "headline_a": a["headline"], "headline_b": b["headline"]})
        pair_key.append({**pair, "a_is_candidate": flipped})
    packets = [{"singles": sorted(single_rows, key=lambda x: stable_order(x["headline_id"], "natural-reader-%d-" % i)),
                "pairs": sorted(pair_rows, key=lambda x: stable_order(x["pair_id"], "natural-reader-%d-" % i))} for i in (1, 2)]
    single_key = [{**text_record(row), "arm": row.arm, "headline_id": item["headline_id"]}
                  for (_, row), item in zip(singles.iterrows(), single_rows)]
    return packets, {"singles": single_key, "pairs": pair_key}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Use a new selection directory")
    if sha256(FEATURES) != FEATURE_HASH:
        raise ValueError("Feature snapshot changed")
    ids, texts, exposure_hashes, inventory = load_exposures()
    pool, counts = prepare_pool(pd.read_parquet(FEATURES, columns=TEXT_COLUMNS), ids, texts)
    singles = select_singles(pool)
    slots, pairs = select_counterparts(pool, singles)
    packets, key = make_packets(singles, pairs)
    counts.update({"singles": len(singles), "search_slots": len(slots), "unique_pairs": len(pairs),
                   "slot_status_counts": dict(Counter(s["status"] for s in slots)),
                   "topic_arm_counts": [{"topic": topic, "arm": arm, "n": len(group)} for (topic, arm), group in singles.groupby(["selective_primary_topic", "arm"])],
                   "single_year_counts": {str(year): int(n) for year, n in singles._time.dt.year.value_counts().sort_index().items()},
                   "pair_candidate_unique_ids": len({p["candidate"]["sample_id"] for p in pairs})})
    args.output.mkdir(parents=True, exist_ok=False)
    for i, packet in enumerate(packets, 1):
        write_json(args.output / ("reader_%d_packet.json" % i), packet)
    write_json(args.output / "reading_key.json", key)
    write_json(args.output / "retrieval_slots.json", slots)
    write_json(args.output / "selection_summary.json", counts)
    write_json(args.output / "exposure_inventory.json", inventory)
    (args.output / "READER_GUIDE.md").write_text(GUIDE, encoding="utf-8")
    (args.output / "PROTOCOL.md").write_text(PROTOCOL.read_text(), encoding="utf-8")
    write_json(args.output / "manifest.json", {
        "status": "exploratory outcome-blind natural-text sample, not independent holdout or semantic gold",
        "input_sha256": {"features": FEATURE_HASH, "protocol": sha256(PROTOCOL), "builder": sha256(__file__), "exposure_inputs": exposure_hashes},
        "output_sha256": {p.name: sha256(p) for p in sorted(args.output.iterdir()) if p.is_file()},
        "text_columns_read": TEXT_COLUMNS, "cue_regex": CUE,
        "source_record_representative": "ascending sample_id per casefolded normalized text",
        "tfidf": {"ngram_range": [1, 2], "stop_words": "english", "sublinear_tf": True, "max_features": 20000},
        "no_sentiment_selection": True, "no_market_outcomes": True, "no_api_calls": True,
    })
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()

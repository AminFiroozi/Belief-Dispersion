"""Synthetic-only regression tests for natural-headline selection and agreement."""

import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import pandas as pd

from research.sentiment import natural_headline_transfer as sampler
from research.sentiment import evaluate_natural_headline_transfer as evaluator


def record(identifier, headline, source="fixture-a", hours=0, topic=None):
    return {
        "sample_id": identifier, "record_id": "record-" + identifier,
        "headline": headline, "clean_text": sampler.normalized_text(headline),
        "source": source,
        "published_utc": str(pd.Timestamp("2024-01-04", tz="UTC") + pd.Timedelta(hours=hours)),
        "selective_primary_topic": topic or sampler.TOPICS[0],
    }


def sampling_pool():
    rows = [record(f"t{t}-{i}", f"Harbor {t} crews {'may ' if i < 8 else ''}restore route {i}",
                   topic=topic) for t, topic in enumerate(sampler.TOPICS) for i in range(10)]
    return sampler.prepare_pool(pd.DataFrame(rows), set(), set())[0]


def answers_for(packet):
    # These are schema fixtures, not semantic references or real reader answers.
    return {
        "singles": [{"headline_id": row["headline_id"], "headline_assessment": "usable",
                     "claims": [{"evidence": row["headline"], "status": "asserted_event_or_state",
                                 "role": "other", "attribution": "unattributed", "reading": "Fixture claim."}],
                     "ambiguity_flag": "N", "rationale": "Fixture rationale.", "text_limit": "Title only."}
                    for row in packet["singles"]],
        "pairs": [{"pair_id": row["pair_id"], "episode_relation": "same_specific_development",
                   "information_relation": "same_explicit_information", "contrast_types": ["paraphrase"],
                   "evidence_a": [row["headline_a"]], "evidence_b": [row["headline_b"]],
                   "ambiguity_flag": "N", "rationale": "Fixture rationale.", "text_limit": "Titles only."}
                  for row in packet["pairs"]],
    }


class SamplerTests(unittest.TestCase):
    def test_exact_projection_rejects_sentiment_and_missing_fields(self):
        frame = pd.DataFrame([record("one", "Crews may restore ferry service")])
        self.assertEqual(len(sampler.prepare_pool(frame, set(), set())[0]), 1)
        self.assertEqual(len(sampler.prepare_pool(frame[sampler.TEXT_COLUMNS[::-1]], set(), set())[0]), 1)
        for field in ("sentiment", "sentiment_score", "label", "market_return"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "allowlist"):
                sampler.prepare_pool(frame.assign(**{field: 1}), set(), set())
        with self.assertRaisesRegex(ValueError, "allowlist"):
            sampler.prepare_pool(frame.drop(columns="source"), set(), set())

    def test_nested_exposure_ids_text_exclusions_and_dated_conflicts(self):
        ids, texts = sampler.exposure_fields({"nested": [
            {"sample_id": "sample-seen", "record_id": "record-record-seen"},
            {"headline": "  HARBOR   closure (Published 2024)"},
            {"clean_text": "Ferry update", "sentiment": "not exposure text"},
        ]})
        self.assertEqual(ids, {"sample-seen", "record-record-seen"})
        self.assertEqual(texts, {"harbor closure", "ferry update"})
        rows = [record("sample-seen", "First title"), record("record-seen", "Second title"),
                record("text-seen", "Harbor closure"), record("both", "Ferry update"),
                record("conflict", "Old briefing (Published 2023)"),
                record("dated", "Current briefing (Published 2024)"),
                record("a-keep", "Crews may restore ferries"),
                record("z-duplicate", "CREWS MAY RESTORE FERRIES"),
                record("off-topic", "Another title", topic="unrelated")]
        ids.add("both")
        pool, counts = sampler.prepare_pool(pd.DataFrame(rows), ids, texts)
        self.assertEqual(set(pool.sample_id), {"dated", "a-keep"})
        self.assertEqual(counts["previous_exposure_rows"], 4)
        self.assertEqual(counts["previous_exposure_id_rows"], 3)
        self.assertEqual(counts["previous_exposure_text_rows"], 2)
        self.assertEqual(counts["previous_exposure_both_rows"], 1)
        self.assertEqual(counts["explicit_year_conflict_rows"], 1)
        self.assertEqual(counts["eligible_source_records_before_text_dedup"], 3)
        self.assertEqual(counts["eligible_normalized_text_units"], 2)

    def test_exposure_loader_uses_only_synthetic_required_inputs(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            (base / "one.json").write_text(json.dumps({"sample_id": "seen"}))
            (base / "two.jsonl").write_text('\n{"headline": "Harbor update"}\n')
            with mock.patch.object(sampler, "EXPOSURES", ("one.json", "two.jsonl")):
                ids, texts, hashes, inventory = sampler.load_exposures(base)
                self.assertEqual((ids, texts), ({"seen"}, {"harbor update"}))
                self.assertEqual(hashes, {name: sampler.sha256(base / name) for name in hashes})
                self.assertEqual(len(inventory), 2)
                (base / "two.jsonl").write_text('{"sentiment": "ignored"}\n')
                with self.assertRaisesRegex(ValueError, "no supported"):
                    sampler.load_exposures(base)
                (base / "two.jsonl").unlink()
                with self.assertRaises(FileNotFoundError):
                    sampler.load_exposures(base)

    def test_deterministic_24_topic_arm_quotas_and_nonoverlap(self):
        pool = sampling_pool()
        selected = sampler.select_singles(pool)
        pd.testing.assert_frame_equal(selected, sampler.select_singles(pool.iloc[::-1]))
        self.assertEqual(len(selected), 24)
        self.assertEqual(selected.sample_id.nunique(), 24)
        self.assertEqual(selected._norm.nunique(), 24)
        self.assertTrue(selected.loc[selected.arm.eq("cue"), "_cue"].all())
        for topic in sampler.TOPICS:
            group = selected.loc[selected.selective_primary_topic.eq(topic)]
            self.assertEqual(group.arm.value_counts().to_dict(), {"uniform": 4, "cue": 4})
            self.assertTrue(set(group.loc[group.arm.eq("uniform"), "sample_id"]).isdisjoint(
                group.loc[group.arm.eq("cue"), "sample_id"]))

    def test_insufficient_uniform_or_remaining_cue_support_fails(self):
        pool = sampling_pool()
        first = pool.selective_primary_topic.eq(sampler.TOPICS[0])
        with self.assertRaisesRegex(ValueError, "uniform-arm support"):
            sampler.select_singles(pd.concat([pool.loc[first].head(3), pool.loc[~first]]))
        pool.loc[first, "_cue"] = False
        with self.assertRaisesRegex(ValueError, "fixed-cue support"):
            sampler.select_singles(pool)

    def test_counterparts_enforce_source_time_topic_and_all_single_exclusions(self):
        title = "Harbor crews may restore ferry service"
        for boundary in (-72, 72):
            rows = [record("anchor", title), record("uniform", title + " today", "fixture-b"),
                    record("same-source", title + " tomorrow"),
                    record("too-late", title + " soon", "fixture-b", 72 + 1 / 3600),
                    record("too-early", title + " again", "fixture-b", -72 - 1 / 3600),
                    record("missing-source", title + " elsewhere", None),
                    record("blank-source", title + " nearby", " "),
                    record("wrong-topic", title + " here", "fixture-b", topic=sampler.TOPICS[1]),
                    record("eligible", "Harbor ferry service resumes", "fixture-b", boundary)]
            pool = sampler.prepare_pool(pd.DataFrame(rows), set(), set())[0]
            singles = pool.loc[pool.sample_id.isin(["anchor", "uniform"])].copy()
            singles["arm"] = singles.sample_id.map({"anchor": "cue", "uniform": "uniform"})
            slots, pairs = sampler.select_counterparts(pool, singles)
            with self.subTest(boundary=boundary):
                self.assertEqual(len(slots), 1)
                self.assertEqual(slots[0]["candidate_count"], 1)
                self.assertEqual(slots[0]["status"], "retrieved")
                self.assertEqual(pairs[0]["candidate"]["sample_id"], "eligible")
                self.assertEqual(pairs[0]["stored_gap_hours"], 72)
                self.assertGreater(pairs[0]["cosine"], 0)
                self.assertLessEqual(pairs[0]["cosine"], 1)
                self.assertEqual((slots, pairs), sampler.select_counterparts(pool.iloc[::-1], singles))

    def test_counterpart_no_match_slots_are_retained(self):
        cases = [
            (None, "Crews may restore ferries", "Ferries resume", "fixture-b", "missing_anchor_source", 0),
            (" ", "Crews may restore ferries", "Ferries resume", "fixture-b", "missing_anchor_source", 0),
            ("fixture-a", "Crews may restore ferries", "Ferries resume", "fixture-a", "no_eligible_candidate", 0),
            ("fixture-a", "Crews may restore ferries", "Orchids bloom beside fountains", "fixture-b", "zero_lexical_overlap", 1),
            ("fixture-a", "the and", "and the", "fixture-b", "empty_vocabulary", 1),
        ]
        for source, title, other, other_source, status, count in cases:
            pool = sampler.prepare_pool(pd.DataFrame([
                record("anchor", title, source), record("candidate", other, other_source),
            ]), set(), set())[0]
            singles = pool.loc[pool.sample_id.eq("anchor")].assign(arm="cue")
            slots, pairs = sampler.select_counterparts(pool, singles)
            with self.subTest(status=status, source=source):
                self.assertEqual(pairs, [])
                self.assertEqual(len(slots), 1)
                self.assertEqual(slots[0]["status"], status)
                self.assertEqual(slots[0]["candidate_count"], count)
                self.assertNotIn("pair_id", slots[0])

    def test_packets_mask_metadata_keep_content_and_near_balance_sides(self):
        singles = sampler.select_singles(sampling_pool())
        for count in (4, 5):
            pairs = [{"pair_id": f"pair-{i}", "anchor": record(f"a{i}", f"Anchor headline {i}"),
                      "candidate": record(f"c{i}", f"Candidate headline {i}", "fixture-b"),
                      "cosine": 0.5, "stored_gap_hours": 1.0} for i in range(count)]
            packets, key = sampler.make_packets(singles, pairs)
            self.assertEqual((packets, key), sampler.make_packets(singles, pairs))
            self.assertEqual(sum(row["a_is_candidate"] for row in key["pairs"]), count // 2)
            self.assertNotEqual(packets[0]["singles"], packets[1]["singles"])
            for field, identifier in (("singles", "headline_id"), ("pairs", "pair_id")):
                self.assertEqual(sorted(packets[0][field], key=lambda r: r[identifier]),
                                 sorted(packets[1][field], key=lambda r: r[identifier]))
            keyed = {row["pair_id"]: row for row in key["pairs"]}
            for packet in packets:
                for row in packet["singles"]:
                    self.assertEqual(set(row), {"headline_id", "headline"})
                for row in packet["pairs"]:
                    self.assertEqual(set(row), {"pair_id", "headline_a", "headline_b"})
                    meta = keyed[row["pair_id"]]
                    a, b = ("candidate", "anchor") if meta["a_is_candidate"] else ("anchor", "candidate")
                    self.assertEqual((row["headline_a"], row["headline_b"]),
                                     (meta[a]["headline"], meta[b]["headline"]))


class EvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.packet = {
            "singles": [{"headline_id": f"s{i}", "headline": f"Harbor crews restore route {i}"} for i in range(3)],
            "pairs": [{"pair_id": f"p{i}", "headline_a": f"Crews restore route {i}",
                       "headline_b": f"Route {i} restore crews"} for i in range(3)],
        }
        self.answers = answers_for(self.packet)

    def test_complete_schema_and_missing_duplicate_foreign_ids(self):
        evaluator.validate_answers(self.answers, self.packet)
        for field, identifier in (("singles", "headline_id"), ("pairs", "pair_id")):
            for kind in ("missing", "duplicate", "foreign"):
                answers = copy.deepcopy(self.answers)
                if kind == "missing":
                    answers[field].pop()
                elif kind == "duplicate":
                    answers[field][0] = answers[field][1]
                else:
                    answers[field][0][identifier] = "foreign"
                with self.subTest(field=field, kind=kind), self.assertRaises(ValueError):
                    evaluator.validate_answers(answers, self.packet)

    def test_exact_answer_fields_codes_and_claim_cap(self):
        for field, key, value in (
            ("singles", "sentiment", "positive"), ("pairs", "accuracy", 1),
            ("singles", "headline_assessment", "bullish"), ("singles", "ambiguity_flag", True),
            ("singles", "rationale", " "), ("pairs", "text_limit", ""),
            ("pairs", "episode_relation", "same_topic"), ("pairs", "information_relation", "equal_mean"),
            ("pairs", "contrast_types", []), ("pairs", "contrast_types", ["other", "other"]),
            ("pairs", "contrast_types", ["bullish"]), ("singles", "claims", []),
        ):
            answers = copy.deepcopy(self.answers)
            answers[field][0][key] = value
            with self.subTest(field=field, key=key, value=value), self.assertRaises(ValueError):
                evaluator.validate_answers(answers, self.packet)
        answers = copy.deepcopy(self.answers)
        answers["singles"][0]["claims"] *= 4
        with self.assertRaises(ValueError):
            evaluator.validate_answers(answers, self.packet)
        for key in ("singles", "pairs"):
            answers = copy.deepcopy(self.answers)
            del answers[key][0]["rationale"]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                evaluator.validate_answers(answers, self.packet)

    def test_claim_quotes_codes_and_achieved_role_status_validity(self):
        for key, value in (("evidence", "invented quote"), ("evidence", ""), ("reading", " "),
                           ("status", "completed"), ("role", "positive"), ("attribution", "verified"),
                           ("sentiment", "positive")):
            answers = copy.deepcopy(self.answers)
            answers["singles"][0]["claims"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                evaluator.validate_answers(answers, self.packet)
        for status in sorted(sampler.STATUSES):
            answers = copy.deepcopy(self.answers)
            claim = answers["singles"][0]["claims"][0]
            claim.update(role="achieved_prevention_or_recovery", status=status)
            with self.subTest(status=status):
                if status == "asserted_event_or_state":
                    evaluator.validate_answers(answers, self.packet)
                else:
                    with self.assertRaisesRegex(ValueError, "Prospective achievement"):
                        evaluator.validate_answers(answers, self.packet)

    def test_pair_quotes_must_be_nonempty_verbatim_and_side_specific(self):
        for side in ("a", "b"):
            wrong_side = self.packet["pairs"][0]["headline_" + ("b" if side == "a" else "a")]
            for value in ([], "Crews", ["invented quote"], [""], [4], [wrong_side]):
                answers = copy.deepcopy(self.answers)
                answers["pairs"][0]["evidence_" + side] = value
                with self.subTest(side=side, value=value), self.assertRaises(ValueError):
                    evaluator.validate_answers(answers, self.packet)

    def test_insufficient_and_unclear_empty_claim_sets_are_valid(self):
        for assessment in ("insufficient_content", "unclear"):
            answers = copy.deepcopy(self.answers)
            answers["singles"][0].update(headline_assessment=assessment, claims=[], ambiguity_flag="Y")
            evaluator.validate_answers(answers, self.packet)
            summary, _, _ = evaluator.compare_readers(answers, answers, self.packet, [])
            self.assertEqual(summary["singles"]["both_empty_claim_sets"], 1)
            self.assertEqual(summary["singles"]["total"], 3)

    def test_claim_signature_preserves_status_role_associations_not_marginals(self):
        first = copy.deepcopy(self.answers)
        claims = first["singles"][0]["claims"]
        claims[0].update(status="asserted_event_or_state", role="harm_or_threat")
        claims.append({**claims[0], "status": "prospective_or_conditional", "role": "prevention_or_recovery_effort"})
        second = copy.deepcopy(first)
        changed = second["singles"][0]["claims"]
        changed[0]["role"], changed[1]["role"] = changed[1]["role"], changed[0]["role"]
        self.assertEqual({c["status"] for c in claims}, {c["status"] for c in changed})
        self.assertEqual({c["role"] for c in claims}, {c["role"] for c in changed})
        self.assertNotEqual(evaluator.claim_signature(first["singles"][0]),
                            evaluator.claim_signature(second["singles"][0]))
        summary, queue, _ = evaluator.compare_readers(first, second, self.packet, [])
        self.assertEqual(summary["singles"]["status_role_set_agreement"], 2)
        self.assertIn("s0", queue["singles"])
        second = copy.deepcopy(first)
        second["singles"][0]["claims"].reverse()
        second["singles"][0]["claims"][0]["attribution"] = "attributed"
        summary, _, _ = evaluator.compare_readers(first, second, self.packet, [])
        self.assertEqual(summary["singles"]["status_role_set_agreement"], 3)
        self.assertEqual(summary["singles"]["status_role_attribution_set_agreement"], 2)

    def test_positive_role_intersection_union_and_zero_is_not_perfect_agreement(self):
        first, second = copy.deepcopy(self.answers), copy.deepcopy(self.answers)
        for batch, positions in ((first, (0, 1)), (second, (1, 2))):
            for i in positions:
                batch["singles"][i]["claims"][0]["role"] = "harm_or_threat"
        summary, _, _ = evaluator.compare_readers(first, second, self.packet, [])
        roles = summary["singles"]["per_role"]
        self.assertEqual(roles["harm_or_threat"], {"reader_1_positive": 2, "reader_2_positive": 2,
                         "intersection": 1, "union": 3, "intersection_over_union": 1 / 3})
        self.assertEqual(roles["achieved_prevention_or_recovery"]["union"], 0)
        self.assertIsNone(roles["achieved_prevention_or_recovery"]["intersection_over_union"])

    def test_pair_conditioning_slot_vs_unique_yields_keep_unmatched_denominator(self):
        first, second = copy.deepcopy(self.answers), copy.deepcopy(self.answers)
        first["pairs"][1]["episode_relation"] = "related_topic_only"
        second["pairs"][1]["episode_relation"] = "unclear"
        second["pairs"][2]["information_relation"] = "different_explicit_information"
        slots = [{"status": "retrieved", "pair_id": "p0"},
                 {"status": "duplicate_pair", "pair_id": "p0"},
                 {"status": "retrieved", "pair_id": "p1"},
                 {"status": "retrieved", "pair_id": "p2"},
                 {"status": "no_eligible_candidate"}]
        summary, _, rows = evaluator.compare_readers(first, second, self.packet, slots)
        pairs = summary["pairs"]
        self.assertEqual((pairs["unique_pairs"], pairs["all_search_slots"]), (3, 5))
        self.assertEqual(pairs["information_agreement_all_pairs_diagnostic_only"], 2)
        self.assertEqual(pairs["joint_same_development_pair_ids"], ["p0", "p2"])
        self.assertEqual(pairs["information_agreement_given_joint_same_development"], 1)
        self.assertEqual(pairs["joint_equivalent_information"], 1)
        self.assertEqual(pairs["joint_equivalent_search_slots"], 2)
        self.assertEqual(summary["word_bag"]["joint_same_development_denominator"], 2)
        self.assertEqual(summary["word_bag"]["reader_1_agreement_given_joint_same_development"], 2)
        self.assertEqual(summary["word_bag"]["reader_2_agreement_given_joint_same_development"], 1)
        self.assertFalse(rows[1]["joint_same_development"])
        second["pairs"][0]["ambiguity_flag"] = "Y"
        summary, _, _ = evaluator.compare_readers(first, second, self.packet, slots)
        self.assertEqual(summary["pairs"]["joint_equivalent_information"], 1)
        self.assertEqual(summary["pairs"]["joint_unambiguous_equivalent_information"], 0)
        with self.assertRaisesRegex(ValueError, "unread pair"):
            evaluator.compare_readers(first, second, self.packet, [{"pair_id": "foreign"}])

    def test_no_semantic_gold_accuracy_metrics(self):
        summary, _, _ = evaluator.compare_readers(self.answers, self.answers, self.packet, [])
        self.assertIn("not accuracy or semantic gold", summary["word_bag"]["status"])

        for section in summary.values():
            self.assertFalse(any("accuracy" in key or "gold" in key for key in section))

    def test_frozen_hashes_rejected_before_metadata_and_no_output_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            output = root / "output"
            output.mkdir()
            sentinel = output / "keep.txt"
            sentinel.write_text("unchanged")
            with self.assertRaises(FileExistsError):
                evaluator.evaluate(root / "absent-bundle", [], output)
            self.assertEqual(sentinel.read_text(), "unchanged")
            with mock.patch("sys.argv", ["sampler", "--output", str(output)]), \
                    mock.patch.object(sampler, "sha256", side_effect=AssertionError("Input opened")), \
                    self.assertRaises(FileExistsError):
                sampler.main()
            packet = root / "reader_1_packet.json"
            packet.write_text(json.dumps(self.packet))
            digest = sampler.sha256(packet)
            (root / "manifest.json").write_text(json.dumps({"output_sha256": {packet.name: digest}}))
            packet.write_text(packet.read_text() + "\n")
            readers = [root / "reader-one", root / "reader-two"]
            result = root / "result"
            with self.assertRaisesRegex(ValueError, "Frozen selection bundle changed"):
                evaluator.evaluate(root, readers, result)
            self.assertFalse(result.exists())
            (root / "manifest.json").write_text(json.dumps({"output_sha256": {packet.name: sampler.sha256(packet)}}))
            readers[0].mkdir()
            (root / "READER_GUIDE.md").write_text("Synthetic guide only.")
            (readers[0] / "manifest.json").write_text(json.dumps({
                "metadata_seen": False, "other_reader_seen": False,
                "packet_sha256": digest, "guide_sha256": sampler.sha256(root / "READER_GUIDE.md"),
            }))
            with self.assertRaisesRegex(ValueError, "Reader freeze hash mismatch"):
                evaluator.evaluate(root, readers, result)
            self.assertFalse(result.exists())


if __name__ == "__main__":
    unittest.main()

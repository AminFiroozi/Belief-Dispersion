"""Selection, staged blinding, temporal bounds, and frozen-run audit checks."""

import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from research.sentiment import probe_packaging_pairs as probe
from research.sentiment.provenance import recorded_version


def row(sid, text="Iran Navy seizes drones Red Sea Israel Israeli troops withdrawal Rafah assault",
        time="2022-09-04T07:00:00Z",
        topic="red_sea_houthi"):
    return dict(sample_id=sid, headline=text, clean_text=text, published_utc=time,
                selective_primary_topic=topic, source="synthetic-test")


def base_frame():
    return pd.DataFrame([row(sid) for sid in probe.ANCHORS])


def empty_judgments():
    return {"authorship": "agent-authored, not human validation", "labels_seen": False,
            "rationales_seen": False,
            "anchors": [{"anchor_id": sid, "focus_pairs": [], "strict_pairs": [],
                         "conclusion": "No candidate support in this bounded synthetic test.",
                         "candidates": []} for sid in probe.ANCHORS]}


class SelectionTests(unittest.TestCase):
    def test_exact_anchor_ids(self):
        self.assertEqual(list(probe.ANCHORS), [
            "DUP-45b895eb56507376", "DUP-b27be3566f6c93e5",
            "DUP-fafe67777f0e105f", "DUP-6275ff798ae13142"])

    def test_selection_rejects_label_columns_even_if_unused(self):
        for column in ("equity_sentiment", "reviewer_notes", "rating_group"):
            with self.subTest(column=column), self.assertRaisesRegex(ValueError, "text-only"):
                probe.select_candidates(base_frame().assign(**{column: "do not read"}))

    def test_time_bounds_inclusive_both_sides_and_exact_topic(self):
        frame = pd.concat([base_frame(), pd.DataFrame([
            row("past-edge", time="2022-09-01T07:00:00Z"),
            row("future-edge", time="2022-09-07T07:00:00Z"),
            row("past-out", time="2022-09-01T06:59:59Z"),
            row("future-out", time="2022-09-07T07:00:01Z"),
            row("different-topic", topic="iran_israel"),
        ])], ignore_index=True)
        for packet in probe.select_candidates(frame):
            ids = {c["sample_id"] for c in packet["candidates"]}
            self.assertTrue({"past-edge", "future-edge"} <= ids)
            self.assertFalse({"past-out", "future-out", "different-topic"} & ids)
            self.assertNotIn(packet["anchor"]["sample_id"], ids)
            self.assertTrue(all(c["absolute_stored_hours"] <= 72 for c in packet["candidates"]))

    def test_timezone_offsets_compare_as_instants(self):
        frame = pd.concat([base_frame(), pd.DataFrame([
            row("offset", time="2022-09-07T10:30:00+03:30")])], ignore_index=True)
        for packet in probe.select_candidates(frame):
            candidate = next(c for c in packet["candidates"] if c["sample_id"] == "offset")
            self.assertEqual(candidate["absolute_stored_hours"], 72)

    def test_missing_time_rejected(self):
        frame = base_frame()
        frame.loc[0, "published_utc"] = None
        with self.assertRaisesRegex(ValueError, "stored UTC"):
            probe.select_candidates(frame)

    def test_invalid_time_rejected(self):
        frame = base_frame()
        frame.loc[2, "published_utc"] = "not-a-date"
        with self.assertRaises(ValueError):
            probe.select_candidates(frame)

    def test_duplicate_id_rejected(self):
        frame = base_frame()
        with self.assertRaisesRegex(ValueError, "unique"):
            probe.select_candidates(pd.concat([frame, frame.iloc[:1]], ignore_index=True))

    def test_missing_anchor_rejected(self):
        with self.assertRaisesRegex(ValueError, "Missing anchor"):
            probe.select_candidates(base_frame().iloc[1:])

    def test_empty_eligible_pool(self):
        frame = base_frame()
        frame["selective_primary_topic"] = [f"unique-{i}" for i in range(4)]
        packets = probe.select_candidates(frame)
        self.assertEqual([p["eligible_pool_n"] for p in packets], [0] * 4)
        self.assertTrue(all(not p["candidates"] for p in packets))
        probe.validate_judgments(empty_judgments(), packets)

    def test_empty_vocabulary_is_empty_support_not_crash(self):
        frame = base_frame()
        frame["clean_text"] = "the and or"
        self.assertTrue(all(not p["candidates"] for p in probe.select_candidates(frame)))

    def test_zero_query_overlap_does_not_invent_support(self):
        frame = base_frame()
        frame["clean_text"] = "xylophone kaleidoscope"
        self.assertTrue(all(not p["candidates"] for p in probe.select_candidates(frame)))

    def test_cap_determinism_and_no_input_mutation(self):
        frame = pd.concat([base_frame(), pd.DataFrame([
            row(f"candidate-{i:02d}") for i in range(25)])], ignore_index=True)
        before = frame.copy(deep=True)
        selected = probe.select_candidates(frame)
        self.assertEqual(selected, probe.select_candidates(frame.sample(frac=1, random_state=8)))
        self.assertEqual([len(p["candidates"]) for p in selected], [12] * 4)
        for packet in selected:
            self.assertEqual(len({c["sample_id"] for c in packet["candidates"]}), 12)
        pd.testing.assert_frame_equal(before, frame)


class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packets = probe.verified_packet(probe.OUTPUT)
        cls.judgments = probe.load_json(probe.OUTPUT / "authored_judgments.json")

    def test_hash_check_and_exclusive_write(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "test.json"
            probe.write_json(path, {"synthetic": True})
            expected = probe.sha256(path)
            self.assertEqual(probe.check_hash(path, expected), expected)
            with self.assertRaisesRegex(ValueError, "Hash mismatch"):
                probe.check_hash(path, "0" * 64)
            with self.assertRaises(FileExistsError):
                probe.write_json(path, {})

    def test_labels_or_rationales_seen_cannot_be_frozen(self):
        for flag in ("labels_seen", "rationales_seen"):
            judgments = copy.deepcopy(self.judgments)
            judgments[flag] = True
            with self.subTest(flag=flag), self.assertRaisesRegex(ValueError, "precede"):
                probe.validate_judgments(judgments, self.packets)

    def test_every_candidate_must_have_a_judgment(self):
        judgments = copy.deepcopy(self.judgments)
        judgments["anchors"][0]["candidates"].pop()
        with self.assertRaisesRegex(ValueError, "Every candidate"):
            probe.validate_judgments(judgments, self.packets)

    def test_theme_overlap_cannot_support_a_pair(self):
        judgments = copy.deepcopy(self.judgments)
        anchor = judgments["anchors"][1]
        anchor["focus_pairs"] = [[c["sample_id"] for c in anchor["candidates"][:2]]]
        with self.assertRaisesRegex(ValueError, "Unsupported component"):
            probe.validate_judgments(judgments, self.packets)

    def test_overlapping_drone_focus_pair_not_a_strict_split(self):
        judgments = copy.deepcopy(self.judgments)
        drone = judgments["anchors"][3]
        drone["strict_pairs"] = drone["focus_pairs"]
        with self.assertRaisesRegex(ValueError, "separate"):
            probe.validate_judgments(judgments, self.packets)

    def test_no_harm_not_inferred_from_interception(self):
        warship = self.judgments["anchors"][2]
        self.assertFalse(warship["focus_pairs"])
        self.assertEqual(sum(c["role"] == "outcome_proxy" for c in warship["candidates"]), 3)
        self.assertFalse(any("c2" in c["explicit_components"] for c in warship["candidates"]))

    def test_empty_support_summary_uses_no_arithmetic_or_fabricated_pair(self):
        judgments = empty_judgments()
        labels = [{"sample_id": sid, "headline_usable": "Y", "market_relevance": "R",
                   "equity_sentiment": "C"} for sid in probe.ANCHORS]
        summary = probe.comparison_summary(judgments, labels)
        self.assertEqual(len(summary), 4)
        self.assertTrue(all(s["strict_pairs_n"] == 0 and not s["focus_pairs"] for s in summary))

    def test_reveal_without_freeze_never_reads_parquet(self):
        with tempfile.TemporaryDirectory() as temporary:
            with patch.object(probe, "verified_packet", return_value=self.packets):
                with patch.object(probe.pd, "read_parquet") as read:
                    with self.assertRaises(FileNotFoundError):
                        probe.reveal_labels(output=Path(temporary))
                    read.assert_not_called()

    def test_tampered_judgments_stop_before_label_read(self):
        frozen = {"authored_judgments_sha256": "0" * 64}
        with patch.object(probe, "verified_packet", return_value=self.packets):
            with patch.object(probe, "load_json", return_value=frozen):
                with patch.object(probe.pd, "read_parquet") as read:
                    with self.assertRaisesRegex(ValueError, "Hash mismatch"):
                        probe.reveal_labels()
                    read.assert_not_called()

    def test_packet_reads_only_projected_text_columns(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "packet"
            with patch.object(probe, "check_hash", return_value=probe.FEATURE_SHA256):
                with patch.object(probe.pd, "read_parquet", return_value=base_frame()) as read:
                    with self.assertRaisesRegex(ValueError, "row count"):
                        probe.make_packet(output=output)
                    read.assert_called_once_with(probe.FEATURES, columns=probe.TEXT_COLUMNS)

    def test_label_read_projects_no_rationales(self):
        real_read = pd.read_parquet
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            for name in ("selection_config.json", "text_only_packet.jsonl", "packet_manifest.json",
                         "authored_judgments.json", "judgment_freeze.json"):
                # Byte copies only into an isolated synthetic replay, never edits to frozen originals.
                (output / name).write_bytes((probe.OUTPUT / name).read_bytes())
            with patch.object(probe.pd, "read_parquet", wraps=real_read) as read:
                with patch("builtins.print"):
                    probe.reveal_labels(output=output)
                read.assert_called_once_with(probe.FEATURES, columns=probe.LABEL_COLUMNS)
            self.assertEqual(probe.load_json(output / "revealed_labels.json"),
                             probe.load_json(probe.OUTPUT / "revealed_labels.json"))


class FrozenArtifactTests(unittest.TestCase):
    def test_original_feature_hash_and_text_selection_reproduction(self):
        probe.check_hash(probe.FEATURES, probe.FEATURE_SHA256)
        frame = pd.read_parquet(probe.FEATURES, columns=probe.TEXT_COLUMNS)
        self.assertEqual(len(frame), 26475)
        packets = probe.verified_packet(probe.OUTPUT)
        self.assertEqual(probe.select_candidates(frame), packets)
        self.assertEqual([p["eligible_pool_n"] for p in packets], [74, 33, 6, 15])
        self.assertEqual([len(p["candidates"]) for p in packets], [12, 12, 6, 12])

    def test_freeze_and_reveal_hash_chain_and_stage_times(self):
        out = probe.OUTPUT
        packet = probe.load_json(out / "packet_manifest.json")
        frozen = probe.load_json(out / "judgment_freeze.json")
        reveal = probe.load_json(out / "label_reveal_manifest.json")
        for name, expected in (
            ("authored_judgments.json", frozen["authored_judgments_sha256"]),
            ("packet_manifest.json", frozen["packet_manifest_sha256"]),
            ("text_only_packet.jsonl", frozen["text_only_packet_sha256"]),
            ("judgment_freeze.json", reveal["judgment_freeze_sha256"]),
            ("authored_judgments.json", reveal["authored_judgments_sha256"]),
            ("revealed_labels.json", reveal["labels_sha256"]),
            ("comparison_summary.json", reveal["comparison_summary_sha256"]),
        ):
            self.assertEqual(probe.sha256(out / name), expected)
        self.assertLessEqual(pd.Timestamp(packet["created_utc"]), pd.Timestamp(frozen["frozen_utc"]))
        self.assertLess(pd.Timestamp(frozen["frozen_utc"]), pd.Timestamp(reveal["revealed_utc"]))
        self.assertFalse(packet["labels_read"])
        self.assertFalse(frozen["labels_read"])
        self.assertFalse(reveal["rationales_read"])
        self.assertEqual(reveal["label_columns_read"], probe.LABEL_COLUMNS)
        program = reveal["program_sha256_at_reveal"]
        self.assertEqual(program, probe.sha256(recorded_version(probe.__file__, program)))

    def test_actual_complete_accounting_and_preserved_ids(self):
        out = probe.OUTPUT
        packets = probe.verified_packet(out)
        judgments = probe.load_json(out / "authored_judgments.json")
        probe.validate_judgments(judgments, packets)
        self.assertEqual(sum(len(a["candidates"]) for a in judgments["anchors"]), 42)
        self.assertEqual(sum(len(a["focus_pairs"]) for a in judgments["anchors"]), 1)
        self.assertEqual(sum(len(a["strict_pairs"]) for a in judgments["anchors"]), 0)
        labels = probe.load_json(out / "revealed_labels.json")
        expected = {p["anchor"]["sample_id"] for p in packets}
        expected.update(c["sample_id"] for p in packets for c in p["candidates"])
        self.assertEqual(len(labels), 46)
        self.assertEqual({r["sample_id"] for r in labels}, expected)
        self.assertTrue(all(set(r) == set(probe.LABEL_COLUMNS) for r in labels))
        self.assertEqual(probe.comparison_summary(judgments, labels),
                         probe.load_json(out / "comparison_summary.json"))


if __name__ == "__main__":
    unittest.main()

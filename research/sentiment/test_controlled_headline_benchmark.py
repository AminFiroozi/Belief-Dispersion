import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from research.sentiment.controlled_headline_benchmark import (
    CASES, FAMILY_TARGETS, build_bundle, evaluate_bundle, mask_cases,
    reader_agreement, score_answers, sha256, validate_answers, validate_cases,
    write_json,
)


def ideal_answers(packet, key):
    targets = {k["pair_id"]: k for k in key}
    return [{"pair_id": p["pair_id"],
             "information_relation": targets[p["pair_id"]]["expected_relation"],
             "contrast_type": targets[p["pair_id"]]["expected_contrast"],
             "evidence_a": [p["headline_a"]], "evidence_b": [p["headline_b"]],
             "rationale": "Fixture author-target answer, not a model reading.",
             "ambiguity_flag": "N", "confound_note": "Test fixture only."} for p in packet]


def reader_fixture(bundle, directory, number):
    directory.mkdir()
    packet_path = bundle / ("reader_%d_packet.json" % number)
    packet = json.loads(packet_path.read_text())
    answers = ideal_answers(packet, json.loads((bundle / "author_key.json").read_text()))
    write_json(directory / "answers.json", answers)
    write_json(directory / "manifest.json", {
        "packet_sha256": sha256(packet_path), "guide_sha256": sha256(bundle / "READER_GUIDE.md"),
        "answers_sha256": sha256(directory / "answers.json"),
        # Fixtures exercise declarations, not actual research masking.
        "author_key_seen": False, "other_reader_seen": False,
    })


class ControlledBenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads(CASES.read_text())
        self.packet, self.key = mask_cases(self.cases)
        self.answers = ideal_answers(self.packet, self.key)

    def test_fixed_size_families_and_shared_verbatim_ledger(self):
        validate_cases(self.cases)
        self.assertEqual(len(self.packet), 24)
        self.assertEqual(len(FAMILY_TARGETS), 6)
        self.assertEqual(sum(k["expected_relation"] == "same_explicit_information" for k in self.key), 8)

    def test_bad_case_coverage_quotes_and_targets_rejected(self):
        for field in ("coverage", "quote", "target", "id", "text"):
            bad = copy.deepcopy(self.cases)
            if field == "coverage":
                bad.pop()
            elif field == "quote":
                bad[0]["shared_claims"][0]["left"] = "fabricated quote"
            elif field == "target":
                bad[0]["expected_relation"] = "same_explicit_information"
            elif field == "id":
                bad[0]["case_id"] = bad[1]["case_id"]
            else:
                bad[0]["right"] = bad[0]["left"]
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_cases(bad)

    def test_masking_determinism_counterbalance_and_no_answer_fields(self):
        self.assertEqual(mask_cases(self.cases), (self.packet, self.key))
        self.assertEqual(sum(k["a_is_original_right"] for k in self.key), 12)
        for p, k in zip(self.packet, self.key):
            self.assertEqual(set(p), {"pair_id", "headline_a", "headline_b"})
            self.assertEqual(p["headline_a"], k["right"] if k["a_is_original_right"] else k["left"])

    def test_distinct_reader_orders_same_counterbalanced_versions(self):
        with tempfile.TemporaryDirectory() as td:
            bundle = build_bundle(Path(td) / "bundle")
            first, second = [json.loads((bundle / ("reader_%d_packet.json" % i)).read_text()) for i in (1, 2)]
            self.assertNotEqual(first, second)
            self.assertEqual(sorted(first, key=lambda x: x["pair_id"]), sorted(second, key=lambda x: x["pair_id"]))

    def test_missing_duplicate_foreign_answer_ids_rejected(self):
        for kind in ("missing", "duplicate", "foreign"):
            answers = copy.deepcopy(self.answers)
            if kind == "missing":
                answers.pop()
            elif kind == "duplicate":
                answers[0] = answers[1]
            else:
                answers[0]["pair_id"] = "foreign"
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                validate_answers(answers, self.packet)

    def test_extra_sentiment_field_or_invalid_domain_rejected(self):
        for field, value in (("sentiment", "C"), ("information_relation", "equal_mean"),
                             ("contrast_type", "bullish"), ("ambiguity_flag", True), ("rationale", "")):
            answers = copy.deepcopy(self.answers)
            answers[0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_answers(answers, self.packet)

    def test_quotes_must_be_lists_verbatim_and_on_correct_side(self):
        for value in ("quote", ["invented evidence"], [], [4], [self.packet[0]["headline_b"]]):
            answers = copy.deepcopy(self.answers)
            answers[0]["evidence_a"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_answers(answers, self.packet)

    def test_primary_and_secondary_scores_are_separate(self):
        answers = copy.deepcopy(self.answers)
        answers[0]["contrast_type"] = "unclear"
        score, rows = score_answers(answers, self.key)
        self.assertEqual(score["overall"]["primary_matches"], 24)
        self.assertEqual(score["overall"]["secondary_matches"], 23)
        self.assertTrue(rows[0]["primary_match"])

    def test_unclear_is_valid_but_not_correct_and_class_recalls_separate(self):
        self.answers[0]["information_relation"] = "unclear"
        self.answers[0]["ambiguity_flag"] = "Y"
        validate_answers(self.answers, self.packet)
        score, _ = score_answers(self.answers, self.key)
        self.assertEqual(score["overall"]["primary_matches"], 23)
        self.assertEqual(score["overall"]["unclear_primary"], 1)
        self.assertEqual(score["overall"]["ambiguous"], 1)
        self.assertEqual(score["overall"]["same_explicit_information_recall"], 1)
        self.assertAlmostEqual(score["overall"]["different_explicit_information_recall"], 15 / 16)
        self.assertIsNone(score["by_family"]["forecast_vs_event"]["same_explicit_information_recall"])

    def test_agreement_does_not_imply_correctness(self):
        for answer in self.answers:
            answer["information_relation"] = "same_explicit_information"
        self.assertEqual(reader_agreement(self.answers, self.answers)["primary_agreement"], 24)
        self.assertEqual(score_answers(self.answers, self.key)[0]["overall"]["primary_matches"], 8)
        with self.assertRaises(ValueError):
            reader_agreement(self.answers, self.answers[:-1])

    def test_build_freezes_outputs_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            bundle = build_bundle(Path(td) / "bundle")
            manifest = json.loads((bundle / "manifest.json").read_text())
            self.assertEqual(manifest["pairs"], 24)
            for name, digest in manifest["output_sha256"].items():
                self.assertEqual(sha256(bundle / name), digest)
            with self.assertRaises(FileExistsError):
                build_bundle(bundle)

    def test_end_to_end_evaluation_and_output_hashes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bundle = build_bundle(root / "bundle")
            readers = [("one", root / "one"), ("two", root / "two")]
            for i, (_, directory) in enumerate(readers, 1):
                reader_fixture(bundle, directory, i)
            output = root / "results"
            score = evaluate_bundle(bundle, output, readers)
            self.assertEqual(score["one"]["overall"]["primary_matches"], 24)
            for name, digest in json.loads((output / "output_sha256.json").read_text()).items():
                self.assertEqual(sha256(output / name), digest)
            with self.assertRaises(FileExistsError):
                evaluate_bundle(bundle, output, readers)

    def test_mutated_bundle_or_reader_hash_rejected_without_output(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bundle = build_bundle(root / "bundle")
            readers = [("one", root / "one"), ("two", root / "two")]
            for i, (_, directory) in enumerate(readers, 1):
                reader_fixture(bundle, directory, i)
            answers = readers[0][1] / "answers.json"
            answers.write_text(answers.read_text() + "\n")
            with self.assertRaises(ValueError):
                evaluate_bundle(bundle, root / "results", readers)
            self.assertFalse((root / "results").exists())
            guide = bundle / "READER_GUIDE.md"
            guide.write_text(guide.read_text() + "\n")
            with self.assertRaises(ValueError):
                evaluate_bundle(bundle, root / "results", readers)

    def test_bad_second_reader_validated_before_answer_key_opened(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bundle = build_bundle(root / "bundle")
            readers = [("one", root / "one"), ("two", root / "two")]
            for i, (_, directory) in enumerate(readers, 1):
                reader_fixture(bundle, directory, i)
            second = readers[1][1]
            answers = json.loads((second / "answers.json").read_text())
            answers[0]["contrast_type"] = "bad-code"
            (second / "answers.json").write_text(json.dumps(answers))
            manifest = json.loads((second / "manifest.json").read_text())
            manifest["answers_sha256"] = sha256(second / "answers.json")
            (second / "manifest.json").write_text(json.dumps(manifest))
            original = Path.read_text

            def no_key(path, *args, **kwargs):
                if path.name == "author_key.json":
                    raise AssertionError("Key opened before both validations")
                return original(path, *args, **kwargs)

            with mock.patch.object(Path, "read_text", no_key), self.assertRaises(ValueError):
                evaluate_bundle(bundle, root / "results", readers)
            self.assertFalse((root / "results").exists())

    def test_mask_declarations_and_reader_names_required(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bundle = build_bundle(root / "bundle")
            readers = [("one", root / "one"), ("two", root / "two")]
            for i, (_, directory) in enumerate(readers, 1):
                reader_fixture(bundle, directory, i)
            path = readers[0][1] / "manifest.json"
            frozen = json.loads(path.read_text())
            frozen["author_key_seen"] = True
            path.write_text(json.dumps(frozen))
            with self.assertRaises(ValueError):
                evaluate_bundle(bundle, root / "results", readers)
            for bad in ([readers[0]], [("one", root / "one"), ("one", root / "two")],
                        [("../one", root / "one"), readers[1]]):
                with self.assertRaises(ValueError):
                    evaluate_bundle(bundle, root / "results", bad)


if __name__ == "__main__":
    unittest.main()

"""Focused synthetic and frozen-artifact tests for neutral coverage diagnostics."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal

from research.sentiment import audit_neutral_coverage as audit
from research.sentiment.provenance import recorded_version, resolve_recorded


def make_members(labels="CCCCB", sources=None):
    n = len(labels)
    frame = pd.DataFrame({
        "record_id": ["record-%02d" % i for i in range(n)],
        "sample_id": ["dup-%02d" % i for i in range(n)],
        "duplicate_group_id": ["dup-%02d" % i for i in range(n)],
        "headline": ["Plain headline %d" % i for i in range(n)],
        "source": sources if sources is not None else ["source-%02d" % i for i in range(n)],
        "published_utc": pd.to_datetime(["2024-01-02"] * n, utc=True),
        "news_session": ["2024-01-02"] * n,
        "window_end": ["2024-01-04"] * n,
        "topic_family": ["iran_israel"] * n,
        "headline_usable": ["Y"] * n,
        "market_relevance": ["R"] * n,
        "equity_sentiment": list(labels),
        "exact": ["cluster-%02d" % i for i in range(n)],
    })
    return frame


class NeutralCoverageTests(unittest.TestCase):
    def test_denominator_excludes_irrelevant_unresolved_and_unusable(self):
        frame = make_members("CCCCBCUC")
        frame.loc[5, "market_relevance"] = "I"
        frame.loc[7, "headline_usable"] = "N"
        before = frame.copy(deep=True)
        result = audit.counterfactual(frame)
        self.assertEqual(result["resolved_count"], 5)
        self.assertEqual(result["unresolved_R_U_count"], 1)
        self.assertEqual(result["irrelevant_C_count"], 1)
        self.assertEqual(result["p_C"], .8)
        self.assertAlmostEqual(result["erroneous_p_C_including_I"], 5 / 6)
        self.assertAlmostEqual(result["apparent_neutral_inflation"], 1 / 30)
        assert_frame_equal(before, frame)

    def test_irrelevant_C_can_create_only_apparent_neutrality(self):
        frame = make_members("CCCBBCCCCC")
        frame.loc[5:, "market_relevance"] = "I"
        result = audit.counterfactual(frame)
        self.assertEqual(result["p_C"], .6)
        self.assertEqual(result["erroneous_p_C_including_I"], .8)
        self.assertEqual(result["resolved_count"], 5)

    def test_gates_use_relevant_resolved_sources_only(self):
        frame = make_members("CCCCBCCCU")
        frame.loc[:4, "source"] = ["a", "a", "a", "b", "b"]
        frame.loc[5:7, "market_relevance"] = "I"
        self.assertFalse(audit.masses(frame)["eligible"])
        frame.loc[4, "source"] = "c"
        self.assertTrue(audit.masses(frame)["eligible"])
        self.assertFalse(audit.masses(frame)["eligible_h8_s4"])
        self.assertEqual(audit.status(.99, 4, 4), "below_gate")
        self.assertEqual(audit.status(.99, 8, 2), "below_gate")
        self.assertEqual(audit.status(.8, 5, 3), "still_neutral")
        self.assertEqual(audit.status(.79, 5, 3), "no_longer_strict")
        self.assertTrue(audit.masses(make_members("CCCCCCCB"))["eligible_h8_s4"])

    def test_one_C_deletion_below_gate_is_not_threshold_loss(self):
        trials = audit.deletion_trials(make_members(), "one_C_deletion")
        self.assertEqual(len(trials), 4)
        self.assertTrue(trials.state.eq("below_gate").all())
        self.assertTrue(trials.resolved_count.eq(4).all())
        self.assertTrue(trials.p_C.eq(.75).all())

    def test_one_C_deletion_can_remain_eligible_but_lose_strictness(self):
        trials = audit.deletion_trials(make_members("CCCCCCCCBB"), "one_C_deletion")
        self.assertEqual(len(trials), 8)
        self.assertTrue(trials.state.eq("no_longer_strict").all())
        self.assertTrue(trials.eligible.all())
        self.assertTrue(np.allclose(trials.p_C, 7 / 9))

    def test_one_C_deletion_removes_one_source_member_not_all_label_copies(self):
        frame = make_members("CCCCCCB")
        frame.loc[1, ["sample_id", "duplicate_group_id", "exact"]] = frame.loc[0, ["sample_id", "duplicate_group_id", "exact"]].to_numpy()
        before = frame.copy(deep=True)
        trials = audit.deletion_trials(frame, "one_C_deletion")
        self.assertEqual(len(trials), 6)
        self.assertTrue(trials.deleted_resolved_count.eq(1).all())
        self.assertTrue(trials.resolved_count.eq(6).all())
        self.assertTrue(trials.state.eq("still_neutral").all())
        assert_frame_equal(before, frame)

    def test_leave_source_out_recomputes_gate_and_includes_I_only_source(self):
        frame = make_members("CCCCCCBC", ["a", "a", "b", "b", "c", "c", "d", "i-only"])
        frame.loc[7, "market_relevance"] = "I"
        before = frame.copy(deep=True)
        trials = audit.deletion_trials(frame, "leave_one_source_out").set_index("deleted_id")
        self.assertEqual(trials.loc["a", "resolved_count"], 5)
        self.assertEqual(trials.loc["a", "resolved_sources"], 3)
        self.assertEqual(trials.loc["a", "state"], "still_neutral")
        self.assertEqual(trials.loc["d", "p_C"], 1)
        self.assertEqual(trials.loc["i-only", "deleted_resolved_count"], 0)
        self.assertEqual(trials.loc["i-only", "p_C"], 6 / 7)
        assert_frame_equal(before, frame)

    def test_leave_source_out_can_fail_sources_despite_sufficient_headlines(self):
        frame = make_members("CCCCCCCCB", ["a", "a", "a", "a", "b", "b", "b", "c", "c"])
        trial = audit.deletion_trials(frame, "leave_one_source_out").set_index("deleted_id").loc["c"]
        self.assertEqual(trial.resolved_count, 7)
        self.assertEqual(trial.resolved_sources, 2)
        self.assertEqual(trial.state, "below_gate")

    def test_exact_weights_are_window_local_preserve_mixed_labels_and_recompute(self):
        frame = make_members("CCBCUC")
        frame["exact"] = ["mixed", "mixed", "mixed", "solo", "mixed", "mixed"]
        frame.loc[5, "market_relevance"] = "I"
        result = audit.masses(frame)
        self.assertAlmostEqual(result["exact_weighted_p_C"], (2 / 3 + 1) / 2)
        self.assertEqual(result["exact_clusters"], 2)
        trial = audit.deletion_trials(frame, "one_C_deletion").set_index("deleted_id").loc["record-00"]
        self.assertAlmostEqual(trial.exact_weighted_p_C, .75)
        self.assertEqual(trial.resolved_count, 3)
        self.assertEqual(trial.exact_weighted_state, "below_gate")

    def test_source_balancing_recomputed_not_fixed_original_weights(self):
        frame = make_members("CCBCC", ["a", "a", "a", "b", "c"])
        self.assertAlmostEqual(audit.masses(frame)["source_balanced_p_C"], (2 / 3 + 1 + 1) / 3)
        trial = audit.deletion_trials(frame, "one_C_deletion").set_index("deleted_id").loc["record-00"]
        self.assertAlmostEqual(trial.source_balanced_p_C, (1 / 2 + 1 + 1) / 3)

    def test_scope_exact_screened_unique_fixed_and_order_deterministic(self):
        frame = pd.DataFrame({"window_end": ["2024-01-04"] * 3 + ["2024-01-05"],
                              "topic_family": ["iran_israel"] * 4,
                              "view": ["exact", "near_primary_092", "near_sensitivity_096", "exact"],
                              "year_screened": [True, True, True, False]})
        a = audit.select_scope(frame)
        b = audit.select_scope(frame.sample(frac=1, random_state=5))
        assert_frame_equal(a, b)
        self.assertEqual(len(a), 1)
        with self.assertRaises(ValueError):
            audit.select_scope(pd.concat([frame, frame.iloc[:1]]))
        with self.assertRaises(ValueError):
            audit.select_scope(frame, audit.EXPECTED)
        with self.assertRaises(ValueError):
            audit.select_scope(frame.assign(year_screened="true"))

    def test_deletion_order_deterministic_under_member_permutation(self):
        frame = make_members("CCCCCCB")
        for kind in ("one_C_deletion", "leave_one_source_out"):
            assert_frame_equal(audit.deletion_trials(frame, kind),
                               audit.deletion_trials(frame.sample(frac=1, random_state=3), kind))

    def test_overlap_components_and_greedy_are_membership_coverage_not_counts(self):
        first = make_members("CCC")
        second = first.copy()
        second["window_end"] = "2024-01-05"
        third = make_members("CCC")
        third["duplicate_group_id"] += "-new"
        third["window_end"] = "2024-01-08"
        members = pd.concat([first, second, third], ignore_index=True)
        windows = members[audit.KEYS].drop_duplicates()
        a, summary = audit.overlap_coverage(members, windows)
        b, _ = audit.overlap_coverage(members.sample(frac=1, random_state=9), windows.iloc[::-1])
        assert_frame_equal(a, b)
        resolved = next(x for x in summary if x["topic_family"] == "iran_israel" and x["basis"] == "resolved")
        self.assertEqual(resolved["windows"], 3)
        self.assertEqual(resolved["shared_member_components"], 2)
        self.assertEqual(resolved["greedy_disjoint_member_windows"], 2)
        self.assertEqual(resolved["unique_source_duplicate_members"], 6)

    def test_schema_refuses_invalid_I_and_duplicated_members(self):
        frame = make_members()
        audit.validate_member_schema(frame)
        with self.assertRaises(ValueError):
            audit.validate_member_schema(pd.concat([frame, frame.iloc[:1]]))
        frame.loc[0, "market_relevance"] = "I"
        frame.loc[0, "equity_sentiment"] = "B"
        with self.assertRaises(ValueError):
            audit.validate_member_schema(frame)

    def test_metadata_and_patterns_do_not_infer_semantics_or_read_notes(self):
        frame = make_members()
        frame.loc[0, "headline"] = "Ukraine war briefing: what we know (Published 2023)"
        flags = frame[["sample_id", "headline_usable", "market_relevance", "equity_sentiment"]].copy()
        flags["ambiguity_flag"], flags["label_confidence"], flags["explicit_year_conflict"] = "N", "H", False
        result = audit.add_retrieval_flags(frame, flags)
        self.assertTrue(result.loc[0, "cue_roundup_template"])
        self.assertTrue(result.loc[0, "member_explicit_year_conflict"])
        self.assertEqual(result.loc[0, "equity_sentiment"], "C")
        self.assertNotIn("reviewer_notes", audit.FEATURE_COLUMNS)

    def test_hash_failure_and_overwrite_refusal_before_reading_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            path.write_text("{}")
            with self.assertRaises(ValueError):
                audit.checked_hash(path, "0" * 64)
            with patch.object(audit, "verify_inputs", side_effect=AssertionError("must not run")):
                with self.assertRaises(FileExistsError):
                    audit.run(output=Path(tmp))


class NeutralCoverageArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output = audit.DEFAULT_OUTPUT
        if not (cls.output / "summary.json").exists():
            raise unittest.SkipTest("Run diagnostics once before frozen-output integration tests")
        cls.census = pd.read_parquet(cls.output / "window_census.parquet")
        cls.trials = pd.read_parquet(cls.output / "deletion_trials.parquet")

    def test_saved_upstream_hashes_and_inputs_unchanged_without_market_access(self):
        original = audit.sha256

        def guarded(path):
            self.assertNotEqual(Path(path), audit.ROOT / "data/market_panel.csv")
            return original(path)

        with patch.object(audit, "sha256", side_effect=guarded):
            verified, deferred = audit.verify_inputs(audit.DEFAULT_INPUT)
        self.assertTrue(verified)
        self.assertEqual(len(deferred), 3)
        manifest = json.loads((self.output / "input_verification.json").read_text())
        for name, expected in manifest["verified_before_and_after"].items():
            self.assertEqual(original(recorded_version(resolve_recorded(name), expected)), expected, name)
        self.assertEqual(original(recorded_version(audit.__file__, manifest["analysis_sha256"])), manifest["analysis_sha256"])
        self.assertEqual(original(recorded_version(__file__, manifest["test_sha256"])), manifest["test_sha256"])

    def test_output_hashes_and_no_overwrite(self):
        hashes = json.loads((self.output / "artifact_sha256.json").read_text())
        for name, expected in hashes.items():
            self.assertEqual(audit.sha256(self.output / name), expected, name)
        with self.assertRaises(FileExistsError):
            audit.run()

    def test_exact_universe_and_frozen_primary_counts(self):
        c = self.census
        self.assertEqual(len(c), 1399)
        self.assertFalse(c.duplicated(audit.KEYS).any())
        self.assertEqual(c.groupby("topic_family").size().to_dict(), audit.EXPECTED)
        self.assertEqual(c.loc[c.strict_neutral].groupby("topic_family").size().reindex(audit.TOPICS, fill_value=0).to_dict(), audit.EXPECTED_STRICT)
        self.assertTrue(c.eligible.all())
        self.assertTrue(c.missing_label_fraction_expected.eq(0).all())
        saved = pd.read_parquet(audit.DEFAULT_INPUT / "window_comparisons.parquet")
        reference = audit.select_scope(saved, audit.EXPECTED)
        assert_frame_equal(c[audit.KEYS], reference[audit.KEYS])
        self.assertTrue(np.allclose(c.p_C, reference.raw_p_C, rtol=0, atol=1e-12))
        self.assertTrue(np.allclose(c.exact_weighted_p_C, reference.weighted_p_C, rtol=0, atol=1e-12))

    def test_counterfactual_fixed_denominator_identity_and_no_U_to_C(self):
        c = self.census
        expected = (c.n_C + c.irrelevant_C_count) / (c.resolved_count + c.irrelevant_C_count)
        self.assertTrue(np.allclose(c.erroneous_p_C_including_I, expected))
        self.assertTrue(c.erroneous_resolved_count_including_I.eq(c.resolved_count + c.irrelevant_C_count).all())
        identity = c.irrelevant_C_count * (1 - c.p_C) / (c.resolved_count + c.irrelevant_C_count)
        self.assertTrue(np.allclose(c.apparent_neutral_inflation, identity))
        self.assertTrue(c.apparent_neutral_inflation.ge(-1e-12).all())

    def test_real_deletions_reconstruct_and_never_mutate_original_rows(self):
        members = pd.read_parquet(audit.DEFAULT_INPUT / "original_window_members.parquet")
        members = members.rename(columns={"selective_primary_topic": "topic_family"})
        strict = self.census.loc[self.census.strict_neutral, audit.KEYS]
        members = members.merge(strict, on=audit.KEYS, validate="many_to_one")
        before = members.copy(deep=True)
        originals = members.groupby(audit.KEYS)
        for key, group in self.trials.groupby(audit.KEYS):
            original = originals.get_group(key)
            n = len(audit.resolved(original))
            for kind in ("one_C_deletion", "leave_one_source_out"):
                actual = group.loc[group.kind.eq(kind)].drop(columns=audit.KEYS).reset_index(drop=True)
                rebuilt = audit.deletion_trials(original, kind).sort_values("deleted_id").reset_index(drop=True)
                assert_frame_equal(actual, rebuilt, check_dtype=False)
            c_trials = group.loc[group.kind.eq("one_C_deletion")]
            self.assertTrue(c_trials.resolved_count.eq(n - 1).all())
            self.assertEqual(len(c_trials), int(audit.resolved(original).equity_sentiment.eq("C").sum()))
        assert_frame_equal(before, members)


if __name__ == "__main__":
    unittest.main()

import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from research.sentiment.probe_narrative_trajectories import (
    CLASSES, CONFIG, SHARES, assert_split_disjoint, assign_bins, build_bins, calendar_block_check,
    can_fit, chronological_split, eligible_bins, feature_matrix, fitted_predictions,
    make_triplets, project_simplex, reserve_output, resolved_conditional_mean, support,
)


def synthetic_bins(n=20):
    dates = pd.bdate_range("2022-11-28", periods=3 * n)
    return pd.DataFrame([
        {"topic": "russia_ukraine", "bin_id": i, "start": str(dates[3*i].date()),
         "end": str(dates[3*i+2].date()), "complete": True, "within_snapshot": True,
         "year_conflict": False, "n": 8, "sources": 4, "irrelevant_share": .25,
         "expected_ids": ["id-" + str(i)], "text_identities": ["headline-" + str(i)],
         **{name: float(c == "B") for name, c in zip(SHARES, CLASSES)}} for i in range(n)
    ])


class NarrativeTrajectoryTests(unittest.TestCase):
    def test_calendar_bins_nonoverlapping_next_session_mapping(self):
        sessions = pd.bdate_range("2024-01-01", periods=9)
        frame = pd.DataFrame({"published_utc": ["2024-01-03T23:59:59Z", "2024-01-04", "2024-01-06",
                                                "2023-12-31", "2024-02-01"]})
        work = assign_bins(frame, sessions)
        self.assertEqual(work.bin_id.tolist(), [0, 1, 1])
        self.assertEqual(work.mapped_session.tolist(), ["2024-01-03", "2024-01-04", "2024-01-08"])
        self.assertFalse(work.index.duplicated().any())

    def test_missing_and_sparse_bins_never_filled_or_skipped(self):
        bins = synthetic_bins(10)
        bins.loc[4, "complete"] = False
        bins.loc[7, "n"] = 0
        triples = make_triplets(bins)
        self.assertFalse(triples.bin_id.isin([3, 4, 5, 6, 7, 8]).any())
        self.assertTrue((triples.target_bin - triples.bin_id).eq(1).all())
        self.assertTrue((triples.bin_id - triples.previous_bin).eq(1).all())

    def test_long_calendar_gap_rejected_even_with_adjacent_bin_ids(self):
        bins = synthetic_bins(3)
        bins.loc[2, "end"] = "2023-07-01"
        self.assertTrue(make_triplets(bins).empty)

    def test_completeness_uses_unlabeled_corpus_ids_not_available_features(self):
        sessions = pd.bdate_range("2024-01-01", periods=6)
        corpus = pd.DataFrame({"selective_route": ["auto_accept"] * 2,
                               "selective_primary_topic": ["russia_ukraine"] * 2,
                               "published_utc": ["2024-01-01"] * 2, "source": ["a", "b"],
                               "duplicate_group_id": ["saved", "missing"], "headline": ["Talks", "Attacks"]})
        features = pd.DataFrame({"selective_primary_topic": ["russia_ukraine"],
                                 "published_utc": ["2024-01-01"], "news_session": ["2024-01-01"],
                                 "clean_text": ["Talks"], "market_relevance": ["R"],
                                 "equity_sentiment": ["U"], "source": ["a"]})
        bins, membership, _ = build_bins(corpus, pd.DataFrame({"sample_id": ["saved"]}), features, sessions)
        first = bins.loc[bins.topic.eq("russia_ukraine") & bins.bin_id.eq(0)].iloc[0]
        self.assertFalse(first.complete)
        self.assertEqual(first.missing_ids, ["missing"])
        self.assertEqual(first.expected_source_ids, 2)
        self.assertEqual(first.p_U, 1)
        self.assertEqual(first.p_C, 0)
        self.assertEqual(int(membership.labeled.sum()), 1)
        empty = bins.loc[bins.topic.eq("iran_israel")].iloc[0]
        self.assertFalse(empty.complete)
        self.assertTrue(pd.isna(empty.p_C))

    def test_coverage_year_and_snapshot_gates(self):
        bins = synthetic_bins(5)
        bins.loc[0, "year_conflict"] = True
        bins.loc[1, "within_snapshot"] = False
        bins.loc[2, "sources"] = 2
        bins.loc[3, "n"] = 4
        self.assertEqual(eligible_bins(bins).tolist(), [False, False, False, False, True])

    def test_purge_disjoint_dates_ids_and_headlines(self):
        bins = synthetic_bins()
        triples = make_triplets(bins)
        split, boundary = chronological_split(triples, bins)
        self.assertEqual(int(split.split.eq("boundary_purge").sum()), 2)
        assert_split_disjoint(split)
        train = split.loc[split.split.eq("train")]
        evaluation = split.loc[split.split.eq("evaluation")]
        self.assertLess(train.target_bin.max(), evaluation.previous_bin.min())
        self.assertTrue(evaluation.previous_bin.ge(boundary).all())
        damaged = split.copy()
        damaged.at[train.index[0], "footprint_ids"] = evaluation.iloc[0].footprint_ids
        with self.assertRaises(AssertionError):
            assert_split_disjoint(damaged)

    def test_identity_purge_removes_recurring_text_and_expected_ids(self):
        bins = synthetic_bins()
        boundary = int(bins.loc[bins.start.ge(CONFIG["split_date"]), "bin_id"].min())
        bins.at[1, "text_identities"] = ["repeated title"]
        bins.at[boundary + 1, "text_identities"] = ["repeated title"]
        split, _ = chronological_split(make_triplets(bins), bins)
        self.assertGreater(int(split.split.eq("identity_purge").sum()), 0)
        assert_split_disjoint(split)

    def test_no_target_or_previous_future_lookahead_in_features(self):
        bins = synthetic_bins()
        frame = make_triplets(bins)
        before = feature_matrix(frame, True)
        frame[["target_" + x for x in SHARES]] = 999
        np.testing.assert_array_equal(before, feature_matrix(frame, True))
        changed = bins.copy()
        changed.loc[6, "p_B"], changed.loc[6, "p_D"] = .2, .8
        after = make_triplets(changed)
        np.testing.assert_array_equal(feature_matrix(frame.loc[frame.bin_id.eq(5)], True),
                                      feature_matrix(after.loc[after.bin_id.eq(5)], True))
        current = after.loc[after.bin_id.eq(6)].iloc[0]
        self.assertAlmostEqual(current.delta_p_D, .8)

    def test_train_only_scaling_and_constant_absent_classes(self):
        frame = make_triplets(synthetic_bins())
        train, evaluation = frame.iloc[:5].copy(), frame.iloc[-4:].copy()
        evaluation["log_n"] = 10000
        for changes in (False, True):
            pred, fit = fitted_predictions(train, evaluation, changes)
            np.testing.assert_allclose(fit["scaler_mean"], feature_matrix(train, changes).mean(axis=0))
            np.testing.assert_allclose(pred.sum(axis=1), 1)
            np.testing.assert_allclose(pred[:, CLASSES.index("B")], 1)
            self.assertTrue(np.isfinite(pred).all())

    def test_simplex_projection(self):
        prediction = project_simplex([[2, -1, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0]])
        np.testing.assert_allclose(prediction.sum(axis=1), 1)
        self.assertTrue((prediction >= 0).all())
        np.testing.assert_allclose(prediction[1], np.ones(6) / 6)

    def test_sparse_support_stops_fit(self):
        split, _ = chronological_split(make_triplets(synthetic_bins()), synthetic_bins())
        self.assertFalse(can_fit(support(split)["pooled"]))
        empty, _ = chronological_split(make_triplets(synthetic_bins(1)), synthetic_bins())
        self.assertFalse(can_fit(support(empty)["pooled"]))

    def test_refuse_version_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "version"
            reserve_output(path)
            with self.assertRaises(FileExistsError):
                reserve_output(path)

    def test_unresolved_is_not_neutral_in_resolved_mean(self):
        self.assertIsNone(resolved_conditional_mean([0, 0, 0, 0, 0, 1]))
        self.assertEqual(resolved_conditional_mean([0, 0, .2, 0, 0, .8]), 0)
        self.assertEqual(resolved_conditional_mean([0, 0, .9, 0, 0, .1]), 0)
        self.assertEqual(resolved_conditional_mean([0, .2, .2, 0, 0, .6]),
                         resolved_conditional_mean([0, .4, .4, 0, 0, .2]))

    def test_block_check_preserves_topics_at_origin_and_is_reproducible(self):
        predictions = pd.DataFrame({"bin_id": [0, 0, 1, 11],
                                    "loss_fitted_current": [0, 0, 0, 0],
                                    "loss_current_plus_change": [.1, .2, .3, -.2]})
        first = calendar_block_check(predictions, draws=100)
        self.assertEqual(first, calendar_block_check(predictions, draws=100))
        self.assertEqual(first["nonempty_blocks"], 2)
        self.assertEqual(first["blocks"][0]["count"], 3)
        self.assertAlmostEqual(first["delta_mse"], .1)
        self.assertEqual(first["blocks_change_worse"], 1)
        self.assertEqual(first["blocks_change_better"], 1)


if __name__ == "__main__":
    unittest.main()

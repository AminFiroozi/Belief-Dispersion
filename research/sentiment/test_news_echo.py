import argparse
import itertools
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from research.sentiment.probe_news_echo import (
    BLIND, build_graph, checked_hash, cluster_views, guard_reason, normalize,
    partition, resolved, run, sha256, weighted_masses,
)
from research.sentiment.provenance import recorded_version, resolve_recorded

ARTIFACTS = Path(__file__).parent / "artifacts/news_echo_v1"


def blind_frame(texts, hours=None, topics=None):
    hours = hours if hours is not None else list(range(len(texts)))
    return pd.DataFrame({"node_id": ["node-%02d" % i for i in range(len(texts))],
                         "headline": texts,
                         "published_utc": [pd.Timestamp("2024-01-01", tz="UTC") + pd.Timedelta(hours=h) for h in hours],
                         "selective_primary_topic": topics if topics is not None else ["iran_israel"] * len(texts)})


class NewsEchoTests(unittest.TestCase):
    def test_exact_metadata_normalization_preserves_substance(self):
        self.assertEqual(normalize("  Talks &amp; missiles (Published 2024) "), "talks & missiles")
        self.assertNotEqual(normalize("Troops withdraw"), normalize("Troops do not withdraw"))

    def test_temporal_chain_does_not_bridge(self):
        frame = blind_frame(["Talks resume"] * 3, [0, 60, 120])
        assignments, _, _ = cluster_views(frame)
        for view in ("exact", "near_primary_092", "near_sensitivity_096"):
            self.assertEqual(assignments[view].nunique(), 2)
            self.assertEqual(assignments[view].iloc[0], assignments[view].iloc[1])
            self.assertNotEqual(assignments[view].iloc[0], assignments[view].iloc[2])

    def test_exact_72_hour_boundary_and_topic_separation(self):
        frame = blind_frame(["Talks resume"] * 4, [0, 72, 72.001, 0],
                            ["iran_israel"] * 3 + ["russia_ukraine"])
        assignments, _, _ = cluster_views(frame)
        self.assertEqual(assignments.exact.iloc[0], assignments.exact.iloc[1])
        self.assertEqual(assignments.exact.nunique(), 3)

    def test_complete_link_rejects_similarity_chain_and_respects_sensitivity(self):
        work = blind_frame(["headline one", "headline two", "headline three"])
        work["normalized_text"] = work.headline
        graph = {(0, 1): 0.94, (1, 2): 0.99}
        primary = partition(work, graph, 0.92)
        self.assertEqual(primary.cluster_id.nunique(), 2)
        self.assertEqual(primary.cluster_id.iloc[0], primary.cluster_id.iloc[1])
        self.assertNotEqual(primary.cluster_id.iloc[0], primary.cluster_id.iloc[2])
        self.assertEqual(partition(work, graph, 0.96).cluster_id.nunique(), 2)

    def test_unrelated_generic_overlap_is_not_a_near_copy(self):
        frame = blind_frame(["Latest news update on the situation in Russia",
                             "Latest news update on the situation in Israel",
                             "Israel Iran war: what we know today",
                             "Israel Iran war: what we expect tomorrow"])
        result, _, _ = cluster_views(frame)
        self.assertEqual(result.near_primary_092.nunique(), 4)

    def test_numeric_and_negation_guards(self):
        self.assertEqual(guard_reason("forces report 3 missiles destroyed near the commercial oil shipping tanker",
                                      "forces report 5 missiles destroyed near the commercial oil shipping tanker"), "different_numbers")
        self.assertEqual(guard_reason("officials say the iran nuclear talks will resume",
                                      "officials say the iran nuclear talks will not resume"), "different_negation")

    def test_high_similarity_nonexact_pair_is_detected(self):
        first = "Iran nuclear talks resume as diplomats meet in Vienna to discuss sanctions relief and a final agreement"
        frame = blind_frame([first, first + " today"] + [
            "Shipping companies suspend operations after tanker missile attack",
            "New elections begin as voters debate economic policy"])
        result, diag, _ = cluster_views(frame)
        self.assertEqual(result.near_primary_092.iloc[0], result.near_primary_092.iloc[1])
        self.assertGreater(diag["accepted_nonexact_edges_at_092"], 0)

    def test_order_determinism_and_label_blind_interface(self):
        frame = blind_frame(["Talks resume", "Talks resume (Published 2024)", "Unrelated item"])
        first = cluster_views(frame)[0].set_index("node_id").sort_index()
        second = cluster_views(frame.sample(frac=1, random_state=4))[0].set_index("node_id").sort_index()
        pd.testing.assert_frame_equal(first, second)
        with self.assertRaises(ValueError):
            build_graph(frame.assign(equity_sentiment="B"))
        self.assertEqual(set(frame.columns), set(BLIND))

    def test_weights_preserve_mixed_labels_and_exclude_irrelevant_unresolved(self):
        frame = pd.DataFrame({"headline_usable": ["Y"] * 6 + ["N"],
                              "market_relevance": ["R", "R", "R", "I", "R", "R", "R"],
                              "equity_sentiment": ["B", "D", "C", "C", "U", "B", "B"],
                              "cluster": ["mixed", "mixed", "other", "mixed", "mixed", "third", "mixed"]})
        before = frame.copy(deep=True)
        result = weighted_masses(frame, "cluster")
        self.assertEqual(len(resolved(frame)), 4)
        self.assertEqual(result["total_weight"], 3)
        self.assertAlmostEqual(result["p_B"], 0.5)
        self.assertAlmostEqual(result["p_D"], 1 / 6)
        self.assertAlmostEqual(result["p_C"], 1 / 3)
        self.assertAlmostEqual(result["mean"], -1 / 6)
        self.assertAlmostEqual(result["polarization"], 1 / 3)
        pd.testing.assert_frame_equal(frame, before)

    def test_window_local_weights_ignore_absent_cluster_members(self):
        frame = pd.DataFrame({"headline_usable": ["Y"] * 2, "market_relevance": ["R"] * 2,
                              "equity_sentiment": ["B", "D"], "cluster": ["x", "y"]})
        result = weighted_masses(frame.iloc[:1], "cluster")
        self.assertEqual(result["total_weight"], 1)
        self.assertEqual(result["p_B"], 1)

    def test_hash_failure_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            file = path / "input"
            file.write_bytes(b"abc")
            checks = []
            checked_hash(file, sha256(file), checks, "test")
            with self.assertRaises(ValueError):
                checked_hash(file, "0" * 64, checks, "test")
            with self.assertRaises(FileExistsError):
                run(argparse.Namespace(output=path))
            self.assertEqual(file.read_bytes(), b"abc")

    def test_empty_titles_do_not_merge(self):
        result, _, _ = cluster_views(blind_frame(["", "", "actual text"]))
        self.assertEqual(result.exact.nunique(), 3)


@unittest.skipUnless((ARTIFACTS / "summary.json").exists(), "run the probe first for artifact integration checks")
class NewsEchoArtifactTests(unittest.TestCase):
    def test_every_realized_cluster_has_no_temporal_or_similarity_bridge(self):
        for scope in ("representative", "record"):
            frame = pd.read_parquet(ARTIFACTS / (scope + "_clusters.parquet"))
            for _, topic in frame.groupby("selective_primary_topic"):
                topic = topic.reset_index(drop=True)
                normalized = topic.headline.map(normalize)
                matrix = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True,
                                         token_pattern=r"(?u)\b\w+\b", stop_words=None).fit_transform(normalized)
                for view, threshold in (("exact", None), ("near_primary_092", 0.92), ("near_sensitivity_096", 0.96)):
                    for _, group in topic.groupby(view):
                        if len(group) < 2:
                            continue
                        dates = pd.to_datetime(group.published_utc, utc=True)
                        self.assertLessEqual((dates.max() - dates.min()).total_seconds(), 72 * 3600)
                        for i, j in itertools.combinations(group.index, 2):
                            if normalized[i] == normalized[j]:
                                continue
                            self.assertIsNotNone(threshold)
                            self.assertIsNone(guard_reason(normalized[i], normalized[j]))
                            self.assertGreaterEqual(float((matrix[i] @ matrix[j].T)[0, 0]) + 1e-12, threshold)

    def test_resolved_weight_totals_and_raw_exposure_are_reconstructible(self):
        members = pd.read_parquet(ARTIFACTS / "original_window_members.parquet")
        weights = pd.read_parquet(ARTIFACTS / "resolved_window_weights.parquet")
        comparison = pd.read_parquet(ARTIFACTS / "window_comparisons.parquet")
        keys = ["window_end", "selective_primary_topic"]
        rated = resolved(members)
        self.assertTrue(weights.equity_sentiment.isin(list("ABCDE")).all())
        self.assertTrue(np.allclose(weights.groupby(keys + ["view", "cluster_id"]).equal_cluster_weight.sum(), 1))
        raw = (rated.groupby(keys).equity_sentiment.value_counts(normalize=True)
               .unstack(fill_value=0).reindex(columns=list("ABCDE"), fill_value=0))
        n = rated.groupby(keys).size()
        counts = weights.groupby(keys + ["view"]).size()
        for row in comparison.itertuples():
            key = (row.window_end, row.topic_family)
            self.assertEqual(n.loc[key], row.resolved_members)
            self.assertEqual(counts.loc[key + (row.view,)], row.resolved_members)
            for label in "ABCDE":
                self.assertAlmostEqual(raw.loc[key, label], getattr(row, "raw_p_" + label))
        audit = pd.read_parquet(ARTIFACTS / "membership_audit.parquet")
        self.assertTrue(audit.eda_exact_match.all())
        self.assertEqual(len(audit), 1412)
        self.assertEqual(int(audit.year_screened.sum()), 1399)

    def test_recorded_artifacts_and_analysis_inputs_are_unchanged(self):
        artifacts = json.loads((ARTIFACTS / "artifact_sha256.json").read_text())
        for name, expected in artifacts.items():
            self.assertEqual(sha256(ARTIFACTS / name), expected, name)
        inputs = json.loads((ARTIFACTS / "summary.json").read_text())["input_sha256"]
        for path, expected in inputs.items():
            # The integration tests were added after the initial analysis run.
            live = resolve_recorded(path)
            if live.resolve() == Path(__file__).resolve():
                continue
            self.assertEqual(sha256(recorded_version(live, expected)), expected, path)


if __name__ == "__main__":
    unittest.main()

import copy
import unittest

import pandas as pd

from research.sentiment.analyze_neutral_windows import (
    join_readings, max_unresolved_pair, overlap_groups, tag_summary, validate_annotations,
    validate_window_readings, window_profiles,
)
from research.sentiment.probe_neutral_windows import build_census
from research.sentiment.test_neutral_windows import members, selected


def annotations(packet):
    return [{"record_id": row["record_id"], "tags": ["description_or_analysis"],
             "evidence": [row["headline"]], "note": "A synthetic descriptive example."}
            for row in packet]


class NeutralReadingTests(unittest.TestCase):
    def setUp(self):
        self.summaries, self.packets, self.keys, self.unique = build_census(selected(), members())
        self.annotations = annotations(self.unique)

    def test_exact_coverage_and_verbatim_evidence(self):
        validate_annotations(self.annotations, self.unique)
        for mutation in ("missing", "duplicate", "quote", "tag", "source"):
            value = copy.deepcopy(self.annotations)
            if mutation == "missing":
                value.pop()
            elif mutation == "duplicate":
                value[0] = value[1]
            elif mutation == "quote":
                value[0]["evidence"] = ["invented evidence"]
            elif mutation == "tag":
                value[0]["tags"] = ["validated_bearish"]
            else:
                value[0]["source"] = "masked"
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                validate_annotations(value, self.unique)

    def test_annotations_cannot_have_scalar_tags_or_quotes(self):
        for field, value in (("tags", "description_or_analysis"), ("evidence", "Text")):
            annotated = copy.deepcopy(self.annotations)
            annotated[0][field] = value
            with self.assertRaises(ValueError):
                validate_annotations(annotated, self.unique)

    def test_join_retains_original_labels_and_excludes_irrelevant(self):
        self.annotations[0]["tags"] = ["threat_or_harm"]
        joined = join_readings(self.annotations, self.keys)
        row = joined.loc[joined.record_id.eq(self.annotations[0]["record_id"])].iloc[0]
        self.assertEqual(row.equity_sentiment, "C")
        self.assertTrue(row.tag_threat_or_harm)
        bad = copy.deepcopy(self.keys)
        bad[0]["market_relevance"] = "I"
        with self.assertRaises(ValueError):
            join_readings(self.annotations, bad)

    def test_risk_in_directional_minority_is_not_counted_as_c_risk(self):
        directional = next(x for x in self.keys if x["equity_sentiment"] == "B")
        next(x for x in self.annotations if x["record_id"] == directional["record_id"])["tags"] = ["threat_or_harm"]
        joined = join_readings(self.annotations, self.keys)
        profiles = window_profiles(self.summaries, self.keys, joined)
        self.assertEqual(profiles[0]["threat_or_harm_all_records"], 1)
        self.assertEqual(profiles[0]["threat_or_harm_C_records"], 0)
        self.assertEqual(profiles[0]["C_records"], 4)

    def test_unresolved_share_is_separate_from_conditional_c(self):
        joined = join_readings(self.annotations, self.keys)
        profile = window_profiles(self.summaries, self.keys, joined)[0]
        self.assertEqual(profile["p_C"], .8)
        self.assertAlmostEqual(profile["p_C_among_all_relevant"], 4 / 6)
        self.assertAlmostEqual(profile["unresolved_share_relevant"], 1 / 6)
        self.assertEqual(joined.label_group.value_counts().to_dict(), {"C": 4, "directional_A_B_D_E": 1, "U": 1})

    def test_repeated_window_appearances_are_one_unique_reading(self):
        other = copy.deepcopy(self.keys)
        for row in other:
            row["window_id"] = "other"
        joined = join_readings(self.annotations, self.keys + other)
        self.assertEqual(len(joined), 6)
        joined["topic"] = "iran_israel"
        counts = tag_summary(joined)
        self.assertEqual(sum(r["unique_records"] for r in counts if r["scope"] == "all_unique_records"), 6)

    def test_overlapping_components_are_transitive_not_independent_counts(self):
        summaries = [{"window_id": "a", "sample_ids": ["1"]},
                     {"window_id": "b", "sample_ids": ["1", "2"]},
                     {"window_id": "c", "sample_ids": ["2"]},
                     {"window_id": "d", "sample_ids": ["3"]}]
        self.assertEqual(overlap_groups(summaries), [["a", "b", "c"], ["d"]])

    def test_window_overview_requires_real_member_ids_and_limits(self):
        rows = [{"window_id": self.packets[0]["window_id"],
                 "headline_ids": [self.unique[0]["record_id"]],
                 "reading": "Descriptive content.", "text_limit": "No market conclusion."}]
        validate_window_readings(rows, self.packets)
        rows[0]["headline_ids"] = ["invented"]
        with self.assertRaises(ValueError):
            validate_window_readings(rows, self.packets)

    def test_matched_pair_selection_uses_only_declared_unresolved_gap(self):
        profiles = [{"window_id": "a", "unresolved_share_relevant": 0},
                    {"window_id": "b", "unresolved_share_relevant": .2},
                    {"window_id": "c", "unresolved_share_relevant": .7}]
        pair = max_unresolved_pair(profiles, [{"first": "a", "second": "b"}, {"first": "b", "second": "c"}])
        self.assertAlmostEqual(pair[0], .5)
        self.assertEqual(pair[1:3], ("b", "c"))
        self.assertIsNone(max_unresolved_pair(profiles, []))


if __name__ == "__main__":
    unittest.main()

import unittest

import numpy as np
import pandas as pd

from research.sentiment.explore_news_language import (
    clean_text, component_variance, fit_text_components, json_scalar, lexical_contrast,
    normalized_repeat_diagnostics, rating_group,
)


class NewsLanguageTests(unittest.TestCase):
    def test_metadata_is_removed_but_headline_content_is_preserved(self):
        self.assertEqual(clean_text("  Talks &amp; missiles (Published 2024)  "), "Talks & missiles")

    def test_timestamps_and_numpy_counts_have_explicit_json_types(self):
        self.assertEqual(json_scalar(pd.Timestamp("2024-01-01", tz="UTC")), "2024-01-01T00:00:00+00:00")
        self.assertEqual(json_scalar(np.int64(5)), 5)
        with self.assertRaises(TypeError):
            json_scalar(object())

    def test_irrelevant_c_is_not_substantive_neutrality(self):
        frame = pd.DataFrame({
            "headline_usable": ["Y", "Y", "Y", "N"],
            "market_relevance": ["I", "R", "R", ""],
            "equity_sentiment": ["C", "C", "U", ""],
        })
        self.assertEqual(rating_group(frame).tolist(), ["irrelevant_C", "relevant_C", "unresolved_U", "unusable"])

    def test_normalized_repeats_measure_boundaries_not_necessarily_opposite_directions(self):
        frame = pd.DataFrame({
            "sample_id": ["id-1", "id-2"], "selective_primary_topic": ["iran_israel"] * 2,
            "headline": ["Talks resume", "Talks resume (Published 2024)"],
            "clean_text": ["Talks resume"] * 2, "source": ["Outlet"] * 2,
            "published_utc": ["2024-01-02T08:00:00Z", "2024-01-02T10:00:00Z"],
            "equity_sentiment": ["C", "D"], "market_relevance": ["R", "R"],
        })
        result = normalized_repeat_diagnostics(frame)
        self.assertEqual(result["repeated_groups"], 1)
        self.assertEqual(result["near_date_single_source_sentiment_disagreements"], 1)
        self.assertEqual(result["opposite_direction_groups"], 0)

    def test_lexical_profile_counts_documents_not_word_repetitions(self):
        result = lexical_contrast(
            ["peace peace peace", "peace talks", "peace treaty", "attack rockets", "attack missiles", "attack ships"],
            [True, True, True, False, False, False], [False, False, False, True, True, True], min_df=1,
        )
        peace = next(row for row in result if row["term"] == "peace")
        self.assertEqual(peace["foreground_count"], 3)
        self.assertEqual(peace["background_count"], 0)

    def test_text_components_are_deterministic_without_labels(self):
        texts = ["missile attack naval ship", "missile attack cargo ship", "missile ship attack",
                 "peace talks negotiation", "peace talks treaty", "negotiation peace treaty"]
        first = fit_text_components(texts, n_components=2, min_df=1)
        second = fit_text_components(texts, n_components=2, min_df=1)
        np.testing.assert_array_equal(first[1], second[1])
        self.assertEqual(first[4], second[4])

    def test_component_variance_is_descriptive_and_handles_constant_scores(self):
        frame = pd.DataFrame({"equity_sentiment": ["B", "B", "D", "D"], "text_component": [0, 0, 1, 1]})
        self.assertAlmostEqual(component_variance(frame), 1)
        frame["equity_sentiment"] = "C"
        self.assertIsNone(component_variance(frame))


if __name__ == "__main__":
    unittest.main()

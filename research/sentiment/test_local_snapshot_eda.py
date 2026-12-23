import unittest

import numpy as np
import pandas as pd

from research.sentiment.explore_local_snapshot import (
    deletion_fragility, temporal_components, variance_components,
)


class MeasurementDecompositionTests(unittest.TestCase):
    def test_pure_tone_shift_has_between_session_variance(self):
        group = pd.DataFrame({
            "equity_sentiment": ["B", "B", "D", "D"],
            "news_session": ["2021-04-21"] * 2 + ["2021-04-22"] * 2,
        })
        result = temporal_components(group)
        self.assertAlmostEqual(result["between_session_variance"], 0.25)
        self.assertAlmostEqual(result["within_session_variance"], 0)
        self.assertFalse(result["any_session_has_both_directional_sides"])

    def test_simultaneous_opposing_labels_have_within_session_variance(self):
        group = pd.DataFrame({
            "equity_sentiment": ["B", "D", "B", "D"],
            "news_session": ["2021-04-21"] * 2 + ["2021-04-22"] * 2,
        })
        result = temporal_components(group)
        self.assertAlmostEqual(result["within_session_variance"], 0.25)
        self.assertAlmostEqual(result["between_session_variance"], 0)
        self.assertTrue(result["any_session_has_two_sided_shares"])

    def test_singleton_sources_make_between_source_fraction_mechanical(self):
        result = variance_components(pd.DataFrame({
            "source": ["one", "two", "three", "four"],
            "equity_sentiment": ["B", "D", "B", "D"],
        }))
        self.assertTrue(np.isclose(result["between_source_fraction"], 1))
        self.assertTrue(np.isclose(result["singleton_headline_fraction"], 1))

    def test_one_headline_can_cross_consensus_threshold(self):
        changes, probability = deletion_fragility(pd.Series({
            "resolved_count": 5, "regime": "negative_consensus",
            "n_A": 0, "n_B": 4, "n_C": 1, "n_D": 0, "n_E": 0,
        }))
        self.assertTrue(changes)
        self.assertAlmostEqual(probability, 0.8)


if __name__ == "__main__":
    unittest.main()

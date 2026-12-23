import unittest

import numpy as np
import pandas as pd

from research.sentiment.run_local_snapshot_experiments import (
    BASE, attach_market, design, train_test_masks,
)


class LocalExperimentTimingTests(unittest.TestCase):
    def test_forecast_controls_stop_before_first_target_return(self):
        dates = pd.bdate_range("2020-01-01", periods=40)
        returns = np.linspace(0.001, 0.02, len(dates))
        market = pd.DataFrame({
            "Date": dates, "SPX": 100 * np.exp(np.cumsum(returns)),
            "VIX": np.arange(len(dates), dtype=float) + 10,
            "Volume": np.arange(len(dates), dtype=float) + 1000,
        })
        features = pd.DataFrame({
            "window_end": [dates[25]], "lookback": [3],
            "mean_score": [0.0], "headline_count_deduped": [10],
            "resolved_count": [8], "resolved_source_count": [4],
        })
        row = attach_market(features, market).iloc[0]
        self.assertEqual(row.VIX, market.loc[26, "VIX"])
        self.assertAlmostEqual(row.past_rv5, np.sqrt(np.square(returns[22:27]).sum()))
        self.assertAlmostEqual(row.future_rv5, np.sqrt(np.square(returns[27:32]).sum()))
        self.assertEqual(row.feature_start_index, 23)
        self.assertEqual(row.target_end_index, 31)

    def test_training_targets_end_before_test_news_window(self):
        frame = pd.DataFrame({
            "window_end": pd.bdate_range("2021-12-01", periods=40),
            "session_index": np.arange(40),
        })
        frame["feature_start_index"] = frame.session_index - 2
        frame["target_end_index"] = frame.session_index + 6
        train, test = train_test_masks(frame, pd.Timestamp("2022-01-01"))
        self.assertTrue(train.any())
        self.assertTrue(test.any())
        self.assertLess(
            frame.loc[train, "target_end_index"].max(),
            frame.loc[test, "feature_start_index"].min(),
        )

    def test_scaling_uses_training_only_and_mean_is_forced(self):
        train = pd.DataFrame({col: [0.0, 2.0] for col in BASE + ["polarization"]})
        train["topic_family"] = "russia_ukraine"
        test = pd.DataFrame({col: [100.0] for col in BASE + ["polarization"]})
        test["topic_family"] = "russia_ukraine"
        matrix, _ = design(test, ["polarization"], reference=train)
        self.assertEqual(matrix.polarization.iloc[0], 99)
        self.assertIn("mean_score", matrix)
        self.assertIn("mean_squared", matrix)


if __name__ == "__main__":
    unittest.main()

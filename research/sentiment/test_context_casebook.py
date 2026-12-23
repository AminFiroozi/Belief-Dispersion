import unittest

import numpy as np
import pandas as pd

from research.sentiment.prepare_context_casebook import context_for_window, stored_after_close


class ContextClockTests(unittest.TestCase):
    def frame(self):
        return pd.DataFrame({
            "Date": pd.bdate_range("2024-01-01", periods=45),
            "SPX": 100 * 1.01 ** np.arange(45),
            "VIX": np.arange(45) + 10.0, "Volume": np.arange(45) + 1000,
        })

    def test_preceding_and_subsequent_clocks_are_separate(self):
        market = self.frame()
        summary, trace = context_for_window(market, market.Date.iloc[30])
        self.assertEqual(summary["pre_window_close_date"], market.Date.iloc[27].date().isoformat())
        self.assertEqual(summary["window_start"], market.Date.iloc[28].date().isoformat())
        self.assertAlmostEqual(summary["pre_return20_pct"], 100 * (1.01 ** 20 - 1))
        self.assertAlmostEqual(summary["window_return_pct"], 100 * (1.01 ** 3 - 1))
        self.assertAlmostEqual(summary["next5_return_pct"], 100 * (1.01 ** 5 - 1))
        self.assertAlmostEqual(summary["vix_window_change_points"], 3)
        self.assertEqual(trace.phase.eq("news_window").sum(), 3)

    def test_future_changes_do_not_change_preceding_or_window_values(self):
        market = self.frame()
        first, _ = context_for_window(market, market.Date.iloc[30])
        market.loc[31:, "SPX"] *= 2
        second, _ = context_for_window(market, market.Date.iloc[30])
        for key in ("pre_return5_pct", "pre_return20_pct", "pre_rv20_annualized_pct", "window_return_pct"):
            self.assertEqual(first[key], second[key])
        self.assertNotEqual(first["next5_return_pct"], second["next5_return_pct"])

    def test_zero_volume_is_missing_not_calm_trading(self):
        market = self.frame()
        market.loc[26, "Volume"] = 0
        summary, _ = context_for_window(market, market.Date.iloc[30])
        self.assertIsNone(summary["window_volume_to_pre20_mean"])
        self.assertFalse(summary["volume_valid_positive_values"])

    def test_only_precise_same_local_day_timestamps_can_flag_after_close(self):
        row = {"published_utc": "2024-08-28T20:41:44Z", "timestamp_precision": "timestamp", "news_session": "2024-08-28"}
        self.assertTrue(stored_after_close(row))
        row["timestamp_precision"] = "date"
        self.assertIsNone(stored_after_close(row))
        row.update(timestamp_precision="timestamp", news_session="2024-08-29")
        self.assertFalse(stored_after_close(row))


if __name__ == "__main__":
    unittest.main()

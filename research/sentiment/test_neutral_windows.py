import unittest

import pandas as pd

from research.sentiment.probe_neutral_windows import (
    build_census, exact_pairs, make_casebook, select_windows, window_id,
)


def members(end="2024-01-03", prefix="x"):
    labels = ["C"] * 4 + ["B", "U", "C"]
    relevance = ["R"] * 6 + ["I"]
    return pd.DataFrame([
        {"window_end": end, "selective_primary_topic": "iran_israel",
         "record_id": f"{prefix}-record-{i}", "sample_id": f"{prefix}-id-{i}",
         "duplicate_group_id": f"{prefix}-id-{i}", "source": f"outlet-{i % 3}",
         "headline": f"Text for record {i}", "news_session": end,
         "equity_sentiment": label, "market_relevance": rel, "headline_usable": "Y"}
        for i, (label, rel) in enumerate(zip(labels, relevance))])


def selected(end="2024-01-03"):
    return pd.DataFrame([{"window_end": end, "topic_family": "iran_israel",
                          "resolved_members": 5, "resolved_sources": 3,
                          "raw_mean": -0.1, "raw_polarization": 0,
                          "raw_p_A": 0, "raw_p_B": .2, "raw_p_C": .8,
                          "raw_p_D": 0, "raw_p_E": 0}])


class NeutralWindowTests(unittest.TestCase):
    def test_selects_existing_exact_screened_threshold_without_duplication(self):
        frame = selected().assign(view="exact", year_screened=True)
        other = frame.assign(view="near_primary_092")
        bad = frame.assign(window_end="2024-01-04", year_screened=False)
        low = frame.assign(window_end="2024-01-05", raw_p_C=.799)
        result = select_windows(pd.concat([frame, other, bad, low]))
        self.assertEqual(len(result), 1)
        with self.assertRaises(ValueError):
            select_windows(pd.concat([frame, frame]))

    def test_denominators_exclude_irrelevant_and_u_from_resolved_shares(self):
        summaries, packet, keys, unique = build_census(selected(), members())
        row = summaries[0]
        self.assertEqual(row["n"], 5)
        self.assertEqual(row["p_C"], .8)
        self.assertEqual(row["unresolved_U"], 1)
        self.assertEqual(row["irrelevant_C"], 1)
        self.assertAlmostEqual(row["unresolved_share_relevant"], 1 / 6)
        self.assertEqual(len(packet[0]["headlines"]), 6)
        self.assertEqual(len(unique), 6)

    def test_packet_hides_labels_sources_dates_and_rationales(self):
        frame = members().assign(reviewer_notes="must not appear")
        _, packet, _, _ = build_census(selected(), frame)
        for headline in packet[0]["headlines"]:
            self.assertEqual(set(headline), {"record_id", "sample_id", "headline", "session_offset"})
        self.assertEqual(set(packet[0]), {"window_id", "topic", "headlines"})

    def test_no_input_mutation_and_deterministic_order(self):
        frame = members()
        original = frame.copy(deep=True)
        first = build_census(selected(), frame)
        second = build_census(selected(), frame.sample(frac=1, random_state=4))
        self.assertEqual(first, second)
        pd.testing.assert_frame_equal(frame, original)

    def test_original_membership_and_gate_must_reconcile(self):
        wrong = selected()
        wrong.loc[0, "raw_p_C"] = .9
        with self.assertRaises(ValueError):
            build_census(wrong, members())
        with self.assertRaises(ValueError):
            build_census(selected(), pd.concat([members(), members().iloc[:1]]))
        with self.assertRaises(ValueError):
            build_census(selected(), members().iloc[1:])

    def test_unique_rows_do_not_count_window_appearances(self):
        first, second = members(), members("2024-01-04")
        census = pd.concat([selected(), selected("2024-01-04")])
        summary, packets, keys, unique = build_census(census, pd.concat([first, second]))
        self.assertEqual(len(summary), 2)
        self.assertEqual(len(unique), 6)
        self.assertEqual(len(keys), 12)
        self.assertFalse(exact_pairs(summary))

    def test_exact_pairs_require_same_shape_count_topic_and_no_shared_ids(self):
        summary, *_ = build_census(
            pd.concat([selected(), selected("2024-01-10")]),
            pd.concat([members(), members("2024-01-10", "y")]))
        pair = exact_pairs(summary)
        self.assertEqual(len(pair), 1)
        summary[1]["topic"] = "russia_ukraine"
        self.assertFalse(exact_pairs(summary))

    def test_casebook_preserves_whole_headlines_and_original_labels(self):
        summaries, packets, keys, _ = build_census(selected(), members())
        text = make_casebook(summaries, packets, keys)
        self.assertIn("pC=0.800", text)
        self.assertIn("[U |", text)
        self.assertIn("Text for record 0", text)
        self.assertEqual(window_id("iran_israel", "2024-01-03"), summaries[0]["window_id"])


if __name__ == "__main__":
    unittest.main()

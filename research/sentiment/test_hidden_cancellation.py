import argparse
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from research.sentiment.probe_hidden_cancellation import (
    CUES, READ_COLUMNS, TOPICS, blind_packet, check_hash, draw_stratified,
    normalized_text, prepare_frame, run_sample, sample_frame, sha256_file, validate_readings,
)


def fixture():
    rows = []
    for topic in TOPICS:
        for year in range(2020, 2025):
            for group, sentiment, relevance in [("relevant_C", "C", "R"), ("adverse", "B", "R"),
                                                 ("favorable", "D", "R"), ("irrelevant_C", "C", "I"),
                                                 ("unresolved_U", "U", "R")]:
                for number in range(12):
                    text = f"Ships resume despite disruption number {number}"
                    rows.append(dict(sample_id=f"{topic}-{year}-{group}-{number}", headline=text,
                                     clean_text=text, source="Outlet", published_utc=f"{year}-03-01T22:00:00Z",
                                     news_session=f"{year}-03-02", timestamp_precision="date_only",
                                     selective_primary_topic=topic, headline_usable="Y", market_relevance=relevance,
                                     equity_sentiment=sentiment, rating_group=group, explicit_year_conflict=False))
    return pd.DataFrame(rows)


class HiddenCancellationTests(unittest.TestCase):
    def test_exact_reproducibility_and_input_order_invariance(self):
        frame = fixture()
        first, strata, _ = sample_frame(frame)
        second, other_strata, _ = sample_frame(frame.sample(frac=1, random_state=7).reset_index(drop=True))
        self.assertEqual(first.sample_id.tolist(), second.sample_id.tolist())
        self.assertEqual(strata, other_strata)
        third, _, _ = sample_frame(frame, seed=7)
        self.assertNotEqual(first.sample_id.tolist(), third.sample_id.tolist())

    def test_topic_direction_quotas_year_balance_and_disjoint_arms(self):
        sample, strata, _ = sample_frame(fixture())
        self.assertEqual(len(sample), 48)
        self.assertEqual(sample.sample_id.nunique(), 48)
        for topic in TOPICS:
            piece = sample.loc[sample.selective_primary_topic.eq(topic)]
            self.assertEqual(piece.arm.value_counts().to_dict(), {
                "random_C": 8, "retrieved_C": 4, "control_adverse": 2, "control_favorable": 2})
        for arm in sample.arm.unique():
            for topic in TOPICS:
                counts = [row["selected_n"] for row in strata if row["arm"] == arm and row["topic"] == topic]
                self.assertLessEqual(max(counts) - min(counts), 1)
        self.assertTrue(sample.loc[sample.arm.eq("retrieved_C"), "retrieval_candidate"].all())

    def test_no_irrelevant_u_unusable_flagged_or_mismatched_c(self):
        frame = fixture()
        bad = frame.head(8).copy()
        bad.sample_id = "bad-" + bad.sample_id
        bad.loc[bad.index[:2], "headline_usable"] = "N"
        bad.loc[bad.index[2:4], "explicit_year_conflict"] = True
        bad.loc[bad.index[4:6], "market_relevance"] = "I"
        bad.loc[bad.index[6:], "equity_sentiment"] = "U"
        sample, _, _ = sample_frame(pd.concat([frame, bad], ignore_index=True))
        self.assertTrue(sample.market_relevance.eq("R").all())
        self.assertTrue(sample.headline_usable.eq("Y").all())
        self.assertFalse(sample.sample_id.str.startswith("bad-").any())
        self.assertFalse(sample.equity_sentiment.eq("U").any())
        self.assertTrue(sample.loc[sample.arm.isin(["random_C", "retrieved_C"]), "equity_sentiment"].eq("C").all())

    def test_normalization_preserves_content_and_raw_metadata(self):
        self.assertEqual(normalized_text("  Talks &amp; missiles (Published 2024)  "), "Talks & missiles")
        self.assertEqual(normalized_text("Ｗａｒ (2024) ends?"), "War (2024) ends?")
        frame = fixture().head(1).copy()
        frame.headline = "  Talks &amp; missiles (Published 2020)  "
        frame.clean_text = frame.headline.map(normalized_text)
        frame.news_session = None
        frame.source = None
        prepared = prepare_frame(frame)
        self.assertEqual(prepared.iloc[0].headline, frame.iloc[0].headline)
        self.assertTrue(prepared.iloc[0].session_missing)
        self.assertTrue(prepared.iloc[0].source_missing)
        frame.published_utc = "2021-01-01"
        self.assertTrue(prepare_frame(frame).empty)

    def test_cues_are_diagnostics_not_claims_and_as_alone_not_retrieved(self):
        frame = fixture().head(4).copy()
        frame.headline = ["War and peace", "Russia as seen from abroad", "Attack but attack again", "Missiles hit as talks begin"]
        frame.clean_text = frame.headline
        prepared = prepare_frame(frame)
        self.assertEqual(prepared.retrieval_candidate.tolist(), [False, False, True, True])
        self.assertNotIn("category", prepared)
        self.assertIn("contrast", CUES)

    def test_blind_packet_is_strict_allowlist_despite_extra_rationales(self):
        frame = fixture()
        frame["reviewer_notes"] = "DO NOT READ"
        frame["market_return"] = 999
        sample, _, _ = sample_frame(frame)
        self.assertNotIn("reviewer_notes", sample)
        self.assertNotIn("reviewer_notes", READ_COLUMNS)
        for row in blind_packet(sample):
            self.assertEqual(set(row), {"sample_id", "headline", "clean_text"})

    def test_exhausted_years_are_skipped_and_insufficient_pools_fail(self):
        frame = prepare_frame(fixture().head(9))
        sample, strata = draw_stratified(frame, 8, "test", TOPICS[0])
        self.assertEqual(len(sample), 8)
        self.assertEqual(sum(row["selected_n"] for row in strata), 8)
        with self.assertRaises(ValueError):
            draw_stratified(frame, 10, "test", TOPICS[0])
        with self.assertRaises(ValueError):
            sample_frame(fixture().loc[lambda f: ~f.selective_primary_topic.eq(TOPICS[0])])

    def test_duplicate_ids_bad_dates_and_changed_clean_text_rejected(self):
        frame = fixture().head(2).copy()
        with self.assertRaises(ValueError):
            prepare_frame(pd.concat([frame, frame]))
        frame.loc[0, "published_utc"] = "not a date"
        with self.assertRaises(ValueError):
            prepare_frame(frame)
        frame = fixture().head(2).copy()
        frame.loc[0, "clean_text"] = "changed"
        with self.assertRaises(ValueError):
            prepare_frame(frame)

    def test_hash_and_output_overwrite_guards(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            path.touch()
            self.assertEqual(check_hash(path, sha256_file(path)), sha256_file(path))
            with self.assertRaises(ValueError):
                check_hash(path, "0" * 64)
            with self.assertRaises(FileExistsError):
                run_sample(argparse.Namespace(output=Path(directory)))

    def test_annotations_require_verbatim_evidence_complete_coverage_and_status(self):
        packet = [{"sample_id": "id", "clean_text": "Ships burn but rescue begins"}]
        annotation = dict(sample_id="id", status="EXPLORATORY", annotator="agent", category="two_explicit_channels",
                          evidence=["Ships burn", "rescue begins"], reading="Two developments, not calibrated sentiment.",
                          caveat="Does not establish offsetting SPY effects.", attribution_note="Unattributed.", packaging=False)
        validate_readings([annotation], packet)
        for update in [{"evidence": ["Ships burn", "peace achieved"]}, {"status": "HUMAN"},
                       {"evidence": ["Ships burn", "Ships burn"]}, {"arm": "random_C"}]:
            with self.assertRaises(ValueError):
                validate_readings([{**annotation, **update}], packet)
        with self.assertRaises(ValueError):
            validate_readings([], packet)


if __name__ == "__main__":
    unittest.main()

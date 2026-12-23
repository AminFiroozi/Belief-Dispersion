import json
import unittest

from research.sentiment.controlled_headline_benchmark import CASES, mask_cases
from research.sentiment.controlled_headline_shortcuts import shortcut_scores, word_bag


class ShortcutAuditTests(unittest.TestCase):
    def test_bag_ignores_case_order_punctuation_not_counts_or_negation(self):
        self.assertEqual(word_bag("Port opens; attack ends."), word_bag("Attack ends; port opens"))
        self.assertNotEqual(word_bag("Port opens"), word_bag("Port does not open"))
        self.assertNotEqual(word_bag("12 sailors freed"), word_bag("20 sailors freed"))

    def test_order_insensitivity_is_not_general_semantic_equivalence(self):
        self.assertEqual(word_bag("Country A attacks Country B"), word_bag("Country B attacks Country A"))

    def test_fixed_pilot_exposes_shortcut_not_model_understanding(self):
        packet, key = mask_cases(json.loads(CASES.read_text()))
        score, rows = shortcut_scores(packet, key)
        self.assertEqual(score["word_bag_matches"], 20)
        self.assertEqual(score["always_different_matches"], 16)
        self.assertEqual(score["same_explicit_information_recall"], .5)
        self.assertEqual(score["different_explicit_information_recall"], 1)
        self.assertEqual(len(rows), 24)

    def test_mismatched_and_duplicate_ids_rejected(self):
        packet, key = mask_cases(json.loads(CASES.read_text()))
        for bad in (packet[:-1], [packet[1], *packet[1:]]):
            with self.assertRaises(ValueError):
                shortcut_scores(bad, key)


if __name__ == "__main__":
    unittest.main()

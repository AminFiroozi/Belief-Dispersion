import unittest

from research.sentiment.probe_packaging_invariance import summarize_packaging


class PackagingInvarianceTests(unittest.TestCase):
    def test_same_claims_can_have_different_headline_variance(self):
        separate = summarize_packaging([[-0.5], [0.5]])
        combined = summarize_packaging([[-0.5, 0.5]])
        self.assertEqual(separate["equal_article_mean"], combined["equal_article_mean"])
        self.assertEqual(separate["equal_article_variance"], 0.25)
        self.assertEqual(combined["equal_article_variance"], 0)
        self.assertEqual(separate["total_synthetic_claim_variance"], combined["total_synthetic_claim_variance"])

    def test_unequal_packaging_can_also_change_equal_headline_mean(self):
        separate = summarize_packaging([[-0.5], [0.5], [0.5]])
        combined = summarize_packaging([[-0.5], [0.5, 0.5]])
        self.assertNotEqual(separate["equal_article_mean"], combined["equal_article_mean"])
        self.assertAlmostEqual(separate["claim_weighted_mean"], combined["claim_weighted_mean"])

    def test_decomposition_recovers_variation_hidden_within_articles(self):
        result = summarize_packaging([[-1, 0, 0.5], [0.5, 1]])
        self.assertAlmostEqual(result["total_synthetic_claim_variance"],
                               result["claim_weighted_between_article_variance"] +
                               result["claim_weighted_within_article_variance"])

    def test_order_does_not_change_results(self):
        first = summarize_packaging([[-0.5, 0.5], [1]])
        second = summarize_packaging([[1], [0.5, -0.5]])
        for field in ("equal_article_mean", "equal_article_variance", "total_synthetic_claim_variance"):
            self.assertEqual(first[field], second[field])

    def test_empty_and_nonfinite_claims_are_rejected(self):
        for groups in ([], [[]], [[float("nan")]], [[float("inf")]]):
            with self.assertRaises(ValueError):
                summarize_packaging(groups)


if __name__ == "__main__":
    unittest.main()

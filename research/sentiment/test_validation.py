import json
import unittest
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pandas as pd

from research.sentiment.build_validation_sample import (
    RATER_COLUMNS,
    blinded_sheet,
    select_sample,
    write_csv,
)
from research.sentiment.validate_ratings import validate_sheet
from research.sentiment.build_reference_labels import build_reference
from research.sentiment.build_development_input import select_development, select_split
from research.sentiment.evaluate_development import compare_llms, evaluate_deepseek, prepare_reference
from research.sentiment.evaluate_holdout import evaluate as evaluate_holdout
from research.sentiment.build_reference_v2 import build_v2, RETAIN_U, UNUSABLE, OFFSET_C, DESCRIPTIVE_C
from research.sentiment.build_validation_sample_v2 import (
    RATER_COLUMNS_V2,
    rater_sheet as rater_sheet_v2,
    select_fresh_sample,
)
from research.sentiment.validate_ratings_v2 import validate_sheet_v2
from research.sentiment.finalize_validation_v2 import agreement_metrics
from research.sentiment.evaluate_validation_v2 import c_balanced_accuracy
from research.sentiment.build_production_input import build_input as build_production_input
from research.sentiment.build_budgeted_teacher_sample import (
    representative_pool,
    select_budgeted_sample,
)
from research.sentiment.run_production import batches as production_batches
from research.sentiment.build_distribution_features import build_features
from research.sentiment.build_shape_atlas import build_atlas, cell_shape, shape_regime
from research.sentiment.audit_shape_atlas import pair_similarity, near_duplicate_candidates
from research.sentiment.evaluate_budgeted_event_pilot import market_outcomes
from research.sentiment.run_benchmarks import (
    finbert_rows,
    request_llm,
    validate_deepseek_response,
    validate_compact_response,
    validate_v2_response,
    validate_input,
)


class ValidationPackageTests(unittest.TestCase):
    def test_shape_audit_flags_near_duplicate_without_merging_stories(self):
        rows = pd.DataFrame([
            {"duplicate_group_id": "a", "headline": "Russia orders troops back to base after buildup near Ukraine", "source": "one"},
            {"duplicate_group_id": "b", "headline": "Russia orders troops back to base after build-up near Ukraine", "source": "two"},
            {"duplicate_group_id": "c", "headline": "Ukraine discusses new economic support package", "source": "three"},
        ])
        self.assertGreater(pair_similarity(rows.headline.iloc[0], rows.headline.iloc[1])[1], 0.9)
        matches = near_duplicate_candidates(rows)
        self.assertEqual(len(matches), 1)
        self.assertEqual({matches[0]["sample_id_a"], matches[0]["sample_id_b"]}, {"a", "b"})

    def test_shape_regimes_are_interpretable_and_exclusive(self):
        self.assertEqual(shape_regime(0, 1, 0), "neutral_consensus")
        self.assertEqual(shape_regime(0.8, 0.2, 0), "negative_consensus")
        self.assertEqual(shape_regime(0.4, 0.2, 0.4), "two_sided")
        self.assertEqual(shape_regime(0.2, 0.8, 0), "downside_warning")
        self.assertEqual(shape_regime(0, 0.8, 0.2), "upside_warning")

    def test_shape_atlas_excludes_irrelevant_c_and_u_from_distribution(self):
        labels = [("A", "R"), ("B", "R"), ("C", "R"), ("D", "R"), ("E", "R"),
                  ("C", "I"), ("U", "R")]
        rows = [{
            "record_id": f"r{i}", "duplicate_group_id": f"d{i}",
            "published_utc": "2024-01-02T20:00:00Z", "source": f"source-{i % 3}",
            "selective_route": "auto_accept", "selective_primary_topic": "test_topic",
            "headline_usable": "Y", "market_relevance": relevance,
            "equity_sentiment": label,
        } for i, (label, relevance) in enumerate(labels)]
        sessions = pd.DatetimeIndex(pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"]))
        atlas = build_atlas(pd.DataFrame(rows), sessions, 1)
        cell = atlas.loc[atlas.scope.eq("accepted_topic")].iloc[0]
        self.assertEqual(cell.resolved_count, 5)
        self.assertEqual(cell.irrelevant_count, 1)
        self.assertEqual(cell.unresolved_count, 1)
        self.assertEqual(cell.resolved_source_count, 3)
        self.assertEqual(cell.eligible_h5_s3_relevant, 1)
        self.assertAlmostEqual(cell.p_C, 0.2)
        self.assertAlmostEqual(cell.mean_score, 0)
        self.assertAlmostEqual(cell.polarization, 0.64)
        self.assertEqual(cell.regime, "two_sided")

    def test_shape_gate_counts_resolved_sources_not_usable_sources(self):
        rows = pd.DataFrame([
            {"record_id": f"r{i}", "duplicate_group_id": f"d{i}",
             "source": "first" if i < 5 else "second", "headline_usable": "Y",
             "market_relevance": "R", "equity_sentiment": "B" if i < 5 else "U"}
            for i in range(6)
        ])
        cell = cell_shape(rows)
        self.assertEqual(cell["resolved_count"], 5)
        self.assertEqual(cell["resolved_source_count"], 1)
        self.assertEqual(cell["eligible_h5_s3_relevant"], 0)

    def test_event_pilot_outcomes_start_after_feature_session(self):
        import numpy as np

        market = pd.DataFrame({
            "Date": pd.date_range("2020-01-01", periods=8).astype(str),
            "SPX": np.exp(np.arange(8, dtype=float)),
            "VIX": np.repeat(20.0, 8),
        })
        outcomes = market_outcomes(market)
        self.assertAlmostEqual(outcomes.loc[1, "future_abs_1"], 1.0)
        self.assertAlmostEqual(outcomes.loc[1, "future_rv_5"], np.sqrt(5))
        self.assertTrue(pd.isna(outcomes.loc[2, "future_rv_5"]))
        self.assertTrue(pd.isna(outcomes.loc[0, "past_rv_5"]))
        self.assertAlmostEqual(outcomes.loc[5, "past_rv_5"], np.sqrt(5))

    def test_distribution_features_decompose_source_variance(self):
        rows = []
        for number, (source, label) in enumerate([
            ("one", "A"), ("one", "C"), ("two", "D"), ("two", "U"),
        ]):
            rows.append({
                "record_id": f"record-{number}",
                "duplicate_group_id": f"duplicate-{number}",
                "published_utc": "2021-01-04T00:00:00Z",
                "source": source,
                "selective_route": "auto_accept",
                "selective_primary_topic": "monetary_policy",
                "headline_usable": "Y",
                "equity_sentiment": label,
            })
        sessions = pd.DatetimeIndex(pd.to_datetime(["2021-01-04", "2021-01-05", "2021-01-06"]))
        result = build_features(pd.DataFrame(rows), sessions, 1)
        topic = result.loc[result.scope.eq("accepted_topic")].iloc[0]
        self.assertEqual(topic.directional_count, 3)
        self.assertAlmostEqual(topic.uncertain_mass, 0.25)
        self.assertAlmostEqual(
            topic.variance_score,
            topic.within_source_variance + topic.between_source_variance,
        )
        self.assertEqual(topic.eligible_h3_s2, 1)

    def test_production_input_deduplicates_and_prioritizes_accepted_route(self):
        corpus = pd.DataFrame([
            {
                "record_id": "later", "headline": "Same headline!",
                "headline_key": "same headline", "duplicate_group_id": "DUP-one",
                "published_utc": "2021-01-02T00:00:00Z", "selective_route": "auto_accept",
            },
            {
                "record_id": "earlier", "headline": "Same headline",
                "headline_key": "same headline", "duplicate_group_id": "DUP-one",
                "published_utc": "2021-01-01T00:00:00Z", "selective_route": "model_review",
            },
            {
                "record_id": "other", "headline": "Other headline",
                "headline_key": "other headline", "duplicate_group_id": "DUP-two",
                "published_utc": "2021-01-01T00:00:00Z", "selective_route": "retain_other_unclear",
            },
        ])
        blinded, diagnostics = build_production_input(corpus)
        self.assertEqual(blinded.sample_id.tolist(), ["DUP-one", "DUP-two"])
        self.assertEqual(blinded.headline.iloc[0], "Same headline!")
        self.assertEqual(diagnostics["groups_spanning_multiple_routes"], 1)
        self.assertEqual([len(batch) for batch in production_batches(blinded.to_dict("records"), 1)], [1, 1])

    def test_budgeted_teacher_sample_balances_routes_and_excludes_completed(self):
        rows = []
        for route in ("auto_accept", "model_review", "retain_other_unclear"):
            for number in range(6):
                rows.append({
                    "record_id": f"{route}-{number}",
                    "headline": f"Headline {route} {number}",
                    "duplicate_group_id": f"group-{route}-{number}",
                    "published_utc": f"202{number % 2}-01-01T00:00:00Z",
                    "selective_route": route,
                    "selective_primary_topic": "monetary_policy" if route != "retain_other_unclear" else "",
                    "year": str(2020 + number % 2),
                    "origin": f"origin-{number % 2}",
                })
        completed = {"group-auto_accept-0"}
        pool = representative_pool(pd.DataFrame(rows), completed)
        sample = select_budgeted_sample(pool, 4)
        self.assertNotIn("group-auto_accept-0", set(sample.sample_id))
        self.assertEqual(sample.groupby("selective_route").size().to_dict(), {
            "auto_accept": 4, "model_review": 4, "retain_other_unclear": 4,
        })
        self.assertEqual(sample.head(3).selective_route.tolist(), [
            "auto_accept", "model_review", "retain_other_unclear",
        ])
        self.assertEqual(set(sample.split), {"development", "holdout"})

    def test_v2_agreement_metrics(self):
        first = pd.DataFrame([
            {"sample_id": "same", "headline_usable": "Y", "market_relevance": "R", "equity_sentiment": "B"},
            {"sample_id": "different", "headline_usable": "Y", "market_relevance": "I", "equity_sentiment": "C"},
        ])
        second = first.copy()
        second.loc[second.sample_id.eq("different"), ["market_relevance", "equity_sentiment"]] = ["R", "U"]
        metrics = agreement_metrics(first, second)
        self.assertEqual(metrics["sentiment_exact_n"], 1)
        self.assertEqual(metrics["relevance_exact_n"], 1)

    def test_v2_c_balanced_accuracy_penalizes_unusable_predictions(self):
        truth = pd.Series(["C", "C", "B", "D"])
        predicted = pd.Series(["C", "N", "B", "N"])
        self.assertAlmostEqual(c_balanced_accuracy(truth, predicted), 0.5)

    def test_sample_balances_routes_and_hides_metadata(self):
        rows = []
        for route in ("auto_accept", "model_review", "retain_other_unclear"):
            for number in range(8):
                rows.append({
                    "record_id": f"{route}-{number}",
                    "headline": f"Headline {route} {number}",
                    "duplicate_group_id": f"group-{route}-{number}",
                    "year": 2020 + number % 2,
                    "source": f"Source {number % 3}",
                    "origin": "student_news",
                    "published_utc": "2020-01-01T00:00:00Z",
                    "selective_route": route,
                    "topic_family_primary": "monetary_policy" if route != "retain_other_unclear" else "other_unclear",
                })
        sample = select_sample(pd.DataFrame(rows), {"auto_accept-0"}, 4)
        self.assertEqual(len(sample), 12)
        self.assertEqual(sample.groupby("selective_route").size().to_dict(), {
            "auto_accept": 4, "model_review": 4, "retain_other_unclear": 4,
        })
        self.assertEqual(sample.groupby("split").size().to_dict(), {"development": 6, "holdout": 6})
        self.assertNotIn("auto_accept-0", set(sample["record_id"]))
        sheet = blinded_sheet(sample, "rater_1")
        self.assertEqual(sheet.columns.tolist(), list(RATER_COLUMNS))
        self.assertTrue(sheet["equity_sentiment"].eq("").all())
        validate_input(sheet)

    def test_response_requires_exact_codes_and_order(self):
        item = {
            "sample_id": "one", "equity_sentiment": "C", "label_confidence": "M",
            "ambiguity_flag": "Y", "reviewer_notes": "Mixed implication",
        }
        self.assertEqual(validate_deepseek_response({"items": [item]}, ["one"])[0]["equity_sentiment"], "C")
        with self.assertRaises(ValueError):
            validate_deepseek_response({"items": [item]}, ["two"])
        with self.assertRaises(ValueError):
            validate_deepseek_response({"items": [{**item, "equity_sentiment": "F"}]}, ["one"])

    def test_v2_response_enforces_usability_relevance_and_sentiment(self):
        relevant_u = {
            "sample_id": "one", "headline_usable": "Y", "market_relevance": "R",
            "equity_sentiment": "U", "label_confidence": "M",
            "ambiguity_flag": "Y", "reviewer_notes": "Outcome is unresolved",
        }
        self.assertEqual(validate_v2_response({"items": [relevant_u]}, ["one"])[0]["equity_sentiment"], "U")
        irrelevant = {**relevant_u, "market_relevance": "I", "equity_sentiment": "C"}
        validate_v2_response({"items": [irrelevant]}, ["one"])
        validate_v2_response({"items": [{**relevant_u, "headline_usable": "N", "market_relevance": "", "equity_sentiment": ""}]}, ["one"])
        with self.assertRaises(ValueError):
            validate_v2_response({"items": [{**irrelevant, "equity_sentiment": "B"}]}, ["one"])
        with self.assertRaises(ValueError):
            validate_v2_response({"items": [{**relevant_u, "market_relevance": "I"}]}, ["one"])

    def test_v2_production_response_can_restore_exact_id_set_order(self):
        def item(sample_id):
            return {
                "sample_id": sample_id, "headline_usable": "Y",
                "market_relevance": "I", "equity_sentiment": "C",
                "label_confidence": "H", "ambiguity_flag": "N",
                "reviewer_notes": "No broad SPY channel",
            }
        payload = {"items": [item("two"), item("one")]}
        with self.assertRaises(ValueError):
            validate_v2_response(payload, ["one", "two"])
        restored = validate_v2_response(payload, ["one", "two"], allow_reorder=True)
        self.assertEqual([row["sample_id"] for row in restored], ["one", "two"])

    def test_compact_response_enforces_core_v2_decisions(self):
        def item(sample_id):
            return {
                "sample_id": sample_id, "headline_usable": "Y",
                "market_relevance": "I", "equity_sentiment": "C",
            }
        restored = validate_compact_response(
            {"items": [item("two"), item("one")]}, ["one", "two"], allow_reorder=True
        )
        self.assertEqual([row["sample_id"] for row in restored], ["one", "two"])
        with self.assertRaises(ValueError):
            validate_compact_response(
                {"items": [{**item("one"), "equity_sentiment": "B"}]}, ["one"]
            )

    def test_finbert_score_uses_model_labels_not_position(self):
        def classify(texts, **kwargs):
            return [[
                {"label": "negative", "score": 0.2},
                {"label": "positive", "score": 0.7},
                {"label": "neutral", "score": 0.1},
            ] for _ in texts]

        result = finbert_rows([{"sample_id": "one", "headline": "A headline"}], classify)
        self.assertAlmostEqual(result[0]["expected_tone"], 0.5)
        self.assertAlmostEqual(sum(result[0][key] for key in ("p_positive", "p_neutral", "p_negative")), 1.0)

    def test_frontier_request_omits_temperature(self):
        item = {
            "sample_id": "one", "equity_sentiment": "U", "label_confidence": "H",
            "ambiguity_flag": "Y", "reviewer_notes": "Missing market channel",
        }
        client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(
            create=Mock(return_value=SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
                content=json.dumps({"items": [item]})
            ))]))
        )))
        result, _ = request_llm(client, "claude-sonnet-5-5", "Rubric", [{"sample_id": "one", "headline": "Headline"}], 1, None)
        self.assertEqual(result[0]["equity_sentiment"], "U")
        self.assertNotIn("temperature", client.chat.completions.create.call_args.kwargs)

    def test_generator_preserves_an_edited_rater_sheet(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ratings.csv"
            original = pd.DataFrame([{"sample_id": "one", "headline": "A headline", "equity_sentiment": ""}])
            write_csv(original, path)
            write_csv(original, path)
            edited = original.copy()
            edited.loc[0, "equity_sentiment"] = "B"
            edited.to_csv(path, index=False)
            with self.assertRaises(FileExistsError):
                write_csv(original, path)

    def test_completed_sheet_validation(self):
        original = pd.DataFrame([dict(zip(RATER_COLUMNS, ["one", "A headline", "", "", "", ""]))])
        completed = original.copy()
        completed.loc[0, ["equity_sentiment", "label_confidence", "ambiguity_flag"]] = ["U", "L", "Y"]
        validate_sheet(completed, original)
        completed.loc[0, "headline"] = "Different text"
        with self.assertRaises(ValueError):
            validate_sheet(completed, original)

    def test_reference_requires_exact_disagreement_coverage(self):
        first = pd.DataFrame([
            {"sample_id": "one", "headline": "First", "equity_sentiment": "B"},
            {"sample_id": "two", "headline": "Second", "equity_sentiment": "U"},
        ])
        second = pd.DataFrame([
            {"sample_id": "two", "headline": "Second", "equity_sentiment": "C"},
            {"sample_id": "one", "headline": "First", "equity_sentiment": "B"},
        ])
        decision = pd.DataFrame([
            {"sample_id": "two", "adjudicated_sentiment": "C", "rationale": "Descriptive"},
        ])
        reference = build_reference(first, second, decision)
        self.assertEqual(reference.reference_sentiment.tolist(), ["B", "C"])
        self.assertEqual(reference.decision_source.tolist(), ["rater_agreement", "agent_adjudication"])
        with self.assertRaises(ValueError):
            build_reference(first, second, decision.iloc[0:0])
        with self.assertRaises(ValueError):
            build_reference(first, second, pd.concat([decision, decision]))

    def test_development_selection_and_reference_alignment(self):
        blinded = pd.DataFrame([
            {"sample_id": "hold", "headline": "Held out", "equity_sentiment": ""},
            {"sample_id": "dev", "headline": "Development", "equity_sentiment": ""},
        ])
        key = pd.DataFrame([
            {"sample_id": "dev", "split": "development"},
            {"sample_id": "hold", "split": "holdout"},
        ])
        selected = select_development(blinded, key)
        self.assertEqual(selected.sample_id.tolist(), ["dev"])
        self.assertEqual(selected.columns.tolist(), ["sample_id", "headline"])
        self.assertEqual(select_split(blinded, key, "holdout").sample_id.tolist(), ["hold"])
        with self.assertRaises(ValueError):
            select_split(blinded, key, "other")
        reference = pd.DataFrame([
            {"sample_id": "hold", "headline": "Held out", "reference_sentiment": "U"},
            {"sample_id": "dev", "headline": "Development", "reference_sentiment": "B"},
        ])
        self.assertEqual(prepare_reference(reference, selected).reference_sentiment.tolist(), ["B"])
        blinded.loc[0, "equity_sentiment"] = "U"
        with self.assertRaises(ValueError):
            select_development(blinded, key)

    def test_evaluator_rejects_non_development_predictions(self):
        reference = pd.DataFrame([{"sample_id": "dev", "reference_sentiment": "U"}]).set_index("sample_id")
        output = pd.DataFrame([
            {"sample_id": "hold", "equity_sentiment": "B", "label_confidence": "H", "ambiguity_flag": "N"},
        ]).set_index("sample_id")
        with self.assertRaises(ValueError):
            evaluate_deepseek(reference, output)

    def test_paired_comparison_uses_matching_ids(self):
        reference = pd.DataFrame([
            {"sample_id": "one", "reference_sentiment": "B"},
            {"sample_id": "two", "reference_sentiment": "U"},
        ]).set_index("sample_id")
        first = pd.DataFrame([
            {"sample_id": "one", "equity_sentiment": "B"},
            {"sample_id": "two", "equity_sentiment": "C"},
        ]).set_index("sample_id")
        second = pd.DataFrame([
            {"sample_id": "two", "equity_sentiment": "U"},
            {"sample_id": "one", "equity_sentiment": "C"},
        ]).set_index("sample_id")
        comparison = compare_llms(reference, first, second)
        self.assertEqual(comparison["deepseek_only_correct"], 1)
        self.assertEqual(comparison["frontier_only_correct"], 1)

    def test_holdout_evaluator_requires_full_split_and_reports_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reference = root / "reference.csv"
            blinded = root / "holdout.csv"
            output = root / "ratings.jsonl"
            rows = [{"sample_id": str(i), "headline": f"Headline {i}",
                     "reference_sentiment": "U" if i < 60 else "B"}
                    for i in range(120)]
            pd.DataFrame(rows).to_csv(reference, index=False)
            pd.DataFrame(rows)[["sample_id", "headline"]].to_csv(blinded, index=False)
            with output.open("w", encoding="utf-8") as handle:
                for row in rows:
                    handle.write(json.dumps({"sample_id": row["sample_id"],
                                             "equity_sentiment": row["reference_sentiment"],
                                             "label_confidence": "H", "ambiguity_flag": "N"}) + "\n")
            result = evaluate_holdout(reference, blinded, output)
            self.assertTrue(result["passes_all"])
            self.assertAlmostEqual(result["metrics"]["accuracy_gain_over_always_u"], 0.5)
            pd.DataFrame(rows[:119])[["sample_id", "headline"]].to_csv(blinded, index=False)
            with self.assertRaises(ValueError):
                evaluate_holdout(reference, blinded, output)

    def test_v2_boundary_preserves_v1_and_flags_unusable(self):
        reviewed_ids = set(RETAIN_U) | set(UNUSABLE) | set(OFFSET_C) | set(DESCRIPTIVE_C)
        filler_u = [f"extra-u-{i}" for i in range(123 - len(reviewed_ids))]
        ids = list(reviewed_ids) + filler_u + [f"determinate-{i}" for i in range(117)]
        reference = pd.DataFrame({
            "sample_id": ids,
            "headline": [f"Headline {i}" for i in range(240)],
            "rater_1": ["U"] * 123 + ["B"] * 117,
            "rater_2": ["U"] * 123 + ["B"] * 117,
            "reference_sentiment": ["U"] * 123 + ["B"] * 117,
        })
        result = build_v2(reference)
        self.assertEqual(len(result), 240)
        self.assertEqual(result.v2_review_status.eq("excluded_unusable").sum(), len(UNUSABLE))
        self.assertEqual(result.v2_review_status.eq("retained_u").sum(), len(RETAIN_U))
        self.assertEqual(result.v2_reference_sentiment.eq("B").sum(), 117)
        self.assertTrue(reference.reference_sentiment.iloc[:123].eq("U").all())
        with self.assertRaises(ValueError):
            build_v2(reference.drop(index=0))

    def test_fresh_v2_sample_excludes_old_records_and_groups(self):
        rows = []
        for route in ("auto_accept", "model_review", "retain_other_unclear"):
            for number in range(6):
                rows.append({
                    "record_id": f"{route}-{number}",
                    "headline": f"Headline {route} {number}",
                    "duplicate_group_id": f"group-{route}-{number}",
                    "year": 2020 + number % 2,
                    "source": f"Source {number % 2}",
                    "origin": "student_news",
                    "published_utc": "2020-01-01T00:00:00Z",
                    "selective_route": route,
                    "topic_family_primary": "monetary_policy" if route != "retain_other_unclear" else "other_unclear",
                })
        sample = select_fresh_sample(
            pd.DataFrame(rows), {"auto_accept-0"}, {"group-model_review-0"}, 2,
        )
        self.assertEqual(sample.selective_route.value_counts().to_dict(), {
            "auto_accept": 2, "model_review": 2, "retain_other_unclear": 2,
        })
        self.assertNotIn("auto_accept-0", set(sample.record_id))
        self.assertNotIn("group-model_review-0", set(sample.duplicate_group_id))
        sheet = rater_sheet_v2(sample, "rater_1")
        self.assertEqual(sheet.columns.tolist(), list(RATER_COLUMNS_V2))

    def test_v2_completed_sheet_validation(self):
        completed = pd.DataFrame([
            dict(zip(RATER_COLUMNS_V2, ["one", "Story", "Y", "I", "C", "H", "N", "No SPY channel"])),
            dict(zip(RATER_COLUMNS_V2, ["two", "Section", "N", "", "", "H", "N", "No story"])),
        ])
        key = completed[["sample_id", "headline"]].copy()
        validate_sheet_v2(completed, key)
        invalid = completed.copy()
        invalid.loc[0, "equity_sentiment"] = "B"
        with self.assertRaises(ValueError):
            validate_sheet_v2(invalid, key)


if __name__ == "__main__":
    unittest.main()

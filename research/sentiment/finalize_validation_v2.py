#!/usr/bin/env python3
"""Measure v2 human agreement and build the final blinded reference."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import cohen_kappa_score

from research.sentiment.validate_ratings_v2 import validate_sheet_v2
from research.topic_discovery.build_corpus import sha256_file


LABELS = list("ABCDEU")

# Decisions use only the headline, the frozen guide, and the two human ratings.
# The model output and market outcomes were not available during adjudication.
DECISIONS = {
    "GENSENTV2-446489d976687c03": ("Y", "I", "C", "Usable analysis title, but it states no concrete near-term broad US equity channel."),
    "GENSENTV2-d0d7d22a26a8fdf4": ("Y", "R", "U", "OPEC production is consequential, but the decision needed to infer supply direction is unresolved."),
    "GENSENTV2-d0180b2fe2f1e8a6": ("Y", "I", "C", "A possible arms transfer is usable news but has no defensible near-term broad SPY implication in the headline."),
    "GENSENTV2-9eab76ab41b893c6": ("N", "", "", "The vague 'headache' title supplies no rateable event or decision."),
    "GENSENTV2-31a76d75a6bcb99c": ("Y", "R", "B", "A prolonged operation with 1,000 targets and no end stated implies elevated conflict risk."),
    "GENSENTV2-690211da641fb02e": ("Y", "I", "C", "The penalty is material to UBS but the headline gives no broad near-term SPY channel."),
    "GENSENTV2-b1d7f4fbee76109f": ("Y", "I", "C", "Bonuses at the rescued UK bank are company-specific and do not imply a broad US equity move."),
    "GENSENTV2-cb334467a298de26": ("Y", "I", "C", "This is advocacy for UK policy rather than an adopted decision with a near-term SPY implication."),
    "GENSENTV2-a924cc673f0473ab": ("Y", "I", "C", "UK campaign talk about tax cuts has no clear near-term broad US equity channel."),
    "GENSENTV2-eda0fcc5d9962d6b": ("Y", "I", "C", "The UK bank fines are usable but too geographically and institutionally limited for a broad SPY implication."),
    "GENSENTV2-356c08cb159808bd": ("Y", "I", "C", "UK bank outages imply operational risk locally, not a defensible near-term broad SPY direction."),
    "GENSENTV2-5500fc0b0295b3df": ("N", "", "", "The broad policy-paper title identifies no concrete decision, event, or outcome to rate."),
    "GENSENTV2-0a0b7264b02c9065": ("Y", "R", "B", "An explicit US cyberattack on an Iranian vessel raises escalation risk."),
    "GENSENTV2-d626f5fb3c6043ac": ("Y", "R", "D", "Firming Israel-UAE ties implies regional normalization and expanded trade and investment channels."),
    "GENSENTV2-bf50b73c7faa2139": ("Y", "R", "D", "The operation explicitly reduces the risk of a major spill and associated shipping disruption."),
    "GENSENTV2-d52e1dc478c423af": ("Y", "I", "C", "Two airlines' response to a state mandate has no clear broad SPY implication."),
    "GENSENTV2-caee66bcb214b143": ("Y", "I", "C", "The analytical title states no new Houthi action or immediate market transmission."),
    "GENSENTV2-88101a736f40220e": ("Y", "R", "U", "A credit-card rate cap could affect US lenders, but enactment remains unresolved."),
    "GENSENTV2-97b2e64fd9ed9e33": ("Y", "I", "C", "One UK retailer's warning and share move do not establish a broad US equity implication."),
    "GENSENTV2-439ddded9d0b0bc0": ("Y", "R", "C", "A reported AI competitor changes industry competition, but the net SPY implication is offsetting or unclear."),
    "GENSENTV2-c4f7e09b7088cc2d": ("N", "", "", "This numbered chapter heading names a subject but no rateable event."),
    "GENSENTV2-e08e62a8d642b494": ("Y", "I", "C", "The retrospective UK recession comparison has no current broad US equity implication."),
    "GENSENTV2-ea53bbe8132c7171": ("N", "", "", "The topic phrase states no concrete event, decision, or outcome."),
    "GENSENTV2-62c93df406302293": ("Y", "I", "C", "The NSW lockdown is local and supplies no clear near-term US equity channel."),
    "GENSENTV2-57410a2cb79d94af": ("Y", "I", "C", "Manchester restrictions are geographically limited with no clear broad SPY channel."),
    "GENSENTV2-0380aefcbb81ece8": ("Y", "I", "C", "This retrospective account of an earlier Wall Street episode states no new current catalyst."),
    "GENSENTV2-dc8045ec9b7586e8": ("Y", "I", "C", "The UK pension pledge is long-term and gives no clear near-term broad SPY direction."),
    "GENSENTV2-1d22065fdeacea49": ("Y", "R", "U", "A Ukrainian breakthrough could alter consequential conflict risk, but the question leaves the outcome unresolved."),
    "GENSENTV2-6cdaae75138703c0": ("Y", "I", "C", "One UK retailer's hiring response does not establish a broad near-term US equity implication."),
    "GENSENTV2-3830df6ffff61a32": ("Y", "R", "U", "The US election could be market-relevant, but the headline leaves the influence and election outcome unresolved."),
    "GENSENTV2-931c0ae985fe8d7f": ("Y", "R", "C", "A harder Iran stance and softer US tone create opposing geopolitical channels."),
    "GENSENTV2-eecd26a78fdfe9ba": ("Y", "R", "U", "An effort to stop escalation is reported, but whether it succeeds remains unresolved."),
    "GENSENTV2-a416ed3aff91aed1": ("Y", "R", "U", "The plea confirms material war risk but does not resolve whether escalation will be prevented."),
    "GENSENTV2-a1af0ab737cbfa10": ("Y", "I", "C", "Diplomatic criticism states no new sanction, policy, or near-term market transmission."),
    "GENSENTV2-d7c648c5baad90bc": ("Y", "R", "C", "The seizure removes weapons but also signals regional tension, yielding offsetting implications."),
    "GENSENTV2-308952d1392532f9": ("Y", "I", "C", "The UK household tax change has no clear near-term broad US equity channel."),
    "GENSENTV2-ded1a98f8390197d": ("Y", "I", "C", "The Credit Suisse allegation is institution-specific and gives no broad near-term SPY implication."),
    "GENSENTV2-b79fe11d61961715": ("Y", "R", "C", "Higher Airbnb IPO pricing signals demand, but its net implication for the broad index is limited and non-directional."),
}


def agreement_metrics(first: pd.DataFrame, second: pd.DataFrame) -> dict:
    first = first.set_index("sample_id")
    second = second.set_index("sample_id").reindex(first.index)
    jointly_usable = first.headline_usable.eq("Y") & second.headline_usable.eq("Y")
    sentiment_first = first.loc[jointly_usable, "equity_sentiment"]
    sentiment_second = second.loc[jointly_usable, "equity_sentiment"]
    uc = sentiment_first.isin(["C", "U"]) & sentiment_second.isin(["C", "U"])
    return {
        "n": len(first),
        "usability_exact_n": int(first.headline_usable.eq(second.headline_usable).sum()),
        "usability_exact_rate": float(first.headline_usable.eq(second.headline_usable).mean()),
        "jointly_usable_n": int(jointly_usable.sum()),
        "relevance_exact_n": int(first.loc[jointly_usable, "market_relevance"].eq(second.loc[jointly_usable, "market_relevance"]).sum()),
        "relevance_exact_rate": float(first.loc[jointly_usable, "market_relevance"].eq(second.loc[jointly_usable, "market_relevance"]).mean()),
        "sentiment_exact_n": int(sentiment_first.eq(sentiment_second).sum()),
        "sentiment_exact_rate": float(sentiment_first.eq(sentiment_second).mean()),
        "sentiment_nominal_kappa": float(cohen_kappa_score(sentiment_first, sentiment_second, labels=LABELS)),
        "c_u_boundary_n": int(uc.sum()),
        "c_u_boundary_exact_rate": float(sentiment_first[uc].eq(sentiment_second[uc]).mean()) if uc.any() else None,
    }


def build_reference(first: pd.DataFrame, second: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    left = first.set_index("sample_id")
    right = second.set_index("sample_id").reindex(left.index)
    core = ["headline_usable", "market_relevance", "equity_sentiment"]
    disagreement = left[core].ne(right[core]).any(axis=1)
    if set(left.index[disagreement]) != set(DECISIONS):
        missing = sorted(set(left.index[disagreement]) - set(DECISIONS))
        extra = sorted(set(DECISIONS) - set(left.index[disagreement]))
        raise ValueError(f"Adjudication coverage differs; missing={missing}, extra={extra}")

    adjudications = []
    references = []
    for sample_id in left.index:
        one, two = left.loc[sample_id], right.loc[sample_id]
        if disagreement.loc[sample_id]:
            usable, relevance, sentiment, rationale = DECISIONS[sample_id]
            source = "blinded_agent_adjudication"
            adjudications.append({
                "sample_id": sample_id,
                "headline": one.headline,
                "rater_1_usable": one.headline_usable,
                "rater_1_relevance": one.market_relevance,
                "rater_1_sentiment": one.equity_sentiment,
                "rater_2_usable": two.headline_usable,
                "rater_2_relevance": two.market_relevance,
                "rater_2_sentiment": two.equity_sentiment,
                "adjudicated_usable": usable,
                "adjudicated_relevance": relevance,
                "adjudicated_sentiment": sentiment,
                "rationale": rationale,
            })
        else:
            usable, relevance, sentiment = (one[column] for column in core)
            rationale, source = "", "rater_agreement"
        references.append({
            "sample_id": sample_id,
            "headline": one.headline,
            "rater_1_usable": one.headline_usable,
            "rater_1_relevance": one.market_relevance,
            "rater_1_sentiment": one.equity_sentiment,
            "rater_2_usable": two.headline_usable,
            "rater_2_relevance": two.market_relevance,
            "rater_2_sentiment": two.equity_sentiment,
            "reference_usable": usable,
            "reference_relevance": relevance,
            "reference_sentiment": sentiment,
            "decision_source": source,
            "adjudication_rationale": rationale,
        })
    return pd.DataFrame(adjudications), pd.DataFrame(references)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rater-1", type=Path, default=Path("data/general_sentiment_v2_validation_rater_1.csv"))
    parser.add_argument("--rater-2", type=Path, default=Path("data/general_sentiment_v2_validation_rater_2.csv"))
    parser.add_argument("--key", type=Path, default=Path("data/general_sentiment_v2_validation_key.csv"))
    parser.add_argument("--adjudication", type=Path, default=Path("data/general_sentiment_v2_validation_adjudication.csv"))
    parser.add_argument("--reference", type=Path, default=Path("data/general_sentiment_v2_validation_reference.csv"))
    args = parser.parse_args()
    read = lambda path: pd.read_csv(path, dtype=str, keep_default_na=False)
    first, second, key = read(args.rater_1), read(args.rater_2), read(args.key)
    validate_sheet_v2(first, key)
    validate_sheet_v2(second, key)
    metrics = agreement_metrics(first, second)
    if metrics["sentiment_exact_rate"] < 0.70 or metrics["sentiment_nominal_kappa"] < 0.50:
        raise ValueError("Frozen human-agreement gate failed; refusing to construct a confirmatory reference")
    adjudication, reference = build_reference(first, second)
    for path in (args.adjudication, args.reference):
        if path.exists():
            raise FileExistsError(f"Refusing to overwrite frozen output: {path}")
    adjudication.to_csv(args.adjudication, index=False)
    reference.to_csv(args.reference, index=False)
    result = {
        "human_agreement": metrics,
        "adjudicated_disagreements": len(adjudication),
        "reference_usable_counts": reference.reference_usable.value_counts().to_dict(),
        "reference_relevance_counts": reference.reference_relevance.value_counts().to_dict(),
        "reference_sentiment_counts": reference.reference_sentiment.value_counts().to_dict(),
        "adjudication_sha256": sha256_file(args.adjudication),
        "reference_sha256": sha256_file(args.reference),
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

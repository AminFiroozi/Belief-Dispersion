#!/usr/bin/env python3
"""Evaluate direct-label coverage and exploratory volatility comparisons."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error

from research.sentiment.build_distribution_features import build_features
from research.sentiment.evaluate_development import read_jsonl
from research.sentiment.run_benchmarks import RATING_KEYS_V2, validate_v2_response


ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/topic_family_v2_selective_assignments.parquet"
KEY = ROOT / "data/general_sentiment_budgeted_event_key.csv"
NEW_LABELS = ROOT / "data/general_sentiment_budgeted_event_full_v3.jsonl"
OLD_LABELS = ROOT / "data/general_sentiment_production_deepseek.jsonl"
MARKET = ROOT / "data/market_panel.csv"


def market_outcomes(market: pd.DataFrame) -> pd.DataFrame:
    work = market.copy().sort_values("Date").reset_index(drop=True)
    returns = np.log(work.SPX.astype(float)).diff()
    # Full publication dates are known by the next close; outcomes begin after it.
    work["future_abs_1"] = returns.shift(-2).abs()
    work["future_rv_5"] = pd.concat(
        [returns.shift(-step).pow(2) for step in range(2, 7)], axis=1
    ).sum(axis=1, min_count=5).pow(0.5)
    work["past_rv_5"] = pd.concat(
        [returns.shift(step).pow(2) for step in range(5)], axis=1
    ).sum(axis=1, min_count=5).pow(0.5)
    return work


def model_comparison(frame: pd.DataFrame, scope: str, outcome: str) -> dict:
    data = frame.loc[frame.scope.eq(scope) & frame.eligible_h5_s3.eq(1)].copy()
    data["log_count"] = np.log1p(data.directional_count)
    data = data.dropna(subset=[
        "mean_score", "variance_score", "past_rv_5", "VIX", outcome,
    ])
    data = data.sort_values("window_end")
    first_test_date = pd.Timestamp("2024-01-01")
    sessions = pd.DatetimeIndex(pd.to_datetime(frame.window_end.unique()).sort_values())
    first_test_position = sessions.searchsorted(first_test_date)
    embargo = sessions[max(0, first_test_position - 6)]
    dates = pd.to_datetime(data.window_end)
    train = dates < embargo
    test = dates >= first_test_date
    if train.sum() < 30 or test.sum() < 20:
        return {"status": "insufficient_temporal_split", "train_n": int(train.sum()), "test_n": int(test.sum())}

    base = data[["mean_score", "log_count", "source_count", "past_rv_5", "VIX"]].astype(float)
    if scope == "accepted_topic":
        topic = pd.get_dummies(data.topic_family, prefix="topic", drop_first=True, dtype=float)
        topic = topic.loc[:, topic.loc[train].sum().gt(0) & topic.loc[train].sum().lt(train.sum())]
        base = pd.concat([base, topic], axis=1)
    extended = base.assign(variance_score=data.variance_score.astype(float))
    target = data[outcome].astype(float)
    models = {}
    for name, design in (("mean_only", base), ("mean_plus_variance", extended)):
        estimator = LinearRegression().fit(design.loc[train], target.loc[train])
        predicted = estimator.predict(design.loc[test])
        models[name] = {
            "test_rmse": float(np.sqrt(mean_squared_error(target.loc[test], predicted))),
            "test_sse": float(np.square(target.loc[test] - predicted).sum()),
        }
    return {
        "status": "exploratory_only",
        "train_n": int(train.sum()),
        "test_n": int(test.sum()),
        "embargo_start": embargo.date().isoformat(),
        "test_start": first_test_date.date().isoformat(),
        "mean_only_rmse": models["mean_only"]["test_rmse"],
        "mean_plus_variance_rmse": models["mean_plus_variance"]["test_rmse"],
        "incremental_oos_r2_vs_mean_only": float(
            1 - models["mean_plus_variance"]["test_sse"] / models["mean_only"]["test_sse"]
        ),
    }


def evaluate(corpus: pd.DataFrame, key: pd.DataFrame, fresh: pd.DataFrame,
             previous: pd.DataFrame, market: pd.DataFrame) -> dict:
    if len(key) != 3000 or len(fresh) != 3000 or set(fresh.index) != set(key.sample_id):
        raise ValueError("The frozen 3,000-headline sample is not fully labeled")
    if set(previous.index) & set(fresh.index):
        raise ValueError("Fresh and existing labels overlap")
    for sample_id, row in fresh.iterrows():
        payload = {field: row[field] for field in RATING_KEYS_V2 if field != "sample_id"}
        validate_v2_response({"items": [{"sample_id": sample_id, **payload}]}, [sample_id])
    labels = pd.concat([previous, fresh]).reset_index().rename(columns={"sample_id": "duplicate_group_id"})
    records = corpus.merge(labels, on="duplicate_group_id", how="inner", validate="many_to_one")
    dates = pd.DatetimeIndex(pd.to_datetime(market.Date).sort_values().unique())
    features = build_features(records, dates, 3)
    data = features.merge(
        market_outcomes(market), left_on="window_end", right_on="Date", how="left", validate="many_to_one"
    )
    labeled_key = key.merge(fresh.reset_index(), on="sample_id", validate="one_to_one")
    eligible = features.loc[features.eligible_h5_s3.eq(1)]
    return {
        "status": "exploratory; selected event windows; not representative of all news",
        "new_unique_labels": len(fresh),
        "existing_unique_labels": len(previous),
        "new_sentiment_counts": labeled_key.equity_sentiment.value_counts().to_dict(),
        "new_sentiment_by_route": pd.crosstab(
            labeled_key.selective_route, labeled_key.equity_sentiment
        ).to_dict(),
        "eligible_cells_by_scope": eligible.scope.value_counts().to_dict(),
        "eligible_cells_by_topic": eligible.loc[
            eligible.scope.eq("accepted_topic"), "topic_family"
        ].value_counts().to_dict(),
        "comparisons": {
            scope: {
                outcome: model_comparison(data, scope, outcome)
                for outcome in ("future_abs_1", "future_rv_5")
            }
            for scope in ("accepted_topic", "all_news")
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--key", type=Path, default=KEY)
    parser.add_argument("--new-labels", type=Path, default=NEW_LABELS)
    parser.add_argument("--old-labels", type=Path, default=OLD_LABELS)
    parser.add_argument("--market", type=Path, default=MARKET)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = evaluate(
        pd.read_parquet(args.corpus),
        pd.read_csv(args.key, dtype=str, keep_default_na=False),
        read_jsonl(args.new_labels),
        read_jsonl(args.old_labels),
        pd.read_csv(args.market),
    )
    if args.output:
        if args.output.exists():
            raise FileExistsError("Refusing to overwrite pilot results")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

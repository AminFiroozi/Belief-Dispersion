#!/usr/bin/env python3
"""Exploratory, strictly lagged tests of sentiment shape and market outcomes."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import t as student_t
from statsmodels.stats.multitest import multipletests


ROOT = Path(__file__).resolve().parents[2]
ATLAS = ROOT / "data/distributional_sentiment_shape_atlas_v1.parquet"
MARKET = ROOT / "data/market_panel.csv"
DEFAULT_OUTPUT = ROOT / "research/sentiment/artifacts/shape_outcome_tests_v1.json"


def make_market_panel(market: pd.DataFrame) -> pd.DataFrame:
    work = market.copy()
    work["Date"] = pd.to_datetime(work["Date"])
    work = work.sort_values("Date").reset_index(drop=True)
    log_return = np.log(work["SPX"].astype(float)).diff()
    work["ret"] = log_return
    work["past_rv5"] = pd.concat(
        [log_return.shift(lag).pow(2) for lag in range(5)], axis=1
    ).sum(axis=1, min_count=5).pow(0.5)
    work["past_return5"] = np.log(work["SPX"] / work["SPX"].shift(5))
    volume = work["Volume"].astype(float)
    work["log_volume"] = np.log(volume.where(volume > 0))
    work["past_log_volume20"] = work["log_volume"].rolling(20, min_periods=20).mean()

    # A headline window ending at t is assumed fully observed by close t+1.
    # Outcomes therefore begin with the close-to-close return ending at t+2.
    future_returns = pd.concat(
        [log_return.shift(-step) for step in range(2, 7)], axis=1
    )
    work["future_rv5"] = future_returns.pow(2).sum(axis=1, min_count=5).pow(0.5)
    work["future_downside_rv5"] = future_returns.clip(upper=0).pow(2).sum(
        axis=1, min_count=5
    ).pow(0.5)
    work["future_abs_return1"] = log_return.shift(-2).abs()
    work["future_return1"] = log_return.shift(-2)
    work["future_return5"] = future_returns.sum(axis=1, min_count=5)
    work["future_log_volume"] = work["log_volume"].shift(-2)
    work["future_abnormal_log_volume"] = work["future_log_volume"] - work["past_log_volume20"]
    tiny = 1e-8
    work["log_future_rv5"] = np.log(work["future_rv5"].clip(lower=tiny))
    work["log_future_downside_rv5"] = np.log(work["future_downside_rv5"].clip(lower=tiny))
    work["log_future_abs_return1"] = np.log(work["future_abs_return1"].clip(lower=tiny))
    work["session_index"] = np.arange(len(work))
    return work


def prepare(atlas: pd.DataFrame, market: pd.DataFrame) -> dict[str, pd.DataFrame]:
    market_panel = make_market_panel(market)
    base = atlas.loc[atlas.eligible_h5_s3_relevant.eq(1)].copy()
    base["window_end"] = pd.to_datetime(base["window_end"])
    base = base.merge(market_panel, left_on="window_end", right_on="Date", how="left", validate="many_to_one")
    base["month_cluster"] = base.window_end.dt.to_period("M").astype(str)
    base["log_news_count"] = np.log1p(base.headline_count_deduped.astype(float))
    base["log_resolved_count"] = np.log1p(base.resolved_count.astype(float))
    base["source_count"] = base.resolved_source_count.astype(float)
    base["time_block_cluster"] = (base.session_index // 20).astype(int)
    base["two_sided"] = ((base.p_negative >= 0.25) & (base.p_positive >= 0.25)).astype(float)
    base["downside_warning"] = base.regime.eq("downside_warning").astype(float)
    base["source_balanced_polarization"] = (
        4 * base.source_balanced_p_negative * base.source_balanced_p_positive
    )
    base["log_future_rv5"] = np.log(np.maximum(base.future_rv5.to_numpy(dtype=float), 1e-8))
    base["log_future_downside_rv5"] = np.log(np.maximum(base.future_downside_rv5.to_numpy(dtype=float), 1e-8))
    base["log_future_abs_return1"] = np.log(np.maximum(base.future_abs_return1.to_numpy(dtype=float), 1e-8))
    controls = [
        "mean_score", "log_news_count", "log_resolved_count", "source_count",
        "past_rv5", "VIX", "past_return5", "past_log_volume20",
    ]
    scopes = {}
    for scope, frame in base.groupby("scope"):
        if scope == "accepted_topic":
            frame = frame.copy()
            dummies = pd.get_dummies(frame.topic_family, prefix="topic", drop_first=True, dtype=float)
            frame = pd.concat([frame, dummies], axis=1)
        scopes[scope] = frame.dropna(subset=controls + [
            "polarization", "variance_score", "source_balanced_polarization",
            "log_future_rv5", "log_future_downside_rv5", "log_future_abs_return1",
            "future_return1", "future_abnormal_log_volume", "session_index",
            "future_return5",
        ]).copy()
    return scopes


def design(frame: pd.DataFrame, feature: str | None, topic_effects: bool,
           center: float | None = None, scale: float | None = None) -> pd.DataFrame:
    cols = [
        "mean_score", "log_news_count", "log_resolved_count", "source_count",
        "past_rv5", "VIX", "past_return5", "past_log_volume20",
    ]
    cols += sorted(c for c in frame if c.startswith("topic_") and c not in {"topic_family", "topic_covid_pandemic"}) if topic_effects else []
    x = frame[cols].astype(float).copy()
    if feature is not None:
        values = frame[feature].astype(float)
        mean = values.mean() if center is None else center
        sd = values.std(ddof=0) if scale is None else scale
        x[feature] = (values - mean) / (sd if sd > 0 else 1)
    return sm.add_constant(x, has_constant="add")


def fit_clustered(frame: pd.DataFrame, outcome: str, feature: str,
                  topic_effects: bool) -> dict:
    y = frame[outcome].astype(float)
    x = design(frame, feature, topic_effects)
    fitted = sm.OLS(y, x).fit(
        cov_type="cluster", cov_kwds={"groups": frame.time_block_cluster, "use_correction": True}
    )
    estimate = float(fitted.params[feature])
    se = float(fitted.bse[feature])
    z = estimate / se if se else float("nan")
    p = float(2 * student_t.sf(abs(z), df=max(1, frame.time_block_cluster.nunique() - 1)))
    return {
        "n_rows": int(len(frame)), "n_dates": int(frame.window_end.nunique()),
        "n_20_session_clusters": int(frame.time_block_cluster.nunique()),
        "n_calendar_months": int(frame.month_cluster.nunique()),
        "std_effect": estimate, "cluster_se": se,
        "ci95": [estimate - 1.96 * se, estimate + 1.96 * se], "p_value": p,
        "r_squared": float(fitted.rsquared),
    }


def chronological_oos(frame: pd.DataFrame, outcome: str, feature: str,
                      topic_effects: bool) -> dict:
    first_test = pd.Timestamp("2024-01-01")
    first_test_index = int(frame.loc[frame.Date.ge(first_test), "session_index"].min())
    embargo_index = max(0, first_test_index - 6)
    embargo_start = frame.loc[frame.session_index.ge(embargo_index), "Date"].min()
    train = frame.window_end < embargo_start
    test = frame.window_end >= first_test
    if train.sum() < 30 or test.sum() < 20:
        return {"status": "insufficient_rows", "train_n": int(train.sum()), "test_n": int(test.sum())}
    matrices = {"mean_controls": design(frame, None, topic_effects)}
    for name, col in (("mean_plus_polarization", "polarization"),
                      ("mean_plus_variance", "variance_score"),
                      ("mean_plus_two_sided", "two_sided")):
        train_values = frame.loc[train, col].astype(float)
        matrices[name] = design(frame, col, topic_effects,
                                center=float(train_values.mean()), scale=float(train_values.std(ddof=0)))
    actual = frame.loc[test, outcome].astype(float)
    results = {}
    for name, x in matrices.items():
        fitted = sm.OLS(frame.loc[train, outcome].astype(float), x.loc[train]).fit()
        prediction = fitted.predict(x.loc[test])
        errors = actual - prediction
        results[name] = {
            "rmse": float(np.sqrt(np.mean(errors.pow(2)))),
            "mae": float(np.mean(errors.abs())),
            "sse": float(np.square(errors).sum()),
        }
    baseline_sse = results["mean_controls"]["sse"]
    return {
        "status": "exploratory_temporal_split; 2024-2025 previously inspected",
        "train_n": int(train.sum()), "test_n": int(test.sum()),
        "train_unique_dates": int(frame.loc[train, "window_end"].nunique()),
        "test_unique_dates": int(frame.loc[test, "window_end"].nunique()),
        "embargo_start": embargo_start.date().isoformat(), "test_start": first_test.date().isoformat(),
        "models": results,
        "incremental_oos_r2_polarization": 1 - results["mean_plus_polarization"]["sse"] / baseline_sse,
        "incremental_oos_r2_variance": 1 - results["mean_plus_variance"]["sse"] / baseline_sse,
        "incremental_oos_r2_two_sided": 1 - results["mean_plus_two_sided"]["sse"] / baseline_sse,
    }


def thin_dates(frame: pd.DataFrame, gap_sessions: int = 6) -> pd.DataFrame:
    unique = frame[["window_end", "session_index"]].drop_duplicates().sort_values("session_index")
    keep, last = [], -gap_sessions
    for row in unique.itertuples(index=False):
        if row.session_index - last >= gap_sessions:
            keep.append(row.window_end)
            last = row.session_index
    return frame.loc[frame.window_end.isin(keep)].copy()


def run(atlas: pd.DataFrame, market: pd.DataFrame) -> dict:
    scopes = prepare(atlas, market)
    tests = []
    results = {}
    outcomes = {
        "primary_future_volatility_5session": "log_future_rv5",
        "secondary_future_downside_semivolatility": "log_future_downside_rv5",
        "secondary_next_session_absolute_return": "log_future_abs_return1",
        "secondary_future_trading_volume": "future_abnormal_log_volume",
    }
    for scope, frame in scopes.items():
        topic_effects = scope == "accepted_topic"
        models = {}
        for key, outcome in outcomes.items():
            for feature in ("polarization", "variance_score"):
                label = f"{key}__{feature}"
                models[label] = fit_clustered(frame, outcome, feature, topic_effects)
                tests.append((scope, label, models[label]["p_value"]))
        models["exploratory_downside_warning_to_downside_semivol"] = fit_clustered(
            frame, "log_future_downside_rv5", "downside_warning", topic_effects
        )
        tests.append((scope, "exploratory_downside_warning_to_downside_semivol",
                      models["exploratory_downside_warning_to_downside_semivol"]["p_value"]))
        models["exploratory_two_sided_shape_to_future_volatility"] = fit_clustered(
            frame, "log_future_rv5", "two_sided", topic_effects
        )
        tests.append((scope, "exploratory_two_sided_shape_to_future_volatility",
                      models["exploratory_two_sided_shape_to_future_volatility"]["p_value"]))
        models["secondary_mean_sentiment_to_next_session_return"] = fit_clustered(
            frame, "future_return1", "mean_score", topic_effects
        )
        models["secondary_mean_sentiment_to_five_session_return"] = fit_clustered(
            frame, "future_return5", "mean_score", topic_effects
        )
        for key in ("secondary_mean_sentiment_to_next_session_return",
                    "secondary_mean_sentiment_to_five_session_return"):
            tests.append((scope, key, models[key]["p_value"]))
        models["oos_primary_volatility"] = chronological_oos(
            frame, "log_future_rv5", "polarization", topic_effects
        )
        models["oos_variance_benchmark"] = models["oos_primary_volatility"].get("models", {})
        thinned = thin_dates(frame)
        models["six_session_nonoverlap_primary_sensitivity"] = fit_clustered(
            thinned, "log_future_rv5", "polarization", topic_effects
        ) if len(thinned) >= 20 else {"status": "insufficient_rows", "n_rows": len(thinned)}
        story = frame.loc[frame.eligible_h5_s3_story.eq(1)]
        models["exact_story_gate_primary_sensitivity"] = fit_clustered(
            story, "log_future_rv5", "polarization", topic_effects
        ) if len(story) >= 20 else {"status": "insufficient_rows", "n_rows": len(story)}
        if scope == "accepted_topic":
            high = frame.loc[frame.eligible_h8_s4_relevant.eq(1)]
            models["eight_headline_four_source_primary_sensitivity"] = fit_clustered(
                high, "log_future_rv5", "polarization", topic_effects
            ) if len(high) >= 20 else {"status": "insufficient_rows", "n_rows": len(high)}
        models["source_balanced_polarization_primary_sensitivity"] = fit_clustered(
            frame, "log_future_rv5", "source_balanced_polarization", topic_effects
        )
        tests.append((scope, "source_balanced_polarization_primary_sensitivity",
                      models["source_balanced_polarization_primary_sensitivity"]["p_value"]))
        results[scope] = {
            "eligible_atlas_rows": int(((atlas.scope == scope) & atlas.eligible_h5_s3_relevant.eq(1)).sum()),
            "rows_with_complete_outcome_and_controls": len(frame),
            "unique_market_dates": int(frame.window_end.nunique()),
            "models": models,
        }
    pvals = [item[2] for item in tests]
    qvals = multipletests(pvals, method="fdr_bh")[1]
    for (scope, name, _), q in zip(tests, qvals):
        results[scope]["models"][name]["bh_q_value_all_tests"] = float(q)
    market_start = pd.to_datetime(market.Date).min().date().isoformat()
    market_end = pd.to_datetime(market.Date).max().date().isoformat()
    return {
        "status": "exploratory prediction/association analysis; no causal interpretation",
        "design": {
            "feature_cutoff": "three-session window ending t; conservatively assume fully observed by close t+1",
            "outcome_start": "first close-to-close return ending t+2",
            "primary_feature": "polarization = 4 * negative_share * positive_share, standardized within scope",
            "primary_outcome": "log five-session realized volatility from returns ending t+2 through t+6",
            "baseline": "mean implication, log headline counts, resolved source count, past 5-session RV, VIX, past 5-session return, past 20-session log volume; topic indicators for topic panel",
            "uncertainty": "OLS with standard errors clustered by contiguous 20-market-session blocks",
            "multiple_testing": "Benjamini-Hochberg q-values across all listed coefficient tests in both scopes; primary unadjusted p-values are also reported",
            "out_of_sample": "train before embargoed 2024 split; test 2024 onward; prior pilot already inspected this period",
            "nonoverlap_sensitivity": "retain at most one eligible date per six market sessions",
            "limitations": [
                "Sampled-news aggregate is a selected 3,000-headline study sample, not the full news universe.",
                "Three-session features and five-session targets overlap; uncertainty uses contiguous 20-session clusters, and the temporal split is not an untouched holdout.",
                "The 2024-2025 outcome period was already inspected in the variance pilot.",
                "Model ratings in this atlas have not completed the independent human window audit.",
            ],
        },
        "market_panel_dates": [market_start, market_end],
        "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--atlas", type=Path, default=ATLAS)
    parser.add_argument("--market", type=Path, default=MARKET)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = run(pd.read_parquet(args.atlas), pd.read_csv(args.market))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

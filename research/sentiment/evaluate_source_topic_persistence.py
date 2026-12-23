#!/usr/bin/env python3
"""Explore source-topic sentiment persistence and prior-only baselines."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from research.sentiment.evaluate_development import read_jsonl

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/topic_family_v2_selective_assignments.parquet"
NEW_LABELS = ROOT / "data/general_sentiment_budgeted_event_full_v3.jsonl"
OLD_LABELS = ROOT / "data/general_sentiment_production_deepseek.jsonl"
OUT_JSON = Path(__file__).parent / "artifacts/source_topic_persistence_v1.json"
OUT_MD = Path(__file__).parent / "SOURCE_TOPIC_PERSISTENCE_V1.md"
SCORES = {"A": -1.0, "B": -0.5, "C": 0.0, "D": 0.5, "E": 1.0}
GAP_LIMITS = (30, 90, 180)
SHRINKAGE_PRIOR_DATES = 5
RNG = np.random.default_rng(20261126)


def load_observations(corpus_path: Path, old_path: Path, new_path: Path) -> pd.DataFrame:
    labels = pd.concat([read_jsonl(old_path), read_jsonl(new_path)]).reset_index().rename(
        columns={"sample_id": "duplicate_group_id"}
    )
    corpus = pd.read_parquet(corpus_path)
    merged = corpus.merge(labels, on="duplicate_group_id", how="inner", validate="many_to_one")
    eligible = merged.loc[
        merged.selective_route.eq("auto_accept")
        & merged.headline_usable.eq("Y")
        & merged.market_relevance.eq("R")
        & merged.equity_sentiment.isin(SCORES)
    ].copy()
    eligible["score"] = eligible.equity_sentiment.map(SCORES).astype(float)
    eligible["date"] = pd.to_datetime(eligible.published_date, errors="coerce")
    eligible = eligible.dropna(subset=["date", "source", "selective_primary_topic"])
    return eligible.drop_duplicates(
        ["source", "duplicate_group_id", "selective_primary_topic"], keep="first"
    )


def source_topic_days(records: pd.DataFrame) -> pd.DataFrame:
    daily = (
        records.groupby(["source", "selective_primary_topic", "date"], as_index=False)
        .agg(score=("score", "mean"), article_count=("score", "size"))
        .rename(columns={"selective_primary_topic": "topic"})
    )
    daily["date"] = pd.to_datetime(daily.date)
    peers = daily.groupby(["topic", "date"]).agg(
        topic_day_sum=("score", "sum"), topic_day_sources=("source", "nunique")
    )
    daily = daily.join(peers, on=["topic", "date"])
    daily["peer_score"] = np.where(
        daily.topic_day_sources.gt(1),
        (daily.topic_day_sum - daily.score) / (daily.topic_day_sources - 1),
        np.nan,
    )
    daily["peer_residual"] = daily.score - daily.peer_score
    return daily.sort_values(["source", "topic", "date"]).reset_index(drop=True)


def lag_analysis(daily: pd.DataFrame) -> dict:
    matched = daily.dropna(subset=["peer_residual"])
    pair_rows = []
    for (source, topic), group in matched.groupby(["source", "topic"], sort=False):
        group = group.sort_values("date").copy()
        group["previous"] = group.peer_residual.shift()
        group["gap_days"] = group.date.diff().dt.days
        for max_gap in GAP_LIMITS:
            pairs = group.loc[group.gap_days.le(max_gap) & group.previous.notna()]
            for row in pairs.itertuples():
                pair_rows.append({
                    "source": source, "topic": topic, "gap_limit": max_gap,
                    "gap_days": row.gap_days, "previous": row.previous,
                    "current": row.peer_residual,
                })
    pairs = pd.DataFrame(pair_rows)
    summaries = {}
    for gap in GAP_LIMITS:
        sample = pairs.loc[pairs.gap_limit.eq(gap)].copy() if len(pairs) else pairs
        if len(sample):
            for col in ("previous", "current"):
                sample[col] -= sample.groupby(["source", "topic"])[col].transform("mean")
        r = float(sample.previous.corr(sample.current)) if len(sample) >= 3 else None
        denominator = float(np.dot(sample.previous, sample.previous)) if len(sample) else 0
        slope = float(np.dot(sample.previous, sample.current) / denominator) if denominator > 0 else None
        clusters = [
            group for _, group in sample.groupby(["source", "topic"], sort=False)
        ] if len(sample) else []
        boot_r, boot_slope = [], []
        if len(clusters) > 1:
            for _ in range(2000):
                selected = RNG.integers(0, len(clusters), size=len(clusters))
                boot = pd.concat([clusters[index] for index in selected], ignore_index=True)
                boot_r.append(float(boot.previous.corr(boot.current)))
                boot_denominator = float(np.dot(boot.previous, boot.previous))
                if boot_denominator > 0:
                    boot_slope.append(
                        float(np.dot(boot.previous, boot.current) / boot_denominator)
                    )
        summaries[str(gap)] = {
            "lag_pairs": int(len(sample)),
            "source_topic_series": int(sample.groupby(["source", "topic"]).ngroups) if len(sample) else 0,
            "pearson_r_within_series_centered": r,
            "pearson_r_source_topic_cluster_bootstrap_95pct_ci": [
                float(np.nanquantile(boot_r, 0.025)), float(np.nanquantile(boot_r, 0.975))
            ] if boot_r else None,
            "ols_slope_within_series_centered": slope,
            "ols_slope_source_topic_cluster_bootstrap_95pct_ci": [
                float(np.nanquantile(boot_slope, 0.025)),
                float(np.nanquantile(boot_slope, 0.975)),
            ] if boot_slope else None,
            "median_gap_days": float(sample.gap_days.median()) if len(sample) else None,
        }
    return {
        "matched_source_topic_days": int(len(matched)),
        "source_topic_series_with_peer_matches": int(matched.groupby(["source", "topic"]).ngroups),
        "lags": summaries,
    }


def sequential_baseline(daily: pd.DataFrame) -> dict:
    topic_day = daily.groupby(["topic", "date"], as_index=False).score.mean()
    topic_history = {
        topic: group.sort_values("date").reset_index(drop=True)
        for topic, group in topic_day.groupby("topic")
    }
    rows = []
    for row in daily.itertuples():
        prior_topic = topic_history[row.topic]
        prior_topic = prior_topic.loc[prior_topic.date.lt(row.date), "score"]
        if len(prior_topic) < 3:
            continue
        topic_mean = float(prior_topic.mean())
        hist = daily.loc[
            daily.source.eq(row.source)
            & daily.topic.eq(row.topic)
            & daily.date.lt(row.date)
        ]
        prior_dates = int(hist.date.nunique())
        if prior_dates < 3:
            continue
        weight = prior_dates / (prior_dates + SHRINKAGE_PRIOR_DATES)
        prediction = topic_mean + weight * (float(hist.score.mean()) - topic_mean)
        rows.append({
            "date": row.date, "source": row.source, "topic": row.topic,
            "actual": float(row.score), "topic_prediction": topic_mean,
            "source_topic_prediction": prediction,
        })
    predictions = pd.DataFrame(rows)
    if predictions.empty:
        return {"evaluated_source_topic_days": 0}
    predictions["topic_sq_error"] = (predictions.actual - predictions.topic_prediction) ** 2
    predictions["source_topic_sq_error"] = (predictions.actual - predictions.source_topic_prediction) ** 2
    predictions["topic_abs_error"] = (predictions.actual - predictions.topic_prediction).abs()
    predictions["source_topic_abs_error"] = (
        predictions.actual - predictions.source_topic_prediction
    ).abs()
    date_diff = (
        predictions.assign(
            improvement=predictions.topic_sq_error - predictions.source_topic_sq_error
        ).groupby("date").improvement.mean()
    )
    values = date_diff.to_numpy()
    bootstrap = [
        float(RNG.choice(values, size=len(values), replace=True).mean())
        for _ in range(2000)
    ] if len(values) > 1 else []
    topic_mse = float(predictions.topic_sq_error.mean())
    source_mse = float(predictions.source_topic_sq_error.mean())
    return {
        "evaluated_source_topic_days": int(len(predictions)),
        "distinct_dates": int(predictions.date.nunique()),
        "source_topic_series": int(predictions.groupby(["source", "topic"]).ngroups),
        "minimum_prior_source_topic_dates": 3,
        "shrinkage_prior_dates": SHRINKAGE_PRIOR_DATES,
        "topic_only_mse": topic_mse,
        "source_topic_shrunk_mse": source_mse,
        "mse_skill_vs_topic_only": float(1 - source_mse / topic_mse) if topic_mse else None,
        "topic_only_mae": float(predictions.topic_abs_error.mean()),
        "source_topic_shrunk_mae": float(predictions.source_topic_abs_error.mean()),
        "mean_mse_improvement_per_date": float(date_diff.mean()),
        "date_cluster_bootstrap_95pct_ci_mse_improvement": [
            float(np.quantile(bootstrap, 0.025)), float(np.quantile(bootstrap, 0.975))
        ] if bootstrap else None,
    }


def make_result(records: pd.DataFrame) -> dict:
    daily = source_topic_days(records)
    groups = daily.groupby(["source", "topic"]).agg(
        source_topic_days=("date", "size"),
        months=("date", lambda s: s.dt.to_period("M").nunique()),
    )
    return {
        "status": "exploratory; selected/irregular headline sample; not confirmatory",
        "sample": {
            "eligible_headlines": int(len(records)),
            "sources": int(records.source.nunique()),
            "topics": int(records.selective_primary_topic.nunique()),
            "source_topic_pairs": int(len(groups)),
            "date_start": str(records.date.min().date()),
            "date_end": str(records.date.max().date()),
            "source_topic_pairs_at_least_5_days": int(groups.source_topic_days.ge(5).sum()),
            "source_topic_pairs_at_least_6_months": int(groups.months.ge(6).sum()),
            "source_topic_pairs_at_least_12_months": int(groups.months.ge(12).sum()),
        },
        "lag_persistence": lag_analysis(daily),
        "sequential_forecast": sequential_baseline(daily),
    }


def render_report(result: dict) -> str:
    sample = result["sample"]
    lag = result["lag_persistence"]["lags"]
    forecast = result["sequential_forecast"]
    lines = [
        "# Source-Topic Sentiment Persistence v1",
        "",
        "Status: exploratory results, 2026-11-26. The sample is selected and irregular;",
        "these results are not confirmatory and do not establish editorial bias.",
        "",
        "## Question and Construction",
        "",
        "Does an outlet's sentiment on a topic persist beyond the tone shared by other",
        "outlets covering that same topic on the same date? Does a prior-only source-topic",
        "baseline improve prediction of later source-topic-day sentiment over a topic-only",
        "baseline? The outcomes are headline-derived ratings, not investor beliefs.",
        "",
        "The analysis uses auto-accepted, usable, market-relevant, resolved A-E labels.",
        "A-E are mapped to -1, -0.5, 0, 0.5, 1 for this exploratory calculation. Headlines",
        "are deduplicated within source, duplicate group, and topic, then averaged to",
        "source-topic-calendar-day cells. For each cell with peer coverage, the relative",
        "sentiment residual is its score minus the equal-weight mean of other sources on the",
        "same topic and date. Autocorrelation is estimated on consecutive observed matched",
        "dates, within-source-topic centered, and reported by maximum gap. This removes stable",
        "source-topic offsets and common same-day topic tone, but not all event-composition",
        "differences.",
        "",
        "The sequential comparison predicts each source-topic-day using only earlier dates.",
        "It compares the prior topic-date mean with a source-topic mean shrunk toward that",
        "topic mean (five prior dates as the fixed shrinkage prior; at least three prior",
        "source-topic dates required). MSE uncertainty resamples publication dates.",
        "",
        "## Coverage",
        "",
        f"- Eligible headlines: {sample['eligible_headlines']:,} across {sample['sources']:,} sources and {sample['topics']} topics.",
        f"- Source-topic pairs: {sample['source_topic_pairs']:,}; {sample['source_topic_pairs_at_least_5_days']} have at least five observed days.",
        f"- {sample['source_topic_pairs_at_least_6_months']} pairs span six distinct months; {sample['source_topic_pairs_at_least_12_months']} span twelve.",
        f"- Date range: {sample['date_start']} to {sample['date_end']}; collection is highly uneven.",
        "",
        "## Results",
        "",
        "### Shared-tone-adjusted persistence",
        "",
        "| Maximum gap | Lag pairs | Series | Within-series r (cluster 95% CI) | Slope | Median gap |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for gap in GAP_LIMITS:
        value = lag[str(gap)]
        r = value["pearson_r_within_series_centered"]
        slope = value["ols_slope_within_series_centered"]
        fmt = lambda x: "n/a" if x is None or not np.isfinite(x) else f"{x:.3f}"
        r_ci = value["pearson_r_source_topic_cluster_bootstrap_95pct_ci"]
        r_text = fmt(r)
        if r_ci:
            r_text += f" [{r_ci[0]:.3f}, {r_ci[1]:.3f}]"
        median_gap = value["median_gap_days"]
        median_gap_text = "n/a" if median_gap is None else f"{median_gap:.0f} days"
        lines.append(
            f"| {gap} days | {value['lag_pairs']} | {value['source_topic_series']} | "
            f"{r_text} | {fmt(slope)} | {median_gap_text} |"
        )
    lines.extend(["", "### Prior-only baseline comparison", ""])
    if forecast.get("evaluated_source_topic_days", 0):
        ci = forecast["date_cluster_bootstrap_95pct_ci_mse_improvement"]
        lines.extend([
            f"The sequential test evaluated {forecast['evaluated_source_topic_days']:,} source-topic-day cells on {forecast['distinct_dates']:,} dates across {forecast['source_topic_series']:,} series.",
            f"- Topic-only MSE: {forecast['topic_only_mse']:.4f}; shrunk source-topic MSE: {forecast['source_topic_shrunk_mse']:.4f}.",
            f"- MSE skill relative to topic-only: {forecast['mse_skill_vs_topic_only']:.1%}.",
            f"- Date-cluster bootstrap 95% CI for MSE improvement (topic minus source-topic): [{ci[0]:.4f}, {ci[1]:.4f}].",
            f"- MAE: topic-only {forecast['topic_only_mae']:.4f}; shrunk source-topic {forecast['source_topic_shrunk_mae']:.4f}.",
        ])
    else:
        lines.append("Insufficient prior observations for an out-of-sample comparison.")
    lines.extend([
        "",
        "Across matched source-topic series, the estimated relative-tone association",
        "is negative at all three gap thresholds: deviations from same-day peer coverage",
        "tend to reverse rather than persist in this sample. The source-topic forecast",
        "baseline does not improve MSE, and the small MAE difference does not establish",
        "a practical advantage.",
        "",
        "## Interpretation and Limits",
        "",
        "Even a positive lag association would be evidence of persistence in relative",
        "outlet tone, not proof of bias. A source-topic baseline can also encode story-selection",
        "patterns or unobserved event mix. The forecast comparison is prequential (each",
        "prediction uses only earlier observations), but it is not an untouched holdout:",
        "this dataset was selected around events, has sparse gaps, and sentiment labels are",
        "model-derived. Date-clustered uncertainty does not solve selection or annotation",
        "uncertainty.",
        "",
        "Treat this run as a feasibility signal. Validate any apparent source adjustment",
        "on a broader, systematically collected corpus with event-matched comparisons and",
        "human-checked sentiment. Do not treat the residual as corrected 'true' sentiment",
        "or feed it into market-outcome tests yet.",
        "",
        "## Reproduction",
        "",
        "    /home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.evaluate_source_topic_persistence",
        "",
        "Full machine-readable output: research/sentiment/artifacts/source_topic_persistence_v1.json",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    records = load_observations(CORPUS, OLD_LABELS, NEW_LABELS)
    result = make_result(records)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    OUT_MD.write_text(render_report(result), encoding="utf-8")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Freeze and evaluate the exploratory local-snapshot experiment sequence."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import norm, t
from statsmodels.stats.multitest import multipletests

from research.sentiment.build_distribution_features import SCORES, expand_windows
from research.sentiment.build_shape_atlas import cell_shape
from research.sentiment.evaluate_shape_outcomes import make_market_panel, thin_dates
from research.sentiment.explore_local_snapshot import resolved_rows, temporal_components
from research.sentiment.offline_labeler.label_offline import sha256_file
from research.sentiment.validate_offline_labels import read_jsonl

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
TOPICS = ("russia_ukraine", "iran_israel")
OUT = HERE / "artifacts/local_snapshot_experiments_v1"
OVERLAY = HERE / "local_snapshot_topic_exclusions_v1.json"
MARKET = ROOT / "data/market_panel.csv"
CORPUS = ROOT / "data/topic_family_v2_selective_assignments.parquet"
EDA = HERE / "artifacts/local_snapshot_eda_v1"
SNAPSHOT = ROOT / "tmp/sentiment_labels_review"
BASE = [
    "mean_score", "mean_squared", "log_news_count", "log_resolved_count",
    "source_count", "largest_source_share",
    "past_rv5", "VIX", "past_return5", "past_log_volume20",
]
CONTROL_MARKET = ["past_rv5", "VIX", "past_return5", "past_log_volume20"]
FEATURES = {
    "polarization": ["polarization"],
    "variance": ["variance_score"],
    "components": ["within_session_variance", "between_session_variance"],
}
PRIMARY = "log_future_rv5"
SECONDARY = [
    "log_future_abs_return1", "log_future_downside_rv5",
    "future_abnormal_log_volume",
]


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, default=int, allow_nan=False) + "\n")


def features(group):
    row = cell_shape(group)
    rated = resolved_rows(group)
    if rated.empty:
        return row
    counts = rated.source.value_counts()
    row["largest_source_share"] = float(counts.iloc[0] / len(rated))
    row["guardian_share"] = float(rated.source.eq("The Guardian").mean())
    row["nyt_share"] = float(rated.source.eq("The New York Times").mean())
    score = rated.assign(score=rated.equity_sentiment.map(SCORES))
    source_moments = score.groupby("source").agg(
        mean=("score", "mean"), second=("score", lambda x: float((x ** 2).mean()))
    )
    row["balanced_mean"] = float(source_moments["mean"].mean())
    row["balanced_variance"] = float(
        source_moments.second.mean() - row["balanced_mean"] ** 2
    )
    row["balanced_polarization"] = float(
        4 * row["source_balanced_p_negative"] * row["source_balanced_p_positive"]
    )
    row.update(temporal_components(rated))
    return row


def prepare(output):
    if output.exists():
        raise FileExistsError("Use a new output directory; freeze already exists")
    output.mkdir(parents=True)
    source_summary = json.loads((SNAPSHOT / "summary.json").read_text())
    if sha256_file(SNAPSHOT / "labels.jsonl") != source_summary["validation"]["labels_sha256"]:
        raise ValueError("Labels differ from validated snapshot")
    if sha256_file(CORPUS) != source_summary["topic_corpus_sha256"]:
        raise ValueError("Topic corpus differs from validated snapshot")
    corpus = pd.read_parquet(CORPUS)
    labels = pd.DataFrame(read_jsonl(SNAPSHOT / "labels.jsonl"))
    overlay = json.loads(OVERLAY.read_text())
    excluded = set(overlay["exclusions"])
    accepted = corpus.loc[
        corpus.selective_route.eq("auto_accept")
        & corpus.selective_primary_topic.isin(TOPICS)
    ].copy()
    # Apply the topic overlay before computing attention counts or completeness.
    accepted = accepted.loc[~(
        accepted.selective_primary_topic.eq("iran_israel")
        & accepted.duplicate_group_id.isin(excluded)
    )]
    sessions = pd.DatetimeIndex(pd.to_datetime(
        pd.read_csv(MARKET, usecols=["Date"]).Date
    ).sort_values().unique())
    conflicts = pd.read_parquet(EDA / "publication_year_conflicts.parquet")
    conflict_ids = set(conflicts.sample_id)
    rows = []
    rejected = []
    for lookback in (3, 1):
        expected = expand_windows(accepted, sessions, lookback).drop_duplicates(
            ["window_end", "selective_primary_topic", "source", "duplicate_group_id"]
        )
        expected["saved"] = expected.duplicate_group_id.isin(labels.sample_id)
        expected_groups = expected.groupby(["window_end", "selective_primary_topic"])
        labeled = expected.loc[expected.saved].merge(
            labels, left_on="duplicate_group_id", right_on="sample_id",
            validate="many_to_one",
        )
        # A headline's own session is distinct from its trailing window end.
        original_sessions = expand_windows(
            accepted[["record_id", "published_utc"]], sessions, 1
        ).set_index("record_id").window_end
        labeled["news_session"] = labeled.record_id.map(original_sessions)
        for (window, topic), group in labeled.groupby(["window_end", "selective_primary_topic"]):
            full = expected_groups.get_group((window, topic))
            key = {"window_end": window, "topic_family": topic, "lookback": lookback}
            if not full.saved.all():
                rejected.append({**key, "reason": "incomplete_labeled_coverage"})
                continue
            if full.duplicate_group_id.isin(conflict_ids).any():
                rejected.append({**key, "reason": "explicit_publication_year_conflict"})
                continue
            if sessions.get_loc(pd.Timestamp(window)) < lookback - 1:
                rejected.append({**key, "reason": "insufficient_leading_calendar_history"})
                continue
            row = features(group)
            if not row["eligible_h5_s3_relevant"]:
                continue
            rows.append({**key, "variant": "headline_weighted", **row})
            if lookback == 3:
                rated = resolved_rows(group)
                dominant = rated.source.value_counts().index[0]
                dropped = group.loc[~group.source.eq(dominant)]
                alternative = features(dropped)
                if alternative["eligible_h5_s3_relevant"]:
                    rows.append({
                        **key, "variant": "drop_dominant_source", **alternative,
                    })
    panel = pd.DataFrame(rows)
    panel.to_parquet(output / "frozen_features.parquet", index=False)
    write_json(output / "rejected_windows.json", rejected)
    protocol = {
        "status": "frozen before inspecting local-snapshot outcome results",
        "topics": list(TOPICS),
        "forecast_origin": "close of t+1; feature window ends t",
        "market_controls": "observations through close t+1",
        "primary_outcome": "log RV from returns ending t+2 through t+6",
        "baseline_columns": BASE,
        "primary_features": ["polarization", "variance_score"],
        "primary_inference_family": "two pooled-topic feature tests; Holm adjustment",
        "secondary_families": (
            "four topic-specific primary-outcome tests; "
            "nine component/equality tests; 18 secondary-outcome tests, BH within each family"
        ),
        "split": "train before 2022; test 2022, purging targets before evaluation news begins",
        "purge": "training target_end < first evaluation feature_start",
        "expanding_evaluation": "monthly origins from 2021-07; at least max(40,4*p) training rows",
        "association_uncertainty": "20-market-session clusters; t intervals with G-1 df",
        "forecast_uncertainty": "2000 resamples of 20-session blocks of paired losses",
        "precision_simulation": (
            "299 fixed-design wild time-block residual draws; imposed log-RV effects "
            "0, 0.05, 0.10, 0.20 per SD; approximate conditional power, not observed power"
        ),
        "sensitivity_order": [
            "eight_headlines_four_sources", "source_balanced", "six_session_thinning",
            "source_composition_controls", "unresolved_share_control", "drop_dominant_source",
            "one_session_matched_dates",
        ],
        "source_overlay": str(OVERLAY.relative_to(ROOT)),
        "counts": panel.groupby(
            ["lookback", "variant", "topic_family"]
        ).size().rename("rows").reset_index().to_dict("records"),
        "input_sha256": {
            str(path.relative_to(ROOT)): sha256_file(path)
            for path in (CORPUS, SNAPSHOT / "labels.jsonl", OVERLAY, MARKET,
                         EDA / "publication_year_conflicts.parquet", Path(__file__))
        },
        "frozen_features_sha256": sha256_file(output / "frozen_features.parquet"),
        "limitations": [
            "Local human-reference validation is deferred.",
            "Earlier research inspected these historical market periods.",
            "Date-only headlines and a marker-conflict screen do not establish original publication timing.",
            "Known topic exclusions are targeted; broad topic membership is not exhaustively re-audited.",
        ],
    }
    write_json(output / "protocol.json", protocol)
    print(panel.groupby(["lookback", "variant", "topic_family"]).size().to_string())


def attach_market(features_frame, market):
    market = make_market_panel(market)
    # t+1 is fully observed at prediction time, so use those available controls.
    for col in CONTROL_MARKET:
        market[col] = market[col].shift(-1)
    market["feature_start_index"] = market.session_index - 2
    market["target_end_index"] = market.session_index + 6
    result = features_frame.copy()
    result["window_end"] = pd.to_datetime(result.window_end)
    result = result.merge(market, left_on="window_end", right_on="Date", validate="many_to_one")
    result["feature_start_index"] = result.session_index - result.lookback + 1
    result["time_block"] = (result.session_index // 20).astype(int)
    result["mean_squared"] = result.mean_score ** 2
    result["log_news_count"] = np.log1p(result.headline_count_deduped)
    result["log_resolved_count"] = np.log1p(result.resolved_count)
    result["source_count"] = result.resolved_source_count
    return result


def design(frame, feature_columns, reference=None, linear_mean=False, extra=()):
    reference = frame if reference is None else reference
    columns = [col for col in BASE if not (linear_mean and col == "mean_squared")]
    columns += list(extra) + list(feature_columns)
    data = {"const": np.ones(len(frame))}
    scales = {}
    for col in columns:
        center = float(reference[col].mean())
        sd = float(reference[col].std(ddof=0))
        if not np.isfinite(sd) or sd < 1e-12:
            sd = 1.0
        scales[col] = sd
        data[col] = (frame[col].to_numpy(dtype=float) - center) / sd
    if reference.topic_family.nunique() > 1:
        data["topic_iran_israel"] = frame.topic_family.eq("iran_israel").astype(float).to_numpy()
    return pd.DataFrame(data, index=frame.index), scales


def fitted(frame, outcome, feature_columns, linear_mean=False, extra=()):
    x, scales = design(frame, feature_columns, linear_mean=linear_mean, extra=extra)
    rank = np.linalg.matrix_rank(x.to_numpy()) if len(frame) else 0
    groups = frame.time_block.nunique()
    if len(frame) < max(30, 2 * len(x.columns)) or groups < 6 or rank < len(x.columns):
        return None, x, scales
    model = sm.OLS(frame[outcome], x).fit(
        cov_type="cluster", cov_kwds={"groups": frame.time_block, "use_correction": True}
    )
    return model, x, scales


def association(frame, outcome, feature_columns, linear_mean=False, extra=()):
    model, x, scales = fitted(frame, outcome, feature_columns, linear_mean, extra)
    condition = float(np.linalg.cond(x)) if len(frame) else float("inf")
    metadata = {
        "rows": len(frame), "dates": int(frame.window_end.nunique()),
        "time_blocks": int(frame.time_block.nunique()), "parameters": len(x.columns),
        "rank": int(np.linalg.matrix_rank(x)) if len(frame) else 0,
        "condition_number": condition if np.isfinite(condition) else None,
    }
    if model is None:
        return {**metadata, "status": "insufficient_rows_blocks_or_rank"}
    df = metadata["time_blocks"] - 1
    cutoff = float(t.ppf(0.975, df))
    result = {
        **metadata, "status": "ok",
        "adjusted_r_squared": float(model.rsquared_adj),
        "aic": float(model.aic), "bic": float(model.bic),
        "features": {},
    }
    for col in feature_columns:
        estimate, se = float(model.params[col]), float(model.bse[col])
        p = float(2 * t.sf(abs(estimate / se), df)) if se > 0 else None
        result["features"][col] = {
            "standardized_effect": estimate, "se": se,
            "ci95": [estimate - cutoff * se, estimate + cutoff * se],
            "p": p, "raw_scale_per_unit": estimate / scales[col],
        }
    if len(feature_columns) == 1:
        col = feature_columns[0]
        base_x = x.drop(columns=[col])
        residual = x[col].to_numpy() - base_x.to_numpy() @ np.linalg.lstsq(
            base_x, x[col], rcond=None
        )[0]
        result["feature_fraction_variation_after_baseline"] = float(np.var(residual))
    if len(feature_columns) == 2:
        contrast = np.zeros(len(x.columns))
        first, second = feature_columns
        contrast[x.columns.get_loc(first)] = 1 / scales[first]
        contrast[x.columns.get_loc(second)] = -1 / scales[second]
        difference = float(contrast @ model.params)
        se = float(np.sqrt(max(0.0, contrast @ model.cov_params() @ contrast)))
        result["equal_raw_component_coefficients"] = {
            "difference": difference, "se": se,
            "p": float(2 * t.sf(abs(difference / se), df)) if se else None,
        }
    return result


def train_test_masks(frame, test_start, test_end=None):
    test = frame.window_end.ge(test_start)
    if test_end is not None:
        test &= frame.window_end.lt(test_end)
    if not test.any():
        return pd.Series(False, index=frame.index), test
    first_information = int(frame.loc[test, "feature_start_index"].min())
    train = frame.window_end.lt(test_start) & frame.target_end_index.lt(first_information)
    return train, test


def predict_comparison(frame, outcome, train, test, extra=()):
    names = {"baseline": [], **FEATURES}
    predictions = frame.loc[test, ["window_end", "session_index", "time_block", "topic_family", outcome]].copy()
    minimum_train = 40
    for name, columns in names.items():
        x_train, _ = design(frame.loc[train], columns, reference=frame.loc[train], extra=extra)
        minimum_train = max(minimum_train, 4 * len(x_train.columns))
        if train.sum() < minimum_train or not test.any():
            return None
        if np.linalg.matrix_rank(x_train) < len(x_train.columns):
            return None
        x_test, _ = design(frame.loc[test], columns, reference=frame.loc[train], extra=extra)
        beta = np.linalg.lstsq(x_train, frame.loc[train, outcome], rcond=None)[0]
        predictions[name] = x_test.to_numpy() @ beta
    return predictions


def loss_summary(predictions, outcome, seed=20261213):
    rng = np.random.default_rng(seed)
    errors = predictions[["baseline", *FEATURES]].sub(predictions[outcome], axis=0)
    squared = errors ** 2
    blocks = squared.groupby(predictions.time_block).sum()
    draws = rng.integers(0, len(blocks), size=(2000, len(blocks)))
    baseline_boot = blocks.baseline.to_numpy()[draws].sum(axis=1)
    result = {
        "rows": len(predictions), "dates": int(predictions.window_end.nunique()),
        "time_blocks": len(blocks), "models": {},
    }
    baseline_sse = float(squared.baseline.sum())
    for name in squared:
        boot = blocks[name].to_numpy()[draws].sum(axis=1)
        gains = 1 - boot / np.maximum(baseline_boot, 1e-15)
        result["models"][name] = {
            "rmse": float(np.sqrt(squared[name].mean())),
            "mae": float(errors[name].abs().mean()),
            "incremental_oos_r2": float(1 - squared[name].sum() / baseline_sse),
            "incremental_oos_r2_block_ci95": np.quantile(gains, [0.025, 0.975]).tolist(),
        }
    return result


def forecasts(frame, outcome, extra=()):
    train, test = train_test_masks(frame, pd.Timestamp("2022-01-01"))
    prediction = predict_comparison(frame, outcome, train, test, extra)
    result = {
        "train_rows": int(train.sum()), "test_rows": int(test.sum()),
        "purged_training_rows": int((frame.window_end.lt("2022-01-01") & ~train).sum()),
        "train_last_target_index": int(frame.loc[train, "target_end_index"].max()) if train.any() else None,
        "test_first_information_index": int(frame.loc[test, "feature_start_index"].min()) if test.any() else None,
    }
    result["fixed_2022_split"] = (
        loss_summary(prediction, outcome) if prediction is not None else {"status": "insufficient_training_or_rank"}
    )
    monthly_predictions = []
    fold_info = []
    for month in pd.date_range("2021-07-01", "2022-07-01", freq="MS"):
        train, test = train_test_masks(frame, month, month + pd.offsets.MonthBegin(1))
        predicted = predict_comparison(frame, outcome, train, test, extra)
        if predicted is None:
            continue
        monthly_predictions.append(predicted)
        fold_info.append({"month": month.strftime("%Y-%m"), "train": int(train.sum()), "test": int(test.sum())})
    result["monthly_expanding"] = (
        {**loss_summary(pd.concat(monthly_predictions), outcome), "folds": fold_info}
        if monthly_predictions else {"status": "insufficient_training_or_rank"}
    )
    predictions = []
    if prediction is not None:
        predictions.append(prediction.assign(evaluation="fixed_2022"))
    predictions.extend(piece.assign(evaluation="monthly_expanding") for piece in monthly_predictions)
    return result, pd.concat(predictions) if predictions else pd.DataFrame()


def wild_precision(frame, outcome, feature):
    model, x, _ = fitted(frame, outcome, [feature])
    if model is None:
        return {"status": "insufficient_rows_blocks_or_rank"}
    matrix = x.to_numpy()
    inverse = np.linalg.pinv(matrix)
    groups, codes = np.unique(frame.time_block, return_inverse=True)
    rng = np.random.default_rng(20261213)
    shocks = rng.choice([-1.0, 1.0], size=(len(groups), 299))
    simulated_noise = model.resid.to_numpy()[:, None] * shocks[codes]
    coefficients = inverse @ simulated_noise
    residuals = simulated_noise - matrix @ coefficients
    j = x.columns.get_loc(feature)
    cluster_scores = np.stack([
        inverse[j, codes == g] @ residuals[codes == g] for g in range(len(groups))
    ])
    n, p = matrix.shape
    correction = len(groups) / (len(groups) - 1) * (n - 1) / (n - p)
    standard_errors = np.sqrt(correction * (cluster_scores ** 2).sum(axis=0))
    threshold = t.ppf(0.975, len(groups) - 1)
    return {
        "status": "approximate_fixed_design_wild_time_block_simulation",
        "draws": 299, "time_blocks": len(groups),
        "conditional_detection_rates": {
            str(delta): float((np.abs(
                (coefficients[j] + delta) / np.maximum(standard_errors, 1e-15)
            ) > threshold).mean())
            for delta in (0.0, 0.05, 0.10, 0.20)
        },
        "approximate_80pct_mde_from_cluster_se": float(
            (threshold + norm.ppf(0.80)) * model.bse[feature]
        ),
    }


def evaluate(output):
    protocol = json.loads((output / "protocol.json").read_text())
    if sha256_file(output / "frozen_features.parquet") != protocol["frozen_features_sha256"]:
        raise ValueError("Frozen features changed")
    for path, digest in protocol["input_sha256"].items():
        if sha256_file(ROOT / path) != digest:
            raise ValueError("Frozen input changed: " + path)
    features_frame = pd.read_parquet(output / "frozen_features.parquet")
    joined = attach_market(features_frame, pd.read_csv(MARKET))
    primary = joined.loc[joined.lookback.eq(3) & joined.variant.eq("headline_weighted")].copy()
    complete_cols = BASE + [
        PRIMARY, "polarization", "variance_score",
        "within_session_variance", "between_session_variance",
    ]
    primary = primary.dropna(subset=complete_cols).reset_index(drop=True)
    scopes = {
        "russia_ukraine": primary.loc[primary.topic_family.eq("russia_ukraine")],
        "iran_israel": primary.loc[primary.topic_family.eq("iran_israel")],
        "pooled_topics": primary,
    }
    results, predictions = {}, []
    families = {"primary_pooled": [], "topic_specific": [], "components": [], "secondary": []}
    for scope, frame in scopes.items():
        associations = {
            name: association(frame, PRIMARY, columns)
            for name, columns in FEATURES.items()
        }
        diagnostic = association(frame, PRIMARY, ["variance_score"], linear_mean=True)
        forecast, predicted = forecasts(frame, PRIMARY)
        if len(predicted):
            predictions.append(predicted.assign(scope=scope))
        result = {
            "date_range": [str(frame.window_end.min().date()), str(frame.window_end.max().date())],
            "associations": associations, "linear_mean_variance_diagnostic": diagnostic,
            "forecast": forecast,
            "precision": {name: wild_precision(frame, PRIMARY, columns[0])
                          for name, columns in FEATURES.items() if len(columns) == 1},
            "sensitivities": {}, "secondary": {},
        }
        for name in ("polarization", "variance"):
            record = associations[name]
            if record["status"] == "ok":
                family = "primary_pooled" if scope == "pooled_topics" else "topic_specific"
                families[family].append(record["features"][FEATURES[name][0]])
        component = associations["components"]
        if component["status"] == "ok":
            families["components"].extend(component["features"].values())
            families["components"].append(component["equal_raw_component_coefficients"])
        sensitivity_frames = {
            "eight_headlines_four_sources": (frame.loc[frame.eligible_h8_s4_relevant.eq(1)].copy(), ()),
            "source_balanced": (frame.copy(), ()),
            "six_session_thinning": (thin_dates(frame), ()),
            "source_composition_controls": (frame, ("guardian_share", "nyt_share")),
            "unresolved_share_control": (frame, ("unresolved_share_relevant",)),
            "drop_dominant_source": (
                joined.loc[
                    joined.lookback.eq(3) & joined.variant.eq("drop_dominant_source")
                    & joined.topic_family.isin(frame.topic_family.unique())
                ].dropna(subset=complete_cols).copy(), ()
            ),
        }
        balanced = sensitivity_frames["source_balanced"][0]
        balanced["mean_score"] = balanced.balanced_mean
        balanced["mean_squared"] = balanced.balanced_mean ** 2
        balanced["variance_score"] = balanced.balanced_variance
        balanced["polarization"] = balanced.balanced_polarization
        for name, (sample, extra) in sensitivity_frames.items():
            result["sensitivities"][name] = {
                feature: association(sample, PRIMARY, FEATURES[feature], extra=extra)
                for feature in ("polarization", "variance")
            }
        daily = joined.loc[
            joined.lookback.eq(1) & joined.variant.eq("headline_weighted")
            & joined.topic_family.isin(frame.topic_family.unique())
        ].dropna(subset=complete_cols)
        keys = ["topic_family", "window_end"]
        matched = daily[keys].merge(frame[keys], on=keys, validate="one_to_one")
        for label, sample in (("one_session", daily), ("three_session", frame)):
            sample = sample.merge(matched, on=keys, validate="one_to_one")
            result["sensitivities"][label + "_matched_dates"] = {
                feature: association(sample, PRIMARY, FEATURES[feature])
                for feature in ("polarization", "variance")
            }
        for outcome in SECONDARY:
            sample = frame.dropna(subset=[outcome])
            result["secondary"][outcome] = {}
            for name in ("polarization", "variance"):
                record = association(sample, outcome, FEATURES[name])
                result["secondary"][outcome][name] = record
                if record["status"] == "ok":
                    families["secondary"].append(record["features"][FEATURES[name][0]])
        results[scope] = result
    for name, entries in families.items():
        usable = [entry for entry in entries if entry["p"] is not None]
        adjusted = multipletests(
            [entry["p"] for entry in usable],
            method="holm" if name == "primary_pooled" else "fdr_bh",
        )[1] if usable else []
        for entry, q in zip(usable, adjusted):
            entry["adjusted_p"] = float(q)
            entry["adjustment_family"] = name
    final = {
        "status": "exploratory local-label results; validation deferred; historical periods previously inspected",
        "protocol": protocol, "results": results,
    }
    write_json(output / "results.json", final)
    if predictions:
        pd.concat(predictions).to_parquet(output / "predictions.parquet", index=False)
    plot_results(results, output)
    print_summary(results)


def print_summary(results):
    for scope, result in results.items():
        print(scope)
        for name in ("polarization", "variance", "components"):
            record = result["associations"][name]
            print(name, json.dumps(record))
        print("forecast", json.dumps(result["forecast"]))
        print("precision", json.dumps(result["precision"]))


def plot_results(results, output):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    colors = {"polarization": "#277d78", "variance": "#b65f46"}
    for i, (scope, result) in enumerate(results.items()):
        for name, offset in (("polarization", -0.12), ("variance", 0.12)):
            record = result["associations"][name]
            if record["status"] != "ok":
                continue
            feature = record["features"][FEATURES[name][0]]
            effect, ci = feature["standardized_effect"], feature["ci95"]
            axes[0].errorbar(
                effect, i + offset, xerr=[[effect - ci[0]], [ci[1] - effect]],
                fmt="o", color=colors[name], label=name if i == 0 else None,
            )
            forecast = result["forecast"]["fixed_2022_split"]
            if "models" in forecast:
                value = forecast["models"][name]
                ci = value["incremental_oos_r2_block_ci95"]
                effect = value["incremental_oos_r2"]
                # Bootstrap intervals need not contain the point estimate.
                axes[1].plot(ci, [i + offset, i + offset], color=colors[name])
                axes[1].plot(effect, i + offset, "o", color=colors[name])
    labels = [scope.replace("_", " ") for scope in results]
    for ax in axes:
        ax.axvline(0, color="#888888", linewidth=1)
        ax.set(yticks=range(len(labels)), yticklabels=labels)
        ax.invert_yaxis()
    axes[0].set(xlabel="Effect per feature SD on log future RV5", title="Association and cluster 95% interval")
    axes[1].set(xlabel="Incremental OOS R-squared vs nonlinear-mean baseline",
                title="2022 development evaluation; block 95% interval")
    axes[0].legend(frameon=False)
    fig.suptitle("Local snapshot: shape beyond mean and mean squared", fontsize=14)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    for extension in ("png", "pdf"):
        fig.savefig(output / ("primary_results." + extension), dpi=180, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--evaluate", action="store_true")
    args = parser.parse_args()
    if args.prepare_only == args.evaluate:
        parser.error("Choose --prepare-only or --evaluate")
    if args.prepare_only:
        prepare(args.output)
    else:
        if (args.output / "results.json").exists():
            raise FileExistsError("Refusing to overwrite experiment results")
        evaluate(args.output)


if __name__ == "__main__":
    main()

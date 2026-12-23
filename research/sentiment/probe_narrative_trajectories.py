#!/usr/bin/env python3
"""Bounded development forecast of model-rated news shares, without market outcomes."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from research.sentiment.build_production_input import ROUTE_PRIORITY

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
TOPICS = ("russia_ukraine", "iran_israel", "red_sea_houthi")
CLASSES = tuple("ABCDEU")
SHARES = ["p_" + c for c in CLASSES]
FEATURE_HASH = "5b5f1321253812682e5e4f3b8bdb013ccd7f080e414d38eb32d1e9fefae6527b"
CONFIG = {
    "bin_sessions": 3, "anchor": "first date in frozen calendar (2020-05-01)",
    "split_date": "2023-01-01", "max_triplet_calendar_days": 21,
    "primary_min_relevant": 5, "primary_min_sources": 3,
    "sensitivity_min_relevant": 8, "sensitivity_min_sources": 4,
    "ridge_alpha": 10.0, "scaling": "training rows only; StandardScaler",
    "target": "next-bin six A-E/U shares among usable relevant representatives",
    "controls": ["topic one-hot", "log1p relevant count", "log1p relevant sources",
                 "irrelevant share among usable representatives"],
    "added_features": "six current-minus-previous class-share changes only",
    "split_rule": "train target before split bin; evaluation previous bin at/after split bin",
    "identity_purge": "remove train triplets sharing expected IDs or normalized text with evaluation",
    "pooled_min_train": 60, "pooled_min_eval": 30,
    "pooled_min_train_origins": 40, "pooled_min_eval_origins": 20,
    "topic_fit_min_train": 30, "topic_fit_min_eval": 20,
    "climatology_shrinkage": 0.5,
    "primary_comparison": "current_plus_change MSE minus fitted_current MSE; negative favors change",
    "loss": "equal topic-bin weight, mean squared error over six shares; not headline Brier score",
    "sensitivity": "one stricter coverage gate, unchanged bins/split/penalty/features",
    "example_rule": "training-only same-topic histories; current L1 <= .20; opposite resolved-conditional mean changes >= .05; disjoint bins; skip all-U",
}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    def scalar(item):
        if isinstance(item, np.generic):
            return item.item()
        if isinstance(item, pd.Timestamp):
            return item.isoformat()
        raise TypeError(type(item).__name__)
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False, default=scalar) + "\n")


def reserve_output(path):
    Path(path).mkdir(parents=True, exist_ok=False)


def load_inputs():
    language = HERE / "artifacts/news_language_v1"
    eda = HERE / "artifacts/local_snapshot_eda_v2"
    snapshot = ROOT / "tmp/sentiment_labels_review_v2"
    corpus_path = ROOT / "data/topic_family_v2_selective_assignments.parquet"
    calendar_path = ROOT / "data/market_panel.csv"
    feature_path = language / "headline_text_features.parquet"
    manifests = [language / "summary.json", eda / "summary.json", snapshot / "summary.json"]
    parsed = [json.loads(p.read_text()) for p in manifests]
    checked = {}
    for manifest in parsed[:2]:
        for relative, expected in manifest["input_sha256"].items():
            path = ROOT / relative
            actual = checked.setdefault(relative, sha256(path))
            if actual != expected:
                raise ValueError("Manifest hash mismatch: " + relative)
    prior = parsed[2]
    labels_path = snapshot / "labels.jsonl"
    if (sha256(labels_path) != prior["validation"]["labels_sha256"]
            or sha256(corpus_path) != prior["topic_corpus_sha256"]
            or sha256(calendar_path) != prior["session_calendar_sha256"]):
        raise ValueError("Snapshot provenance mismatch")
    if sha256(feature_path) != FEATURE_HASH:
        raise ValueError("Feature parquet differs from parent-verified frozen hash")
    columns = ["record_id", "duplicate_group_id", "headline", "source", "published_utc",
               "selective_primary_topic", "selective_route"]
    corpus = pd.read_parquet(corpus_path, columns=columns)
    labels = pd.read_json(labels_path, lines=True, dtype=False)
    if labels.sample_id.duplicated().any():
        raise ValueError("Duplicate label ID")
    features = pd.read_parquet(feature_path)
    # Never load values from the market panel. Hashes above verify file identity only.
    sessions = pd.DatetimeIndex(pd.to_datetime(
        pd.read_csv(calendar_path, usecols=["Date"]).Date, errors="raise"
    ))
    if not sessions.is_monotonic_increasing or sessions.has_duplicates:
        raise ValueError("Calendar must be sorted and unique")
    representatives = (corpus.assign(priority=corpus.selective_route.map(ROUTE_PRIORITY))
                       .sort_values(["duplicate_group_id", "priority", "published_utc", "record_id"])
                       .drop_duplicates("duplicate_group_id"))
    representatives = representatives.merge(labels, left_on="duplicate_group_id", right_on="sample_id",
                                             validate="one_to_one")
    years = pd.to_numeric(representatives.headline.str.extract(r"\(Published (20\d{2})\)", expand=False), errors="coerce")
    bad_year = years.notna() & years.ne(pd.to_datetime(representatives.published_utc, utc=True).dt.year)
    expected = representatives.loc[
        representatives.selective_primary_topic.isin(TOPICS)
        & representatives.headline_usable.eq("Y") & ~bad_year
    ]
    if features.sample_id.duplicated().any() or set(features.sample_id) != set(expected.sample_id):
        raise ValueError("Feature membership differs from reconstructed representative membership")
    fields = ["headline", "source", "published_utc", "selective_primary_topic",
              "headline_usable", "market_relevance", "equity_sentiment", "duplicate_group_id"]
    first = features.set_index("sample_id").sort_index()[fields].astype(str)
    second = expected.set_index("sample_id").sort_index()[fields].astype(str)
    if not first.equals(second):
        raise ValueError("Feature content differs from corpus/frozen labels")
    for path in [feature_path, labels_path, corpus_path, calendar_path, *manifests, Path(__file__),
                 HERE / "test_narrative_trajectories.py"]:
        checked[str(path.relative_to(ROOT))] = sha256(path)
    return corpus, labels, features, sessions, checked


def assign_bins(frame, sessions):
    """Map UTC publication date to the next session, once, then to anchored bins."""
    dates = pd.to_datetime(frame.published_utc, utc=True, errors="raise", format="ISO8601").dt.tz_localize(None).dt.normalize()
    positions = sessions.searchsorted(dates, side="left")
    valid = dates.ge(sessions[0]).to_numpy() & (positions < len(sessions))
    work = frame.loc[valid].copy()
    work["session_index"] = positions[valid]
    work["mapped_session"] = sessions[positions[valid]].strftime("%Y-%m-%d")
    work["bin_id"] = positions[valid] // CONFIG["bin_sessions"]
    return work


def build_bins(corpus, labels, features, sessions):
    accepted = corpus.loc[corpus.selective_route.eq("auto_accept")
                          & corpus.selective_primary_topic.isin(TOPICS)]
    membership = assign_bins(accepted, sessions).drop_duplicates(
        ["selective_primary_topic", "bin_id", "source", "duplicate_group_id"]
    )
    membership["labeled"] = membership.duplicate_group_id.isin(labels.sample_id)
    years = pd.to_numeric(membership.headline.str.extract(r"\(Published (20\d{2})\)", expand=False), errors="coerce")
    membership["year_conflict"] = years.notna() & years.ne(pd.to_datetime(membership.published_utc, utc=True).dt.year)
    work = assign_bins(features, sessions)
    if not work.mapped_session.eq(work.news_session).all():
        raise ValueError("Session mapping differs from frozen news-language artifact")
    work["text_identity"] = work.clean_text.str.casefold()
    expected_groups = dict(tuple(membership.groupby(["selective_primary_topic", "bin_id"])))
    feature_groups = dict(tuple(work.groupby(["selective_primary_topic", "bin_id"])))
    rows = []
    snapshot_end = work.mapped_session.max()
    # Include absent/insufficient bins explicitly; never compress time by dropping them first.
    for topic in TOPICS:
        for bid in range(len(sessions) // 3):
            raw = expected_groups.get((topic, bid), membership.iloc[:0])
            group = feature_groups.get((topic, bid), work.iloc[:0])
            relevant = group.loc[group.market_relevance.eq("R") & group.equity_sentiment.isin(CLASSES)]
            count = len(relevant)
            shares = relevant.equity_sentiment.value_counts(normalize=True).reindex(CLASSES, fill_value=0)
            end = sessions[3 * bid + 2].strftime("%Y-%m-%d")
            rows.append({
                "topic": topic, "bin_id": bid,
                "start": sessions[3 * bid].strftime("%Y-%m-%d"), "end": end,
                "expected_source_ids": len(raw), "labeled_source_ids": int(raw.labeled.sum()),
                "expected_unique_ids": raw.duplicate_group_id.nunique(),
                "missing_ids": sorted(set(raw.loc[~raw.labeled, "duplicate_group_id"])),
                "expected_ids": sorted(set(raw.duplicate_group_id)),
                "complete": bool(len(raw) and raw.labeled.all()),
                "year_conflict": bool(raw.year_conflict.any()),
                "within_snapshot": bool(end <= snapshot_end),
                "usable_count": len(group), "n": count, "sources": relevant.source.nunique(),
                "resolved_n": int(relevant.equity_sentiment.isin(tuple("ABCDE")).sum()),
                "irrelevant_share": float(group.market_relevance.eq("I").mean()) if len(group) else None,
                "text_identities": sorted(set(group.text_identity)),
                **{name: float(shares[c]) if count else None for name, c in zip(SHARES, CLASSES)},
            })
    return pd.DataFrame(rows), membership, work


def eligible_bins(bins, min_n=5, min_sources=3):
    return (bins.complete & ~bins.year_conflict & bins.within_snapshot
            & bins.n.ge(min_n) & bins.sources.ge(min_sources))


def make_triplets(bins, min_n=5, min_sources=3):
    eligible = eligible_bins(bins, min_n, min_sources)
    lookup = {(row.topic, row.bin_id): row for row in bins.loc[eligible].itertuples()}
    rows = []
    for (topic, bid), current in sorted(lookup.items()):
        previous, target = lookup.get((topic, bid - 1)), lookup.get((topic, bid + 1))
        if previous is None or target is None:
            continue
        if (pd.Timestamp(target.end) - pd.Timestamp(previous.start)).days > CONFIG["max_triplet_calendar_days"]:
            continue
        row = {"topic": topic, "bin_id": bid, "previous_bin": bid - 1, "target_bin": bid + 1,
               "previous_start": previous.start, "origin": current.end, "target_end": target.end,
               "log_n": float(np.log1p(current.n)), "log_sources": float(np.log1p(current.sources)),
               "irrelevant_share": current.irrelevant_share,
               "footprint_ids": sorted(set(previous.expected_ids + current.expected_ids + target.expected_ids)),
               "footprint_text": sorted(set(previous.text_identities + current.text_identities + target.text_identities))}
        for name in SHARES:
            row[name] = getattr(current, name)
            row["delta_" + name] = getattr(current, name) - getattr(previous, name)
            row["target_" + name] = getattr(target, name)
        rows.append(row)
    columns = ["topic", "bin_id", "previous_bin", "target_bin", "previous_start", "origin", "target_end",
               "log_n", "log_sources", "irrelevant_share", "footprint_ids", "footprint_text"]
    return pd.DataFrame(rows, columns=columns + SHARES + ["delta_" + x for x in SHARES] + ["target_" + x for x in SHARES])


def chronological_split(triplets, bins):
    boundary = int(bins.loc[bins.start.ge(CONFIG["split_date"]), "bin_id"].min())
    work = triplets.copy()
    work["split"] = "boundary_purge"
    work.loc[work.target_bin.lt(boundary), "split"] = "train"
    work.loc[work.previous_bin.ge(boundary), "split"] = "evaluation"
    evaluation = work.loc[work.split.eq("evaluation")]
    ids = {x for group in evaluation.footprint_ids for x in group}
    texts = {x for group in evaluation.footprint_text for x in group}
    for i, row in work.loc[work.split.eq("train")].iterrows():
        if ids.intersection(row.footprint_ids) or texts.intersection(row.footprint_text):
            work.loc[i, "split"] = "identity_purge"
    assert_split_disjoint(work)
    return work, boundary


def assert_split_disjoint(work):
    train, evaluation = (work.loc[work.split.eq(s)] for s in ("train", "evaluation"))
    if not len(train) or not len(evaluation):
        return
    if train.target_bin.max() >= evaluation.previous_bin.min():
        raise AssertionError("Calendar bins overlap across train/evaluation footprints")
    if train.target_end.max() >= evaluation.previous_start.min():
        raise AssertionError("Dates overlap across train/evaluation footprints")
    for field in ("footprint_ids", "footprint_text"):
        first = {x for group in train[field] for x in group}
        second = {x for group in evaluation[field] for x in group}
        if first.intersection(second):
            raise AssertionError("Headline identity crosses split: " + field)


def feature_matrix(frame, changes=False):
    columns = SHARES + ["log_n", "log_sources", "irrelevant_share"]
    if changes:
        columns += ["delta_" + x for x in SHARES]
    return np.column_stack([frame[columns].to_numpy(dtype=float),
                            *[frame.topic.eq(topic).to_numpy(dtype=float) for topic in TOPICS]])


def project_simplex(values):
    """Euclidean projection onto nonnegative class shares summing to one."""
    values = np.asarray(values, dtype=float)
    sorted_values = np.sort(values, axis=1)[:, ::-1]
    offsets = (np.cumsum(sorted_values, axis=1) - 1) / np.arange(1, values.shape[1] + 1)
    rho = (sorted_values > offsets).sum(axis=1) - 1
    threshold = offsets[np.arange(len(values)), rho]
    return np.maximum(values - threshold[:, None], 0)


def fitted_predictions(train, evaluation, changes=False):
    scaler = StandardScaler()
    xtrain = scaler.fit_transform(feature_matrix(train, changes))
    model = Ridge(alpha=CONFIG["ridge_alpha"], fit_intercept=True)
    model.fit(xtrain, train[["target_" + x for x in SHARES]].to_numpy(dtype=float))
    prediction = project_simplex(model.predict(scaler.transform(feature_matrix(evaluation, changes))))
    return prediction, {"scaler_mean": scaler.mean_.tolist(), "scaler_scale": scaler.scale_.tolist(),
                        "coefficients": model.coef_.tolist(), "intercept": model.intercept_.tolist()}


def support(work):
    result = {}
    for topic in ("pooled", *TOPICS):
        sub = work if topic == "pooled" else work.loc[work.topic.eq(topic)]
        result[topic] = {s: {"rows": int(sub.split.eq(s).sum()),
                             "origins": int(sub.loc[sub.split.eq(s), "bin_id"].nunique())}
                         for s in ("train", "evaluation", "boundary_purge", "identity_purge")}
    return result


def can_fit(counts, pooled=True):
    train, evaluation = counts["train"], counts["evaluation"]
    if pooled:
        return (train["rows"] >= CONFIG["pooled_min_train"] and evaluation["rows"] >= CONFIG["pooled_min_eval"]
                and train["origins"] >= CONFIG["pooled_min_train_origins"]
                and evaluation["origins"] >= CONFIG["pooled_min_eval_origins"])
    return train["rows"] >= CONFIG["topic_fit_min_train"] and evaluation["rows"] >= CONFIG["topic_fit_min_eval"]


def evaluate(work, output, prefix):
    counts = support(work)
    result = {"support": counts, "status": "insufficient support; no fitted models"}
    if not can_fit(counts["pooled"]):
        return result
    train, evaluation = (work.loc[work.split.eq(s)].copy() for s in ("train", "evaluation"))
    target_cols = ["target_" + x for x in SHARES]
    y = evaluation[target_cols].to_numpy(dtype=float)
    climatology = train[target_cols].mean().to_numpy(dtype=float)
    topic_climatology = train.groupby("topic")[target_cols].mean()
    topic_prior = np.array([topic_climatology.loc[t].to_numpy() if t in topic_climatology.index else climatology
                            for t in evaluation.topic])
    predictions = {
        "climatology": np.tile(climatology, (len(evaluation), 1)),
        "topic_climatology": topic_prior,
        "persistence": evaluation[SHARES].to_numpy(dtype=float),
        "half_shrink_to_topic_climatology": .5 * evaluation[SHARES].to_numpy(dtype=float) + .5 * topic_prior,
    }
    fits = {}
    for name, changes in (("fitted_current", False), ("current_plus_change", True)):
        predictions[name], fits[name] = fitted_predictions(train, evaluation, changes)
    losses = {name: np.square(prediction - y).mean(axis=1) for name, prediction in predictions.items()}
    result.update(status="fixed development evaluation completed", train_rows=len(train), evaluation_rows=len(evaluation),
                  mse={name: float(values.mean()) for name, values in losses.items()},
                  primary_delta_mse=float((losses["current_plus_change"] - losses["fitted_current"]).mean()),
                  train_origin_range=[train.origin.min(), train.origin.max()],
                  evaluation_origin_range=[evaluation.origin.min(), evaluation.origin.max()],
                  train_target_class_mean=climatology.tolist(), per_topic={}, per_year={}, fitted_topic_specific={})
    for topic in TOPICS:
        mask = evaluation.topic.eq(topic).to_numpy()
        if mask.any():
            result["per_topic"][topic] = {"n": int(mask.sum()), **{name: float(v[mask].mean()) for name, v in losses.items()}}
        if can_fit(counts[topic], pooled=False):
            first, second = train.loc[train.topic.eq(topic)], evaluation.loc[evaluation.topic.eq(topic)]
            observed = second[target_cols].to_numpy(dtype=float)
            result["fitted_topic_specific"][topic] = {}
            for name, changes in (("fitted_current", False), ("current_plus_change", True)):
                pred, _ = fitted_predictions(first, second, changes)
                result["fitted_topic_specific"][topic][name] = float(np.square(pred - observed).mean())
        else:
            result["fitted_topic_specific"][topic] = "insufficient train/evaluation rows under fixed 30/20 gate"
    for year in sorted(set(evaluation.origin.str[:4])):
        mask = evaluation.origin.str.startswith(year).to_numpy()
        result["per_year"][year] = {"n": int(mask.sum()), **{name: float(v[mask].mean()) for name, v in losses.items()}}
    saved = evaluation.drop(columns=["footprint_ids", "footprint_text"]).copy()
    for name, prediction in predictions.items():
        saved["loss_" + name] = losses[name]
        for j, c in enumerate(CLASSES):
            saved[name + "_" + c] = prediction[:, j]
    saved.to_parquet(output / (prefix + "_predictions.parquet"), index=False)
    write_json(output / (prefix + "_fits.json"), fits)
    return result


def resolved_conditional_mean(shares):
    shares = np.asarray(shares, dtype=float)
    denominator = shares[:5].sum()
    if denominator <= 1e-12:
        return None
    return float(shares[:5] @ np.array([-1, -.5, 0, .5, 1]) / denominator)


def historical_examples(work, bins, features, output):
    train = work.loc[work.split.eq("train")]
    lookup = bins.set_index(["topic", "bin_id"])
    examples = []
    for topic in TOPICS:
        sub = train.loc[train.topic.eq(topic)].sort_values("bin_id").reset_index(drop=True)
        candidates = []
        for i in range(len(sub)):
            for j in range(i + 1, len(sub)):
                first, second = sub.iloc[i], sub.iloc[j]
                if second.bin_id - first.bin_id < 3:
                    continue
                distance = float(np.abs(first[SHARES].to_numpy(float) - second[SHARES].to_numpy(float)).sum())
                m1 = resolved_conditional_mean(first[SHARES].to_numpy(float))
                m2 = resolved_conditional_mean(second[SHARES].to_numpy(float))
                prior1 = resolved_conditional_mean(lookup.loc[(topic, int(first.previous_bin)), SHARES].to_numpy(float))
                prior2 = resolved_conditional_mean(lookup.loc[(topic, int(second.previous_bin)), SHARES].to_numpy(float))
                if any(value is None for value in (m1, m2, prior1, prior2)):
                    continue
                d1, d2 = m1 - prior1, m2 - prior2
                if distance <= .20 and ((d1 >= .05 and d2 <= -.05) or (d2 >= .05 and d1 <= -.05)):
                    candidates.append((distance, int(first.bin_id), int(second.bin_id), d1, d2))
        if not candidates:
            examples.append({"topic": topic, "candidate_pairs": 0, "histories": []})
            continue
        distance, b1, b2, d1, d2 = min(candidates)
        histories = []
        for bid, delta in ((b1, d1), (b2, d2)):
            sequence = []
            for role, b in (("previous", bid - 1), ("current", bid), ("next", bid + 1)):
                cell = lookup.loc[(topic, b)]
                headlines = features.loc[features.selective_primary_topic.eq(topic) & features.bin_id.eq(b)
                                         & features.market_relevance.eq("R")].sort_values(["published_utc", "sample_id"])
                fields = ["sample_id", "headline", "source", "published_utc", "news_session", "equity_sentiment"]
                sequence.append({"role": role, "bin_id": b, "start": cell.start, "end": cell.end,
                                 "n": int(cell.n), "shares": {c: float(cell["p_" + c]) for c in CLASSES},
                                 "headlines": headlines[fields].astype(str).to_dict("records")})
            histories.append({"resolved_conditional_mean_change": delta, "sequence": sequence})
        examples.append({"topic": topic, "candidate_pairs": len(candidates), "current_share_L1": distance,
                         "histories": histories})
    write_json(output / "historical_examples.json", examples)
    return [{k: v for k, v in row.items() if k != "histories"} for row in examples]


def calendar_block_check(predictions, block_bins=10, draws=10000, seed=20261223):
    """Paired descriptive uncertainty; blocks retain all topics at an origin."""
    delta = predictions.loss_current_plus_change - predictions.loss_fitted_current
    work = pd.DataFrame({"block": predictions.bin_id // block_bins, "delta": delta})
    blocks = work.groupby("block").delta.agg(["sum", "count", "mean"])
    if len(blocks) < 2:
        return {"status": "insufficient calendar blocks", "blocks": len(blocks)}
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, len(blocks), size=(draws, len(blocks)))
    bootstrap = blocks["sum"].to_numpy()[indices].sum(axis=1) / blocks["count"].to_numpy()[indices].sum(axis=1)
    return {
        "status": "post-result descriptive block check; not independent confirmatory inference",
        "delta_definition": "change-augmented loss minus fitted-current loss; positive is worse",
        "block_calendar_bins": block_bins, "block_market_sessions": 3 * block_bins,
        "bootstrap_draws": draws, "seed": seed, "nonempty_blocks": len(blocks),
        "delta_mse": float(delta.mean()),
        "percentile_95_interval": np.quantile(bootstrap, [.025, .975]).tolist(),
        "blocks_change_worse": int(blocks["mean"].gt(0).sum()),
        "blocks_change_better": int(blocks["mean"].lt(0).sum()),
        "blocks": blocks.reset_index().to_dict("records"),
        "limitations": "few selected historical blocks; adjacent block dependence, shared input bins, no pristine holdout",
    }


def review_existing(base, output):
    expected_hashes = json.loads((base / "output_hashes.json").read_text())
    for name, expected in expected_hashes.items():
        if sha256(base / name) != expected:
            raise ValueError("Initial artifact changed: " + name)
    _, _, features, sessions, hashes = load_inputs()
    bins = pd.read_parquet(base / "bins.parquet")
    work = pd.read_parquet(base / "primary_triplets.parquet")
    assert_split_disjoint(work)
    reserve_output(output)
    hashes.update({str((base / name).relative_to(ROOT)): sha256(base / name) for name in (
        "bins.parquet", "primary_triplets.parquet", "primary_predictions.parquet", "results.json", "output_hashes.json")})
    write_json(output / "input_hashes.json", hashes)
    write_json(output / "configuration.json", {
        "scope": "corrected historical examples and fixed block check only; models/predictions unchanged",
        "example_rule": CONFIG["example_rule"],
        "resolved_mean": "sum(score_AE * share_AE) / sum(share_AE); U excluded; all-U skipped",
        "block_bins": 10, "block_seed": 20261223, "block_draws": 10000,
        "supersedes": "v1 signed_change_diagnostic_U_zero examples, not v1 predictions or metrics",
    })
    examples = historical_examples(work, bins, assign_bins(features, sessions), output)
    predictions = pd.read_parquet(base / "primary_predictions.parquet")
    block_check = calendar_block_check(predictions)
    write_json(output / "block_check.json", block_check)
    write_json(output / "summary.json", {"examples": examples, "block_check": block_check})
    write_json(output / "output_hashes.json", {p.name: sha256(p) for p in sorted(output.iterdir()) if p.is_file()})
    print(json.dumps({"examples": examples, "block_check": block_check}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "artifacts/narrative_trajectories_v1")
    parser.add_argument("--review-existing", type=Path, help="Write a fresh example/block-check overlay; never refit")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Refusing to overwrite an existing version directory")
    if args.review_existing is not None:
        review_existing(args.review_existing.resolve(), args.output.resolve())
        return
    corpus, labels, features, sessions, hashes = load_inputs()
    reserve_output(args.output)
    write_json(args.output / "configuration.json", CONFIG)
    write_json(args.output / "input_hashes.json", hashes)
    bins, membership, features = build_bins(corpus, labels, features, sessions)
    bins.to_parquet(args.output / "bins.parquet", index=False)
    membership.to_parquet(args.output / "expected_membership.parquet", index=False)
    results = {"configuration": CONFIG, "feature_rows": len(features), "calendar_dates": len(sessions),
               "calendar_first": str(sessions[0].date()), "calendar_last": str(sessions[-1].date()),
               "bin_counts": {}, "runs": {}}
    for topic in TOPICS:
        group = bins.loc[bins.topic.eq(topic)]
        results["bin_counts"][topic] = {
            "total_full_calendar_bins": len(group), "expected_nonempty": int(group.expected_source_ids.gt(0).sum()),
            "complete_nonempty": int(group.complete.sum()),
            "incomplete_nonempty": int((group.expected_source_ids.gt(0) & ~group.complete).sum()),
            "known_year_conflict": int(group.year_conflict.sum()),
            "primary_eligible": int(eligible_bins(group).sum()),
            "stricter_eligible": int(eligible_bins(group, 8, 4).sum()),
        }
    for name, min_n, min_sources in (("primary", 5, 3), ("stricter_coverage", 8, 4)):
        triplets = make_triplets(bins, min_n, min_sources)
        work, boundary = chronological_split(triplets, bins)
        work.to_parquet(args.output / (name + "_triplets.parquet"), index=False)
        feasibility = {"split_bin": boundary, "support": support(work), "bin_counts": results["bin_counts"]}
        write_json(args.output / (name + "_feasibility.json"), feasibility)
        print(json.dumps({"run": name, **feasibility}, indent=2), flush=True)
        results["runs"][name] = evaluate(work, args.output, name)
        if name == "primary":
            results["historical_examples"] = historical_examples(work, bins, features, args.output)
        write_json(args.output / "results.json", results)
        print(json.dumps({"run": name, "result": results["runs"][name]}, indent=2), flush=True)
    outputs = {str(path.name): sha256(path) for path in sorted(args.output.iterdir()) if path.is_file()}
    write_json(args.output / "output_hashes.json", outputs)


if __name__ == "__main__":
    main()

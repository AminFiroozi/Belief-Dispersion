#!/usr/bin/env python3
"""Explore local sentiment measurement, coverage and shapes without market outcomes."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from research.sentiment.audit_shape_atlas import near_duplicate_candidates
from research.sentiment.build_distribution_features import SCORES, expand_windows
from research.sentiment.build_production_input import ROUTE_PRIORITY
from research.sentiment.build_shape_atlas import shape_regime
from research.sentiment.offline_labeler.label_offline import sha256_file
from research.sentiment.validate_offline_labels import read_jsonl

ROOT = Path(__file__).resolve().parents[2]
TOPICS = ("russia_ukraine", "iran_israel", "covid_pandemic")
CLASSES = list("ABCDE")
CLASS_COLORS = ("#a82f39", "#d17967", "#899395", "#77a68d", "#24735c")
KEYS = ["window_end", "selective_primary_topic"]


def resolved_rows(frame):
    return frame.loc[
        frame.headline_usable.eq("Y") & frame.market_relevance.eq("R")
        & frame.equity_sentiment.isin(CLASSES)
    ].copy()


def masses(frame):
    p = frame.equity_sentiment.value_counts(normalize=True).reindex(CLASSES, fill_value=0)
    negative, neutral, positive = p.A + p.B, p.C, p.D + p.E
    score = frame.equity_sentiment.map(SCORES)
    return {
        "n": len(frame), "mean": float(score.mean()),
        "variance": float(score.var(ddof=0)),
        "polarization": float(4 * negative * positive),
        "regime": shape_regime(negative, neutral, positive),
        **{"p_" + key: float(p[key]) for key in CLASSES},
    }


def deletion_fragility(row):
    n = int(row.resolved_count)
    switches, probability = [], 0.0
    for label in CLASSES:
        count = int(row["n_" + label])
        if not count:
            continue
        after = np.array([row["n_" + key] for key in CLASSES], dtype=float)
        after[CLASSES.index(label)] -= 1
        after /= n - 1
        regime = shape_regime(after[0] + after[1], after[2], after[3] + after[4])
        if regime != row.regime:
            switches.append(label)
            probability += count / n
    return bool(switches), probability


def variance_components(group):
    scores = group.equity_sentiment.map(SCORES)
    source = group.assign(score=scores).groupby("source").score.agg(
        n="size", mean="mean", variance=lambda s: s.var(ddof=0)
    )
    weights = source.n / len(group)
    within = float((weights * source.variance).sum())
    between = float((weights * (source["mean"] - scores.mean()) ** 2).sum())
    total = float(scores.var(ddof=0))
    if not np.isclose(total, within + between, atol=1e-12):
        raise AssertionError("Source variance decomposition failed")
    return {
        "within_source_variance": within,
        "between_source_variance": between,
        "between_source_fraction": between / total if total > 0 else np.nan,
        "singleton_source_fraction": float(source.n.eq(1).mean()),
        "singleton_headline_fraction": float(source.loc[source.n.eq(1), "n"].sum() / len(group)),
        "largest_source_share": float(weights.max()),
        "effective_source_count": float(1 / (weights ** 2).sum()),
    }


def temporal_components(group):
    scores = group.equity_sentiment.map(SCORES)
    total = float(scores.var(ddof=0))
    within, between = 0.0, 0.0
    same_session_both_sides = False
    same_session_two_sided = False
    for _, piece in group.groupby("news_session"):
        values = piece.equity_sentiment.map(SCORES)
        weight = len(piece) / len(group)
        within += weight * float(values.var(ddof=0))
        between += weight * float((values.mean() - scores.mean()) ** 2)
        negative, positive = float(values.lt(0).mean()), float(values.gt(0).mean())
        same_session_both_sides |= negative > 0 and positive > 0
        same_session_two_sided |= negative >= 0.25 and positive >= 0.25
    if not np.isclose(total, within + between, atol=1e-12):
        raise AssertionError("Session variance decomposition failed")
    return {
        "within_session_variance": within,
        "between_session_variance": between,
        "between_session_variance_fraction": between / total if total else np.nan,
        "any_session_has_both_directional_sides": bool(same_session_both_sides),
        "any_session_has_two_sided_shares": bool(same_session_two_sided),
    }


def matched_pairs(cells, sessions):
    pairs = []
    for topic in TOPICS:
        sub = cells.loc[cells.topic_family.eq(topic)].sort_values("window_end").reset_index(drop=True)
        candidates = []
        for i in range(len(sub)):
            first = sub.iloc[i]
            for j in range(i + 1, len(sub)):
                second = sub.iloc[j]
                if abs(first.mean_score - second.mean_score) > 0.02:
                    continue
                gap = abs(
                    sessions.get_loc(pd.Timestamp(first.window_end))
                    - sessions.get_loc(pd.Timestamp(second.window_end))
                )
                if gap < 6:
                    continue
                if max(first.resolved_count, second.resolved_count) / min(
                    first.resolved_count, second.resolved_count
                ) > 2:
                    continue
                if max(first.resolved_source_count, second.resolved_source_count) / min(
                    first.resolved_source_count, second.resolved_source_count
                ) > 2:
                    continue
                candidates.append((abs(first.polarization - second.polarization), i, j))
        if candidates:
            difference, i, j = max(candidates)
            first, second = sub.iloc[i], sub.iloc[j]
            columns = [
                "window_end", "mean_score", "polarization", "variance_score",
                "resolved_count", "resolved_source_count", "regime",
            ] + ["p_" + label for label in CLASSES]
            pairs.append({
                "topic": topic, "candidate_pairs": len(candidates),
                "absolute_polarization_difference": float(difference),
                "first": first[columns].to_dict(), "second": second[columns].to_dict(),
            })
    return pairs


def figures(monthly, cells, pairs, output):
    fig, axes = plt.subplots(3, 2, figsize=(12, 9), sharex=True)
    for index, topic in enumerate(TOPICS):
        sub = monthly.loc[monthly.topic.eq(topic)].sort_values("month")
        x = pd.to_datetime(sub.month)
        bottom = np.zeros(len(sub))
        for key, color in zip(CLASSES, CLASS_COLORS):
            values = sub["p_" + key].to_numpy()
            axes[index, 0].bar(x, values, bottom=bottom, width=24, color=color, label=key)
            bottom += values
        axes[index, 0].set(ylim=(0, 1), ylabel="Resolved class share", title=topic.replace("_", " ").title())
        axes[index, 1].plot(x, sub.resolved_count, color="#277d78", label="Resolved relevant")
        axes[index, 1].plot(x, sub.unresolved_count, color="#b36b36", label="Unresolved U")
        axes[index, 1].set(ylabel="Unique headlines", title="Monthly coverage")
    axes[0, 0].legend(ncol=5, frameon=False, loc="upper right")
    axes[0, 1].legend(frameon=False)
    fig.suptitle("Local snapshot: topic sentiment and coverage", fontsize=15)
    fig.text(0.5, 0.015, "Monthly, unique representative headlines; incomplete final month; descriptive sample only",
             ha="center", fontsize=9)
    fig.autofmt_xdate()
    fig.tight_layout(rect=(0, 0.035, 1, 0.96))
    save_figure(fig, output, "topic_timeline")

    fig, axes = plt.subplots(1, len(pairs), figsize=(5 * len(pairs), 4.4), squeeze=False)
    for ax, pair in zip(axes[0], pairs):
        for offset, key, color in ((-0.18, "first", "#277d78"), (0.18, "second", "#b65f46")):
            row = pair[key]
            ax.bar(np.arange(5) + offset, [row["p_" + label] for label in CLASSES],
                   width=0.36, color=color,
                   label=(row["window_end"] + "\nmean %.3f; P %.2f; n %d" %
                          (row["mean_score"], row["polarization"], row["resolved_count"])))
        ax.set(xticks=np.arange(5), xticklabels=CLASSES, ylim=(0, 1),
               title=pair["topic"].replace("_", " ").title(), ylabel="Resolved class share")
        ax.legend(frameon=False, fontsize=8)
    fig.suptitle("Similar means can conceal different distributions", fontsize=14)
    fig.text(0.5, 0.01, "Outcome-blind illustrative pairs selected for large shape differences; not a statistical test",
             ha="center", fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    save_figure(fig, output, "matched_mean_shapes")

    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for topic, color in zip(TOPICS, ("#277d78", "#b65f46", "#62687e")):
        sub = cells.loc[cells.topic_family.eq(topic)]
        label = topic.replace("_", " ")
        axes[0].scatter(sub.mean_score, sub.variance_score, s=14, alpha=0.55, color=color, label=label)
        axes[1].scatter(sub.mean_score, sub.polarization, s=14, alpha=0.55, color=color)
        axes[2].scatter(sub.singleton_headline_fraction, sub.between_source_fraction,
                        s=14, alpha=0.55, color=color)
    axes[0].set(xlabel="Mean sentiment", ylabel="Ordinal variance")
    axes[1].set(xlabel="Mean sentiment", ylabel="Two-sided polarization")
    axes[2].set(xlabel="Share of headlines from singleton sources",
                ylabel="Between-source / total variance", ylim=(-0.03, 1.03))
    axes[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Measurement geometry and source sparsity", fontsize=14)
    fig.text(0.5, 0.01, "Eligible rolling topic cells; overlapping observations; between-source variance can reflect singleton coverage",
             ha="center", fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    save_figure(fig, output, "shape_diagnostics")


def save_figure(fig, output, name):
    for extension in ("png", "pdf"):
        fig.savefig(output / (name + "." + extension), dpi=180, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=ROOT / "tmp/sentiment_labels_review")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "artifacts/local_snapshot_eda_v1")
    args = parser.parse_args()
    args.snapshot = args.snapshot.resolve()
    args.output = args.output.resolve()
    if args.output.exists():
        raise FileExistsError("Use a new output directory to preserve this exploratory run")
    args.output.mkdir(parents=True)
    corpus_path = ROOT / "data/topic_family_v2_selective_assignments.parquet"
    calendar_path = ROOT / "data/market_panel.csv"
    labels_path = args.snapshot / "labels.jsonl"
    atlas_path = args.snapshot / "shape_atlas.parquet"
    prior = json.loads((args.snapshot / "summary.json").read_text())
    if sha256_file(labels_path) != prior["validation"]["labels_sha256"]:
        raise ValueError("Labels differ from the validated snapshot")
    if sha256_file(corpus_path) != prior["topic_corpus_sha256"]:
        raise ValueError("Corpus differs from snapshot metadata")
    labels = pd.DataFrame(read_jsonl(labels_path))
    corpus = pd.read_parquet(corpus_path)
    representatives = (
        corpus.assign(priority=corpus.selective_route.map(ROUTE_PRIORITY))
        .sort_values(["duplicate_group_id", "priority", "published_utc", "record_id"])
        .drop_duplicates("duplicate_group_id")
    )
    unique = representatives.merge(labels, left_on="duplicate_group_id", right_on="sample_id", validate="one_to_one")
    unique["month"] = pd.to_datetime(unique.published_utc, utc=True).dt.strftime("%Y-%m")
    explicit_year = pd.to_numeric(unique.headline.str.extract(
        r"\(Published (20[0-9]{2})\)", expand=False
    ), errors="coerce")
    unique["explicit_publication_year_conflict"] = (
        explicit_year.notna()
        & explicit_year.ne(pd.to_datetime(unique.published_utc, utc=True).dt.year)
    )
    conflict_ids = set(unique.loc[unique.explicit_publication_year_conflict, "sample_id"])
    unique.loc[unique.explicit_publication_year_conflict].to_parquet(
        args.output / "publication_year_conflicts.parquet", index=False
    )
    resolved = resolved_rows(unique)
    resolved["score"] = resolved.equity_sentiment.map(SCORES)
    monthly_rows = []
    for (topic, month), group in unique.groupby(["selective_primary_topic", "month"]):
        rated = resolved_rows(group)
        row = {
            "topic": topic, "month": month, "count": len(group),
            "resolved_count": len(rated),
            "relevant_count": int(group.market_relevance.eq("R").sum()),
            "unresolved_count": int(group.equity_sentiment.eq("U").sum()),
            "irrelevant_count": int(group.market_relevance.eq("I").sum()),
        }
        row.update(masses(rated) if len(rated) else {"p_" + key: np.nan for key in CLASSES})
        monthly_rows.append(row)
    monthly = pd.DataFrame(monthly_rows)
    monthly.to_parquet(args.output / "monthly.parquet", index=False)
    sessions = pd.DatetimeIndex(pd.to_datetime(
        pd.read_csv(calendar_path, usecols=["Date"]).Date
    ).sort_values().unique())
    accepted = corpus.loc[corpus.selective_route.eq("auto_accept")]
    expected = expand_windows(accepted, sessions, 3).drop_duplicates(
        KEYS + ["source", "duplicate_group_id"]
    )
    expected["saved"] = expected.duplicate_group_id.isin(labels.sample_id)
    completeness = expected.groupby(KEYS).agg(
        expected_headlines=("saved", "size"), saved_headlines=("saved", "sum")
    ).reset_index().rename(columns={"selective_primary_topic": "topic_family"})
    completeness["complete"] = completeness.expected_headlines.eq(completeness.saved_headlines)
    atlas = pd.read_parquet(atlas_path)
    cells = atlas.loc[
        atlas.scope.eq("accepted_topic") & atlas.eligible_h5_s3_relevant.eq(1)
    ].merge(completeness, on=["window_end", "topic_family"], validate="one_to_one")

    records = corpus.merge(labels, left_on="duplicate_group_id", right_on="sample_id", validate="many_to_one")
    daily = expand_windows(records.loc[records.selective_route.eq("auto_accept")], sessions, 1)
    daily = daily.rename(columns={"window_end": "news_session"})
    expanded = expand_windows(daily, sessions, 3)
    expanded = expanded.sort_values(["source", "duplicate_group_id", "record_id"]).drop_duplicates(
        KEYS + ["source", "duplicate_group_id"]
    )
    groups = {(window, topic): group for (window, topic), group in expanded.groupby(KEYS)}
    details, examples, near_pairs = [], [], []
    for row in cells.itertuples():
        group = groups[(row.window_end, row.topic_family)]
        rated = resolved_rows(group)
        if len(rated) != row.resolved_count:
            raise AssertionError("Window membership differs from frozen atlas")
        components = variance_components(rated)
        counts = rated.source.value_counts()
        dominant = counts.index[0]
        dropped = rated.loc[~rated.source.eq(dominant)]
        after = masses(dropped) if len(dropped) else {}
        stable_p = 4 * row.source_balanced_p_negative * row.source_balanced_p_positive
        balanced_regime = shape_regime(
            row.source_balanced_p_negative, row.source_balanced_p_neutral,
            row.source_balanced_p_positive,
        )
        details.append({
            "window_end": row.window_end, "topic_family": row.topic_family,
            **components, **temporal_components(rated),
            "source_balanced_polarization": stable_p,
            "balanced_regime": balanced_regime,
            "dominant_source": dominant,
            "drop_dominant_polarization": after.get("polarization", np.nan),
            "drop_dominant_regime": after.get("regime", ""),
            "drop_dominant_passes_gate": len(dropped) >= 5 and dropped.source.nunique() >= 3,
            "no_positive_headlines": bool(rated.equity_sentiment.isin(["D", "E"]).sum() == 0),
            "resolved_explicit_year_conflict": bool(rated.sample_id.isin(conflict_ids).any()),
        })
        if row.regime == "two_sided":
            found = near_duplicate_candidates(rated)
            near_pairs.extend({
                "window_end": row.window_end, "topic_family": row.topic_family, **pair
            } for pair in found)
    cells = cells.merge(pd.DataFrame(details), on=["window_end", "topic_family"], validate="one_to_one")
    fragility = cells.apply(deletion_fragility, axis=1)
    cells["any_single_deletion_changes_shape"] = [value[0] for value in fragility]
    cells["random_single_deletion_shape_change_probability"] = [value[1] for value in fragility]
    cells["source_balance_changes_shape"] = cells.regime.ne(cells.balanced_regime)
    cells["balanced_polarization_gap"] = (
        cells.polarization - cells.source_balanced_polarization
    ).abs()
    cells.to_parquet(args.output / "window_diagnostics.parquet", index=False)
    core = cells.loc[cells.complete].copy()
    bc_only = (core.n_A + core.n_D + core.n_E).eq(0)
    if not np.allclose(
        core.loc[bc_only, "variance_score"],
        -core.loc[bc_only, "mean_score"] ** 2 - 0.5 * core.loc[bc_only, "mean_score"],
        atol=1e-12,
    ):
        raise AssertionError("B/C-only variance identity failed")
    pairs = matched_pairs(core.loc[~core.resolved_explicit_year_conflict], sessions)
    targets = {(side["window_end"], pair["topic"])
               for pair in pairs for side in (pair["first"], pair["second"])}
    for topic in TOPICS:
        sub = core.loc[core.topic_family.eq(topic) & core.regime.eq("two_sided")]
        if len(sub):
            example = sub.sort_values(["resolved_count", "window_end"], ascending=[False, True]).iloc[0]
            targets.add((example.window_end, topic))
    example_fields = [
        "sample_id", "headline", "source", "published_utc", "equity_sentiment",
        "market_relevance", "headline_usable", "label_confidence", "reviewer_notes",
    ]
    for window, topic in sorted(targets):
        examples.append({
            "window_end": window, "topic": topic,
            "headlines": groups[(window, topic)][example_fields].to_dict("records"),
        })
    source_profiles = resolved.groupby(["selective_primary_topic", "source"]).agg(
        n=("score", "size"), mean=("score", "mean"),
        months=("month", "nunique"), positive_share=("score", lambda x: float(x.gt(0).mean())),
    ).reset_index()
    source_profiles.to_parquet(args.output / "source_profiles.parquet", index=False)
    daily_resolved = resolved_rows(daily).drop_duplicates(
        ["news_session", "selective_primary_topic", "source", "duplicate_group_id"]
    )
    daily_counts = daily_resolved.groupby(
        ["news_session", "selective_primary_topic"]
    ).agg(n=("sample_id", "size"), sources=("source", "nunique"))
    daily_eligible = daily_counts.loc[daily_counts.n.ge(5) & daily_counts.sources.ge(3)]
    summary_topics = []
    for topic in TOPICS:
        sub = core.loc[core.topic_family.eq(topic)]
        all_topic = unique.loc[unique.selective_primary_topic.eq(topic)]
        topic_resolved = resolved.loc[resolved.selective_primary_topic.eq(topic)]
        source_counts = topic_resolved.source.value_counts()
        two_sided = sub.loc[sub.regime.eq("two_sided")]
        summary_topics.append({
            "topic": topic, "headlines": len(all_topic), "resolved": len(topic_resolved),
            "resolved_class_counts": topic_resolved.equity_sentiment.value_counts().to_dict(),
            "resolved_top_two_source_share": float(source_counts.head(2).sum() / len(topic_resolved)),
            "resolved_effective_source_count": float(1 / ((source_counts / len(topic_resolved)) ** 2).sum()),
            "resolved_top_sources": source_counts.head(5).to_dict(),
            "eligible_complete_cells": len(sub),
            "median_resolved_headlines": float(sub.resolved_count.median()),
            "median_resolved_sources": float(sub.resolved_source_count.median()),
            "fraction_cells_no_positive": float(sub.no_positive_headlines.mean()),
            "B_C_only_cells": int((sub.n_A + sub.n_D + sub.n_E).eq(0).sum()),
            "source_balance_changes_shape": int(sub.source_balance_changes_shape.sum()),
            "median_abs_source_balance_p_gap": float(sub.balanced_polarization_gap.median()),
            "max_abs_source_balance_p_gap": float(sub.balanced_polarization_gap.max()),
            "median_between_source_variance_fraction": float(sub.between_source_fraction.median()),
            "median_singleton_headline_fraction": float(sub.singleton_headline_fraction.median()),
            "any_single_deletion_changes_shape": int(sub.any_single_deletion_changes_shape.sum()),
            "two_sided_cells": len(two_sided),
            "two_sided_any_single_deletion_changes_shape": int(two_sided.any_single_deletion_changes_shape.sum()),
            "two_sided_median_n": float(two_sided.resolved_count.median()) if len(two_sided) else None,
            "two_sided_no_session_has_both_sides": int(
                (~two_sided.any_session_has_both_directional_sides).sum()
            ),
            "two_sided_no_session_has_two_sided_shares": int(
                (~two_sided.any_session_has_two_sided_shares).sum()
            ),
            "two_sided_median_between_session_variance_fraction": float(
                two_sided.between_session_variance_fraction.median()
            ) if len(two_sided) else None,
            "drop_dominant_source_passes_gate": int(sub.drop_dominant_passes_gate.sum()),
            "rank_correlation_mean_variance": float(sub.mean_score.corr(sub.variance_score, method="spearman")),
            "rank_correlation_mean_polarization": float(sub.mean_score.corr(sub.polarization, method="spearman")),
            "rank_correlation_u_polarization": float(
                sub.unresolved_share_relevant.corr(sub.polarization, method="spearman")
            ),
        })
    pooled = []
    for window, group in expanded.groupby("window_end"):
        rated = resolved_rows(group)
        if len(rated) < 5:
            continue
        scores = rated.equity_sentiment.map(SCORES)
        total = float(scores.var(ddof=0))
        within, between = 0.0, 0.0
        for _, piece in rated.groupby("selective_primary_topic"):
            values = piece.equity_sentiment.map(SCORES)
            weight = len(piece) / len(rated)
            within += weight * float(values.var(ddof=0))
            between += weight * float((values.mean() - scores.mean()) ** 2)
        if not np.isclose(total, within + between, atol=1e-12):
            raise AssertionError("Topic variance decomposition failed")
        pooled.append({
            "window_end": window, "total": total, "within": within, "between": between,
            "topics": rated.selective_primary_topic.nunique(),
            "within_fraction": within / total if total else np.nan,
        })
    topic_decomposition = pd.DataFrame(pooled)
    topic_decomposition.to_parquet(args.output / "topic_variance_decomposition.parquet", index=False)
    result = {
        "status": "descriptive EDA; no market outcomes; exploratory observations only",
        "input_sha256": {str(path.relative_to(ROOT)): sha256_file(path)
                         for path in (labels_path, corpus_path, calendar_path, atlas_path)},
        "label_count": len(unique),
        "resolved_count": len(resolved),
        "resolved_B_or_C_share": float(resolved.equity_sentiment.isin(["B", "C"]).mean()),
        "resolved_extreme_A_or_E_share": float(resolved.equity_sentiment.isin(["A", "E"]).mean()),
        "timestamp_precision_counts": unique.timestamp_precision.value_counts().to_dict(),
        "explicit_publication_year_conflicts": int(unique.explicit_publication_year_conflict.sum()),
        "explicit_publication_year_conflicts_resolved_relevant": int(
            resolved.sample_id.isin(conflict_ids).sum()
        ),
        "complete_cells_with_resolved_year_conflict": int(core.resolved_explicit_year_conflict.sum()),
        "single_session_eligible_counts": daily_eligible.reset_index().selective_primary_topic.value_counts().to_dict(),
        "eligible_cells": len(cells),
        "complete_eligible_cells": len(core),
        "complete_B_C_only_cells": int(bc_only.sum()),
        "B_C_only_variance_identity": "V = -m*m - 0.5*m",
        "excluded_incomplete_cells": cells.loc[~cells.complete, ["window_end", "topic_family"]].to_dict("records"),
        "topics": summary_topics,
        "matched_mean_pairs": pairs,
        "complete_cells_shape_change_after_single_deletion": int(core.any_single_deletion_changes_shape.sum()),
        "complete_cells_mean_random_deletion_shape_change_probability": float(
            core.random_single_deletion_shape_change_probability.mean()
        ),
        "complete_cells_source_balance_changes_shape": int(core.source_balance_changes_shape.sum()),
        "complete_cells_p_gap_gt_0_2": int(core.balanced_polarization_gap.gt(0.2).sum()),
        "near_duplicate_diagnostics_two_sided_cells_only": {
            "candidate_pairs_with_window_repetition": len(near_pairs),
            "affected_topic_windows": len({(p["window_end"], p["topic_family"]) for p in near_pairs}),
            "note": "Lexical candidates from the existing audit heuristic; not adjudicated story identities.",
        },
        "selected_news_topic_decomposition": {
            "windows": len(topic_decomposition),
            "median_within_topic_variance_fraction": float(topic_decomposition.within_fraction.median()),
            "note": "Includes only labeled accepted-topic coverage; not the general-news universe.",
        },
    }
    (args.output / "summary.json").write_text(json.dumps(result, indent=2, default=int) + "\n")
    for name, rows in (("examples.jsonl", examples), ("near_duplicate_candidates.jsonl", near_pairs)):
        (args.output / name).write_text(
            "".join(json.dumps(row, ensure_ascii=False, default=str) + "\n" for row in rows), encoding="utf-8"
        )
    figures(monthly, core, pairs, args.output)
    print(json.dumps(result, indent=2, default=int))


if __name__ == "__main__":
    main()

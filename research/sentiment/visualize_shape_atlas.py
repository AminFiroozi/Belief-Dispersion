#!/usr/bin/env python3
"""Render outcome-blind sentiment-shape figures and an offline explorer."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from research.sentiment.build_distribution_features import expand_windows
from research.sentiment.build_shape_atlas import CALENDAR, CLASSES, CORPUS, NEW_LABELS, OLD_LABELS
from research.sentiment.evaluate_development import read_jsonl


ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "data/distributional_sentiment_shape_atlas_v1.parquet"
OUTPUT = Path(__file__).parent / "artifacts/shape_atlas_v1_figures"
REGIMES = (
    "negative_consensus", "downside_warning", "neutral_consensus",
    "two_sided", "upside_warning", "positive_consensus", "other_mixed",
)
COLORS = {
    "negative_consensus": "#bd4d3d",
    "downside_warning": "#d28a34",
    "neutral_consensus": "#757b80",
    "two_sided": "#277d78",
    "upside_warning": "#5394a6",
    "positive_consensus": "#4269aa",
    "other_mixed": "#9a849f",
}


def eligible_rows(atlas: pd.DataFrame) -> pd.DataFrame:
    return atlas.loc[atlas.eligible_h5_s3_relevant.eq(1)].copy()


def plot_geometry(atlas: pd.DataFrame, output: Path) -> None:
    topic = eligible_rows(atlas).query("scope == 'accepted_topic'")
    topics = topic.topic_family.value_counts().index.tolist()
    fig, axes = plt.subplots(2, 2, figsize=(10, 9), sharex=True, sharey=True)
    for ax, family in zip(axes.flat, topics):
        sub = topic.loc[topic.topic_family.eq(family)]
        for regime in REGIMES:
            cells = sub.loc[sub.regime.eq(regime)]
            if cells.empty:
                continue
            ax.scatter(cells.p_negative, cells.p_positive,
                       s=22 + 2.5 * cells.resolved_count.clip(upper=30),
                       c=COLORS[regime], alpha=0.78, edgecolors="white", linewidths=0.45,
                       label=regime.replace("_", " "))
        ax.plot([0, 1], [1, 0], color="#9aa2a9", lw=0.8)
        ax.set(xlim=(-0.03, 1.03), ylim=(-0.03, 1.03),
               title=f"{family.replace('_', ' ').title()}  ·  {len(sub)} cells")
        ax.grid(color="#e5e9eb", linewidth=0.6)
        ax.set_axisbelow(True)
    for ax in axes[:, 0]:
        ax.set_ylabel("Positive share")
    for ax in axes[-1, :]:
        ax.set_xlabel("Negative share")
    handles, labels = [], []
    for ax in axes.flat:
        h, l = ax.get_legend_handles_labels()
        for handle, label in zip(h, l):
            if label not in labels:
                handles.append(handle)
                labels.append(label)
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.005), fontsize=9)
    fig.suptitle("Topic-conditioned sentiment shapes", fontsize=17, y=0.985)
    fig.text(0.5, 0.075, "Relevant, resolved headlines only · three-session rolling cells · descriptive, overlapping observations",
             ha="center", fontsize=9, color="#4f5960")
    fig.subplots_adjust(top=0.92, bottom=0.14, hspace=0.24, wspace=0.2)
    for ext in ("png", "pdf"):
        fig.savefig(output / f"shape_geometry.{ext}", dpi=220, bbox_inches="tight")
    plt.close(fig)


def plot_counts(atlas: pd.DataFrame, output: Path) -> None:
    topic = eligible_rows(atlas).query("scope == 'accepted_topic'")
    counts = pd.crosstab(topic.topic_family, topic.regime).reindex(columns=REGIMES, fill_value=0)
    counts = counts.loc[topic.topic_family.value_counts().index]
    fig, ax = plt.subplots(figsize=(10, 5))
    left = pd.Series(0, index=counts.index, dtype=float)
    for regime in REGIMES:
        values = counts[regime]
        ax.barh(counts.index.str.replace("_", " "), values, left=left,
                color=COLORS[regime], label=regime.replace("_", " "), height=0.68)
        left += values
    ax.invert_yaxis()
    ax.set_xlabel("Eligible topic-window cells")
    ax.set_title("Available shape states by topic", fontsize=15)
    ax.grid(axis="x", color="#e5e9eb", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=4, frameon=False, fontsize=9)
    fig.text(0.5, 0.01, "Counts are rolling cells, not independent events. Sparse states should not be treated as powered comparisons.",
             ha="center", fontsize=9, color="#4f5960")
    fig.subplots_adjust(left=0.18, right=0.98, top=0.87, bottom=0.27)
    for ext in ("png", "pdf"):
        fig.savefig(output / f"shape_counts.{ext}", dpi=220, bbox_inches="tight")
    plt.close(fig)


def plot_shape_gallery(atlas: pd.DataFrame, output: Path) -> None:
    topic = eligible_rows(atlas).query("scope == 'accepted_topic'")
    classes = list("ABCDE")
    class_colors = ["#bd4d3d", "#d28a34", "#939b9d", "#5394a6", "#4269aa"]
    fig, axes = plt.subplots(2, 4, figsize=(13, 6.8), sharey=True)
    for ax, regime in zip(axes.flat, REGIMES):
        group = topic.loc[topic.regime.eq(regime)]
        values = group[[f"p_{c}" for c in classes]]
        median = values.median()
        low = values.quantile(0.25)
        high = values.quantile(0.75)
        for i, cls in enumerate(classes):
            key = f"p_{cls}"
            ax.vlines(i, low[key], high[key], color=class_colors[i], lw=8, alpha=0.55)
            ax.scatter(i, median[key], color=class_colors[i], edgecolor="white", s=60, zorder=3)
        ax.set(xlim=(-0.45, 4.45), ylim=(-0.04, 1.04), xticks=range(5), xticklabels=classes,
               title=f"{regime.replace('_', ' ').title()}  ·  {len(group)}")
        ax.grid(axis="y", color="#e5e9eb", linewidth=0.6)
        ax.set_axisbelow(True)
    axes.flat[-1].axis("off")
    for ax in axes[:, 0]:
        ax.set_ylabel("Share of resolved relevant headlines")
    fig.suptitle("Observed sentiment shapes across topic windows", fontsize=17, y=0.98)
    fig.text(0.5, 0.035,
             "Dots: median class share; thick lines: interquartile range. Three-session rolling cells overlap; rare shapes are descriptive.",
             ha="center", fontsize=9, color="#4f5960")
    fig.subplots_adjust(top=0.88, bottom=0.14, hspace=0.38, wspace=0.26)
    for ext in ("png", "pdf"):
        fig.savefig(output / f"shape_gallery.{ext}", dpi=220, bbox_inches="tight")
    plt.close(fig)


def write_explorer(atlas: pd.DataFrame, output: Path) -> None:
    columns = ["window_end", "scope", "topic_family", "regime", "resolved_count",
               "resolved_source_count", "p_A", "p_B", "p_C", "p_D", "p_E",
               "p_negative", "p_neutral", "p_positive", "mean_score", "variance_score",
               "polarization", "irrelevant_count", "unresolved_count"]
    rows = eligible_rows(atlas)[columns].round(5).to_dict("records")
    labels = pd.concat([read_jsonl(OLD_LABELS), read_jsonl(NEW_LABELS)])
    labels = labels.reset_index().rename(columns={"sample_id": "duplicate_group_id"})
    records = pd.read_parquet(CORPUS).merge(labels, on="duplicate_group_id", how="inner", validate="many_to_one")
    sessions = pd.DatetimeIndex(pd.to_datetime(pd.read_csv(CALENDAR, usecols=["Date"]).Date).sort_values().unique())
    expanded = expand_windows(records, sessions, 3)
    wanted = {(row["window_end"], row["scope"], row["topic_family"]) for row in rows}
    headlines = {}
    for (date, scope, family) in wanted:
        group = expanded.loc[expanded.window_end.eq(date)]
        if scope == "accepted_topic":
            group = group.loc[group.selective_route.eq("auto_accept") & group.selective_primary_topic.eq(family)]
        deduped = group.sort_values(["source", "duplicate_group_id", "record_id"]).drop_duplicates(
            ["source", "duplicate_group_id"], keep="first"
        )
        items = []
        for item in deduped.itertuples(index=False):
            resolved = item.headline_usable == "Y" and item.market_relevance == "R" and item.equity_sentiment in CLASSES
            items.append({"headline": item.headline, "source": item.source,
                          "sentiment": item.equity_sentiment if resolved else None,
                          "status": "resolved" if resolved else (
                              "unresolved" if item.equity_sentiment == "U" else
                              "irrelevant" if item.market_relevance == "I" else "unusable")})
        if sum(item["status"] == "resolved" for item in items) != next(
            row["resolved_count"] for row in rows
            if row["window_end"] == date and row["scope"] == scope and row["topic_family"] == family
        ):
            raise ValueError(f"Headline membership disagrees with atlas: {date}/{scope}/{family}")
        headlines[f"{date}|{scope}|{family}"] = items
    html = (Path(__file__).with_name("shape_atlas_explorer_template.html").read_text(encoding="utf-8")
            .replace("__ATLAS_DATA__", json.dumps(rows, separators=(",", ":")))
            .replace("__HEADLINE_DATA__", json.dumps(headlines, separators=(",", ":")).replace("<", "\\u003c")))
    (output / "shape_explorer.html").write_text(html, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT)
    parser.add_argument("--overwrite", action="store_true", help="Replace previously generated figures")
    args = parser.parse_args()
    names = ("shape_geometry.png", "shape_geometry.pdf", "shape_counts.png",
             "shape_counts.pdf", "shape_gallery.png", "shape_gallery.pdf", "shape_explorer.html")
    if not args.overwrite and any((args.output_dir / name).exists() for name in names):
        raise FileExistsError("Refusing to overwrite existing atlas figures")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    atlas = pd.read_parquet(args.input)
    plot_geometry(atlas, args.output_dir)
    plot_counts(atlas, args.output_dir)
    plot_shape_gallery(atlas, args.output_dir)
    write_explorer(atlas, args.output_dir)
    print(json.dumps({"output_dir": str(args.output_dir), "files": names,
                      "eligible_rows": len(eligible_rows(atlas))}, indent=2))


if __name__ == "__main__":
    main()

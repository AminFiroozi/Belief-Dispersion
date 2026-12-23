#!/usr/bin/env python3
"""Join frozen masked-text readings to original labels; no sentiment relabeling."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from research.sentiment.probe_neutral_windows import (
    HERE, OUTPUT, ROOT, scalar, sha256, write_json,
)

TAGS = (
    "threat_or_harm", "observed_relief", "bounded_outcome", "mixed_developments",
    "conditional_or_unresolved", "description_or_analysis", "generic_roundup", "topic_link_unclear",
)
COLORS = ("#a82f39", "#d17967", "#899395", "#77a68d", "#24735c")


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def validate_annotations(annotations, packet):
    expected = {item["record_id"]: item for item in packet}
    if len(annotations) != len(expected) or {x["record_id"] for x in annotations} != set(expected):
        raise ValueError("Annotations must cover unique masked record IDs exactly")
    if len({x["record_id"] for x in annotations}) != len(annotations):
        raise ValueError("Duplicate semantic readings")
    forbidden = {"equity_sentiment", "reviewer_notes", "market_return", "source"}
    for row in annotations:
        if forbidden & set(row):
            raise ValueError("Readings contain a masked field")
        tags = row.get("tags", [])
        if not isinstance(tags, list) or not tags or len(tags) != len(set(tags)) or not set(tags).issubset(TAGS):
            raise ValueError("Invalid semantic tags: " + row["record_id"])
        evidence = row.get("evidence", [])
        text = expected[row["record_id"]]["headline"]
        if not isinstance(evidence, list) or not evidence or any(not item or item not in text for item in evidence):
            raise ValueError("Nonverbatim evidence: " + row["record_id"])
        if not row.get("note"):
            raise ValueError("Missing text reading: " + row["record_id"])


def validate_window_readings(readings, packets):
    expected = {x["window_id"]: x for x in packets}
    if len(readings) != len(expected) or {x["window_id"] for x in readings} != set(expected):
        raise ValueError("Window readings must cover each window exactly once")
    for row in readings:
        ids = {x["record_id"] for x in expected[row["window_id"]]["headlines"]}
        if not row.get("reading") or not row.get("text_limit"):
            raise ValueError("Window reading requires interpretation and a limit")
        if not row.get("headline_ids") or not set(row["headline_ids"]).issubset(ids):
            raise ValueError("Window reading cites outside members")


def join_readings(annotations, keys):
    key = pd.DataFrame(keys)
    invariant = ["sample_id", "headline", "source", "equity_sentiment", "market_relevance"]
    for field in invariant:
        if key.groupby("record_id")[field].nunique().gt(1).any():
            raise ValueError("Record metadata varies across window appearances: " + field)
    if not key.market_relevance.eq("R").all() or not key.equity_sentiment.isin(list("ABCDEU")).all():
        raise ValueError("Only frozen usable relevant A-E/U belong to the reading population")
    unique = key.drop_duplicates("record_id")
    work = unique.merge(pd.DataFrame(annotations), on="record_id", how="inner", validate="one_to_one")
    if len(work) != len(unique):
        raise ValueError("Label join drops semantic rows")
    for tag in TAGS:
        work["tag_" + tag] = work.tags.map(lambda tags: tag in tags)
    work["label_group"] = np.select([
        work.equity_sentiment.eq("C"), work.equity_sentiment.eq("U")],
        ["C", "U"], default="directional_A_B_D_E")
    return work


def tag_summary(joined):
    rows = []
    for scope, table in [("all_unique_records", joined),
                         *[(topic, sub) for topic, sub in joined.groupby("topic")]]:
        for label, sub in table.groupby("label_group"):
            rows.append({"scope": scope, "label_group": label, "unique_records": len(sub),
                         **{tag: int(sub["tag_" + tag].sum()) for tag in TAGS}})
    return rows


def overlap_groups(summaries):
    by_id = {row["window_id"]: row for row in summaries}
    remaining = set(by_id)
    groups = []
    while remaining:
        start = min(remaining)
        remaining.remove(start)
        component, pending = {start}, [start]
        while pending:
            current = pending.pop()
            ids = set(by_id[current]["sample_ids"])
            neighbors = {other for other in remaining if ids & set(by_id[other]["sample_ids"])}
            remaining.difference_update(neighbors)
            component.update(neighbors)
            pending.extend(sorted(neighbors))
        groups.append(sorted(component))
    return groups


def window_profiles(summaries, keys, joined):
    all_keys = pd.DataFrame(keys)
    rows = []
    for summary in summaries:
        key = all_keys.loc[all_keys.window_id.eq(summary["window_id"])]
        table = key[["record_id"]].merge(joined, on="record_id", validate="one_to_one")
        neutral = table.loc[table.equity_sentiment.eq("C")]
        row = {**summary, "C_records": len(neutral),
               "p_C_among_all_relevant": len(neutral) / len(table),
               **{tag + "_C_records": int(neutral["tag_" + tag].sum()) for tag in TAGS},
               **{tag + "_all_records": int(table["tag_" + tag].sum()) for tag in TAGS}}
        if not np.isclose(row["p_C_among_all_relevant"], summary["p_C"] * (1 - summary["unresolved_share_relevant"])):
            raise AssertionError("Resolved-conditional neutral identity failed")
        rows.append(row)
    return rows


def plot_census(profiles, output):
    frame = pd.DataFrame(profiles).sort_values(["topic", "window_end"])
    n = len(frame)
    y = np.arange(n)
    fig, axes = plt.subplots(1, 3, figsize=(13, max(7, n * .30)),
                             gridspec_kw={"width_ratios": [4.5, 1.4, 1.6]}, sharey=True)
    left = np.zeros(n)
    for letter, color in zip("ABCDE", COLORS):
        values = frame["p_" + letter].to_numpy()
        axes[0].barh(y, values, left=left, color=color, height=.72, label=letter)
        left += values
    labels = [r.topic.replace("_", " ") + " / " + r.window_end for r in frame.itertuples()]
    axes[0].set(yticks=y, yticklabels=labels, xlim=(0, 1), xlabel="Share among relevant resolved A-E", title="Original headline distribution")
    handles, legend_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, ncol=5, frameon=False,
               loc="upper center", bbox_to_anchor=(.5, .955))
    axes[1].barh(y, frame.unresolved_share_relevant, color="#c6a145", height=.72)
    axes[1].set(xlim=(0, 1), xlabel="U / relevant A-E-U", title="Unresolved share")
    axes[2].scatter(frame.n, y, color="#24735c", s=24, label="Resolved n")
    axes[2].scatter(frame.sources, y, marker="x", color="#a82f39", s=24, label="Sources")
    axes[2].set(xlabel="Count", title="Coverage")
    axes[2].legend(frameon=False, fontsize=8, loc="upper right")
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(axis="y", labelsize=8)
    axes[0].invert_yaxis()
    fig.suptitle("All 26 neutral-heavy windows: neutrality is conditional on resolved labels", fontsize=12)
    fig.text(.5, .012, "Original SPY-implication labels; overlapping windows are not independent; U has no signed score.", ha="center", fontsize=9)
    fig.tight_layout(rect=(0, .035, 1, .90))
    for ext in ("png", "svg"):
        fig.savefig(output / ("neutral_census." + ext), dpi=180, bbox_inches="tight")
    plt.close(fig)


def max_unresolved_pair(profiles, pairs):
    indexed = {row["window_id"]: row for row in profiles}
    eligible = []
    for pair in pairs:
        first, second = indexed[pair["first"]], indexed[pair["second"]]
        gap = abs(first["unresolved_share_relevant"] - second["unresolved_share_relevant"])
        eligible.append((gap, pair["first"], pair["second"], first, second))
    return max(eligible, key=lambda x: (x[0], x[1], x[2])) if eligible else None


def plot_unresolved_pair(profiles, pairs, output):
    chosen = max_unresolved_pair(profiles, pairs)
    if chosen is None:
        return None
    gap, _, _, first, second = chosen
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.5), sharey=True)
    for i, row in enumerate((first, second)):
        shares = np.array([row["p_" + c] for c in "ABCDE"])
        q_u = row["unresolved_share_relevant"]
        axes[i, 0].bar(range(5), shares, color=COLORS, width=.7)
        axes[i, 0].set(xticks=range(5), xticklabels=list("ABCDE"), ylim=(0, 1), ylabel="Share")
        full = np.r_[shares * (1 - q_u), q_u]
        axes[i, 1].bar(range(6), full, color=[*COLORS, "#c6a145"], width=.7)
        axes[i, 1].set(xticks=range(6), xticklabels=[*list("ABCDE"), "U"], ylim=(0, 1))
        for ax in axes[i]:
            ax.spines[["top", "right"]].set_visible(False)
        axes[i, 0].set_title(row["topic"].replace("_", " ") + " / " + row["window_end"] + " | resolved n=" + str(row["n"]), fontsize=10)
        axes[i, 1].set_title("All relevant: n=%d, U=%d" % (row["n"] + row["unresolved_U"], row["unresolved_U"]), fontsize=10)
    axes[1, 0].set_xlabel("A-E shares conditional on resolved labels")
    axes[1, 1].set_xlabel("A-E-U shares; U has no signed score")
    fig.suptitle("Identical resolved shapes can hide different unresolved coverage", fontsize=12)
    fig.text(.5, .012, "Largest U-share gap among six algorithmically matched pairs; illustrative, not independent evidence.", ha="center", fontsize=9)
    fig.tight_layout(rect=(0, .04, 1, .95))
    for extension in ("png", "svg"):
        fig.savefig(output / ("matched_shape_unresolved." + extension), dpi=180, bbox_inches="tight")
    plt.close(fig)
    return {"first": first["window_id"], "second": second["window_id"],
            "U_share_gap": gap, "selection": "maximum absolute unresolved-share difference among frozen exact-shape pairs"}


def evidence_casebook(profiles, keys, joined, window_readings):
    info = {row["window_id"]: row for row in profiles}
    windows = {row["window_id"]: row for row in window_readings}
    records = joined.set_index("record_id")
    lines = ["# Neutral-Heavy Windows: Text and Original Labels", "",
             "EXPLORATORY agent interpretations, not human-reference labels or validated SPY effects.",
             "Each C example is identified explicitly; U and directional minorities are not treated as C.", ""]
    for wid, group in pd.DataFrame(keys).groupby("window_id", sort=False):
        row, reading = info[wid], windows[wid]
        lines += ["## " + row["topic"] + " / " + row["window_end"], "",
                  "Resolved n=%d; C=%.1f%% of resolved; C=%.1f%% of all relevant; U=%d; sources=%d." % (
                      row["n"], 100 * row["p_C"], 100 * row["p_C_among_all_relevant"], row["unresolved_U"], row["sources"]),
                  "Reading: " + reading["reading"], "Limit: " + reading["text_limit"], ""]
        for item in group.itertuples():
            annotation = records.loc[item.record_id]
            lines += ["- [%s | %s | %s] %s" % (item.equity_sentiment, item.source, item.record_id, item.headline),
                      "  Tags: " + ", ".join(annotation.tags) + ". " + annotation.note]
        lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--census", type=Path, default=OUTPUT)
    parser.add_argument("--output", type=Path, default=OUTPUT / "analysis_v1")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Use a new analysis directory; prior evidence cannot be overwritten")
    census = args.census
    manifest = json.loads((census / "manifest.json").read_text())
    for name, expected in manifest["output_sha256"].items():
        if sha256(census / name) != expected:
            raise ValueError("Frozen census artifact changed: " + name)
    annotations, readings, hashes = [], [], {}
    for topic, suffix in (("iran_israel", "iran"), ("russia_ukraine", "russia")):
        directory = census / ("readings_" + suffix + "_v1")
        if not (directory / "manifest.json").exists():
            raise FileNotFoundError("Reader must finish and fingerprint its interpretations first")
        reader_manifest = json.loads((directory / "manifest.json").read_text())
        if reader_manifest.get("labels_seen") is not False:
            raise ValueError("Reader must declare label masking; this is not independent certification")
        for field, path in (("packet_sha256", census / ("blind_" + topic + ".jsonl")),
                            ("annotations_sha256", directory / "annotations.json"),
                            ("window_readings_sha256", directory / "window_readings.json")):
            if sha256(path) != reader_manifest.get(field):
                raise ValueError("Reader freeze differs: " + str(path))
        packets = read_jsonl(census / ("blind_" + topic + ".jsonl"))
        packet = {x["record_id"]: x for window in packets for x in window["headlines"]}
        batch = json.loads((directory / "annotations.json").read_text())
        window_batch = json.loads((directory / "window_readings.json").read_text())
        validate_annotations(batch, list(packet.values()))
        validate_window_readings(window_batch, packets)
        annotations.extend(batch)
        readings.extend(window_batch)
        for path in (directory / "annotations.json", directory / "window_readings.json", directory / "manifest.json", census / ("blind_" + topic + ".jsonl")):
            hashes[str(path.relative_to(ROOT))] = sha256(path)
    # Labels are joined only after both masked annotation batches pass validation.
    keys = read_jsonl(census / "reading_key.jsonl")
    joined = join_readings(annotations, keys)
    joined["topic"] = joined.window_id.map({x["window_id"]: x["topic"] for x in json.loads((census / "window_summary.json").read_text())})
    summaries = json.loads((census / "window_summary.json").read_text())
    profiles = window_profiles(summaries, keys, joined)
    args.output.mkdir(parents=True, exist_ok=False)
    joined.to_parquet(args.output / "joined_unique_readings.parquet", index=False)
    write_json(args.output / "window_profiles.json", profiles)
    write_json(args.output / "tag_summary.json", tag_summary(joined))
    groups = overlap_groups(summaries)
    write_json(args.output / "overlap_groups.json", {"shared_resolved_ID_components": groups,
               "count": len(groups), "limit": "Not independent events; separate components can still share broader context."})
    (args.output / "EVIDENCE_CASEBOOK.md").write_text(evidence_casebook(profiles, keys, joined, readings), encoding="utf-8")
    plot_census(profiles, args.output)
    pair = plot_unresolved_pair(profiles, json.loads((census / "exact_shape_pairs.json").read_text()), args.output)
    write_json(args.output / "illustrative_pair.json", pair)
    write_json(args.output / "summary.json", {
        "status": "exploratory text interpretations joined to original model labels, not sentiment validation",
        "windows": len(profiles), "unique_relevant_records": len(joined),
        "unique_C_records": int(joined.equity_sentiment.eq("C").sum()),
        "unique_U_records": int(joined.equity_sentiment.eq("U").sum()),
        "overlap_components": len(groups), "tag_counts": tag_summary(joined),
        "input_sha256": hashes, "analysis_code_sha256": sha256(Path(__file__)),
        "census_manifest_sha256": sha256(census / "manifest.json"),
        "limits": ["Physical-domain content is not calibrated SPY direction.",
                   "Agent interpretations and the selected topic corpus are not independent human validation.",
                   "Multi-label tags overlap; window counts are not independent observations.",
                   "No market outcomes or investor-belief claims."]})
    write_json(args.output / "output_sha256.json", {p.name: sha256(p) for p in sorted(args.output.iterdir()) if p.is_file()})
    print(json.dumps({"windows": len(profiles), "unique_relevant_records": len(joined), "overlap_components": len(groups)}, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Explore headline language and narrative mixtures without market outcomes or APIs."""

import argparse
import html
import json
import re
import unicodedata
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

from research.sentiment.build_distribution_features import SCORES, expand_windows
from research.sentiment.build_production_input import ROUTE_PRIORITY
from research.sentiment.explore_local_snapshot import resolved_rows
from research.sentiment.offline_labeler.label_offline import sha256_file
from research.sentiment.validate_offline_labels import read_jsonl

ROOT = Path(__file__).resolve().parents[2]
TOPICS = ("russia_ukraine", "iran_israel", "red_sea_houthi")
CASES = (
    ("iran_israel", "2021-04-06", "Matched mean: opposing implications"),
    ("iran_israel", "2024-05-22", "Matched mean: neutral majority and adverse minority"),
    ("russia_ukraine", "2021-04-23", "High-coverage two-sided window with temporal change"),
    ("russia_ukraine", "2022-02-24", "Invasion-period coverage"),
    ("iran_israel", "2023-03-10", "Two-sided rolling window without same-session opposition"),
    ("iran_israel", "2024-05-07", "A second temporal-mixture case"),
    ("iran_israel", "2024-10-17", "Later-period opposing implications"),
    ("red_sea_houthi", "2023-12-20", "Shipping disruption and responses"),
    ("red_sea_houthi", "2024-08-28", "Tanker rescue and continuing conflict"),
)
CUES = {
    "question": r"\?",
    "hedging": r"\b(?:could|might|whether|uncertain|unclear|possibly)\b",
    "attribution": r"\b(?:says?|said|claims?|claimed|warns?|warned|according to)\b",
    "conflict_words": r"\b(?:attacks?|strikes?|missiles?|killed|bombing|invasion|military)\b",
    "diplomacy_relief_words": r"\b(?:talks|negotiations?|ceasefire|truce|peace|rescue[ds]?|reopen(?:ing)?|withdrawal)\b",
    "roundup_template": r"\bat a glance\b|\bwhat we know\b|\bas it happened\b|\bwar briefing\b",
}
FIELDS = [
    "sample_id", "headline", "source", "published_utc", "headline_usable",
    "market_relevance", "equity_sentiment", "label_confidence", "ambiguity_flag",
    "reviewer_notes", "news_session", "text_component", "component_name",
]


def json_scalar(value):
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError("Unsupported JSON value: " + type(value).__name__)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False, default=json_scalar) + "\n")


def clean_text(text):
    text = unicodedata.normalize("NFKC", html.unescape(str(text)))
    text = re.sub(r"\(Published 20\d{2}\)", "", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip()


def rating_group(frame):
    result = pd.Series("unusable", index=frame.index)
    usable = frame.headline_usable.eq("Y")
    result.loc[usable & frame.market_relevance.eq("I")] = "irrelevant_C"
    relevant = usable & frame.market_relevance.eq("R")
    result.loc[relevant & frame.equity_sentiment.isin(["A", "B"])] = "adverse"
    result.loc[relevant & frame.equity_sentiment.eq("C")] = "relevant_C"
    result.loc[relevant & frame.equity_sentiment.isin(["D", "E"])] = "favorable"
    result.loc[relevant & frame.equity_sentiment.eq("U")] = "unresolved_U"
    return result


def lexical_contrast(texts, foreground, background, min_df=5):
    """Headline document frequencies, not repeated word counts or significance tests."""
    vectorizer = CountVectorizer(
        stop_words="english", ngram_range=(1, 2), min_df=min_df,
        max_features=12000, binary=True,
    )
    matrix = vectorizer.fit_transform(texts)
    terms = vectorizer.get_feature_names_out()
    foreground, background = np.asarray(foreground), np.asarray(background)
    nf, nb = int(foreground.sum()), int(background.sum())
    first = np.asarray(matrix[foreground].sum(axis=0)).ravel()
    second = np.asarray(matrix[background].sum(axis=0)).ravel()
    log_odds = np.log((first + 0.5) / (nf - first + 0.5)) - np.log(
        (second + 0.5) / (nb - second + 0.5)
    )
    rows = []
    for index in np.argsort(-log_odds):
        if first[index] < 3 or first[index] + second[index] < min_df:
            continue
        rows.append({
            "term": str(terms[index]), "foreground_count": int(first[index]),
            "background_count": int(second[index]), "foreground_n": nf,
            "background_n": nb, "log_odds": float(log_odds[index]),
        })
        if len(rows) == 20:
            break
    return rows


def fit_text_components(texts, n_components=6, min_df=5):
    """The unsupervised representation receives headline text only, never ratings."""
    vectorizer = TfidfVectorizer(
        stop_words="english", ngram_range=(1, 2), min_df=min_df,
        max_df=0.85, max_features=10000, sublinear_tf=True,
    )
    matrix = vectorizer.fit_transform(texts)
    model = NMF(n_components=n_components, init="nndsvda", random_state=20261216, max_iter=500)
    weights = model.fit_transform(matrix)
    totals = weights.sum(axis=1)
    dominant = weights.argmax(axis=1)
    dominant[totals == 0] = -1
    strengths = np.divide(weights.max(axis=1), totals, out=np.zeros(len(totals)), where=totals > 0)
    vocabulary = vectorizer.get_feature_names_out()
    terms = [[str(vocabulary[j]) for j in np.argsort(-component)[:10]]
             for component in model.components_]
    return matrix, dominant, strengths, weights, terms, int(model.n_iter_)


def opposite_pairs(frame, matrix, max_days=3, threshold=0.3):
    adverse = np.flatnonzero(frame.rating_group.eq("adverse"))
    favorable = np.flatnonzero(frame.rating_group.eq("favorable"))
    similarity = (matrix[adverse] @ matrix[favorable].T).tocoo()
    candidates = []
    for i, j, score in zip(similarity.row, similarity.col, similarity.data):
        if score < threshold:
            continue
        first, second = frame.iloc[adverse[i]], frame.iloc[favorable[j]]
        gap = abs(pd.Timestamp(first.published_utc) - pd.Timestamp(second.published_utc))
        if gap > pd.Timedelta(days=max_days) or first.source == second.source:
            continue
        candidates.append({
            "cosine_similarity": float(score), "gap_hours": gap.total_seconds() / 3600,
            "adverse": first[FIELDS[:-3]].to_dict(),
            "favorable": second[FIELDS[:-3]].to_dict(),
        })
    candidates.sort(key=lambda row: -row["cosine_similarity"])
    selected, used = [], set()
    for row in candidates:
        ids = {row[side]["sample_id"] for side in ("adverse", "favorable")}
        if ids & used:
            continue
        selected.append(row)
        used.update(ids)
        if len(selected) == 12:
            break
    return {"candidate_pairs": len(candidates), "examples": selected}


def component_variance(group):
    scores = group.equity_sentiment.map(SCORES)
    total = float(scores.var(ddof=0))
    between = sum(
        len(piece) / len(group) * (piece.equity_sentiment.map(SCORES).mean() - scores.mean()) ** 2
        for _, piece in group.groupby("text_component")
    )
    return float(between / total) if total > 0 else None


def normalized_repeat_diagnostics(frame):
    work = frame.assign(normalized_key=frame.clean_text.str.casefold())
    repeated = work.loc[work.duplicated(["selective_primary_topic", "normalized_key"], keep=False)]
    rows = []
    for (topic, key), group in repeated.groupby(["selective_primary_topic", "normalized_key"]):
        dates = pd.to_datetime(group.published_utc, utc=True)
        labels = set(group.equity_sentiment)
        rows.append({
            "topic": topic, "normalized_text": key, "n": len(group),
            "span_days": (dates.max() - dates.min()).total_seconds() / 86400,
            "single_source": bool(group.source.nunique() == 1),
            "sentiment_disagreement": bool(len(labels) > 1),
            "relevance_disagreement": bool(group.market_relevance.nunique() > 1),
            "opposite_directions": bool(labels & set("AB") and labels & set("DE")),
            "headlines": group[["sample_id", "headline", "source", "published_utc", "equity_sentiment", "market_relevance"]].to_dict("records"),
        })
    near = [row for row in rows if row["single_source"] and row["span_days"] <= 3]
    return {
        "normalization": "HTML unescape, NFKC, whitespace, casefold, removal of (Published YYYY) metadata only",
        "repeated_rows": len(repeated), "repeated_groups": len(rows),
        "sentiment_disagreement_groups": sum(row["sentiment_disagreement"] for row in rows),
        "near_date_single_source_groups": len(near),
        "near_date_single_source_sentiment_disagreements": sum(row["sentiment_disagreement"] for row in near),
        "near_date_single_source_relevance_disagreements": sum(row["relevance_disagreement"] for row in near),
        "opposite_direction_groups": sum(row["opposite_directions"] for row in rows),
        "groups": rows,
    }


def make_casebook(records, sessions, diagnostics, output):
    daily = expand_windows(records, sessions, 1).rename(columns={"window_end": "news_session"})
    expanded = expand_windows(daily, sessions, 3).sort_values(
        ["source", "duplicate_group_id", "record_id"]
    ).drop_duplicates(["window_end", "selective_primary_topic", "source", "duplicate_group_id"])
    cases = []
    for topic, end, reason in CASES:
        group = expanded.loc[expanded.selective_primary_topic.eq(topic) & expanded.window_end.eq(end)]
        diagnostic = diagnostics.loc[diagnostics.topic_family.eq(topic) & diagnostics.window_end.eq(end)]
        if len(diagnostic) != 1 or not bool(diagnostic.iloc[0].complete):
            raise ValueError("Illustrative case lacks complete eligible membership: " + end)
        if group.explicit_year_conflict.any():
            raise ValueError("Illustrative case contains a date-year flag: " + end)
        rated = resolved_rows(group)
        if len(rated) != int(diagnostic.iloc[0].resolved_count):
            raise ValueError("Casebook and atlas directional membership differ")
        relevant = group.loc[group.market_relevance.eq("R")].sort_values(
            ["news_session", "equity_sentiment", "source", "sample_id"]
        )
        cases.append({
            "topic": topic, "window_end": end, "selection_reason": reason,
            "resolved_count": len(rated), "sources": int(rated.source.nunique()),
            "class_counts": rated.equity_sentiment.value_counts().to_dict(),
            "mean": float(rated.equity_sentiment.map(SCORES).mean()),
            "polarization": float(diagnostic.iloc[0].polarization),
            "between_session_variance_fraction": float(diagnostic.iloc[0].between_session_variance_fraction),
            "between_text_component_variance_fraction": component_variance(rated),
            "irrelevant_count": int(group.market_relevance.eq("I").sum()),
            "unusable_count": int(group.headline_usable.eq("N").sum()),
            "headlines": relevant[FIELDS].to_dict("records"),
        })
    (output / "casebook.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False, allow_nan=False, default=json_scalar) + "\n" for row in cases)
    )
    lines = [
        "# Headline Narrative Casebook v1", "",
        "Illustrative cases selected without market outcomes, not a random sample.",
        "Labels are existing model implications for SPY, not human-verified tone.",
        "All relevant A-E/U headlines are shown; irrelevant/unusable counts remain visible.",
        "Read headline text before the model rationales in casebook.jsonl.", "",
    ]
    for case in cases:
        lines += [
            "## " + case["topic"] + " / " + case["window_end"], "",
            case["selection_reason"] + ".", "",
            "Resolved n=%d, sources=%d, mean=%.3f, polarization=%.3f; counts=%s." % (
                case["resolved_count"], case["sources"], case["mean"],
                case["polarization"], case["class_counts"],
            ),
            "Irrelevant=%d; unusable=%d. Between-session variance fraction=%.3f." % (
                case["irrelevant_count"], case["unusable_count"], case["between_session_variance_fraction"],
            ), "",
        ]
        for row in case["headlines"]:
            lines.append("- [%s | %s | %s | %s] %s" % (
                row["equity_sentiment"], str(row["published_utc"])[:10],
                row["source"], row["sample_id"], row["headline"],
            ))
        lines.append("")
    (output / "CASEBOOK.md").write_text("\n".join(lines))
    return [{key: value for key, value in case.items() if key != "headlines"} for case in cases]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=ROOT / "tmp/sentiment_labels_review_v2")
    parser.add_argument("--eda", type=Path, default=Path(__file__).parent / "artifacts/local_snapshot_eda_v2")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "artifacts/news_language_v1")
    args = parser.parse_args()
    args.snapshot, args.eda, args.output = (p.resolve() for p in (args.snapshot, args.eda, args.output))
    if args.output.exists():
        raise FileExistsError("Use a new output directory to preserve exploratory versions")
    corpus_path = ROOT / "data/topic_family_v2_selective_assignments.parquet"
    calendar_path = ROOT / "data/market_panel.csv"
    prior = json.loads((args.snapshot / "summary.json").read_text())
    if sha256_file(args.snapshot / "labels.jsonl") != prior["validation"]["labels_sha256"]:
        raise ValueError("Snapshot labels changed")
    if sha256_file(corpus_path) != prior["topic_corpus_sha256"]:
        raise ValueError("Topic corpus changed")
    eda_manifest = json.loads((args.eda / "summary.json").read_text())
    for path in (args.snapshot / "labels.jsonl", corpus_path, calendar_path):
        if sha256_file(path) != eda_manifest["input_sha256"][str(path.relative_to(ROOT))]:
            raise ValueError("Inputs differ from the EDA snapshot")
    corpus = pd.read_parquet(corpus_path)
    labels = pd.DataFrame(read_jsonl(args.snapshot / "labels.jsonl"))
    representatives = (
        corpus.assign(priority=corpus.selective_route.map(ROUTE_PRIORITY))
        .sort_values(["duplicate_group_id", "priority", "published_utc", "record_id"])
        .drop_duplicates("duplicate_group_id")
    )
    unique = representatives.merge(labels, left_on="duplicate_group_id", right_on="sample_id", validate="one_to_one")
    explicit = pd.to_numeric(unique.headline.str.extract(r"\(Published (20\d{2})\)", expand=False), errors="coerce")
    unique["explicit_year_conflict"] = explicit.notna() & explicit.ne(pd.to_datetime(unique.published_utc, utc=True).dt.year)
    unique["clean_text"] = unique.headline.map(clean_text)
    unique["rating_group"] = rating_group(unique)
    for name, pattern in CUES.items():
        unique[name] = unique.clean_text.str.contains(pattern, flags=re.I, regex=True)
    work = unique.loc[
        unique.selective_primary_topic.isin(TOPICS) & unique.headline_usable.eq("Y")
        & ~unique.explicit_year_conflict
    ].copy()
    work["text_component"] = -1
    work["component_name"] = ""
    work["component_dominance"] = 0.0
    # This session field is solely for provenance; text fitting does not use dates.
    sessions = pd.DatetimeIndex(pd.to_datetime(pd.read_csv(calendar_path, usecols=["Date"]).Date).sort_values().unique())
    own_session = expand_windows(work[["sample_id", "published_utc"]], sessions, 1).set_index("sample_id").window_end
    work["news_session"] = work.sample_id.map(own_session)
    topics, contrasts, pairs = [], {}, {}
    for topic in TOPICS:
        sub = work.loc[work.selective_primary_topic.eq(topic)].copy().reset_index(drop=True)
        matrix, assignments, strengths, weights, terms, n_iter = fit_text_components(sub.clean_text)
        sub["text_component"] = assignments
        sub["component_dominance"] = strengths
        sub["component_name"] = [" / ".join(terms[i][:3]) if i >= 0 else "unrepresented" for i in assignments]
        work.loc[work.selective_primary_topic.eq(topic), ["text_component", "component_name", "component_dominance"]] = sub[
            ["text_component", "component_name", "component_dominance"]
        ].to_numpy()
        themes = []
        for component in range(len(terms)):
            group = sub.loc[sub.text_component.eq(component)]
            ranked = np.flatnonzero(assignments == component)
            ranked = sorted(ranked, key=lambda i: -weights[i, component])
            exemplars = sub.iloc[ranked[:5]][["sample_id", "headline", "source", "published_utc", "rating_group"]]
            themes.append({
                "component": component, "terms": terms[component], "n": len(group),
                "rating_groups": group.rating_group.value_counts().to_dict(),
                "weak_assignment_fraction": float(group.component_dominance.lt(0.35).mean()),
                "examples": exemplars.to_dict("records"),
            })
        topics.append({"topic": topic, "n": len(sub), "nmf_iterations": n_iter, "components": themes})
        comparisons = {}
        for foreground, background in (("favorable", "adverse"), ("unresolved_U", "resolved")):
            keep = sub.rating_group.eq(foreground) | (
                sub.rating_group.isin(["adverse", "relevant_C", "favorable"])
                if background == "resolved" else sub.rating_group.eq(background)
            )
            portion = sub.loc[keep]
            comparisons[foreground + "_vs_" + background] = lexical_contrast(
                portion.clean_text, portion.rating_group.eq(foreground), ~portion.rating_group.eq(foreground)
            )
        contrasts[topic] = comparisons
        pairs[topic] = opposite_pairs(sub, matrix)
        print(topic + ": text components, lexical profiles, and candidate pairs complete", flush=True)
    args.output.mkdir(parents=True)
    work.to_parquet(args.output / "headline_text_features.parquet", index=False)
    cue_table = work.groupby(["selective_primary_topic", "rating_group"]).agg(
        n=("sample_id", "size"), **{name: (name, "mean") for name in CUES}
    ).reset_index()
    write_json(args.output / "lexical_contrasts.json", contrasts)
    write_json(args.output / "similar_opposite_pairs.json", pairs)
    write_json(args.output / "text_components.json", topics)
    write_json(args.output / "language_cues.json", cue_table.to_dict("records"))
    assigned = work[["sample_id", "text_component", "component_name"]]
    relevant_metadata = unique[["sample_id", "explicit_year_conflict"]]
    records = corpus.loc[corpus.selective_primary_topic.isin(TOPICS)].merge(
        labels, left_on="duplicate_group_id", right_on="sample_id", validate="many_to_one"
    ).merge(assigned, on="sample_id", how="left", validate="many_to_one").merge(
        relevant_metadata, on="sample_id", validate="many_to_one"
    )
    records["text_component"] = records.text_component.fillna(-1).astype(int)
    records["component_name"] = records.component_name.fillna("unrepresented")
    diagnostics = pd.read_parquet(args.eda / "window_diagnostics.parquet")
    cases = make_casebook(records, sessions, diagnostics, args.output)
    groups = ["adverse", "relevant_C", "favorable", "unresolved_U", "irrelevant_C"]
    repeats = normalized_repeat_diagnostics(work)
    write_json(args.output / "normalized_text_repeats.json", repeats)
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.7))
    for ax, topic in zip(axes, TOPICS):
        table = cue_table.loc[cue_table.selective_primary_topic.eq(topic)].set_index("rating_group").reindex(groups)
        values = table[["question", "hedging", "attribution"]].to_numpy()
        ax.imshow(values, vmin=0, vmax=0.6, cmap="YlGnBu", aspect="auto")
        ax.set(xticks=range(3), xticklabels=["Question", "Hedging", "Attribution"],
               yticks=range(5), yticklabels=[g + " (n=%d)" % table.loc[g, "n"] for g in groups],
               title=topic.replace("_", " ").title())
        for i in range(5):
            for j in range(3):
                ax.text(j, i, "%.1f%%" % (100 * values[i, j]), ha="center", va="center",
                        color="white" if values[i, j] > 0.35 else "black", fontsize=9)
    fig.suptitle("Headline language cues by existing rating group")
    fig.text(0.5, 0.01, "Dictionary matches, not validated linguistic annotations or estimates of real-world uncertainty", ha="center", fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    for extension in ("png", "pdf"):
        fig.savefig(args.output / ("language_cues." + extension), dpi=180, bbox_inches="tight")
    plt.close(fig)
    summary = {
        "status": "exploratory natural-language analysis; no market outcomes; no API calls",
        "topics": list(TOPICS), "text_headlines": len(work),
        "configuration": {"components_per_topic": 6, "nmf_seed": 20261216,
                          "pair_min_cosine": 0.3, "pair_max_days": 3},
        "input_sha256": {str(p.relative_to(ROOT)): sha256_file(p) for p in (
            args.snapshot / "labels.jsonl", corpus_path, calendar_path,
            args.eda / "window_diagnostics.parquet", Path(__file__),
        )},
        "excluded_year_conflicts_in_three_topics": int(unique.loc[unique.selective_primary_topic.isin(TOPICS)].explicit_year_conflict.sum()),
        "cases": cases,
        "normalized_repeats": {key: value for key, value in repeats.items() if key != "groups"},
        "limitations": [
            "NMF components are exploratory lexical groupings, not validated events or perspectives.",
            "Unsupervised text fitting does not use sentiment labels, rationales, or outcomes.",
            "Lexical contrasts describe model labels and are not an independent sentiment validation.",
            "Similar opposing headlines need not refer to an identical event or assert incompatible facts.",
            "Attribution to an actor is not automatically an outlet's own opinion.",
            "Date-only data and rolling windows cannot establish precise simultaneity.",
            "Source/time composition, duplicate coverage, and overlapping cases limit inference.",
        ],
    }
    write_json(args.output / "summary.json", summary)
    print(json.dumps({"text_headlines": len(work), "case_count": len(cases)}, indent=2))


if __name__ == "__main__":
    main()

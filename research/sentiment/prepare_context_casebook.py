#!/usr/bin/env python3
"""Assemble readable headline/market case packets, without fitting a hypothesis."""

import argparse
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from research.sentiment.build_distribution_features import expand_windows
from research.sentiment.build_shape_atlas import cell_shape
from research.sentiment.explore_news_language import json_scalar
from research.sentiment.offline_labeler.label_offline import sha256_file
from research.sentiment.validate_offline_labels import read_jsonl

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
ADDITIONAL_CASES = (
    ("russia_ukraine", "2023-06-26", "Wagner escalation and withdrawal; incomplete labeling retained explicitly"),
    ("iran_israel", "2024-04-15", "Attack and interception narratives"),
    ("red_sea_houthi", "2024-06-04", "Severe incident reporting alongside declining attack frequency"),
)
HEADLINE_FIELDS = [
    "sample_id", "headline", "source", "published_utc", "news_session",
    "selective_primary_topic", "equity_sentiment", "label_confidence",
    "ambiguity_flag", "reviewer_notes", "known_date_flag", "timestamp_precision",
]
FINANCIAL_CONTEXT_PATTERN = (
    r"\b(?:stocks?|shares?|wall street|nasdaq|s&p|markets?|inflation|fed|federal reserve|"
    r"payroll|jobs|employment|interest rates?|tax(?:es)?|treasur(?:y|ies)|bonds?|earnings|"
    r"nvidia|microsoft|apple|banks?)\b"
)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False,
                               allow_nan=False, default=json_scalar) + "\n")


def context_for_window(market, end, lookback=3):
    """Use distinct pre-window, within-window and subsequent clocks."""
    position = market.index[market.Date.eq(pd.Timestamp(end))]
    if len(position) != 1:
        raise ValueError("Case end must match exactly one cached market date")
    last = int(position[0])
    first, before = last - lookback + 1, last - lookback
    if before < 20 or last + 5 >= len(market):
        raise ValueError("Insufficient preceding or subsequent context")
    price = market.SPX.astype(float)
    if not np.isfinite(price.iloc[before - 20:last + 6]).all() or price.iloc[before - 20:last + 6].le(0).any():
        raise ValueError("Case price history contains invalid values")
    log_returns = np.log(price).diff()
    prior = market.iloc[before - 19:before + 1]
    window = market.iloc[first:last + 1]
    prior_volume = prior.Volume.astype(float)
    window_volume = window.Volume.astype(float)
    valid_volume = prior_volume.gt(0).all() and window_volume.gt(0).all()
    result = {
        "window_start": market.Date.iloc[first].date().isoformat(),
        "window_end": market.Date.iloc[last].date().isoformat(),
        "pre_window_close_date": market.Date.iloc[before].date().isoformat(),
        "pre_return5_start": market.Date.iloc[before - 5].date().isoformat(),
        "pre_return20_start": market.Date.iloc[before - 20].date().isoformat(),
        "pre_return5_pct": float(100 * (price.iloc[before] / price.iloc[before - 5] - 1)),
        "pre_return20_pct": float(100 * (price.iloc[before] / price.iloc[before - 20] - 1)),
        "pre_rv20_annualized_pct": float(np.sqrt(np.mean(np.square(log_returns.iloc[before - 19:before + 1])) * 252) * 100),
        "vix_before": float(market.VIX.iloc[before]),
        "window_return_pct": float(100 * (price.iloc[last] / price.iloc[before] - 1)),
        "vix_end": float(market.VIX.iloc[last]),
        "vix_window_change_points": float(market.VIX.iloc[last] - market.VIX.iloc[before]),
        "window_volume_to_pre20_mean": float(window_volume.mean() / prior_volume.mean()) if valid_volume else None,
        "volume_valid_positive_values": bool(valid_volume),
        "next_session_date": market.Date.iloc[last + 1].date().isoformat(),
        "next_session_return_pct": float(100 * (price.iloc[last + 1] / price.iloc[last] - 1)),
        "next5_end_date": market.Date.iloc[last + 5].date().isoformat(),
        "next5_return_pct": float(100 * (price.iloc[last + 5] / price.iloc[last] - 1)),
        "next5_vix_change_points": float(market.VIX.iloc[last + 5] - market.VIX.iloc[last]),
    }
    trace = market.iloc[before - 20:last + 6].copy()
    trace["phase"] = np.where(trace.index < first, "preceding",
                              np.where(trace.index <= last, "news_window", "subsequent"))
    trace["SPX_rebased_pre_window_close_100"] = 100 * trace.SPX / price.iloc[before]
    trace["daily_return_pct"] = 100 * (price / price.shift(1) - 1).loc[trace.index]
    return result, trace


def stored_after_close(row):
    if row["timestamp_precision"] != "timestamp":
        return None
    local = pd.Timestamp(row["published_utc"]).tz_convert(ZoneInfo("America/New_York"))
    if local.date().isoformat() != str(row["news_session"]):
        return False
    return bool(local.hour >= 16)


def format_packet(cases, output):
    lines = [
        "# Exploratory Context Casebook v1", "",
        "Twelve purposively selected cases, not a significance test or prediction evaluation.",
        "All nine original language cases are retained, plus three additions selected from headline content.",
        "Prices, VIX and volume are the local cache as stored; provider provenance remains unresolved.",
        "Volume is not verified SPY volume. Counts are headline-source observations, not independent beliefs.",
        "The subsequent clock is visible hindsight, not information available before the news window.", "",
    ]
    for case in cases:
        c, s = case["market_context"], case["shape"]
        lines += ["## " + case["topic"] + " / " + case["window_end"], "",
                  case["selection_reason"] + ".", "",
                  "Complete labeling: %s. Date-year flagged items in window: %d." % (
                      case["complete_labeled_membership"], case["date_flagged_count"]),
                  "Resolved n=%d, sources=%d, mean=%.3f, P=%.3f, A-E counts=%s." % (
                      s["resolved_count"], s["resolved_source_count"], s["mean_score"], s["polarization"],
                      {label: s["n_" + label] for label in "ABCDE"}),
                  "U=%d; irrelevant=%d; unusable=%d." % (s["unresolved_count"], s["irrelevant_count"], s["headline_count_deduped"] - s["usable_count"]), "",
                  "### Market clocks", "",
                  "- Before window (close %s): prior 5-session return %+.2f%%, 20-session return %+.2f%%; VIX %.2f; annualized trailing RV20 %.2f%%." % (
                      c["pre_window_close_date"], c["pre_return5_pct"], c["pre_return20_pct"], c["vix_before"], c["pre_rv20_annualized_pct"]),
                  "- Within window %s to %s: SPX %+.2f%%, VIX %+.2f points to %.2f." % (
                      c["window_start"], c["window_end"], c["window_return_pct"], c["vix_window_change_points"], c["vix_end"]),
                  "- Subsequent: next session (%s) %+.2f%%; next five sessions through %s %+.2f%%; VIX change %+.2f points." % (
                      c["next_session_date"], c["next_session_return_pct"], c["next5_end_date"], c["next5_return_pct"], c["next5_vix_change_points"]), "",
                  "| Session | Index return % | VIX change | Resolved n | Mean | A/B/C/D/E | U |",
                  "|---|---:|---:|---:|---:|---|---:|"]
        for day in case["daily_observations"]:
            lines.append("| %s | %+.2f | %+.2f | %d | %s | %s | %d |" % (
                day["date"], day["return_pct"], day["vix_change_points"], day["resolved_count"],
                "%.3f" % day["mean"] if day["mean"] is not None else "n.a.",
                "/".join(str(day["counts"][label]) for label in "ABCDE"), day["unresolved_count"],
            ))
        lines += ["", "### Relevant headlines", ""]
        for r in case["headlines"]:
            lines.append("- [%s | %s | %s | %s] %s" % (
                r["equity_sentiment"], str(r["published_utc"])[:10], r["source"], r["sample_id"], r["headline"]))
        lines += ["", "### Other labeled topics in the same window", "",
                  "Partial corpus coverage; these items do not exhaust other explanations.", ""]
        for r in case["parallel_headlines"]:
            lines.append("- [%s | %s | %s | %s] %s" % (
                r["selective_primary_topic"], r["equity_sentiment"], str(r["published_utc"])[:10], r["source"], r["headline"]))
        lines += ["", "### Broader financial-context candidates", "",
                  "Keyword retrieval from the raw corpus, including unreviewed and unlabeled records. Not sentiment annotations or a complete event calendar.", ""]
        for r in case["raw_financial_context"]:
            late = " | stored after 16:00 ET" if r["stored_after_close"] else ""
            lines.append("- [%s | %s | %s%s] %s" % (
                r["published_utc"], r["source"], r["selective_route"], late, r["headline"],
            ))
        lines.append("")
    (output / "CASEBOOK.md").write_text("\n".join(lines))


def plot_traces(cases, traces, output):
    for offset in range(0, len(cases), 3):
        subset = cases[offset:offset + 3]
        fig, axes = plt.subplots(2, 3, figsize=(14, 6), squeeze=False)
        for col, case in enumerate(subset):
            trace = traces[case["topic"] + "/" + case["window_end"]]
            dates = pd.to_datetime(trace.Date)
            c, s = case["market_context"], case["shape"]
            axes[0, col].plot(dates, trace.SPX_rebased_pre_window_close_100, color="#28756b")
            axes[0, col].axhline(100, color="#7b8080", linewidth=0.7)
            axes[1, col].plot(dates, trace.VIX, color="#a6534b")
            axes[0, col].set_title(case["topic"].replace("_", " ") + " / " + case["window_end"] + "\nmean %.2f; P %.2f; n %d" % (
                s["mean_score"], s["polarization"], s["resolved_count"]), fontsize=10)
            for ax in axes[:, col]:
                ax.axvspan(pd.Timestamp(c["window_start"]), pd.Timestamp(c["window_end"]), color="#ece2a0", alpha=0.5)
                ax.axvline(pd.Timestamp(c["window_end"]), color="#7b8080", linestyle=":", linewidth=0.8)
                ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=3, maxticks=4))
                ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
                ax.tick_params(labelsize=8)
            axes[0, col].set_ylabel("SPX, pre-window close = 100", fontsize=9)
            axes[1, col].set_ylabel("VIX level", fontsize=9)
        fig.suptitle("Context for close reading: shaded news window, subsequent prices visible")
        fig.text(0.5, 0.015, "Local cache; no causal attribution or forecast test. Volume provenance unresolved. Historical dates already inspected.", ha="center", fontsize=9)
        fig.tight_layout(rect=(0, 0.04, 1, 0.95))
        for extension in ("png", "pdf"):
            fig.savefig(output / ("context_traces_%d.%s" % (offset // 3 + 1, extension)), dpi=170, bbox_inches="tight")
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=ROOT / "tmp/sentiment_labels_review_v2")
    parser.add_argument("--output", type=Path, default=HERE / "artifacts/context_casebook_v1")
    args = parser.parse_args()
    args.snapshot, args.output = args.snapshot.resolve(), args.output.resolve()
    if args.output.exists():
        raise FileExistsError("Use a new output directory to preserve the case reading")
    source_cases = read_jsonl(HERE / "artifacts/news_language_v1/casebook.jsonl")
    selection = [{"topic": c["topic"], "window_end": c["window_end"], "reason": c["selection_reason"]} for c in source_cases]
    selection += [{"topic": t, "window_end": end, "reason": reason} for t, end, reason in ADDITIONAL_CASES]
    args.output.mkdir(parents=True)
    write_json(args.output / "selection.json", {
        "review_date": "2026-12-23", "cases": selection,
        "selection": "Original nine plus three content-chosen additions; recorded before case market-context assembly, not a pristine historical holdout",
        "market_based_filtering": False,
    })
    corpus_path = ROOT / "data/topic_family_v2_selective_assignments.parquet"
    market_path = ROOT / "data/market_panel.csv"
    eda = HERE / "artifacts/local_snapshot_eda_v2"
    prior = json.loads((args.snapshot / "summary.json").read_text())
    if sha256_file(args.snapshot / "labels.jsonl") != prior["validation"]["labels_sha256"] or sha256_file(corpus_path) != prior["topic_corpus_sha256"]:
        raise ValueError("Snapshot or corpus changed")
    market = pd.read_csv(market_path)
    market["Date"] = pd.to_datetime(market.Date)
    market = market.sort_values("Date").reset_index(drop=True)
    if market.Date.duplicated().any():
        raise ValueError("Market cache has duplicate dates")
    sessions = pd.DatetimeIndex(market.Date)
    corpus = pd.read_parquet(corpus_path)
    labels = pd.DataFrame(read_jsonl(args.snapshot / "labels.jsonl"))
    records = corpus.loc[corpus.selective_route.eq("auto_accept")].merge(
        labels, left_on="duplicate_group_id", right_on="sample_id", validate="many_to_one")
    flags = set(pd.read_parquet(eda / "publication_year_conflicts.parquet").sample_id)
    records["known_date_flag"] = records.sample_id.isin(flags)
    daily = expand_windows(records, sessions, 1).rename(columns={"window_end": "news_session"})
    expanded = expand_windows(daily, sessions, 3).sort_values(
        ["source", "duplicate_group_id", "record_id"]
    ).drop_duplicates(["window_end", "selective_primary_topic", "source", "duplicate_group_id"])
    diagnostic = pd.read_parquet(eda / "window_diagnostics.parquet")
    raw_candidates = corpus.loc[corpus.headline.str.contains(FINANCIAL_CONTEXT_PATTERN, case=False, regex=True)].copy()
    raw_daily = expand_windows(raw_candidates, sessions, 1).rename(columns={"window_end": "news_session"})
    raw_expanded = expand_windows(raw_daily, sessions, 3).sort_values(
        ["published_utc", "source", "record_id"]
    ).drop_duplicates(["window_end", "source", "duplicate_group_id"])
    cases, traces, table = [], {}, []
    for selected in selection:
        topic, end = selected["topic"], selected["window_end"]
        whole = expanded.loc[expanded.window_end.eq(end)]
        group = whole.loc[whole.selective_primary_topic.eq(topic)]
        info = diagnostic.loc[diagnostic.topic_family.eq(topic) & diagnostic.window_end.eq(end)]
        if len(info) != 1:
            raise ValueError("Missing atlas diagnostic for " + topic + "/" + end)
        shape = cell_shape(group)
        if shape["resolved_count"] != int(info.iloc[0].resolved_count):
            raise ValueError("Case and atlas membership differ")
        context, trace = context_for_window(market, end)
        days = []
        for session in market.loc[market.Date.between(pd.Timestamp(context["window_start"]), pd.Timestamp(end)), "Date"]:
            day_group = group.loc[group.news_session.eq(session.date().isoformat())]
            if day_group.empty:
                day_shape = {"resolved_count": 0, "mean_score": None, "unresolved_count": 0,
                             **{"n_" + label: 0 for label in "ABCDE"}}
            else:
                day_shape = cell_shape(day_group)
            i = int(market.index[market.Date.eq(session)][0])
            days.append({"date": session.date().isoformat(),
                         "return_pct": float(100 * (market.SPX.iloc[i] / market.SPX.iloc[i - 1] - 1)),
                         "vix_change_points": float(market.VIX.iloc[i] - market.VIX.iloc[i - 1]),
                         "resolved_count": day_shape["resolved_count"],
                         "mean": day_shape["mean_score"] if day_shape["resolved_count"] else None,
                         "counts": {label: day_shape["n_" + label] for label in "ABCDE"},
                         "unresolved_count": day_shape["unresolved_count"]})
        relevant = group.loc[group.market_relevance.eq("R")].sort_values(
            ["news_session", "equity_sentiment", "source", "sample_id"])
        parallel = whole.loc[~whole.selective_primary_topic.eq(topic) & whole.market_relevance.eq("R")].drop_duplicates(
            "sample_id").sort_values(["news_session", "selective_primary_topic", "source", "sample_id"])
        raw_financial = raw_expanded.loc[raw_expanded.window_end.eq(end)].copy()
        raw_financial["stored_after_close"] = raw_financial.apply(stored_after_close, axis=1)
        case = {
            "topic": topic, "window_end": end, "selection_reason": selected["reason"],
            "complete_labeled_membership": bool(info.iloc[0].complete),
            "date_flagged_count": int(group.known_date_flag.sum()),
            "shape": shape, "market_context": context, "daily_observations": days,
            "headlines": relevant[HEADLINE_FIELDS].to_dict("records"),
            "parallel_headlines": parallel[HEADLINE_FIELDS].to_dict("records"),
            "raw_financial_context": raw_financial[[
                "record_id", "headline", "source", "published_utc", "news_session",
                "selective_route", "timestamp_precision", "stored_after_close",
            ]].to_dict("records"),
        }
        cases.append(case)
        traces[topic + "/" + end] = trace
        table.append({"topic": topic, "window_end": end, "complete": case["complete_labeled_membership"],
                      "mean": shape["mean_score"], "polarization": shape["polarization"],
                      "n": shape["resolved_count"], **context})
    write_json(args.output / "cases.json", cases)
    write_json(args.output / "context_summary.json", table)
    pd.concat([trace.assign(case_key=key) for key, trace in traces.items()]).to_parquet(args.output / "market_traces.parquet", index=False)
    format_packet(cases, args.output)
    plot_traces(cases, traces, args.output)
    write_json(args.output / "manifest.json", {
        "status": "exploratory context-enriched close reading; no regression, classification, or predictive evaluation",
        "review_date": "2026-12-23", "cases": len(cases),
        "relevant_headline_observations": sum(len(c["headlines"]) for c in cases),
        "complete_cases": sum(c["complete_labeled_membership"] for c in cases),
        "enrichment": "Daily paths and raw financial-context retrieval added during iterative close reading, not selected as a confirmatory experiment",
        "raw_context_retrieval_pattern": FINANCIAL_CONTEXT_PATTERN,
        "input_sha256": {str(p.relative_to(ROOT)): sha256_file(p) for p in (
            corpus_path, market_path, args.snapshot / "labels.jsonl",
            eda / "window_diagnostics.parquet", eda / "publication_year_conflicts.parquet",
            HERE / "artifacts/news_language_v1/casebook.jsonl", Path(__file__),
        )},
        "limitations": ["Market acquisition/provider provenance unresolved.",
                        "Volume is used as stored, not verified SPY turnover.",
                        "Other simultaneous news and prior expectations are incompletely observed.",
                        "A coarse headline date is not a verified publication timestamp.",
                        "Visible subsequent data support description only, not an ex ante prediction claim."],
    })
    print(pd.DataFrame(table)[["topic", "window_end", "complete", "mean", "polarization", "n", "pre_return20_pct", "vix_before", "window_return_pct", "vix_window_change_points", "next5_return_pct"]].to_string(index=False))


if __name__ == "__main__":
    main()

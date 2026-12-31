#!/usr/bin/env python3
"""Outcome-free, label-blind near-copy reweighting sensitivity, not event discovery."""

import argparse
import hashlib
import html
import importlib.metadata
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

from research.sentiment.build_distribution_features import SCORES, expand_windows
from research.sentiment.build_production_input import ROUTE_PRIORITY
from research.sentiment.build_shape_atlas import shape_regime
from research.sentiment.provenance import record_path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
FEATURE_HASH = "5b5f1321253812682e5e4f3b8bdb013ccd7f080e414d38eb32d1e9fefae6527b"
TOPICS = ("russia_ukraine", "iran_israel", "red_sea_houthi")
VIEWS = {"exact": None, "near_primary_092": 0.92, "near_sensitivity_096": 0.96}
SEED = 20261223
MAX_HOURS = 72
CLASSES = list("ABCDE")
KEYS = ["window_end", "selective_primary_topic"]
META = ["record_id", "duplicate_group_id", "headline", "source", "published_utc",
        "selective_primary_topic", "selective_route"]
RATINGS = ["sample_id", "headline_usable", "market_relevance", "equity_sentiment"]
BLIND = ["node_id", "headline", "published_utc", "selective_primary_topic"]
NEGATIONS = {"no", "not", "never", "without", "deny", "denies", "denied"}
CONFIG = {
    "views": VIEWS, "max_cluster_diameter_stored_hours": MAX_HOURS,
    "grouping": "deterministic chronological greedy complete-link; no transitive closure",
    "normalization": "HTML unescape, NFKC, remove (Published YYYY), whitespace, casefold",
    "tfidf": {"analyzer": "word", "ngram_range": [1, 2], "min_df": 1,
              "sublinear_tf": True, "stop_words": None, "norm": "l2"},
    "nonexact_guards": {"min_tokens_each": 6, "min_shared_nonstop_words": 4,
                        "min_token_set_jaccard": 0.8,
                        "same_digit_number_multiset": True, "same_negation_word_set": True},
    "blocking": "same topic, UTC date blocks of one day against at most four days; exact time <=72h",
    "weighting": "1 / resolved members of cluster IN THIS window; normalize by present clusters",
    "random_candidate_seed": SEED, "random_candidate_count": 4,
    "primary_scope": "complete eligible EDA v2 three-topic windows without resolved representative year flags",
    "labels": "frozen SPY A-E/U; grouping interface receives BLIND columns only",
    "market_data": "Date calendar only; no outcomes",
}


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def json_default(value):
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(type(value).__name__)


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False, default=json_default) + "\n")


def normalize(text):
    text = unicodedata.normalize("NFKC", html.unescape(str(text)))
    text = re.sub(r"\(Published 20\d{2}\)", "", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip().casefold()


def epoch_ns(times):
    """Integer nanoseconds whatever unit pandas stored; pandas 3 often uses microseconds."""
    return times.dt.as_unit("ns").astype("int64").to_numpy()


def tokens(text):
    return re.findall(r"\b\w+\b", text)


def guard_reason(first, second):
    a, b = tokens(first), tokens(second)
    sa, sb = set(a), set(b)
    if min(len(a), len(b)) < 6:
        return "short_nonexact"
    if len((sa & sb) - ENGLISH_STOP_WORDS) < 4:
        return "few_content_words"
    if len(sa & sb) / len(sa | sb) < 0.8:
        return "token_jaccard"
    if sorted(re.findall(r"\b\d+(?:[.,]\d+)*\b", first)) != sorted(re.findall(r"\b\d+(?:[.,]\d+)*\b", second)):
        return "different_numbers"
    if sa & NEGATIONS != sb & NEGATIONS:
        return "different_negation"
    return None


def build_graph(blind):
    """Store high-score edges only; sparse local products, never all-corpus NxN."""
    if set(blind.columns) != set(BLIND) or blind.node_id.duplicated().any():
        raise ValueError("Clustering accepts exactly BLIND columns and unique node IDs")
    work = blind.copy()
    work["published_utc"] = pd.to_datetime(work.published_utc, utc=True, errors="raise")
    if work.published_utc.isna().any() or work.headline.isna().any():
        raise ValueError("Missing text or stored time")
    work["normalized_text"] = work.headline.map(normalize)
    work = work.sort_values(["selective_primary_topic", "published_utc", "node_id"]).reset_index(drop=True)
    graph, rejected = {}, []
    diagnostics = {"topic_rows": {}, "sparse_block_products": 0,
                   "largest_block_shape": [0, 0], "high_cosine_nonexact_pairs": 0,
                   "guard_rejections": defaultdict(int)}
    for topic, group in work.groupby("selective_primary_topic", sort=True):
        positions = group.index.to_numpy()
        text = group.normalized_text.tolist()
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True,
                                     token_pattern=r"(?u)\b\w+\b", stop_words=None)
        try:
            matrix = vectorizer.fit_transform(text)
        except ValueError as error:
            if "empty vocabulary" in str(error):
                continue
            raise
        days = group.published_utc.dt.floor("D").to_numpy()
        times = epoch_ns(group.published_utc)
        diagnostics["topic_rows"][topic] = len(group)
        for day in np.unique(days):
            current = np.flatnonzero(days == day)
            earlier = np.flatnonzero((days >= day - pd.Timedelta(days=3)) & (days <= day))
            shape = [len(current), len(earlier)]
            if np.prod(shape) > np.prod(diagnostics["largest_block_shape"]):
                diagnostics["largest_block_shape"] = shape
            diagnostics["sparse_block_products"] += 1
            overlaps = (matrix[current] @ matrix[earlier].T).tocoo()
            for ai, bi, score in zip(overlaps.row, overlaps.col, overlaps.data):
                i, j = int(current[ai]), int(earlier[bi])
                if j >= i or score + 1e-12 < 0.92 or times[i] - times[j] > MAX_HOURS * 3600 * 10**9:
                    continue
                if text[i] == text[j]:
                    continue  # Exact membership is handled without relying on TF-IDF.
                diagnostics["high_cosine_nonexact_pairs"] += 1
                reason = guard_reason(text[i], text[j])
                if reason:
                    diagnostics["guard_rejections"][reason] += 1
                    rejected.append({"first_node": work.iloc[positions[j]].node_id,
                                     "second_node": work.iloc[positions[i]].node_id,
                                     "cosine": float(score), "reason": reason})
                else:
                    graph[(int(positions[j]), int(positions[i]))] = float(score)
    diagnostics["guard_rejections"] = dict(diagnostics["guard_rejections"])
    diagnostics["accepted_nonexact_edges_at_092"] = len(graph)
    return work, graph, diagnostics, rejected


def partition(work, graph, threshold):
    """Every pair, including temporal extremes, must pass; ties use creation order."""
    near = defaultdict(list)
    if threshold is not None:
        for (i, j), score in graph.items():
            if score + 1e-12 >= threshold:
                near[j].append(i)
    clusters, assigned, exact = [], {}, defaultdict(list)
    times = epoch_ns(work.published_utc)
    texts = work.normalized_text.tolist()
    topics = work.selective_primary_topic.tolist()
    for i in range(len(work)):
        key = (topics[i], texts[i])
        candidates = set(exact[key]) if texts[i] else set()
        candidates.update(assigned[j] for j in near[i])
        chosen = None
        for cluster in sorted(candidates):
            members = clusters[cluster]
            if times[i] - times[members[0]] > MAX_HOURS * 3600 * 10**9:
                continue
            if all((bool(texts[i]) and texts[i] == texts[j]) or
                   (threshold is not None and graph.get((j, i), -1) + 1e-12 >= threshold)
                   for j in members):
                chosen = cluster
                break
        if chosen is None:
            chosen = len(clusters)
            clusters.append([])
        clusters[chosen].append(i)
        assigned[i] = chosen
        if texts[i] and chosen not in exact[key]:
            exact[key].append(chosen)
    ids = {}
    for members in clusters:
        payload = "\n".join(sorted(work.iloc[members].node_id))
        cid = "COPY-" + hashlib.sha256(payload.encode()).hexdigest()[:20]
        for i in members:
            ids[i] = cid
        if times[members[-1]] - times[members[0]] > MAX_HOURS * 3600 * 10**9:
            raise AssertionError("Temporal bridging")
    return pd.DataFrame({"node_id": work.node_id, "cluster_id": [ids[i] for i in range(len(work))]})


def cluster_views(blind):
    work, graph, diagnostics, rejected = build_graph(blind)
    assignments = blind[["node_id"]].copy()
    for name, threshold in VIEWS.items():
        mapping = partition(work, graph, threshold).rename(columns={"cluster_id": name})
        assignments = assignments.merge(mapping, on="node_id", validate="one_to_one")
    return assignments, diagnostics, rejected


def resolved(frame):
    return frame.loc[frame.headline_usable.eq("Y") & frame.market_relevance.eq("R")
                     & frame.equity_sentiment.isin(CLASSES)].copy()


def weighted_masses(frame, cluster_column=None):
    rated = resolved(frame)
    if not len(rated):
        raise ValueError("No resolved relevant members")
    weights = (1 / rated.groupby(cluster_column)[cluster_column].transform("size")
               if cluster_column else pd.Series(1.0, index=rated.index))
    totals = weights.groupby(rated.equity_sentiment).sum().reindex(CLASSES, fill_value=0)
    total = float(weights.sum())
    if cluster_column and not np.isclose(total, rated[cluster_column].nunique(), atol=1e-10):
        raise AssertionError("Each present resolved cluster must have total weight one")
    p = totals / total
    neg, pos = p.A + p.B, p.D + p.E
    return {"resolved_members": len(rated), "total_weight": total,
            "mean": float(sum(p[k] * SCORES[k] for k in CLASSES)),
            "polarization": float(4 * neg * pos),
            "regime": shape_regime(neg, p.C, pos),
            **{"p_" + k: float(p[k]) for k in CLASSES}}


def checked_hash(path, expected, checks, label):
    actual = sha256(path)
    if actual != expected:
        raise ValueError("Input hash mismatch: " + label)
    checks.append({"path": record_path(path), "manifest_check": label, "sha256": actual})


def load_inputs(features, snapshot, eda):
    language = json.loads((features.parent / "summary.json").read_text())
    es = json.loads((eda / "summary.json").read_text())
    ss = json.loads((snapshot / "summary.json").read_text())
    checks = []
    checked_hash(features, FEATURE_HASH, checks, "parent-pinned feature parquet")
    for name, manifest in (("news_language_v1", language), ("local_snapshot_eda_v2", es)):
        for relative, expected in manifest["input_sha256"].items():
            checked_hash(ROOT / relative, expected, checks, name)
    checked_hash(snapshot / "labels.jsonl", ss["validation"]["labels_sha256"], checks, "validated snapshot labels")
    corpus_path = ROOT / "data/topic_family_v2_selective_assignments.parquet"
    checked_hash(corpus_path, ss["topic_corpus_sha256"], checks, "validated snapshot corpus")
    calendar = ROOT / "data/market_panel.csv"
    checked_hash(calendar, ss["session_calendar_sha256"], checks, "validated snapshot calendar")
    features_frame = pd.read_parquet(features, columns=META + RATINGS + ["news_session", "rating_group"])
    if len(features_frame) != 26475 or features_frame.sample_id.duplicated().any() or len(resolved(features_frame)) != 10126:
        raise ValueError("Unexpected usable representative population")
    # Parse only frozen schema fields; no model rationales are retained or used.
    labels = []
    with (snapshot / "labels.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            labels.append({key: row[key] for key in RATINGS})
    labels = pd.DataFrame(labels)
    if labels.sample_id.duplicated().any():
        raise ValueError("Repeated label IDs")
    corpus = pd.read_parquet(corpus_path, columns=META)
    if corpus.record_id.duplicated().any():
        raise ValueError("Repeated record IDs")
    reps = (corpus.assign(priority=corpus.selective_route.map(ROUTE_PRIORITY))
            .sort_values(["duplicate_group_id", "priority", "published_utc", "record_id"])
            .drop_duplicates("duplicate_group_id").set_index("duplicate_group_id"))
    for column in META:
        observed = features_frame[column].reset_index(drop=True)
        expected = (features_frame.sample_id if column == "duplicate_group_id"
                    else features_frame.sample_id.map(reps[column])).reset_index(drop=True)
        if not observed.equals(expected):
            raise ValueError("Representative metadata differs: " + column)
    frozen = labels.set_index("sample_id")
    for column in RATINGS[1:]:
        if not features_frame[column].equals(features_frame.sample_id.map(frozen[column])):
            raise ValueError("Feature labels differ: " + column)
    sessions = pd.DatetimeIndex(pd.to_datetime(pd.read_csv(calendar, usecols=["Date"]).Date).sort_values().unique())
    own = expand_windows(features_frame, sessions, 1).set_index("sample_id").window_end
    if not features_frame.news_session.fillna("<missing>").equals(features_frame.sample_id.map(own).fillna("<missing>")):
        raise ValueError("Representative session mapping changed")
    diagnostics = pd.read_parquet(eda / "window_diagnostics.parquet")
    paths = [features, features.parent / "summary.json", snapshot / "summary.json", eda / "summary.json",
             snapshot / "labels.jsonl", snapshot / "shape_atlas.parquet", corpus_path, calendar,
             eda / "window_diagnostics.parquet", Path(__file__), HERE / "test_news_echo.py",
             HERE / "build_distribution_features.py", HERE / "build_shape_atlas.py",
             ROOT / "research/topic_discovery/topic_window_coverage.py"]
    return features_frame, labels, corpus, sessions, diagnostics, checks, paths


def audit_membership(features, labels, corpus, sessions, diagnostics):
    accepted = corpus.loc[corpus.selective_route.eq("auto_accept") & corpus.selective_primary_topic.isin(TOPICS)]
    expected = expand_windows(accepted, sessions, 3).drop_duplicates(KEYS + ["source", "duplicate_group_id"])
    expected["saved"] = expected.duplicate_group_id.isin(labels.sample_id)
    completeness = expected.groupby(KEYS).saved.agg(expected_headlines="size", saved_headlines="sum")
    records = accepted.merge(labels, left_on="duplicate_group_id", right_on="sample_id", validate="many_to_one")
    daily = expand_windows(records, sessions, 1).rename(columns={"window_end": "news_session"})
    expanded = expand_windows(daily, sessions, 3).sort_values(["source", "duplicate_group_id", "record_id"])
    expanded = expanded.drop_duplicates(KEYS + ["source", "duplicate_group_id"])
    target = diagnostics.loc[diagnostics.topic_family.isin(TOPICS) & diagnostics.complete
                             & diagnostics.eligible_h5_s3_relevant.eq(1)].copy()
    targets = target.rename(columns={"topic_family": "selective_primary_topic"})[KEYS]
    members = expanded.merge(targets, on=KEYS, validate="many_to_one")
    members = members.merge(features[["sample_id", "source", "published_utc", "news_session", "selective_primary_topic"]],
                            on="sample_id", how="left", suffixes=("", "_rep"), validate="many_to_one")
    for field in ("source", "published_utc", "news_session", "selective_primary_topic"):
        members["diff_" + field] = members[field].ne(members[field + "_rep"])
    rep_expanded = expand_windows(features, sessions, 3)
    rep_groups = {key: set(group.sample_id) for key, group in rep_expanded.groupby(KEYS)}
    target_index = target.set_index(["window_end", "topic_family"])
    rows = []
    for key, group in members.groupby(KEYS, sort=True):
        original = target_index.loc[key]
        complete = completeness.loc[key]
        rated = resolved(group)
        raw = weighted_masses(group)
        rep_ids = rep_groups.get(key, set())
        record_ids = set(group.sample_id)
        matched = (len(group) == original.headline_count_deduped == complete.expected_headlines
                   == complete.saved_headlines == original.expected_headlines == original.saved_headlines
                   and len(rated) == original.resolved_count
                   and rated.source.nunique() == original.resolved_source_count)
        for label in CLASSES:
            matched &= int(rated.equity_sentiment.eq(label).sum()) == int(original["n_" + label])
            matched &= np.isclose(raw["p_" + label], original["p_" + label], atol=1e-12)
        matched &= np.isclose(raw["mean"], original.mean_score, atol=1e-12)
        matched &= np.isclose(raw["polarization"], original.polarization, atol=1e-12)
        matched &= raw["regime"] == original.regime
        rows.append({"window_end": key[0], "topic_family": key[1], "eda_exact_match": bool(matched),
                     "members": len(group), "resolved_members": len(rated),
                     "resolved_representatives": rated.sample_id.nunique(),
                     "rep_only_ids": sorted(rep_ids - record_ids), "record_only_ids": sorted(record_ids - rep_ids),
                     "year_screened": not bool(original.resolved_explicit_year_conflict),
                     **{"diff_" + f: int(group["diff_" + f].sum())
                        for f in ("source", "published_utc", "news_session", "selective_primary_topic")}})
    audit = pd.DataFrame(rows)
    metadata = corpus.loc[corpus.duplicate_group_id.isin(features.sample_id)].merge(
        features[["sample_id", "record_id", "source", "published_utc", "selective_primary_topic"]],
        left_on="duplicate_group_id", right_on="sample_id", suffixes=("_record", "_rep"), validate="many_to_one")
    summary = {"complete_eligible_windows": len(target), "exact_eda_matches": int(audit.eda_exact_match.sum()),
               "date_screened_windows": int(audit.year_screened.sum()),
               "feature_representatives": len(features), "feature_resolved_representatives": len(resolved(features)),
               "corpus_records_for_feature_ids_all_routes": len(metadata),
               "record_minus_representative_count": len(metadata) - len(features),
               "all_route_record_metadata_differences": {
                   f: int(metadata[f + "_record"].ne(metadata[f + "_rep"]).sum())
                   for f in ("source", "published_utc", "selective_primary_topic")},
               "windows_with_rep_id_membership_difference": int((audit.rep_only_ids.map(len).gt(0)
                                                                 | audit.record_only_ids.map(len).gt(0)).sum()),
               "windows_with_extra_source_members": int(audit.resolved_members.gt(audit.resolved_representatives).sum()),
               "population": "EDA source x duplicate_group_id per topic/window, original record selection retained"}
    return records, members, audit, summary


def compare_windows(members, audit):
    rows, weights = [], []
    screened = audit.set_index(["window_end", "topic_family"]).year_screened
    for key, group in members.groupby(KEYS, sort=True):
        raw = weighted_masses(group)
        rated = resolved(group)
        for view in VIEWS:
            weighted = weighted_masses(group, view)
            row = {"window_end": key[0], "topic_family": key[1], "view": view,
                   "year_screened": bool(screened.loc[key]), "resolved_sources": rated.source.nunique(),
                   "resolved_members": len(rated), "resolved_clusters": int(round(weighted["total_weight"])),
                   "raw_regime": raw["regime"], "weighted_regime": weighted["regime"],
                   "regime_changed": raw["regime"] != weighted["regime"]}
            for metric in ["mean", "polarization"] + ["p_" + k for k in CLASSES]:
                row["raw_" + metric] = raw[metric]
                row["weighted_" + metric] = weighted[metric]
                row["delta_" + metric] = weighted[metric] - raw[metric]
            rows.append(row)
            w = rated[["window_end", "selective_primary_topic", "record_id", "sample_id", "source", "equity_sentiment", view]].copy()
            w = w.rename(columns={view: "cluster_id"})
            w["view"] = view
            w["equal_cluster_weight"] = 1 / w.groupby("cluster_id").cluster_id.transform("size")
            weights.append(w)
    return pd.DataFrame(rows), pd.concat(weights, ignore_index=True)


def summarize_clusters(frame, node_column):
    rows = []
    for view in VIEWS:
        for topic, group in frame.groupby("selective_primary_topic"):
            sizes = group.groupby(view).size()
            repeated = sizes[sizes.gt(1)].index
            copy = group.loc[group[view].isin(repeated)]
            nonexact = group.groupby(view).headline.agg(lambda x: x.map(normalize).nunique())
            mixed = copy.groupby(view).equity_sentiment.nunique()
            rows.append({"topic": topic, "view": view, "nodes": len(group), "clusters": len(sizes),
                         "repeated_text_candidate_clusters": len(repeated), "candidate_members": len(copy),
                         "nonexact_near_copy_clusters": int(nonexact.gt(1).sum()),
                         "largest_cluster": int(sizes.max()),
                         "mixed_original_sentiment_candidate_clusters": int(mixed.gt(1).sum()),
                         "resolved_members": len(resolved(group)), "node_unit": node_column})
    return rows


def summarize_changes(comparison):
    rows = []
    for scope, table in (("all_complete_eligible", comparison),
                         ("date_screened_primary", comparison.loc[comparison.year_screened])):
        for (topic, view), group in table.groupby(["topic_family", "view"]):
            row = {"scope": scope, "topic": topic, "view": view, "windows": len(group),
                   "windows_reweighted": int(group.resolved_members.gt(group.resolved_clusters).sum()),
                   "regime_changes": int(group.regime_changed.sum())}
            for metric in ["mean", "polarization"] + ["p_" + k for k in CLASSES]:
                values = group["delta_" + metric]
                row[metric] = {"mean_signed_delta": float(values.mean()),
                               "median_absolute_delta": float(values.abs().median()),
                               "mean_absolute_delta": float(values.abs().mean()),
                               "max_absolute_delta": float(values.abs().max())}
            rows.append(row)
    return rows


def candidate_packet(records, comparison):
    view = "near_primary_092"
    sizes = records.groupby(view).size()
    candidates = sizes[sizes.gt(1)].sort_index()
    selection = defaultdict(list)
    for cid in candidates.sort_values(ascending=False, kind="stable").head(4).index:
        selection[cid].append("largest_four_primary_record_clusters")
    for topic in TOPICS:
        sub = records.loc[records.selective_primary_topic.eq(topic)]
        stats = sub.groupby(view).agg(n=("record_id", "size"), sources=("source", "nunique"))
        stats = stats.loc[stats.n.gt(1)].sort_values(["sources", "n"], ascending=False, kind="stable")
        for cid in stats.head(2).index:
            selection[cid].append("source_diverse_two_per_topic")
    rng = np.random.default_rng(SEED)
    for cid in rng.choice(candidates.index.to_numpy(), size=min(4, len(candidates)), replace=False):
        selection[cid].append("fixed_seed_random_from_all_primary_repeated_clusters")
    shifted = comparison.loc[comparison.view.eq(view) & comparison.year_screened].copy()
    shifted["max_delta"] = shifted[["delta_mean", "delta_polarization"]].abs().max(axis=1)
    top = shifted.sort_values(["max_delta", "window_end", "topic_family"], ascending=[False, True, True]).head(4)
    fields = META + RATINGS + list(VIEWS)
    packet = []
    for cid in sorted(selection):
        group = records.loc[records[view].eq(cid)].sort_values(["published_utc", "record_id"])
        dates = pd.to_datetime(group.published_utc, utc=True)
        packet.append({"cluster_id": cid, "selection": selection[cid], "members": len(group),
                       "topic": group.selective_primary_topic.iloc[0], "stored_sources": group.source.nunique(),
                       "stored_hour_diameter": (dates.max() - dates.min()).total_seconds() / 3600,
                       "nonexact_text_count": group.headline.map(normalize).nunique(),
                       "headlines": group[fields].to_dict("records")})
    return packet, top.drop(columns="max_delta").to_dict("records")


def run(args):
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("Refusing to overwrite version artifacts; use --output with a fresh directory")
    features, labels, corpus, sessions, diag, checks, paths = load_inputs(args.features.resolve(), args.snapshot.resolve(), args.eda.resolve())
    records, members, audit, membership_summary = audit_membership(features, labels, corpus, sessions, diag)
    # Reserve once, before writing any artifact; races and partial reruns cannot overwrite.
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "configuration.json", CONFIG)
    write_json(output / "hash_checks.json", checks)
    audit.to_parquet(output / "membership_audit.parquet", index=False)
    write_json(output / "membership_summary.json", membership_summary)
    if not audit.eda_exact_match.all():
        raise ValueError("EDA mismatch: membership audit saved; no clean-window sensitivity claimed")
    print("EDA membership audit: " + str(membership_summary), flush=True)
    graph_diagnostics, cluster_summary = {}, {}
    for scope, frame, node_column in (("representative", features, "sample_id"), ("record", records, "record_id")):
        blind = frame.rename(columns={node_column: "node_id"})[BLIND]
        assignments, graph_diag, rejected = cluster_views(blind)
        assignments = assignments.rename(columns={"node_id": node_column})
        frame = frame.merge(assignments, on=node_column, validate="one_to_one")
        frame[META + RATINGS + list(VIEWS)].to_parquet(output / (scope + "_clusters.parquet"), index=False)
        graph_diagnostics[scope] = graph_diag
        cluster_summary[scope] = summarize_clusters(frame, node_column)
        write_json(output / (scope + "_guard_rejections.json"), rejected)
        if scope == "record":
            records = frame
            members = members.merge(assignments, on="record_id", validate="many_to_one")
        print(scope + " label-blind clustering complete", flush=True)
    comparison, weights = compare_windows(members, audit)
    comparison.to_parquet(output / "window_comparisons.parquet", index=False)
    weights.to_parquet(output / "resolved_window_weights.parquet", index=False)
    members[META + RATINGS + ["news_session", "window_end"] + list(VIEWS)].to_parquet(output / "original_window_members.parquet", index=False)
    packet, shifted = candidate_packet(records, comparison)
    write_json(output / "candidate_packet.json", packet)
    write_json(output / "largest_shift_windows.json", shifted)
    shifts = []
    for row in shifted:
        group = members.loc[members.window_end.eq(row["window_end"]) & members.selective_primary_topic.eq(row["topic_family"])]
        shifts.append({"window": row, "members": group[META + RATINGS + list(VIEWS)].to_dict("records")})
    write_json(output / "largest_shift_members.json", shifts)
    summary = {"status": "descriptive sensitivity to near-copy reweighting; no semantic validation or causal claims",
               "configuration": CONFIG, "membership": membership_summary,
               "cluster_counts": cluster_summary, "window_changes": summarize_changes(comparison),
               "sparse_graph_diagnostics": graph_diagnostics,
               "input_sha256": {record_path(p): sha256(p) for p in paths},
               "runtime": {"python": sys.version, "executable": Path(sys.executable).name,
                           **{name: importlib.metadata.version(name) for name in ("numpy", "pandas", "scipy", "scikit-learn", "pyarrow")}},
               "candidate_packet": {"clusters": len(packet), "fixed_seed": SEED,
                                    "random_selection": "four uniformly sampled without replacement from repeated primary record clusters; illustrative, no precision estimate"},
               "limitations": ["Selected source/topic corpus, not representative general news.",
                               "Lexical near-copies are candidates, not distinct events or misinformation.",
                               "Stored dates and labels are unvalidated; model rationales are not evidence.",
                               "Weights change exposures, not original labels; mixed resolved labels get equal weight inside each cluster.",
                               "Rolling windows overlap; summaries are descriptive and not independent statistical tests.",
                               "Date-only session mapping ignores time of day; <=72 stored hours is not verified publication simultaneity.",
                               "Guards and high thresholds miss paraphrases and can still merge changed developments."]}
    write_json(output / "summary.json", summary)
    write_json(output / "artifact_sha256.json", {p.name: sha256(p) for p in sorted(output.iterdir()) if p.is_file()})
    print("Candidate packet: " + str(output / "candidate_packet.json"), flush=True)
    print("Summary: " + str(output / "summary.json"), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", type=Path, default=HERE / "artifacts/news_language_v1/headline_text_features.parquet")
    parser.add_argument("--snapshot", type=Path, default=ROOT / "tmp/sentiment_labels_review_v2")
    parser.add_argument("--eda", type=Path, default=HERE / "artifacts/local_snapshot_eda_v2")
    parser.add_argument("--output", type=Path, default=HERE / "artifacts/news_echo_v1")
    run(parser.parse_args())


if __name__ == "__main__":
    main()

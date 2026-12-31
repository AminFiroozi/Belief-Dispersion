"""Bounded outcome-free coverage diagnostics; never changes ratings or membership."""

import argparse
import hashlib
import html
import json
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

from research.sentiment.provenance import record_path, resolve_recorded


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEFAULT_INPUT = HERE / "artifacts/news_echo_v1"
DEFAULT_OUTPUT = HERE / "artifacts/neutral_coverage_diagnostics_v1"
FEATURES = HERE / "artifacts/news_language_v1/headline_text_features.parquet"
KEYS = ["window_end", "topic_family"]
TOPICS = ("iran_israel", "red_sea_houthi", "russia_ukraine")
CLASSES = tuple("ABCDE")
EXPECTED = {"iran_israel": 450, "red_sea_houthi": 140, "russia_ukraine": 809}
EXPECTED_STRICT = {"iran_israel": 11, "red_sea_houthi": 0, "russia_ukraine": 15}
# These patterns duplicate the previous news-language retrieval dictionary, unchanged.
CUES = {
    "question": r"\?",
    "hedging": r"\b(?:could|might|whether|uncertain|unclear|possibly)\b",
    "attribution": r"\b(?:says?|said|claims?|claimed|warns?|warned|according to)\b",
    "conflict_words": r"\b(?:attacks?|strikes?|missiles?|killed|bombing|invasion|military)\b",
    "diplomacy_relief_words": r"\b(?:talks|negotiations?|ceasefire|truce|peace|rescue[ds]?|reopen(?:ing)?|withdrawal)\b",
    "roundup_template": r"\bat a glance\b|\bwhat we know\b|\bas it happened\b|\bwar briefing\b",
}
MEMBER_COLUMNS = [
    "record_id", "duplicate_group_id", "sample_id", "headline", "source",
    "published_utc", "selective_primary_topic", "selective_route",
    "headline_usable", "market_relevance", "equity_sentiment",
    "news_session", "window_end", "exact",
]
FEATURE_COLUMNS = ["sample_id", "headline_usable", "market_relevance", "equity_sentiment",
                   "label_confidence", "ambiguity_flag", "explicit_year_conflict"]


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def checked_hash(path, expected):
    actual = sha256(path)
    if actual != expected:
        raise ValueError("Hash mismatch: " + str(path))
    return actual


def verify_inputs(directory):
    """Verify echo artifacts and prior checks without opening the market panel."""
    directory = Path(directory)
    manifest_path = directory / "artifact_sha256.json"
    manifest = json.loads(manifest_path.read_text())
    for required in ("original_window_members.parquet", "window_comparisons.parquet",
                     "hash_checks.json", "membership_audit.parquet", "summary.json"):
        if required not in manifest:
            raise ValueError("Missing artifact hash: " + required)
    observed = {str(manifest_path): sha256(manifest_path)}
    for name, expected in sorted(manifest.items()):
        if Path(name).name != name:
            raise ValueError("Artifact manifest must contain local filenames")
        path = directory / name
        observed[str(path)] = checked_hash(path, expected)
    saved_checks = json.loads((directory / "hash_checks.json").read_text())
    parent_hashes = json.loads((directory / "summary.json").read_text())["input_sha256"]
    parent_hashes = {str(resolve_recorded(name)): expected for name, expected in parent_hashes.items()}
    declared_hashes = dict(parent_hashes)
    for path in (FEATURES.parent / "summary.json", HERE / "artifacts/local_snapshot_eda_v2/summary.json"):
        observed[str(path)] = checked_hash(path, parent_hashes[str(path)])
        for name, expected in json.loads(path.read_text())["input_sha256"].items():
            key = str(ROOT / name)
            if key in declared_hashes and declared_hashes[key] != expected:
                raise ValueError("Pinned upstream manifests disagree: " + key)
            declared_hashes[key] = expected
    deferred = []
    for item in saved_checks:
        path = resolve_recorded(item["path"])
        expected = item["sha256"]
        if declared_hashes.get(str(path)) != expected:
            raise ValueError("Saved hash_checks and summary disagree: " + str(path))
        if path == ROOT / "data/market_panel.csv":
            deferred.append({"path": record_path(path), "saved_sha256": expected,
                             "status": "saved-manifest agreement only; market file NOT opened"})
            continue
        observed[str(path)] = checked_hash(path, expected)
    if str(FEATURES) not in observed:
        raise ValueError("Frozen feature metadata must be hash checked")
    return observed, deferred


def resolved(frame):
    return frame.loc[frame.headline_usable.eq("Y") & frame.market_relevance.eq("R")
                     & frame.equity_sentiment.isin(CLASSES)].copy()


def status(p_c, n, sources):
    if n < 5 or sources < 3:
        return "below_gate"
    return "still_neutral" if p_c >= .8 else "no_longer_strict"


def masses(frame):
    rated = resolved(frame)
    n = len(rated)
    counts = rated.equity_sentiment.value_counts().reindex(CLASSES, fill_value=0)
    p_c = float(counts.C / n) if n else None
    sources = rated.source.nunique()
    if n:
        if rated.exact.isna().any():
            raise ValueError("Missing exact-cluster membership")
        weights = 1 / rated.groupby("exact").exact.transform("size")
        exact_p_c = float(weights.loc[rated.equity_sentiment.eq("C")].sum() / weights.sum())
        balanced = float(rated.assign(is_c=rated.equity_sentiment.eq("C"))
                         .groupby("source").is_c.mean().mean())
    else:
        exact_p_c = balanced = None
    return {"resolved_count": n, "resolved_sources": int(sources), "p_C": p_c,
            "exact_weighted_p_C": exact_p_c, "source_balanced_p_C": balanced,
            "exact_clusters": int(rated.exact.nunique()),
            "eligible": bool(n >= 5 and sources >= 3),
            "eligible_h8_s4": bool(n >= 8 and sources >= 4),
            **{"n_" + label: int(counts[label]) for label in CLASSES}}


def counterfactual(frame):
    raw = masses(frame)
    usable = frame.headline_usable.eq("Y")
    irrelevant = usable & frame.market_relevance.eq("I") & frame.equity_sentiment.eq("C")
    unresolved = usable & frame.market_relevance.eq("R") & frame.equity_sentiment.eq("U")
    i = int(irrelevant.sum())
    u = int(unresolved.sum())
    n = raw["resolved_count"]
    wrong = (raw["n_C"] + i) / (n + i) if n + i else None
    return {**raw, "irrelevant_C_count": i, "unresolved_R_U_count": u,
            "erroneous_resolved_count_including_I": n + i,
            "erroneous_p_C_including_I": wrong,
            "apparent_neutral_inflation": wrong - raw["p_C"] if n else None}


def select_scope(comparisons, expected=None):
    if comparisons.year_screened.isna().any() or not comparisons.year_screened.isin([True, False]).all():
        raise ValueError("Invalid year-screen flag")
    exact = comparisons.loc[comparisons.view.eq("exact")].copy()
    if exact.duplicated(KEYS).any() or not set(exact.topic_family).issubset(TOPICS):
        raise ValueError("Duplicate window keys or unexpected topics")
    scope = exact.loc[exact.year_screened].sort_values(KEYS).reset_index(drop=True)
    if expected is not None:
        counts = scope.groupby("topic_family").size().reindex(TOPICS, fill_value=0).to_dict()
        if counts != expected:
            raise ValueError("Unexpected fixed universe: " + str(counts))
    return scope


def clean_text(text):
    text = unicodedata.normalize("NFKC", html.unescape(str(text)))
    return re.sub(r"\s+", " ", re.sub(r"\(Published 20\d{2}\)", "", text, flags=re.I)).strip()


def add_retrieval_flags(members, features):
    if features.sample_id.duplicated().any():
        raise ValueError("Duplicate representative flag IDs")
    flags = features[FEATURE_COLUMNS].rename(columns={
        name: "rep_" + name for name in FEATURE_COLUMNS if name != "sample_id"})
    work = members.merge(flags, on="sample_id", how="left", validate="many_to_one")
    for name in ("headline_usable", "market_relevance", "equity_sentiment"):
        known = work["rep_" + name].notna()
        if not work.loc[known, name].eq(work.loc[known, "rep_" + name]).all():
            raise ValueError("Frozen rating mismatch: " + name)
    text = work.headline.map(clean_text)
    for name, pattern in CUES.items():
        work["cue_" + name] = text.str.contains(pattern, flags=re.I, regex=True)
    year = pd.to_numeric(work.headline.str.extract(r"\(Published (20\d{2})\)", flags=re.I, expand=False), errors="coerce")
    work["member_explicit_year_conflict"] = year.notna() & year.ne(work.published_utc.dt.year)
    return work


def missing(series):
    return series.isna() | series.astype(str).str.strip().eq("")


def census_windows(members, scope):
    actual_keys = set(map(tuple, members[KEYS].drop_duplicates().to_numpy()))
    if actual_keys != set(map(tuple, scope[KEYS].to_numpy())):
        raise ValueError("Member table does not cover the fixed universe")
    reference = scope.set_index(KEYS)
    rows = []
    for key, group in members.groupby(KEYS, sort=True):
        raw = counterfactual(group)
        saved = reference.loc[key]
        if raw["resolved_count"] != saved.resolved_members or raw["resolved_sources"] != saved.resolved_sources:
            raise ValueError("Saved coverage does not reconstruct")
        for label in CLASSES:
            if not np.isclose(raw["n_" + label] / raw["resolved_count"], saved["raw_p_" + label], atol=1e-12, rtol=0):
                raise ValueError("Saved original distribution does not reconstruct")
        if not np.isclose(raw["exact_weighted_p_C"], saved.weighted_p_C, atol=1e-12, rtol=0):
            raise ValueError("Saved exact weights do not reconstruct")
        if not raw["eligible"]:
            raise ValueError("Primary universe contains an ineligible window")
        rated = resolved(group)
        source_counts = rated.source.value_counts()
        relevant = raw["resolved_count"] + raw["unresolved_R_U_count"]
        row = dict(zip(KEYS, key)) | raw | {
            "strict_neutral": raw["p_C"] >= .8,
            "secondary_neutral_ge06": raw["p_C"] >= .6,
            "erroneously_strict_including_I": raw["erroneous_p_C_including_I"] >= .8,
            "all_saved_members": len(group),
            "unusable_count": int(group.headline_usable.ne("Y").sum()),
            "irrelevant_fraction_all_saved": raw["irrelevant_C_count"] / len(group),
            "unresolved_fraction_relevant": raw["unresolved_R_U_count"] / relevant,
            "unusable_fraction_all_saved": float(group.headline_usable.ne("Y").mean()),
            "missing_label_fraction_expected": 0.0,
            "missing_source_fraction": float(missing(group.source).mean()),
            "missing_session_fraction": float(missing(group.news_session).mean()),
            "missing_flag_fraction_resolved": float(rated.rep_ambiguity_flag.isna().mean()),
            "ambiguity_Y_fraction_resolved": float(rated.rep_ambiguity_flag.eq("Y").mean()),
            "low_confidence_fraction_resolved": float(rated.rep_label_confidence.eq("L").mean()),
            "member_year_flags_all": int(group.member_explicit_year_conflict.sum()),
            "member_year_flags_resolved": int(rated.member_explicit_year_conflict.sum()),
            "top_source_fraction_resolved": float(source_counts.iloc[0] / len(rated)),
            "top_two_source_fraction_resolved": float(source_counts.iloc[:2].sum() / len(rated)),
        }
        for name in CUES:
            row["cue_" + name + "_fraction_resolved"] = float(rated["cue_" + name].mean())
            row["cue_" + name + "_fraction_R_C"] = (float(rated.loc[rated.equity_sentiment.eq("C"), "cue_" + name].mean())
                                                     if raw["n_C"] else None)
        rows.append(row)
    return pd.DataFrame(rows).sort_values(KEYS).reset_index(drop=True)


def deletion_trials(group, kind):
    rated = resolved(group)
    if kind == "leave_one_source_out":
        choices = sorted(group.source.unique())
    elif kind == "one_C_deletion":
        choices = sorted(rated.loc[rated.equity_sentiment.eq("C"), "record_id"])
    else:
        raise ValueError("Unknown deletion kind")
    original = masses(group)
    rows = []
    for choice in choices:
        remove = group.source.eq(choice) if kind == "leave_one_source_out" else group.record_id.eq(choice)
        after = masses(group.loc[~remove])
        if kind == "one_C_deletion" and original["resolved_count"] - after["resolved_count"] != 1:
            raise ValueError("C deletion must remove exactly one original source-member")
        rows.append({"kind": kind, "deleted_id": choice,
                     "deleted_resolved_count": original["resolved_count"] - after["resolved_count"],
                     "deleted_all_saved_count": int(remove.sum()), **after,
                     "state": status(after["p_C"], after["resolved_count"], after["resolved_sources"]),
                     "exact_weighted_state": status(after["exact_weighted_p_C"], after["resolved_count"], after["resolved_sources"]),
                     "source_balanced_state": status(after["source_balanced_p_C"], after["resolved_count"], after["resolved_sources"])})
    return pd.DataFrame(rows)


def overlap_coverage(members, windows):
    """Shared-member coverage components, not independent episodes or sample sizes."""
    assignments, summaries = [], []
    for topic in TOPICS:
        ends = sorted(windows.loc[windows.topic_family.eq(topic), "window_end"])
        selected = members.loc[members.topic_family.eq(topic) & members.window_end.isin(ends)]
        for basis in ("resolved", "all_saved"):
            subset = resolved(selected) if basis == "resolved" else selected
            sets = {end: set(zip(g.source, g.duplicate_group_id)) for end, g in subset.groupby("window_end")}
            parent = {end: end for end in ends}

            def root(node):
                while parent[node] != node:
                    parent[node] = parent[parent[node]]
                    node = parent[node]
                return node

            owner, used, greedy = {}, set(), []
            for end in ends:
                ids = sets[end]
                if not used.intersection(ids):
                    greedy.append(end)
                    used.update(ids)
                for member in sorted(ids):
                    if member in owner:
                        a, b = root(end), root(owner[member])
                        parent[max(a, b)] = min(a, b)
                    else:
                        owner[member] = end
            for end in ends:
                assignments.append({"topic_family": topic, "basis": basis, "window_end": end,
                                    "component_first_end": root(end), "greedy_disjoint_selected": end in greedy})
            summaries.append({"topic_family": topic, "basis": basis, "windows": len(ends),
                              "shared_member_components": len({root(end) for end in ends}),
                              "greedy_disjoint_member_windows": len(greedy),
                              "unique_source_duplicate_members": len(owner),
                              "unique_duplicate_ids": int(subset.duplicate_group_id.nunique()),
                              "unique_news_sessions_with_members": int(subset.news_session.nunique())})
    return pd.DataFrame(assignments), summaries


def cohorts(census):
    yield "full_baseline", census
    yield "strict_ge08", census.loc[census.strict_neutral]
    yield "secondary_ge06_descriptive", census.loc[census.secondary_neutral_ge06]


def summarize_census(census):
    records = []
    columns = ["all_saved_members", "resolved_count", "resolved_sources", "p_C", "exact_weighted_p_C",
               "source_balanced_p_C", "irrelevant_fraction_all_saved", "unresolved_fraction_relevant",
               "unusable_fraction_all_saved", "missing_label_fraction_expected", "missing_source_fraction",
               "missing_session_fraction", "missing_flag_fraction_resolved", "top_source_fraction_resolved",
               "top_two_source_fraction_resolved", "ambiguity_Y_fraction_resolved", "low_confidence_fraction_resolved"]
    for cohort, subset in cohorts(census):
        for topic in ("ALL",) + TOPICS:
            g = subset if topic == "ALL" else subset.loc[subset.topic_family.eq(topic)]
            denominator = census if topic == "ALL" else census.loc[census.topic_family.eq(topic)]
            records.append({"cohort": cohort, "topic_family": topic, "windows": len(g),
                            "fraction_of_full_baseline": len(g) / len(denominator),
                            "h8_s4_windows": int(g.eligible_h8_s4.sum()),
                            "first_window_end": str(g.window_end.min()) if len(g) else None,
                            "last_window_end": str(g.window_end.max()) if len(g) else None,
                            "distinct_end_dates": int(g.window_end.nunique()),
                            "distinct_end_years": int(g.window_end.str[:4].nunique()),
                            "medians": {c: float(g[c].median()) if len(g) else None for c in columns}})
    return records


def retrieval_summaries(members, census):
    source_rows, format_rows = [], []
    for cohort, windows in cohorts(census):
        selected = members.merge(windows[KEYS], on=KEYS, validate="many_to_one")
        for topic in ("ALL",) + TOPICS:
            group = selected if topic == "ALL" else selected.loc[selected.topic_family.eq(topic)]
            for unit in ("window_member_appearances", "unique_topic_source_duplicate"):
                pool = (group if unit == "window_member_appearances" else
                        group.sort_values(KEYS + ["record_id"]).drop_duplicates(["topic_family", "source", "duplicate_group_id"]))
                for label_group in ("resolved_R_AE", "resolved_R_C", "irrelevant_I_C", "relevant_U"):
                    if label_group == "resolved_R_AE":
                        g = resolved(pool)
                    elif label_group == "resolved_R_C":
                        g = resolved(pool).loc[lambda f: f.equity_sentiment.eq("C")]
                    elif label_group == "irrelevant_I_C":
                        g = pool.loc[pool.headline_usable.eq("Y") & pool.market_relevance.eq("I") & pool.equity_sentiment.eq("C")]
                    else:
                        g = pool.loc[pool.headline_usable.eq("Y") & pool.market_relevance.eq("R") & pool.equity_sentiment.eq("U")]
                    base = {"cohort": cohort, "topic_family": topic, "unit": unit, "label_group": label_group}
                    counts = g.source.value_counts().rename_axis("source").reset_index(name="count")
                    counts = counts.sort_values(["count", "source"], ascending=[False, True])
                    for row in counts.itertuples(index=False):
                        source_rows.append(base | {"source": row.source, "count": int(row.count), "fraction": row.count / len(g)})
                    measures = {"ambiguity_Y": g.rep_ambiguity_flag.eq("Y"),
                                "low_confidence_L": g.rep_label_confidence.eq("L"),
                                "missing_representative_flags": g.rep_ambiguity_flag.isna(),
                                "member_explicit_year_conflict": g.member_explicit_year_conflict,
                                **{name: g["cue_" + name] for name in CUES}}
                    for name, values in measures.items():
                        format_rows.append(base | {"diagnostic": name, "count": int(values.sum()),
                                                   "denominator": len(g), "fraction": float(values.mean()) if len(g) else None})
    return pd.DataFrame(source_rows), pd.DataFrame(format_rows)


def summarize_trials(trials):
    records = []
    for kind in ("leave_one_source_out", "one_C_deletion"):
        selected = trials.loc[trials.kind.eq(kind)]
        for topic in ("ALL",) + TOPICS:
            g = selected if topic == "ALL" else selected.loc[selected.topic_family.eq(topic)]
            informative = g.loc[g.deleted_resolved_count.gt(0)]
            windows = informative.groupby(KEYS)
            records.append({"kind": kind, "topic_family": topic, "all_trials": len(g),
                            "resolved_affecting_trials": len(informative),
                            "states_all_trials": {s: int(g.state.eq(s).sum()) for s in ("below_gate", "still_neutral", "no_longer_strict")},
                            "states_resolved_affecting": {s: int(informative.state.eq(s).sum()) for s in ("below_gate", "still_neutral", "no_longer_strict")},
                            "windows_all_trials_still_neutral": int(windows.state.apply(lambda x: x.eq("still_neutral").all()).astype(bool).sum()),
                            "windows_any_below_gate": int(windows.state.apply(lambda x: x.eq("below_gate").any()).astype(bool).sum()),
                            "windows_any_no_longer_strict": int(windows.state.apply(lambda x: x.eq("no_longer_strict").any()).astype(bool).sum()),
                            "p_C_min": float(informative.p_C.min()) if len(informative) else None,
                            "p_C_max": float(informative.p_C.max()) if len(informative) else None})
    return records


def validate_member_schema(members):
    if members.duplicated(KEYS + ["source", "duplicate_group_id"]).any() or members.duplicated(KEYS + ["record_id"]).any():
        raise ValueError("Original source-membership is not unique")
    if members[KEYS + ["source", "duplicate_group_id", "record_id", "exact"]].isna().any().any():
        raise ValueError("Missing membership keys")
    usable = members.headline_usable.eq("Y")
    if not members.headline_usable.isin(["Y", "N"]).all():
        raise ValueError("Invalid usable flag")
    if not members.loc[usable, "market_relevance"].isin(["I", "R"]).all():
        raise ValueError("Invalid relevance")
    if not members.loc[usable & members.market_relevance.eq("I"), "equity_sentiment"].eq("C").all():
        raise ValueError("Irrelevant labels must be C, not directional mass")
    if not members.loc[usable & members.market_relevance.eq("R"), "equity_sentiment"].isin(CLASSES + ("U",)).all():
        raise ValueError("Invalid relevant label")


def run(directory=DEFAULT_INPUT, output=DEFAULT_OUTPUT):
    directory, output = Path(directory), Path(output)
    if output.exists():
        raise FileExistsError("Refusing to overwrite: " + str(output))
    inputs, deferred = verify_inputs(directory)
    comparisons = pd.read_parquet(directory / "window_comparisons.parquet")
    scope = select_scope(comparisons, EXPECTED)
    audit = pd.read_parquet(directory / "membership_audit.parquet")
    selected_audit = audit.merge(scope[KEYS], on=KEYS, validate="one_to_one")
    if len(selected_audit) != 1399 or not selected_audit.eda_exact_match.all() or not selected_audit.year_screened.all():
        raise ValueError("Frozen completeness/membership audit failed")
    members = pd.read_parquet(directory / "original_window_members.parquet", columns=MEMBER_COLUMNS)
    members = members.rename(columns={"selective_primary_topic": "topic_family"})
    members = members.merge(scope[KEYS], on=KEYS, validate="many_to_one").sort_values(KEYS + ["source", "duplicate_group_id", "record_id"]).reset_index(drop=True)
    validate_member_schema(members)
    counts_by_window = members.groupby(KEYS).size()
    if not counts_by_window.equals(selected_audit.set_index(KEYS).members.sort_index().rename(None)):
        raise ValueError("Saved complete membership counts do not reconstruct")
    features = pd.read_parquet(FEATURES, columns=FEATURE_COLUMNS)
    members = add_retrieval_flags(members, features)
    census = census_windows(members, scope)
    strict = census.loc[census.strict_neutral]
    counts = strict.groupby("topic_family").size().reindex(TOPICS, fill_value=0).to_dict()
    if counts != EXPECTED_STRICT:
        raise ValueError("Unexpected strict cohort: " + str(counts))
    trials = []
    for key, group in members.merge(strict[KEYS], on=KEYS, validate="many_to_one").groupby(KEYS, sort=True):
        for kind in ("leave_one_source_out", "one_C_deletion"):
            trial = deletion_trials(group, kind)
            trial["window_end"], trial["topic_family"] = key
            trials.append(trial)
    trials = pd.concat(trials, ignore_index=True).sort_values(KEYS + ["kind", "deleted_id"]).reset_index(drop=True)
    overlaps, coverage = [], []
    for cohort, windows in cohorts(census):
        assignments, summary = overlap_coverage(members, windows)
        assignments["cohort"] = cohort
        overlaps.append(assignments)
        coverage.extend([dict(cohort=cohort, **row) for row in summary])
    sources, formats = retrieval_summaries(members, census)
    inflation = []
    for topic in ("ALL",) + TOPICS:
        g = census if topic == "ALL" else census.loc[census.topic_family.eq(topic)]
        inflation.append({"topic_family": topic, "fixed_eligible_windows": len(g),
                          "proper_strict_windows": int(g.strict_neutral.sum()),
                          "erroneously_strict_windows": int(g.erroneously_strict_including_I.sum()),
                          "new_apparent_strict_windows": int((g.erroneously_strict_including_I & ~g.strict_neutral).sum()),
                          "windows_with_positive_inflation": int(g.apparent_neutral_inflation.gt(0).sum()),
                          "inflation_mean": float(g.apparent_neutral_inflation.mean()),
                          "inflation_median": float(g.apparent_neutral_inflation.median()),
                          "inflation_max": float(g.apparent_neutral_inflation.max()),
                          "proper_p_C_median": float(g.p_C.median()),
                          "erroneous_p_C_median": float(g.erroneous_p_C_including_I.median())})
    configuration = {
        "scope": "EXACT-view year_screened complete eligible three-topic windows; original exposure p_C primary",
        "primary_strict_q_C": .8, "secondary_descriptive_q_C": .6,
        "gate": {"resolved_relevant_headlines": 5, "resolved_relevant_stored_sources": 3},
        "stricter_gate": {"resolved_relevant_headlines": 8, "resolved_relevant_stored_sources": 4},
        "counterfactual": "(resolved relevant C + usable irrelevant C)/(resolved relevant A-E + usable irrelevant C); U excluded",
        "deletions": "All stored sources individually; primary sensitivity summaries restrict to resolved-affecting removals. One C deletion removes one original source x duplicate-ID member (record_id), not all copies of a label.",
        "weights": "Raw exposures primary. Exact weights recomputed as 1/k among remaining resolved members within window/cluster; equal-source shares also recomputed. Gate always unweighted.",
        "overlap": "Connected components via shared topic/source/duplicate-ID members and chronological greedy member-disjoint windows; neither independent observations nor independent developments. Greedy count is not an optimum.",
        "metadata": "Representative flags joined by sample_id; no reviewer_notes or rationales read. Own-record explicit year flags are diagnostic only; saved representative-year screen defines scope.",
        "retrieval_dictionary": CUES, "input_member_columns": MEMBER_COLUMNS,
        "input_feature_columns": FEATURE_COLUMNS, "new_labels": False, "outcomes_read": False,
    }
    summary = {"status": "outcome-free descriptive coverage diagnostics; not label validation",
               "configuration": configuration, "census": summarize_census(census),
               "denominator_counterfactual": inflation, "deletion_sensitivity": summarize_trials(trials),
               "overlap_coverage": coverage,
               "missingness_bound": "All selected windows are complete against frozen expected corpus; zero missing labels is conditional on this selection, not population-wide completeness.",
               "interpretation_bound": "SPY-direction labels are frozen model implications. C is neither emotional neutrality nor investor-belief agreement. Retrieval flags/patterns do not establish semantics, events, truth, or independent sources."}
    # Check every previously opened artifact/input again before creating any output.
    for name, expected in inputs.items():
        checked_hash(name, expected)
    output.mkdir(parents=True, exist_ok=False)
    census.to_parquet(output / "window_census.parquet", index=False)
    trials.to_parquet(output / "deletion_trials.parquet", index=False)
    pd.concat(overlaps, ignore_index=True).to_parquet(output / "overlap_membership.parquet", index=False)
    sources.to_parquet(output / "source_profiles.parquet", index=False)
    formats.to_parquet(output / "retrieval_diagnostics.parquet", index=False)
    write_json(output / "summary.json", summary)
    write_json(output / "configuration.json", configuration)
    write_json(output / "input_verification.json", {"verified_before_and_after": {record_path(p): h for p, h in inputs.items()},
               "saved_market_provenance_not_reopened": deferred,
               "analysis_sha256": sha256(__file__), "test_sha256": sha256(HERE / "test_neutral_coverage.py"),
               "versions": {"pandas": pd.__version__, "numpy": np.__version__}})
    write_json(output / "artifact_sha256.json", {p.name: sha256(p) for p in sorted(output.iterdir()) if p.is_file()})
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    summary = run(args.input, args.output)
    print(json.dumps({"output": str(args.output), "denominator_counterfactual": summary["denominator_counterfactual"],
                      "deletion_sensitivity": summary["deletion_sensitivity"]}, indent=2))


if __name__ == "__main__":
    main()

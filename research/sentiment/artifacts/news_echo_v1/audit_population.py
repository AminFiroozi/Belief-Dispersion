"""Add population clarification and review packets without changing first-run artifacts."""

import json
from pathlib import Path

import pandas as pd

from research.sentiment.build_distribution_features import expand_windows
from research.sentiment.probe_news_echo import ROOT, META, RATINGS, normalize, resolved, sha256, write_json


def main():
    output = Path(__file__).resolve().parent
    names = ["population_membership_audit.parquet", "population_membership_summary.json",
             "nonexact_candidate_packet.json", "rejected_pair_packet.json", "supplemental_manifest.json"]
    if any((output / name).exists() for name in names):
        raise FileExistsError("Refusing to overwrite the population/review overlay")
    feature_path = output.parent / "news_language_v1/headline_text_features.parquet"
    features = pd.read_parquet(feature_path, columns=META + RATINGS + ["news_session"])
    members = pd.read_parquet(output / "original_window_members.parquet")
    records = pd.read_parquet(output / "record_clusters.parquet")
    calendar = ROOT / "data/market_panel.csv"
    sessions = pd.DatetimeIndex(pd.to_datetime(pd.read_csv(calendar, usecols=["Date"]).Date).sort_values().unique())
    expanded = expand_windows(features, sessions, 3)
    keys = ["window_end", "selective_primary_topic"]
    populations = {"all_EDA_vs_usable_features": (members, expanded),
                   "usable_only": (members.loc[members.headline_usable.eq("Y")], expanded),
                   "resolved_AE_only": (resolved(members), resolved(expanded))}
    rows = []
    for population, (original, reps) in populations.items():
        rep_groups = {key: group for key, group in reps.groupby(keys)}
        for key, group in original.groupby(keys):
            other = rep_groups.get(key, reps.iloc[:0])
            left, right = set(group.sample_id), set(other.sample_id)
            left_sources = set(zip(group.source, group.sample_id))
            right_sources = set(zip(other.source, other.sample_id))
            rows.append({"population": population, "window_end": key[0], "topic_family": key[1],
                         "record_members": len(group), "record_unique_ids": len(left), "rep_members": len(other),
                         "record_only_ids": sorted(left - right), "rep_only_ids": sorted(right - left),
                         "sample_id_membership_differs": left != right,
                         "source_sample_membership_differs": left_sources != right_sources,
                         "extra_source_members": len(group) - len(left)})
    audit = pd.DataFrame(rows)
    summary = {"note": "The original 1174 count compares all EDA members to usable, year-screened representatives; it is NOT a metadata-error count.",
               "comparisons": [], "conditional_record_metadata_differences": {}}
    for population, table in audit.groupby("population"):
        summary["comparisons"].append({"population": population, "windows": len(table),
                                       "windows_sample_id_membership_differs": int(table.sample_id_membership_differs.sum()),
                                       "windows_source_sample_membership_differs": int(table.source_sample_membership_differs.sum()),
                                       "windows_with_extra_source_members": int(table.extra_source_members.gt(0).sum())})
    joined = members.merge(features[["sample_id", "source", "published_utc", "news_session", "selective_primary_topic"]],
                           on="sample_id", how="left", suffixes=("", "_rep"), validate="many_to_one")
    matched = joined.loc[joined.source_rep.notna()]
    for population, table in (("all_present_feature_ids", matched), ("resolved_present_feature_ids", resolved(matched))):
        summary["conditional_record_metadata_differences"][population] = {
            "window_member_rows": len(table),
            **{f: int(table[f].ne(table[f + "_rep"]).sum())
               for f in ("source", "published_utc", "news_session", "selective_primary_topic")}}
    missing = joined.loc[joined.source_rep.isna()]
    summary["missing_feature_id_window_members"] = {
        "total": len(missing), "unusable": int(missing.headline_usable.ne("Y").sum()),
        "usable_but_absent_from_feature_population": int(missing.headline_usable.eq("Y").sum()),
        "note": "Feature absence can reflect unusable status, representative topic, or the pre-existing year quarantine; no metadata-error inference."}
    audit.to_parquet(output / names[0], index=False)
    write_json(output / names[1], summary)
    view = "near_primary_092"
    nonexact = records.groupby(view).headline.agg(lambda x: x.map(normalize).nunique())
    packet = [{"cluster_id": cid, "nonexact_normalized_text_count": int(nonexact[cid]),
               "selection": "all nonexact primary record clusters, not an independent semantic validation sample",
               "headlines": group[META + RATINGS].to_dict("records")}
              for cid, group in records.loc[records[view].isin(nonexact[nonexact.gt(1)].index)].groupby(view)]
    write_json(output / names[2], packet)
    rejected = json.loads((output / "record_guard_rejections.json").read_text())
    node_index = records.set_index("record_id")
    for pair in rejected:
        pair["headlines"] = [node_index.loc[pair[key], [c for c in META + RATINGS if c != "record_id"]].to_dict()
                             for key in ("first_node", "second_node")]
    write_json(output / names[3], rejected)
    paths = [feature_path, calendar, output / "original_window_members.parquet", output / "record_clusters.parquet",
             output / "record_guard_rejections.json", Path(__file__)]
    write_json(output / names[4], {"input_sha256": {str(p): sha256(p) for p in paths},
                                   "output_sha256": {name: sha256(output / name) for name in names[:-1]}})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

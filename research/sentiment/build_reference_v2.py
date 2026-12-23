#!/usr/bin/env python3
"""Apply the reviewed U/C boundary to the immutable v1 sentiment reference."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from research.topic_discovery.build_corpus import sha256_file


V1_SHA256 = "fa3a677172e827e52e44b17c1b1b7646608bb73f731b39ff367473504bbcf141"

# Potentially market-relevant headlines whose missing fact prevents an A-E judgment.
RETAIN_U = {
    "GENSENT-1e73a79dd6749aab": "Alleged strike; escalation or economic consequence is unstated.",
    "GENSENT-6bdcf96b92bfada5": "IRGC naval buildup has possible Gulf-risk implications but no escalation outcome.",
    "GENSENT-d999c197fc2eb9ef": "Iranian spy-ship targeting title states no action or outcome.",
    "GENSENT-e4420616bb8cb17b": "Market-drama question omits the event being explained.",
    "GENSENT-dc9d26d923c4fc07": "Regional-war fears are named but their development is unstated.",
    "GENSENT-c1f787853a45fc22": "Question about market manipulation gives no answer.",
    "GENSENT-8933195f5c767c14": "Soft-landing question does not state which outlook holds.",
    "GENSENT-875f96f739697b28": "Chip-war explainer omits the actual restriction or consequence.",
    "GENSENT-dda703110e60a0d7": "US tariff-evasion finding lacks a stated enforcement or market consequence.",
    "GENSENT-5a122ca64bb020da": "Tanker attack is alleged; shipping or oil impact is unstated.",
    "GENSENT-34da7b379bd2a735": "Metaphorical Fed critique omits the policy or mechanism.",
    "GENSENT-8afceee99b15c59b": "Possible unemployment overcount is not established.",
    "GENSENT-169e467d23d3bc30": "Iranian leaders' future choice is unresolved.",
    "GENSENT-52f0fa582bd6fc94": "Potential Persian Gulf competition lacks a realized event or market effect.",
    "GENSENT-f56304e4ce6e2272": "Houthi alliance analysis omits a new action or market effect.",
    "GENSENT-66e3709403be1d23": "Question asks whether diplomacy can succeed; outcome is unknown.",
    "GENSENT-60337c503a013c22": "UK bond-yield explainer omits a new US rate transmission.",
    "GENSENT-d83d321a33596266": "Variant warning lacks scale or policy response needed for market mapping.",
    "GENSENT-af584bec84286fb6": "Cyber capability increase lacks a realized attack or financial effect.",
    "GENSENT-23368799f8b9a1e9": "Iranian strategic dilemma omits the actual decision.",
    "GENSENT-e0f743a675445b97": "Market warning hides the condition behind the apparent calm.",
    "GENSENT-9c001dbe95f855ec": "AI capability question supplies no concrete productivity evidence.",
    "GENSENT-abbb6a781b109e69": "Yemen strike has possible regional-risk implications but no escalation outcome.",
}

# These are not neutral news observations; they provide no rateable event.
UNUSABLE = {
    "GENSENT-a8ca5b31f06bc32f": "Section title only: International.",
    "GENSENT-e66b5be796788b3f": "Vague title only: Russia Tomorrow.",
    "GENSENT-0514612bbfd1b9ed": "Topic title only: Eastern Mediterranean EEZ Delimitation.",
}

OFFSET_C = {
    "GENSENT-bd36e757aa359031": "Reopening and record infections are opposing implications in the headline.",
    "GENSENT-63040cd210834e3c": "Truce and continued strikes are opposing implications in the headline.",
}

DESCRIPTIVE_C = {
    "GENSENT-9961f6d49b07882f": "Retrospective account gives no new market implication.",
    "GENSENT-21227dd6c3d1494f": "Legal scorecard reports no new ruling or outcome.",
    "GENSENT-7353f08553ba0b47": "Strategic dilemma states no new trade policy or effect.",
    "GENSENT-0f567925bd2499fb": "Thinktank advocacy is not an adopted tax policy.",
}

DEFAULT_C_REASON = (
    "Headline describes a usable but non-directional or geographically limited "
    "state with no defensible near-term broad US equity implication."
)


def build_v2(reference: pd.DataFrame) -> pd.DataFrame:
    required = {"sample_id", "headline", "reference_sentiment", "rater_1", "rater_2"}
    if not required <= set(reference.columns) or reference.sample_id.duplicated().any():
        raise ValueError("Invalid v1 reference schema or duplicate IDs")
    if len(reference) != 240 or reference.reference_sentiment.eq("U").sum() != 123 or not reference.reference_sentiment.isin(list("ABCDEU")).all():
        raise ValueError("Unexpected v1 reference size or labels")
    original_u = set(reference.loc[reference.reference_sentiment.eq("U"), "sample_id"])
    explicit = [set(group) for group in (RETAIN_U, UNUSABLE, OFFSET_C, DESCRIPTIVE_C)]
    if any(explicit[i] & explicit[j] for i in range(len(explicit)) for j in range(i + 1, len(explicit))):
        raise ValueError("Conflicting v2 decisions")
    if not set.union(*explicit) <= original_u:
        raise ValueError("V2 decision references a missing or non-U headline")

    rows = []
    for item in reference.itertuples(index=False):
        sample_id = item.sample_id
        if item.reference_sentiment != "U":
            label, status, reason = item.reference_sentiment, "unchanged", "V1 determinate label; outside this U/C audit."
        elif sample_id in UNUSABLE:
            label, status, reason = "", "excluded_unusable", UNUSABLE[sample_id]
        elif sample_id in RETAIN_U:
            label, status, reason = "U", "retained_u", RETAIN_U[sample_id]
        elif sample_id in OFFSET_C:
            label, status, reason = "C", "u_to_c_offsetting", OFFSET_C[sample_id]
        elif sample_id in DESCRIPTIVE_C:
            label, status, reason = "C", "u_to_c_descriptive", DESCRIPTIVE_C[sample_id]
        else:
            label, status, reason = "C", "u_to_c_no_spy_implication", DEFAULT_C_REASON
        rows.append({
            "sample_id": sample_id,
            "headline": item.headline,
            "rater_1": item.rater_1,
            "rater_2": item.rater_2,
            "v1_reference_sentiment": item.reference_sentiment,
            "v2_reference_sentiment": label,
            "v2_review_status": status,
            "v2_review_reason": reason,
        })
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=Path("data/general_sentiment_v1_reference.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/general_sentiment_v2_reference.csv"))
    args = parser.parse_args()
    if sha256_file(args.reference) != V1_SHA256:
        raise ValueError("Frozen v1 reference hash differs; refusing to build v2")
    if args.output.exists():
        raise FileExistsError(f"Refusing to overwrite {args.output}")
    v2 = build_v2(pd.read_csv(args.reference, dtype=str, keep_default_na=False))
    v2.to_csv(args.output, index=False)
    print(f"Wrote {len(v2)} versioned rows to {args.output}")
    print(v2.v2_review_status.value_counts().to_string())


if __name__ == "__main__":
    main()

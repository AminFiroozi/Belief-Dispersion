# Shared Sentiment Data

Sharing checkpoint: 2026-12-23. This guide adds no labels or experiments.
The historical `tmp/` names below are intentional: these two reviewed snapshot
directories are versioned so frozen reports and provenance hashes still resolve.
Other temporary exports, duplicate archives, and collection caches are excluded.

## Start Here

| File | Purpose |
|---|---|
| `tmp/sentiment_labels_review_v2/labels.jsonl` | Latest local-model snapshot: 40,430 unique labeled headline groups. |
| `tmp/sentiment_labels_review/labels.jsonl` | Earlier 15,885-label snapshot used by the frozen daily market experiments. |
| `data/general_sentiment_production_input.csv` | Frozen 171,355-row model input: `sample_id`, `headline`; most rows are not labeled yet. |
| `data/topic_family_v2_selective_assignments.parquet` | Record-level headline, stored date, source, topic, routing, and duplicate-group metadata. |
| `data/general_sentiment_v2_validation_reference.csv` | Separate frozen 120-headline human-reference set; not full-corpus ground truth. |
| `data/market_panel.csv` | Historical daily market data used by prior analyses. |

Each snapshot also includes `audit.jsonl`, `run_manifest.json`, `progress.json`,
`summary.json`, `shape_atlas.parquet`, and `REVIEW.md`. Preserve the entire
directory. Audits retain model/endpoint provenance and batch hashes, not API
credentials. Never use the recorded endpoint to initiate requests without
authorization. The local model is not assumed equivalent to the hosted model.

The corpus, pre-selective assignments, geopolitical headline collection,
validation keys, model outputs, and historical benchmark audits are also shared
to support tracing earlier stages. A new collaborator can inspect previous
answers, so these old packets must not be presented as unseen validation data.
The collection caches are not needed to read the saved results.

## Labels and Denominators

Each label object contains `sample_id`, `headline_usable`, `market_relevance`,
`equity_sentiment`, `label_confidence`, `ambiguity_flag`, and `reviewer_notes`.
See the [v2 guide](../research/sentiment/GENERAL_NEWS_RATER_GUIDE_V2.md).

| Latest snapshot category | Count |
|---|---:|
| Relevant and resolved A-E | 13,782 |
| Irrelevant, assigned C | 20,906 |
| Relevant and unresolved U | 2,567 |
| Unusable | 3,175 |
| Total | 40,430 |

For relevant resolved distributions, use only usable `R` rows with A-E scores
`[-1, -0.5, 0, 0.5, 1]`. Do not mix irrelevant C into that histogram. Report
U separately; do not score it zero. Unusable rows have blank relevance and
sentiment. These counts describe a partly labeled, topic-selected queue, not
the distribution of all news or validated investor beliefs. The latest
local-model comparison against the human reference remains deferred.

## Join Headlines Without Multiplying Labels

For headline text only, join labels to the frozen production input on
`sample_id`, with `validate="one_to_one"`. For the representative source/date
used in the existing EDA, reproduce the original selection:

```python
import pandas as pd
from research.sentiment.build_production_input import ROUTE_PRIORITY

labels = pd.read_json("tmp/sentiment_labels_review_v2/labels.jsonl", lines=True)
corpus = pd.read_parquet("data/topic_family_v2_selective_assignments.parquet")
representatives = (
    corpus.assign(priority=corpus.selective_route.map(ROUTE_PRIORITY))
    .sort_values(["duplicate_group_id", "priority", "published_utc", "record_id"])
    .drop_duplicates("duplicate_group_id")
)
joined = representatives.merge(
    labels, left_on="duplicate_group_id", right_on="sample_id",
    validate="one_to_one",
)
assert len(joined) == 40430
```

The label applies to the chosen representative headline, not separately rated
copies at every source/date. An all-record expansion is a different estimand:
use `validate="many_to_one"`, disclose repeated groups, and do not call the
expanded row count independent labeled headlines. Stored timestamps and source
strings are not independently verified publication times or publisher identities.

## Verify Before Analysis

From the repository root:

```bash
sha256sum -c research/SHARED_DATA_SHA256SUMS
python -m research.sentiment.validate_offline_labels \
  --labels tmp/sentiment_labels_review_v2/labels.jsonl \
  --audit tmp/sentiment_labels_review_v2/audit.jsonl \
  --run-manifest tmp/sentiment_labels_review_v2/run_manifest.json \
  --allow-partial --output /tmp/belief-dispersion-validation-student.json
```

The validator refuses to overwrite an existing output; choose a fresh path for
each rerun. Schema/provenance checks are not a test of sentiment accuracy.
Checksums establish byte identity, not independent evidence that labels are right.
Future labels belong in a new snapshot, never an edited frozen directory.

News text and source metadata retain their providers' rights and usage terms.
The repository's software license does not establish a right to redistribute
third-party headlines publicly. Keep employer credentials, model weights, and
unapproved server files outside the repository.

# Local Sentiment Snapshot v2

Reviewed 2026-12-16 from `tmp/sentiment_labels-1/output/`.
This is an outcome-blind measurement and coverage review, not a new market
experiment. Only the `Date` column of the market panel was read.

## Integrity and Continuity

All 40,430 saved labels pass the seven-field schema, cross-field consistency,
unique-ID, frozen-input membership, and input/prompt provenance checks.
Successful audit batches cover the saved IDs exactly, with no repeated success
IDs. All 6,985 original audit request hashes were reconstructed and verified.
The saved count, total/remaining arithmetic, model, endpoint, input/prompt
hashes, and failure count agree with the progress file.

The earlier 15,885 rows are all retained and identical across every field,
including rationales. The new snapshot adds 24,545 labels rather than rerating
the old sample. The local model and frozen prompt/input hashes are unchanged.
The source model identifier remains `/appdata/models/DeepSeek-V4-Flash-0731/`;
this does not establish equivalence to the earlier hosted model.

Labels SHA-256:
`e291641d55b066dbdf545365a3b9b7baa986643714bbcfd69db4b7250fc12213`.

Audit SHA-256:
`12604cb1bfe40a2fe692c272e3f1ac5fbe8e4bd85707d5429809b97879efc532`.

## Label Composition

| Category | Previous snapshot | New snapshot |
|---|---:|---:|
| Saved unique labels | 15,885 | 40,430 |
| Relevant, resolved A-E | 5,110 | 13,782 |
| Irrelevant, assigned C | 9,026 | 20,906 |
| Relevant, unresolved U | 814 | 2,567 |
| Unusable | 935 | 3,175 |

The run is 23.6% complete: 130,925 of 171,355 input IDs remain unlabeled.
For distributional measurements, 13,782 is the resolved relevant denominator,
not 40,430. The overall 25,105 C labels include 20,906 irrelevant headlines;
only 4,199 are resolved relevant C labels. Do not mix these populations.

Resolved relevant counts are A=117, B=7,981, C=4,199, D=1,461, E=24.
Extreme A/E labels remain rare, and adverse labels substantially outnumber
favorable labels in this topic-selected sample. This describes the ratings,
not a validated measurement of investor beliefs.

## Temporal and Topic Coverage

Representative headline dates now span 2020-05-01 through 2024-12-06,
compared with 2022-07-08 previously. The additions include 4,589 headlines
from 2022, 9,527 from 2023, and 10,429 from 2024. Of the 8,672 added resolved
relevant labels, 1,719 are from 2022, 2,890 from 2023, and 4,063 from 2024.

All saved representatives still come from the `auto_accept` topic queue.
This is not a representative general-news sample, and its pooled distribution
must be described as selected-topic coverage. There are 1,794 stored source
strings, not necessarily independently verified publishers.

| Topic | Unique headlines | Relevant resolved | Eligible cells | Complete eligible cells |
|---|---:|---:|---:|---:|
| Russia-Ukraine | 21,097 | 6,591 | 855 | 810 |
| Iran-Israel | 6,924 | 2,676 | 484 | 459 |
| Red Sea-Houthi | 1,258 | 864 | 143 | 143 |
| Israel-Gaza | 2,132 | 520 | 21 | 21 |
| COVID | 4,693 | 1,151 | 15 | 15 |
| Banking-credit | 154 | 93 | 3 | 3 |

The unchanged gate is five resolved relevant headlines from at least three
stored sources in a trailing three-market-session window. Raw eligible cells
increase from 443 to 1,521, across 943 market dates. Requiring full labeling
of the expected corpus membership leaves 1,451 cells across 907 dates,
compared with 437 complete cells previously. The stricter eight-headline,
four-source gate gives 1,200 raw eligible cells before completeness screening.

These are coverage counts, not independent observations or final regression
sample sizes. Windows overlap, topics share outcomes, and timing/conflict
screens still apply. "Complete" means all expected frozen-corpus members are
labeled; it does not mean all real-world news was collected.

The important improvement is additional historical periods, not simply more
headlines. Russia-Ukraine has 229 complete cells in 2023 and 215 in 2024;
Iran-Israel has 91 and 161; Red Sea-Houthi has 28 and 108. These are newly
labeled periods, not necessarily untouched market-data holdouts: earlier
project work has inspected historical outcomes.

## What Still Limits Shape Analysis

- Among complete cells, Russia-Ukraine has median 21 resolved headlines and
  12 sources; Iran-Israel has nine and eight; Red Sea-Houthi has 11 and 10.
  The top two sources supply 37.0%, 12.2%, and 14.2% of those topics' resolved
  representative headlines, respectively.
- COVID remains 99.4% Guardian/NYT, Israel-Gaza 98.3%, monetary policy 99.7%,
  and inflation 100%. More labels from these samples do not fix publisher
  concentration. Banking's three eligible cells are consecutive windows,
  not three independent episodes; 98.9% of its resolved headlines come from
  the two dominant outlets.
- 710 of 1,451 complete cells (48.9%) contain only B and C. Their variance
  obeys `V = -m*m - 0.5*m`, so it is not incremental to a sufficiently
  flexible mean control. Keep the squared-mean baseline.
- Raw eligible two-sided cells increase from 22 to 68; 63 survive the
  completeness screen. The complete counts are Russia-Ukraine 24,
  Iran-Israel 28, Red Sea-Houthi three, COVID three, Gaza three, and banking
  two. Favorable consensus is still absent. Continuous features remain more
  defensible than a large collection of categorical shape contrasts.
- Deleting at least one possible single headline changes the category in
  418 complete cells (28.8%), before reapplying the coverage gate. Equal source
  weighting changes the category in 194 cells (13.4%). Shape names remain
  descriptive thresholds rather than stable observed market regimes.

## A Clear Same-Mean Illustration

The outcome-blind matched-pair search finds the following Iran-Israel
three-session windows. Both have eight resolved relevant headlines from
seven sources and exactly the same mean, -0.125:

| Window ending | B adverse | C neutral | D favorable | Polarization |
|---|---:|---:|---:|---:|
| 2021-04-06 | 5 | 0 | 3 | 0.9375 |
| 2024-05-22 | 2 | 6 | 0 | 0 |

This makes the original distinction concrete: opposing implications and
mostly neutral coverage with a minority of adverse headlines need not have
different average sentiment. The pair is selected to illustrate a large
shape difference, not as evidence of different market responses. Its date
screen excludes resolved-headline year flags, not every possible metadata
problem or conflict in irrelevant headlines.

Also, two of the 28 complete two-sided Iran-Israel rolling windows have no
individual session containing both directional sides. In those cases the
rolling shape mixes tone changes over time rather than contemporaneous
opposition. Within-session and between-session decomposition remains
necessary. Raw one-session coverage is now 549 Russia-Ukraine cells,
157 Iran-Israel, and 51 Red Sea-Houthi, before full completeness/date screens.

The matched-mean and monthly-coverage figures are saved as
`matched_mean_shapes.png` and `topic_timeline.png` in the EDA artifact folder,
with vector PDF counterparts.

## Gaps, Dates, and Measurement

There are 6,854 successful and 131 failed audit entries. Of 1,215 distinct IDs
ever included in failed batches, 1,140 now have saved labels and 75 remain
missing. All 75 are holes before the latest labeled input position, rather
than merely the unlabeled tail. They fall between 2022-12-14 and 2024-11-27:
47 Russia-Ukraine, 23 Iran-Israel, four Gaza, and one labor-market headline.
The contiguous labeled prefix is 20,085 rows; the last labeled input position
is 40,505. The completeness screen excludes 70 otherwise eligible cells:
45 Russia-Ukraine and 25 Iran-Israel. These can be omitted from exploratory
analysis now, and the existing resumable runner can retry their missing IDs.

The year-marker heuristic flags 15 headline/date mismatches, up from 12;
five are relevant/resolved, up from four. The three new flags include two
NYT headlines explicitly marked Published 2022 under 2023 stored dates, and
a Red Sea headline marked Published 2024 under 2023-12-31. The year-boundary
case could reflect differing publication/update conventions; the heuristic
is a conservative quarantine flag, not proof that every stored date is wrong.
Full timestamp provenance remains unresolved. There are 23,485 date-only
and 16,945 timestamp-tagged representative records; timestamp presence alone
does not verify original publication time.

Spot inspection of favorable Red Sea labels finds both explicit easing of
shipping disruption and less direct inferences, such as treating a military
redeployment or destruction of missiles as favorable. Schema validity does
not establish that such directional implications are correct. No labels or
human references were changed in this review.

The frozen human-reference comparison remains deferred as agreed. Natural
exact-headline overlap with that file has grown to 36 items, including only
16 reference-relevant headlines. The 28/34 usable-item sentiment agreement
is selected historical overlap, not a representative local-model validation.

## Research Implication

This is enough to prepare an expanded exploratory replication without
waiting for all 171,355 labels. Preserve the v1 results and specifications,
screen incomplete and date-conflict windows, and plan a chronological
extension into 2023-2024. Russia-Ukraine and Iran-Israel remain the main
topics. Red Sea-Houthi is now a plausible additional exploratory case, with
continuous dispersion preferred over its three two-sided windows.

Do not silently expand the original hypothesis-testing family or call these
periods a pristine holdout. Freeze any added topic or temporal-evaluation
rules before examining its market results. Label validation remains pending;
this review does not overturn the earlier provisional null market findings.
No additional market regressions or forecasts were run here.

## Reproduction and Outputs

```bash
python -m research.sentiment.inspect_offline_snapshot \
  --source-dir tmp/sentiment_labels-1/output \
  --output-dir tmp/sentiment_labels_review_v2
python -m research.sentiment.explore_local_snapshot \
  --snapshot tmp/sentiment_labels_review_v2 \
  --output research/sentiment/artifacts/local_snapshot_eda_v2
```

Both commands refuse to overwrite existing output directories. The directory
inspector copies only the four fixed export filenames and preserves their
hashes. Raw server outputs and all v1 artifacts remain unchanged.
The inspection summary and atlas are in `tmp/sentiment_labels_review_v2/`.
Tables, examples, outcome-blind figures, and EDA hashes are in
`research/sentiment/artifacts/local_snapshot_eda_v2/`.

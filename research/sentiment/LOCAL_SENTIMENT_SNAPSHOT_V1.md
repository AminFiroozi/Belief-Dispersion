# Local Sentiment Snapshot v1

Reviewed 2026-12-13 from tmp/sentiment_labels.zip.
Archive SHA-256:
57afeb5ffa5d796fa0362e041c83a3b34c76eeaebfe21a636f6f12ff750aa7ca.

## Integrity and Provenance

All 15,885 saved labels have unique IDs, belong to the frozen input, and pass
the full seven-field schema and cross-field consistency checks. The input
and prompt hashes match the frozen project files. All 2,061 audit request
hashes were reconstructed from the frozen headlines and verified. Successful
audit batches cover the saved label IDs exactly, with no duplicate success
IDs. The progress file agrees with the actual saved count.

This is a partial run: 155,470 of 171,355 IDs remain unlabeled. It has a
contiguous labeled prefix of 15,315 rows; five IDs are missing before the
last labeled input position, 15,890. Of 1,140 IDs involved in failed batches,
1,135 were subsequently saved. The 116 historical failed-batch entries
therefore do not mean 116 currently missing batches. The final logged errors
were 93 blank completions, 20 JSON parsing failures, and three ID mismatches.
The logs do not establish why completions were blank.

The local served model is /appdata/models/DeepSeek-V4-Flash-0731/ and the
endpoint is loopback. This identifier does not establish equivalence to the
previous hosted deepseek-v4.1-flash model. Preserve this local run separately.

## Label Composition

| Category | Unique headlines |
|---|---:|
| Usable, relevant, resolved A-E | 5,110 |
| Usable, irrelevant, assigned C | 9,026 |
| Relevant, unresolved U | 814 |
| Unusable | 935 |
| Total | 15,885 |

Within the 5,110 resolved relevant headlines, A=58, B=2,929, C=1,438, D=669,
and E=16. The overall C count of 10,464 includes irrelevant headlines and
must not be treated as substantive neutral mass in topic distributions.

## Coverage

Representative headline dates span 2020-05-01 through 2022-07-08, across
799 calendar dates. All 15,885 representative headlines come from the
auto_accept topic queue. The Guardian contributes 5,617 and The New York
Times 2,789, about 53% combined, despite 1,042 distinct source strings.
These are source labels as stored, not verified independent publishers.

| Topic | Unique headlines | Relevant resolved | Eligible three-session cells |
|---|---:|---:|---:|
| Russia-Ukraine | 7,039 | 2,322 | 250 |
| Iran-Israel | 2,319 | 754 | 171 |
| COVID | 4,444 | 1,092 | 15 |
| Red Sea-Houthi | 145 | 61 | 4 |
| Israel-Gaza | 111 | 19 | 3 |

The existing atlas gate requires at least five relevant resolved headlines
from three such sources. It yields 443 topic cells across 336 market dates;
286 topic cells pass the stricter eight-headline/four-source gate.
The aggregate over this selected input prefix has 533 eligible cells,
but is not a representative general-news distribution.

Of the 443 topic cells, 120 are negative consensus, 74 downside warning,
22 two-sided, 11 neutral consensus, and 216 other mixed. No positive
consensus or upside-warning cell passes the gate.
Cells overlap and multiple topics share market outcomes, so 443 is not an
independent sample size. The unfinished snapshot boundary also yields
incompletely covered trailing windows.

## Measurement Comparability

On the 1,872 IDs shared with the earlier hosted production run, local/hosted
sentiment agreement is 84.1% and relevance agreement 84.7%. Local ratings
shift toward C and away from B/D on that overlap.
On 727 IDs shared with the hosted event sample, both sentiment and relevance
agreement are 77.9%. These comparisons measure model agreement, not accuracy.

Only 21 headlines overlap the existing v2 human-reference validation file
by exact text, including 19 reference-usable and six reference-relevant
items. Sixteen of the 19 reference-usable sentiment labels agree. This
small selected overlap is insufficient to validate the local measurement.
The existing frozen human-reference set can be scored by the local model
to assess comparability without commissioning another human audit.

## Decision

This snapshot supports focused exploratory tests of continuous dispersion and
polarization, especially within Russia-Ukraine and Iran-Israel. Named-shape
comparisons remain sparse, especially two-sided versus neutral consensus.
General-news and later-period conclusions are outside this snapshot's
coverage. No market outcomes were inspected in this review.

Before outcome tests, assess local-model performance on the existing frozen
human reference and freeze an analysis plan covering chronological splits,
mean sentiment and market controls, overlapping windows, source composition,
and the incomplete endpoint. Additional labels should address temporal and
source coverage gaps rather than be selected using market results.

## Reproduction

    python -m research.sentiment.inspect_offline_snapshot

Use --output-dir with a new directory when repeating the inspection.
The extracted files, detailed summary.json, REVIEW.md, and rebuilt
shape_atlas.parquet are saved under tmp/sentiment_labels_review/.
The original ZIP, hosted labels, and earlier atlas are preserved.

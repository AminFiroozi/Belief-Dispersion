# Source-Topic Sentiment Persistence v1

Status: exploratory results, 2026-11-26. The sample is selected and irregular;
these results are not confirmatory and do not establish editorial bias.

## Question and Construction

Does an outlet's sentiment on a topic persist beyond the tone shared by other
outlets covering that same topic on the same date? Does a prior-only source-topic
baseline improve prediction of later source-topic-day sentiment over a topic-only
baseline? The outcomes are headline-derived ratings, not investor beliefs.

The analysis uses auto-accepted, usable, market-relevant, resolved A-E labels.
A-E are mapped to -1, -0.5, 0, 0.5, 1 for this exploratory calculation. Headlines
are deduplicated within source, duplicate group, and topic, then averaged to
source-topic-calendar-day cells. For each cell with peer coverage, the relative
sentiment residual is its score minus the equal-weight mean of other sources on the
same topic and date. Autocorrelation is estimated on consecutive observed matched
dates, within-source-topic centered, and reported by maximum gap. This removes stable
source-topic offsets and common same-day topic tone, but not all event-composition
differences.

The sequential comparison predicts each source-topic-day using only earlier dates.
It compares the prior topic-date mean with a source-topic mean shrunk toward that
topic mean (five prior dates as the fixed shrinkage prior; at least three prior
source-topic dates required). MSE uncertainty resamples publication dates.

## Coverage

- Eligible headlines: 1,478 across 237 sources and 15 topics.
- Source-topic pairs: 347; 54 have at least five observed days.
- 26 pairs span six distinct months; 11 span twelve.
- Date range: 2020-05-01 to 2025-04-17; collection is highly uneven.

## Results

### Shared-tone-adjusted persistence

| Maximum gap | Lag pairs | Series | Within-series r (cluster 95% CI) | Slope | Median gap |
|---:|---:|---:|---:|---:|---:|
| 30 days | 275 | 59 | -0.231 [-0.373, -0.084] | -0.238 | 3 days |
| 90 days | 369 | 78 | -0.186 [-0.305, -0.056] | -0.205 | 8 days |
| 180 days | 433 | 93 | -0.195 [-0.306, -0.084] | -0.211 | 14 days |

### Prior-only baseline comparison

The sequential test evaluated 605 source-topic-day cells on 330 dates across 71 series.
- Topic-only MSE: 0.0979; shrunk source-topic MSE: 0.1001.
- MSE skill relative to topic-only: -2.2%.
- Date-cluster bootstrap 95% CI for MSE improvement (topic minus source-topic): [-0.0058, 0.0000].
- MAE: topic-only 0.2598; shrunk source-topic 0.2593.

Across matched source-topic series, the estimated relative-tone association
is negative at all three gap thresholds: deviations from same-day peer coverage
tend to reverse rather than persist in this sample. The source-topic forecast
baseline does not improve MSE, and the small MAE difference does not establish
a practical advantage.

## Interpretation and Limits

Even a positive lag association would be evidence of persistence in relative
outlet tone, not proof of bias. A source-topic baseline can also encode story-selection
patterns or unobserved event mix. The forecast comparison is prequential (each
prediction uses only earlier observations), but it is not an untouched holdout:
this dataset was selected around events, has sparse gaps, and sentiment labels are
model-derived. Date-clustered uncertainty does not solve selection or annotation
uncertainty.

Treat this run as a feasibility signal. Validate any apparent source adjustment
on a broader, systematically collected corpus with event-matched comparisons and
human-checked sentiment. Do not treat the residual as corrected 'true' sentiment
or feed it into market-outcome tests yet.

## Reproduction

    /home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.evaluate_source_topic_persistence

Full machine-readable output: research/sentiment/artifacts/source_topic_persistence_v1.json

# Distributional sentiment feature registry v1

Status: pre-outcome registry frozen for implementation after production
sentiment completion. No return, volatility, VIX, or volume series was
inspected to select these features.

## Observation and timing unit

The broad design uses a `topic family x information window` cell. Headlines
map to the first market session on or after their publication calendar date.
The primary window is **three completed sessions**, selected from one, three,
and five sessions by the outcome-blind selective-topic coverage report.
Features ending on session `t` are used only for outcomes beginning after
session `t`. Intraday claims require a later timestamp-safe dataset and are
not inferred from date-precision geopolitical records.

Exact normalized-headline duplicates receive one sentiment rating. Each
record remains available for source-coverage accounting, but a repeated
normalized headline contributes at most once per source and information
window to the primary sentiment distribution. Robustness results will also
collapse it once across all sources.

## Sentiment encoding

The validated discrete implication labels use:

| Label | Score |
| --- | ---: |
| A | -1.0 |
| B | -0.5 |
| C | 0.0 |
| D | 0.5 |
| E | 1.0 |

`U` is not assigned a directional score. It enters `uncertain_mass` and the
effective sample-size diagnostics. Unusable headlines are excluded from
sentiment moments but retained in attention and measurement-quality counts.
Clearly irrelevant usable headlines remain `C` in total-news distributions;
topic-conditioned primary features require an accepted substantive topic.

## Required cell statistics

For each eligible cell calculate:

- `headline_count_raw`: all source-headline records.
- `headline_count_usable`: usable deduplicated source-headlines.
- `directional_count`: usable A-E observations.
- `source_count`: distinct sources contributing usable observations.
- `effective_n_source`: inverse Herfindahl effective source count,
  `1 / sum_s(w_s^2)`, where `w_s` is a source's headline share.
- `mean_score`: mean A-E score.
- `variance_score`: population variance of A-E scores.
- `negative_tail_mass`: share in A or B.
- `neutral_mass`: share in C.
- `positive_tail_mass`: share in D or E.
- `extreme_mass`: share in A or E.
- `uncertain_mass`: U share among usable A-E/U observations.
- `entropy_abcde`: normalized Shannon entropy across A-E, divided by
  `log(5)`; zero when all directional mass is in one class.
- `bipolarity`: `4 * negative_tail_mass * positive_tail_mass`, ranging from
  zero to one and high only when both directional tails are represented.
- `skewness_score` and `kurtosis_score`: bias-corrected sample skewness and
  Fisher excess kurtosis, exploratory and reported only with at least eight
  and fifteen directional observations respectively.

No single feature is called investor disagreement. The primary construct is
topic-conditioned coverage dispersion.

## Aggregations

The primary topic-window distribution is headline-weighted after the
source-headline duplicate rule. Required robustness versions are:

1. Equal-source weighting: average source-level class shares and moments.
2. Between-source dispersion: weighted variance of source mean scores.
3. Within-source dispersion: weighted average of source score variances.
4. Total-news distribution: all usable headlines, including irrelevant `C`
   and `other_unclear`, with topic composition entered separately.
5. One-record-per-normalized-headline robustness: collapse across sources.

For directional score `x`, source `s`, source weight `w_s`, source mean
`mu_s`, and overall mean `mu`, verify numerically in every eligible cell:

`total_variance = sum_s w_s * within_variance_s + sum_s w_s * (mu_s - mu)^2`.

The implementation must fail rather than silently continue when the
decomposition differs beyond floating-point tolerance.

## Coverage gates

The primary topic-conditioned analysis requires at least five usable
directional headlines from at least three sources in the selected window.
Predeclared robustness thresholds are 3 headlines/2 sources and 8
headlines/4 sources. Cells below threshold remain in a coverage table but do
not receive an inferential dispersion estimate. Skewness and kurtosis keep
their stricter sample-size rules regardless of the cell coverage gate.

## Model-entry rules

Every incremental specification includes mean score, log headline count,
source count or effective source count, topic composition, calendar controls,
and pre-outcome market state. Distribution features enter in nested families:

1. total variance only;
2. within-topic and between-topic components;
3. equal-source and between-source components;
4. tail mass, entropy, bipolarity, and uncertainty as secondary features.

Collinear feature families are not entered simultaneously without a design-
matrix rank check. Raw skewness and kurtosis remain exploratory. Feature or
threshold selection may not use downstream coefficient signs, significance,
forecast accuracy, or trading performance.

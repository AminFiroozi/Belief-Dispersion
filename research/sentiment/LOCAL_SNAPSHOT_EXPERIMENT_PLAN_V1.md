# Local Snapshot Experiment Plan v1

Date: 2026-12-13.
Status: adopted by the project lead; implementation frozen before the first
local-snapshot outcome run. The first sequence is complete; results are
recorded in LOCAL_SNAPSHOT_RESULTS_V1.md.
The existing human-reference evaluation is deferred, not discarded.
Market estimates using these labels remain provisional until that evaluation.

## Scope and Question

Does a topic's distribution of headline-implied equity implications describe
or predict later market states beyond its mean implication, coverage, source
composition, and known market conditions?

The project is not limited to scheduled consequential events or to an
unconditional rule that disagreement increases volatility. Dispersion may
describe different states in different settings. The small test sequence
below provides an interpretable first measurement of incremental information.
It does not establish investor beliefs or a causal media effect.

Primary data: the validated partial local snapshot, preserved separately
from the hosted-model labels. Primary topics: Russia-Ukraine and Iran-Israel.
COVID and remaining topics are descriptive because of source or window
coverage. This topic prioritization uses coverage only, not market results.
The selected accepted-topic prefix is not a general-news universe.

## Phase A: Freeze the Analytical Sample

- Retain the full seven-field rubric and original labels; record hashes.
- Exclude incomplete cells identified by all expected accepted-topic
  source/headline records, including the unfinished endpoint.
- Flag explicit publication-year conflicts and quarantine their affected
  predictive windows pending a verified timing explanation.
- Preserve broad topic membership while excluding verified unrelated
  retrieval mistakes through an outcome-blind, documented overlay.
  Do not silently substitute keyword matches for the broad-topic definition.
- Primary gate: five relevant resolved headlines from three sources.
  Predeclared sensitivity: eight headlines/four sources.
- Keep irrelevant C and relevant U outside the resolved denominator.
  Retain their counts and rates for coverage diagnostics.
- Quantify source concentration and lexical duplicate exposure.
- Freeze actual retained date ranges and split boundaries before reading
  outcomes. The illustrative matched pairs were selected in discovery and
  are not the formal test sample.

## Phase B: Incremental Shape Test

Primary outcome: log five-session realized SPX volatility.
Primary distribution feature: P = 4 * negative_share * positive_share.
Benchmark feature: ordinal-score variance, fitted in a separate model.

All models include mean sentiment and mean squared. The nonlinear term is
necessary because variance is exactly -m*m - 0.5*m in B/C-only cells.
Use the existing lagged market-control definitions and news/source controls,
adding source concentration or dominant-outlet shares as predeclared
composition sensitivities.

Fit the following low-dimensional comparisons:

| Model | Specification |
|---|---|
| M0 | Topic effects + mean + mean squared + attention/source controls + past market controls |
| M1 | M0 + continuous polarization |
| M2 | M0 + ordinal variance |

For attention, retain raw and resolved headline counts. Past market controls
include prior five-session realized volatility and return, VIX available
at the forecast origin, and prior volume. Exact covariate names and their
availability dates must be recorded before fitting. Every comparator uses
the same rows and covariates apart from its added shape term.

Check model rank and feature variation conditional on the baseline. Do not
add all class shares, neutral mass, variance, and polarization together.
Report a linear-mean baseline only as a diagnostic alongside M0.

Assess two-sided coefficient uncertainty, standardized effects, RMSE/MAE,
and incremental out-of-sample R-squared relative to M0.
Correct the two primary shape-feature association tests as a declared family;
do not promote secondary topic-specific results into primary findings.

Use the existing conservative timing convention: a news window ending on
session t is considered observable by close t+1. Five-session outcomes use
returns ending t+2 through t+6. Controls must use information available at
the forecast origin; no shifted forward-looking targets serve as controls.

## Phase C: Which Kind of Dispersion?

Decompose ordinal variance into within-session diversity and between-session
changes in mean implication:

    V_total = sum_d w_d * V_d + sum_d w_d * (m_d - m_total)^2

Compare M0 plus total variance with M0 plus the two components. Do not enter
all three terms together. The constrained null is equal coefficients on the
two components, not three unrelated predictors.

This distinguishes coverage diversity within a session from story transitions
across the three-session window. It does not impose exact-event identity;
different sub-stories within the broad topic remain part of the construct.

Report a one-session sensitivity, primarily for Russia-Ukraine, which has
168 eligible one-session cells before the final timing/completeness screen.
A matched-coverage comparison on the same dates must accompany comparisons
between one- and three-session designs.

## Phase D: Other Market States

Secondary outcomes: next-session absolute return, downside semivolatility,
and abnormal trading volume, using the same baseline and strict lag.
Assess whether shape is informative about activity or downside conditions
even if its volatility association is weak. Correct secondary inference
across the declared feature/outcome family and report all specifications.

Signed returns, reversals, rare tail-event classification, U-share effects,
and named-shape indicators remain exploratory until coverage and power are
adequate. Do not define tail-event thresholds using test-period outcomes.
Use earlier training data or an externally fixed threshold.

## Evaluation and Robustness

An initial development split can train on 2020-2021 and evaluate 2022 through
the available endpoint. Before timing exclusions there are 131 Iran-Israel
and 119 Russia-Ukraine cells in 2020-2021, versus 40 and 125 in 2022.
This split changes event composition and must be reported as such.
Use an expanding chronological comparison as a second view, with preprocessing,
scaling, smoothing, and any learned source baselines fitted only on training
data. Hyperparameter selection must not use the evaluation outcomes.

Purge training observations whose outcome intervals reach the evaluation
information window, and apply an embargo appropriate for three-session
features and five-session targets. Record the actual origin/target dates.
Nearby dates and multiple topics share outcomes; use market-time blocks,
not independent-topic-row standard errors or random row splits.

Predeclare and report:

- Equal source weighting with its matching source-balanced mean.
- Higher headline/source coverage and single-headline deletion sensitivity.
- Leave-dominant-outlet-out measurements with eligibility rechecked.
- Deduplication sensitivities with a fixed, outcome-blind story rule.
- One-session versus three-session matched coverage.
- Six-session thinning as a diagnostic, not a claim of independence.
- Block-preserving label/date-placebo designs that respect topic, source,
  period and serial dependence. Avoid unrestricted IID date shuffles.
- Topic-specific results alongside the pooled topic panel.

Use time-block uncertainty for prediction-loss differences as well as
associations. State the number of dates, time blocks, and usable cells.
The historical market periods have already been explored in earlier work:
new labels do not turn these dates into an untouched confirmatory holdout.

## Decision Rules

Proceed based on measurement coverage and estimated precision, including a
power/minimum-detectable-effect assessment under realistic dependence.
Do not continue or stop labeling according to coefficient significance.

An informative result requires an interpretable effect or predictive gain
that survives reasonable measurement and coverage checks. A null result
requires an interval or detectable-effect statement; it does not prove that
all possible sentiment shapes lack information.

## First Execution Specification

The runner is run_local_snapshot_experiments.py. The --prepare-only mode
writes frozen features, rejected-window records, and protocol.json using
the session calendar only. The --evaluate mode verifies hashes before
joining market outcomes and refuses to overwrite results.json.

For the first run, source composition enters the baseline as the largest
source's share of resolved headlines. Guardian/NYT shares and unresolved
headline share enter separate sensitivities. The source-balanced sensitivity
uses the corresponding source-balanced mean, squared mean, and variance.
The eight clearly unrelated Iran-Israel retrieval records found in EDA are
listed in local_snapshot_topic_exclusions_v1.json. This targeted overlay
changes attention counts; none contributes to the resolved distribution.
All windows containing any of the twelve explicit publication-year conflicts
are quarantined, including conflicts outside the resolved denominator.

Market controls use close t+1 observations. The first target return ends
t+2, and the last primary target return ends t+6. Training targets must end
strictly before the first evaluation feature session, including its lookback.
One-session and three-session comparison samples are matched on topic/date.

Primary inference adjusts the two pooled-topic polarization/variance tests
with Holm. Four topic-specific primary-outcome tests form a separate BH
family. The six component coefficients and three equality tests form a nine
test BH family. Secondary outcomes have an 18-test BH family. Sensitivities
are diagnostics, reported together without selecting a winning specification.

Association intervals use cluster t critical values with G-1 degrees of
freedom for G contiguous 20-session blocks. Forecast-loss uncertainty resamples
these blocks 2,000 times. Precision is described using 299 wild time-block
residual draws under imposed standardized log-RV effects 0, 0.05, 0.10,
and 0.20. This is a fixed-design approximation conditional on fitted residuals
and the assumed block structure; it is not a retrospective observed-power
claim or a guarantee of sensitivity under a different sample.

Lexical candidate flags remain descriptive until a story-deduplication rule is
validated. The first run retains the existing exact source/headline
deduplication and reports this remaining limitation; it does not automatically
collapse similar-looking headlines about potentially different developments.

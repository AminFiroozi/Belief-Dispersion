# Local Snapshot Experiment Results v1

Date: 2026-12-13.
Status: exploratory historical results. Local-model validation against the
existing frozen human reference remains deferred. These historical market
periods were already inspected in earlier research.

## Result

The local snapshot provides no stable incremental volatility signal from
polarization or ordinal variance after conditioning on mean, mean squared,
news coverage, source concentration, and available market conditions.
Both features worsen squared forecast error in the 2022 development
evaluation and in the monthly expanding comparison.

Separating within-session diversity from changes across sessions does not
produce a clear association or a stable forecasting improvement. The
secondary absolute-return, downside-semivolatility, and abnormal-volume
tests also show no adjusted association.

This concerns the tested daily forecasting design. It does not evaluate
short-lived intraday responses, alternative assets, or the full news universe.

## Frozen Sample and Timing

The feature sample was frozen before joining outcomes. Coverage determined
topic selection, and inclusion rules were fixed in protocol.json.

| Scope | Topic-window rows | Distinct dates | 20-session blocks |
|---|---:|---:|---:|
| Russia-Ukraine | 237 | 237 | 19 |
| Iran-Israel | 160 | 160 | 24 |
| Pooled topics | 397 | 307 | 25 |

Incomplete windows, explicit publication-year conflicts, and insufficient
leading history were excluded. Eight unrelated Iran-Israel retrieval records
were removed through a documented topic overlay; sentiment labels were
unchanged. None was resolved/relevant, so this affects attention counts
rather than resolved class shares.

Features use three sessions ending t; the forecast origin is close t+1.
Market controls include past returns/volatility through t+1, VIX at t+1,
and trailing volume through t+1. The target uses returns ending t+2 to t+6:

    log_RV5 = log(sqrt(sum_{j=2..6} r[t+j]^2))

All models include mean sentiment. The main baseline additionally has mean
squared, log raw/resolved headline counts, resolved source count,
largest-source share, past five-session RV and return, VIX, and past
20-session log volume. Pooled models add a topic indicator.
Prediction scaling uses training rows only.

## Primary Associations

Effects are per feature SD on log future RV5. Intervals use time-cluster
standard errors and t critical values with G-1 degrees of freedom.

| Scope | Feature | Effect | 95% interval | Nominal p |
|---|---|---:|---|---:|
| Russia-Ukraine | Polarization | 0.002 | [-0.126, 0.129] | 0.980 |
| Russia-Ukraine | Variance | 0.010 | [-0.121, 0.140] | 0.879 |
| Iran-Israel | Polarization | 0.022 | [-0.055, 0.098] | 0.564 |
| Iran-Israel | Variance | 0.039 | [-0.076, 0.154] | 0.489 |
| Pooled topics | Polarization | 0.005 | [-0.072, 0.081] | 0.905 |
| Pooled topics | Variance | 0.017 | [-0.082, 0.116] | 0.723 |

Holm-adjusted p-values for the two pooled primary tests are 1.0.
The four topic-specific tests have BH-adjusted p-values approximately 0.980.

The features still vary after controlling for the baseline: pooled
conditional residual-variance fractions are approximately 71% for
standardized polarization and 52% for standardized ordinal variance.
The absence of an estimated effect is not a rank-deficiency artifact.
Main design ranks are full and standardized condition numbers are 9-14.

The pooled baseline's adjusted R-squared is 0.5392; adding polarization yields
0.5381 and variance 0.5385. AIC/BIC also favor the baseline over these
two added-feature models. The linear-mean diagnostic has a pooled variance
effect 0.041, p=0.422, versus 0.017, p=0.723 with mean squared. The linear
specification does not produce a strong signal here either.

## Temporal Prediction

Training ends before 2022, purging every training target that reaches the
first evaluation information window.

| Scope | Training rows after purge | 2022 test rows | Test dates | Test blocks |
|---|---:|---:|---:|---:|
| Russia-Ukraine | 104 | 125 | 125 | 7 |
| Iran-Israel | 120 | 40 | 40 | 7 |
| Pooled topics | 218 | 165 | 126 | 7 |

Pooled purging uses the earliest evaluation window across topics, so it
retains fewer training rows than the sum of separate models.
Incremental OOS R-squared is 1 minus model SSE divided by baseline SSE.
Negative values mean worse squared prediction error:

| Scope | Polarization | Variance | Within/between components |
|---|---:|---:|---:|
| Russia-Ukraine, 2022 split | -0.067 | -0.164 | -0.163 |
| Iran-Israel, 2022 split | -0.090 | -0.161 | -0.085 |
| Pooled topics, 2022 split | -0.056 | -0.095 | -0.087 |
| Russia-Ukraine, monthly expanding | -0.073 | -0.086 | -0.094 |
| Iran-Israel, monthly expanding | -0.038 | -0.033 | -0.006 |
| Pooled topics, monthly expanding | -0.025 | -0.032 | -0.037 |

Pooled 2022 log-RV RMSE is 0.4311 for the baseline, 0.4431 with polarization,
and 0.4510 with variance. Squared errors rise 5.6% and 9.5%. Paired block
bootstrap intervals for incremental OOS R-squared are [-0.095, 0.005] for
polarization and [-0.154, -0.003] for variance. Only seven evaluation blocks
support these intervals.

The Iran-Israel monthly component model has a small MAE reduction:
0.3332 to 0.3287, while RMSE rises from 0.4200 to 0.4213. This isolated
metric improvement is not a consistent gain across losses or evaluations.
These are development comparisons, not untouched holdouts.

## Within-Session Diversity and Story Transitions

Pooled estimates per component SD on log RV5 are:

- Within-session variance: -0.001, interval [-0.099, 0.097].
- Between-session variance: 0.037, interval [-0.022, 0.097].
- Equality of raw component coefficients: nominal p=0.168,
  BH-adjusted p=0.471.

The equality contrast accounts for different component standard deviations.
No component or equality test survives the declared nine-test correction.
Iran-Israel has a larger positive between-session point estimate (0.071),
but its interval includes zero and adjusted p=0.471. Russia-Ukraine has
small estimates for both components. The small Iran-Israel in-sample fit
improvement from adding both components does not yield a stable forecast gain.

## Sensitivities

All main-outcome sensitivity intervals include zero:

- Equal source weighting with its matching mean and squared mean.
- Eight headlines/four sources: 200 Russia-Ukraine and 68 Iran-Israel cells.
- Six-session thinning: 48 Russia-Ukraine and 49 Iran-Israel cells separately.
- Extra Guardian/NYT composition controls or an unresolved-share control.
- Removing the dominant outlet and rechecking coverage: 215 Russia-Ukraine
  and 116 Iran-Israel cells.
- One-session versus three-session features on matched topic/dates:
  162 Russia-Ukraine and 31 Iran-Israel cells.

The higher-coverage pooled polarization effect is -0.028, interval
[-0.101, 0.046]; source balancing gives 0.009, interval [-0.068, 0.086].
There is no stable positive effect across these views.

Some restricted-sample point estimates are negative; some Iran-Israel
composition-adjusted estimates increase. These diagnostics do not establish
an inverse or newly selected conditional trading rule. Sensitivities assess
associations here, without separately optimized forecast splits.
Lexical candidate flags remain descriptive; potentially different stories
were not automatically collapsed. Exact source/headline deduplication remains.

## Secondary Market States

The same polarization and variance contrasts were tested against next
target-session absolute return, five-session downside semivolatility, and
abnormal log volume. None of the 18 tests across the three scopes has an
adjusted association; all BH-adjusted p-values are approximately 0.982.

The downside log transform retains the existing 1e-8 floor at zero.
Abnormal volume retains the existing target definition relative to the
trailing 20-session log-volume mean ending t; available baseline volume
controls end t+1. The stored Volume series is used as provided.

## Precision and Limits

The pooled polarization interval allows roughly -7% to +8.5% differences
in RV per feature SD. Small effects remain plausible. The cluster-SE
approximation gives an 80%-detection threshold around 0.108 log-RV units
for polarization and 0.139 for variance, under the stated assumptions.

Fixed-design wild time-block simulations approximately reproduce a 5% null
rejection rate for pooled polarization and detect an imposed 0.10 log-RV
effect in about 80% of draws. At 0.05, detection falls to about 33%.
These are conditional residual simulations, not sample-size guarantees.

Russia-Ukraine simulations reject under the null in about 11-12% of draws
despite a nominal 5% test. Its uncertainty calibration is imperfect with
this event composition and small number of blocks. Do not treat its
simulated detection rates as calibrated power estimates or infer strong
evidence of an absent effect from its p-values.

Other limits include deferred local-model validation, narrow early-period
coverage, date-only timestamps, possible unobserved timing mistakes, targeted
topic cleanup, and a delayed forecast origin. News effects absorbed into
market information by close t+1 may not remain predictive over t+2 to t+6.
This design does not test all shorter-lived or descriptive relationships.

## Next Step

Prioritize the already-planned local-model evaluation against the frozen
human reference and better publication-time provenance before expanding
the hypothesis list. Further data should address independent dates,
topic/source coverage and timing quality. Preserve this complete exploratory
result rather than selecting additional labels by coefficient significance.

## Artifacts and Reproduction

Frozen features, protocol, rejected windows, full result tables, predictions,
and figures are under artifacts/local_snapshot_experiments_v1/.
The figure is primary_results.png, with a vector PDF companion.
baseline_diagnostics.json contains the same-sample baseline fit summaries.

    python -m research.sentiment.run_local_snapshot_experiments --prepare-only
    python -m research.sentiment.run_local_snapshot_experiments --evaluate
    python -m research.sentiment.visualize_local_snapshot_results

Use a new --output directory for a fresh analytical run; the runner refuses
to overwrite frozen results. Figure rerendering reads saved results.
Seven focused tests cover forecast timing, training-only scaling, purging,
and measurement decompositions.

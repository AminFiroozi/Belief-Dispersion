# Shape-Outcome Tests v1

Status: exploratory results, 2026-11-26. These tests use the frozen,
outcome-blind atlas and do not establish causality or investor beliefs.

## Question and design

The primary question is whether two-sided polarization adds information about
future market volatility beyond mean sentiment and market/news controls. The
primary feature is `P = 4 * p_negative * p_positive`; the primary outcome is
log five-session realized SPX volatility. Ordinal-score variance is a
pre-specified benchmark. The A-E shares and descriptive shape categories stay
visible in the atlas; only the pre-specified low-dimensional contrasts below
enter this first test suite.

A feature window ending on session `t` is conservatively assumed fully
observable by the close of `t+1`. Outcomes start with the close-to-close
return ending on `t+2`. The five-session volatility target uses returns ending
on `t+2` through `t+6`. Controls include mean sentiment, log headline counts,
resolved source count, prior five-session realized volatility, VIX, prior
five-session return, and prior 20-session log volume. Topic-panel models also
include topic indicators.

OLS standard errors are clustered in contiguous blocks of 20 market sessions,
so nearby feature windows and overlapping outcome horizons remain together.
Benjamini-Hochberg q-values cover the listed coefficient tests across both
scopes. The temporal comparison trains before a six-session embargo around
January 2024 and tests 2024 onward; this period was already examined in the
earlier variance pilot and is not a clean holdout. A sensitivity retains no
more than one feature date per six market sessions.

The sampled-news aggregate is built from the selected 3,000-headline research
sample, not the full news universe. Of 332 eligible aggregate cells, 310 had
complete market controls and outcomes. The accepted-topic panel had 295
eligible cells, 282 complete rows, and 248 distinct market dates. Its rows can
share a date and market outcome across topics.

## Primary result

| Scope | Feature | Standardized effect on log future RV5 | 95% CI | Cluster p | BH q | 2024-25 incremental OOS R-squared |
|---|---|---:|---:|---:|---:|---:|
| Sampled-news aggregate | Polarization | 0.028 | [-0.060, 0.116] | 0.532 | 0.659 | -0.0001 |
| Accepted-topic panel | Polarization | 0.053 | [-0.041, 0.147] | 0.274 | 0.509 | 0.0019 |
| Sampled-news aggregate | Ordinal variance | 0.061 | [-0.032, 0.154] | 0.208 | 0.496 | 0.0015 |
| Accepted-topic panel | Ordinal variance | 0.102 | [-0.001, 0.205] | 0.059 | 0.386 | 0.0236 |

Effects are per one standard deviation of the sentiment feature, conditional
on the baseline controls and mean. The polarization estimates are small,
imprecise, and add essentially no forecast accuracy in the inspected temporal
split. Ordinal variance is more suggestive in the accepted-topic panel, but
its interval includes zero, its adjusted q-value is not significant, and the
forecast gain is from a previously inspected period. The primary hypothesis
is therefore not supported by this run.

## Other tests and sensitivities

- A binary two-sided-shape indicator had a near-zero conditional association
  with future RV5 in both scopes (aggregate standardized effect 0.030, p=0.504;
  topic panel 0.032, p=0.322). It reduced temporal OOS R-squared by 4.0% in
  the aggregate and 0.9% in the topic panel.
- Downside-warning status did not reliably predict future downside
  semivolatility (p=0.663 aggregate; p=0.273 topic panel).
- Ordinal variance had nominal associations with next-session absolute return
  in the topic panel (effect 0.225, p=0.008, q=0.205) and future abnormal
  volume in the aggregate (effect 0.050, p=0.024, q=0.276). Neither survives
  the stated multiple-test adjustment. Polarization had no adjusted secondary
  association.
- Mean sentiment had small, statistically uncertain negative coefficients for
  next-session and five-session returns in both scopes (all adjusted q-values
  at least 0.496). This sample does not provide a clear directional benchmark
  signal either.
- The primary polarization result stays near zero after the exact-story gate
  (effect 0.027, p=0.545 aggregate; 0.053, p=0.271 topic panel), after equal
  source weighting (0.025, p=0.401 aggregate; 0.081, p=0.084 topic panel),
  and under six-session thinning (-0.021, p=0.735 aggregate; 0.170, p=0.135
  topic panel).
- The eight-headline/four-source topic sensitivity reverses direction:
  polarization is negatively associated with future RV5 (standardized effect
  -0.175, 95% CI [-0.285, -0.065], p=0.0036; 137 rows on 130 dates). This is
  one pre-specified coverage sensitivity among several, was not adjusted as
  part of the main test family, and contradicts the near-zero primary estimate.
  It signals sensitivity to coverage/sample composition; it is not evidence
  that disagreement reduces risk.

## Interpretation and next step

The current data do not show a stable, incremental positive relationship
between distributional shape and subsequent market volatility. The earlier
variance pilot looked more encouraging under a looser eligibility gate; this
stricter atlas, time-block uncertainty, and explicit two-sided test weaken
that picture. Some secondary point estimates are suggestive, but none survives
the stated adjustment, and there is no untouched 2024-2025 test set.

Before extending the hypothesis suite, complete the blinded headline and story
review in `SHAPE_ATLAS_AUDIT_V1.md`, investigate why the high-coverage
sensitivity reverses sign, and confirm results with labels that pass human
validation. A prospective or otherwise untouched period is needed for a
confirmatory forecasting claim. Do not describe these regressions as causal.

## Reproduction

```bash
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.evaluate_shape_outcomes
```

The complete model tables and run specification are in
`artifacts/shape_outcome_tests_v1.json`.

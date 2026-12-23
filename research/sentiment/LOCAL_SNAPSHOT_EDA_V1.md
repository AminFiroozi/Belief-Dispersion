# Local Snapshot Exploration v1

Date: 2026-12-13. This explores the existing 15,885 local labels before
designing further market experiments. No market prices, returns, volume,
or volatility were read by the exploration; only the market-session calendar
was used. This is discovery evidence, not a significance test.

The local model's comparison with the frozen human reference is deferred by
the project lead. These findings describe the current ratings, whose
measurement quality remains provisional.

## What Was Examined

- Topic and monthly sentiment composition and unresolved-label counts.
- Source concentration, source balancing, and variance decompositions.
- Matched-mean windows with different distributions.
- Sensitivity of descriptive shape categories to single-headline deletion.
- Dispersion within market sessions versus changes across sessions.
- Snapshot completeness, explicit publication-year conflicts, and lexical
  near-duplicate candidates.

Reproduction:

    python -m research.sentiment.explore_local_snapshot

The script refuses to overwrite an existing output directory. Set --output
to a new directory when repeating. Generated tables, examples, figures and
input hashes are in artifacts/local_snapshot_eda_v1/.

## 1. Same Means Really Can Hide Different Shapes

One illustrative Iran-Israel pair has exactly the same mean and number of
resolved relevant headlines:

| Three-session window ending | Negative B | Neutral C | Positive D | Mean | Headlines | Sources | Polarization |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2021-04-06 | 5 | 0 | 3 | -0.125 | 8 | 7 | 0.9375 |
| 2022-03-30 | 3 | 4 | 1 | -0.125 | 8 | 8 | 0.1875 |

The first contains favorable nuclear-negotiation coverage alongside adverse
coverage of attacks on an Iranian vessel and missile capabilities. The second
combines largely descriptive diplomacy with some adverse conflict coverage.
These are different aspects of a broad continuing topic, consistent with the
adopted coverage-dispersion construct.

This pair was selected for illustration using sentiment only, after screening
windows containing explicit publication-year conflicts. Its selection does not
establish a difference in market outcomes, nor does the screen verify all
publication dates or topic memberships.

An earlier raw illustration, 2020-07-27 versus 2021-04-06, also had identical
means/counts, but the July window includes a headline explicitly marked
Published 2019 under a stored 2020 date. It was excluded from the final
illustrative-pair search. This shows why even compelling examples need
provenance checks.

See artifacts/local_snapshot_eda_v1/matched_mean_shapes.png and .pdf.

## 2. Most Apparent Dispersion Is Not Two Opposing Sides

Of the 5,110 resolved relevant headlines, 85.5% are B or C and only 1.45%
are extreme A/E labels. Among complete eligible Iran-Israel windows, 77.2%
have no positive headline; the corresponding Russia-Ukraine share is 46.3%.

More consequentially, 227 of 437 complete eligible topic cells contain only
B and C. With B=-0.5 and C=0, their mean m and variance V obey:

    V = -m*m - 0.5*m

Thus variance carries no additional information once the mean is known in
those cells. A regression with a linear mean term can mistakenly attribute
a nonlinear mean relationship to variance.

For the near-three-class B/C/D scale, the identities are:

    m = 0.5 * (p_D - p_B)
    V = 0.25 * (p_B + p_D) - m*m
    P = (1 - p_C)^2 - 4*m*m

A/E labels break the latter two identities, but are rare here. Do not treat
mean, all class shares, variance, neutral mass, and polarization as unrelated
features. Baselines must include a nonlinear mean term; feature rank and
remaining variation must be checked before interpreting incremental effects.
Skewness and kurtosis are especially poor first targets with these class
frequencies and window counts.

The within-topic rank correlation between mean and variance is 0.83 for
Iran-Israel and 0.47 for Russia-Ukraine. These are descriptive correlations
over overlapping windows, without significance claims.

## 3. Shape Labels Are Less Stable Than Their Names Suggest

In 129 of 437 complete cells (29.5%), deleting at least one possible single
headline changes the descriptive category. This calculation tests the shape
thresholds, before reapplying the minimum-coverage gate. The average chance
of a category change when deleting one uniformly chosen headline is 14.2%.
Nine of 22 two-sided cells have at least one such category-changing deletion.

Equal source weighting changes the shape category in 60 of 437 cells (13.7%),
although the median continuous polarization change is small for the two
geopolitical topics. Category thresholds can magnify small changes.

Keep categories for visualization and examples. Prefer continuous
polarization, ordinal variance, and explicit class shares for testing.
Deletion is a sensitivity diagnostic, not an estimate of actual label error.

## 4. Topic Coverage Has Different Strengths

| Topic | Complete eligible three-session cells | Median resolved headlines per cell | Median sources | Resolved headlines from top two sources |
|---|---:|---:|---:|---:|
| Russia-Ukraine | 244 | 27.5 | 12 | 38.3% |
| Iran-Israel | 171 | 7 | 7 | 14.3% |
| COVID | 15 | 13 | 3 | 99.4% |

Russia-Ukraine is the best-covered topic for a first experiment.
Iran-Israel is a useful second case, but its distributions are noisier.
COVID has 1,092 resolved headlines overall, yet almost all come from The
Guardian and The New York Times. Removing its dominant outlet leaves only
one of the 15 eligible cells above the original coverage gate. Additional
COVID headlines from the same outlets do not solve the source-diversity gap.

One-session coverage at the same five-headline/three-source gate has 168
Russia-Ukraine, 35 Iran-Israel, three COVID, and one Red Sea-Houthi cells.
These one-session counts precede the full completeness/timing screen.

## 5. Between-Source Variance Does Not Automatically Mean Source Bias

For Iran-Israel, the median complete cell has one resolved headline per
source. Median singleton-headline share is 100%, and the median share of
variance assigned to between-source differences is also 100%.

This decomposition is mechanically expected when every source supplies one
observation: there is no within-source variation to estimate. It is not
evidence that editorial bias explains all disagreement. The corresponding
Russia-Ukraine medians are 41.0% singleton headlines and 58.3% between-source
variance. Source effects require repeated observations and common
topic/time support; they cannot be inferred from this decomposition alone.

## 6. Rolling Dispersion Includes Story Transitions

For Russia-Ukraine windows ending 2021-04-22, 2021-04-23, and 2021-04-27,
between-session shifts in average sentiment account for approximately 59%,
75%, and 71% of total variance. Headlines move from military-buildup warnings
to announcements of a troop pullback. This is consistent with a changing
story across time, alongside coverage differences.

All 22 two-sided rolling cells nevertheless contain some session with both
positive and negative headlines. The transition explanation therefore does
not eliminate within-session heterogeneity. Two rolling cells have no
individual session whose positive and negative shares both exceed 25%;
same-session presence is also a weaker condition than simultaneous reporting.

Almost half the unique headlines (7,722) have date-only metadata. Market-day
grouping cannot establish minute-level simultaneity. Preserve the existing
conservative lag and compare one-session distributions with three-session
within/between-session components.

## 7. Textual Ambiguity Is Distinct From Dispersion

The unresolved U category remains present (814 headlines). Its within-topic
rank correlation with rolling polarization is about -0.03 for Russia-Ukraine
and -0.27 for Iran-Israel. These exploratory values do not establish an
independent uncertainty construct, but show that U frequency is not simply
the same series as two-sided sentiment.

Keep U outside the A-E denominator and retain its rate as a separate
measurement/coverage variable. A U label means that headline information was
insufficient; it is not direct evidence of investor uncertainty.

## 8. Provenance and Topic Membership Need Targeted Hygiene

Only 437 of the 443 initially eligible topic cells have all expected
source/headline entries labeled in the frozen accepted-topic corpus. Three
incomplete Russia-Ukraine windows surround a five-ID gap in June 2022; three
more sit at the unfinished July endpoint.

Twelve headlines have explicit Published YYYY markers inconsistent with the
stored year. Four are resolved/relevant and enter ten complete eligible
cells. These are timing conflicts requiring quarantine or a verified
republication explanation before predictive use. Other date-only or
updated titles can have unobserved timing errors; the marker screen is not
an exhaustive date audit.

Clearly unrelated retrieval results also exist in the accepted topic pool:
for example, a local COVID death in Surat and a flood rescue are assigned
Iran-Israel. Both are excluded from directional distributions by the local
model's irrelevance label, but they reveal that accepted retrieval provenance
does not guarantee membership. Topic breadth should remain consistent with
the adopted framework; retrieval mistakes do not justify requiring every
headline to describe one identical event.

Lexical near-duplicate candidates occur in nine of the 22 two-sided cells.
There are 15 candidate pair appearances across these overlapping windows.
These are flags from the existing string heuristic, not verified syndicated
story clusters or independent errors.

## Consequences for Experiments

1. Begin with Russia-Ukraine and Iran-Israel; keep COVID descriptive until
   source coverage improves.
2. Compare continuous shape features against mean AND mean squared, attention,
   source composition, topic identity, and past market conditions.
3. Distinguish within-session dispersion from shifts across sessions.
4. Report original, source-balanced, higher-coverage, and story-deduplicated
   sensitivities without selecting whichever yields significance.
5. Screen incomplete/timing-conflict windows before outcome analysis.
6. Use chronological, purged evaluation with uncertainty by market-time
   blocks; topic cells sharing a market date are dependent.
7. Keep the existing selected illustrations out of confirmatory case selection.

The proposed execution sequence is in LOCAL_SNAPSHOT_EXPERIMENT_PLAN_V1.md.

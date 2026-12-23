# Outcome-Blind Sentiment Shape Atlas v1

Status: descriptive measurement specification, 2026-11-20. No market outcomes
were inspected to choose these definitions. The earlier variance pilot is
discovery evidence, not a fresh holdout for later shape tests.

## Unit and eligible distribution

The unit is a three-market-session trailing window, either across all **sampled**
headlines or within one accepted broad topic family. A title enters its
publication-date session (or the next session on a non-trading date) and the
following two sessions. This calendar mapping is for descriptive measurement;
prediction still requires a conservative information cutoff.

Within each cell, deduplicate repeated normalized headlines within source.
Keep only usable, market-relevant, resolved A-E labels for the directional
distribution. `I+C` titles contribute to coverage counts but never to the
directional denominator. Relevant `U` titles contribute to unresolved counts
and share, not to `C` or the directional denominator. At least five resolved
relevant headlines from three resolved-relevant sources are needed for a
classifiable cell. Report the eight-headline/four-source and five-exact-story
sensitivity gates. Exact duplicate-group IDs do not yet identify all near-
duplicate wire stories.

## Mathematical definitions

Let `n_j` count resolved relevant headlines labeled `j` for `j in A..E`,
`n = sum_j n_j`, and `p_j = n_j/n` when `n > 0`. The complete five-share
vector is retained. Define:

- Negative mass `q- = p_A + p_B`; neutral mass `q0 = p_C`; positive mass
  `q+ = p_D + p_E`.
- Signed mean `m = -p_A - 0.5*p_B + 0.5*p_D + p_E`.
- Two-sided polarization `P = 4*q-*q+`, in `[0,1]`. This is high only when
  both directional sides are present; it is not the same as entropy.
- Ordinal-score variance `V = sum_j p_j*(s_j-m)^2` for scores
  `(-1,-0.5,0,0.5,1)`. This is a secondary summary because equal numerical
  gaps between ordinal classes are an assumption.
- Source-balanced shares are the arithmetic mean of within-source class
  shares over sources with at least one resolved relevant headline.

The shape label is a **descriptive partition**, not an inference target. In
this fixed order, classify eligible cells as:

1. `negative_consensus` if `q- >= 0.8`.
2. `positive_consensus` if `q+ >= 0.8`.
3. `two_sided` if both `q- >= 0.25` and `q+ >= 0.25`.
4. `downside_warning` if `q- >= 0.2`, `q+ < 0.2`, and `q0 >= 0.5`.
5. `upside_warning` if `q+ >= 0.2`, `q- < 0.2`, and `q0 >= 0.5`.
6. `neutral_consensus` if `q0 >= 0.8`.
7. `other_mixed` otherwise.

Cells below the gate are `insufficient_coverage`. Thresholds are deliberately
simple and will be sensitive to small `n`; the shares and continuous measures
remain the scientific objects. A shape with too few independent windows must
not be promoted into a confirmatory hypothesis because it looks interesting.

## Atlas and subsequent experiments

`build_shape_atlas.py` writes a window table and a manifest using headline
labels, topics, sources, and only the `Date` column of the market calendar.
It does not read SPX, VIX, volume, returns, or future outcomes. The `sampled_news`
scope is not the full 172,000-record news universe.

After reviewing feasibility without outcomes:

1. Compare different shapes within mean, topic, count, source-mix, and prior-
   market-state strata. The key contrast is relevant-neutral consensus versus
   two-sided coverage near the same mean.
2. Lock a small nested prediction comparison: mean plus controls versus mean
   plus one or two feasible distribution measures. Prioritize subsequent
   volatility; assess volume and tail risk only where data and power allow.
3. Separate within-topic distributional structure from between-topic mixture,
   then test source-balanced and exact-story sensitivity.
4. Use precise event timestamps to check whether shape precedes or follows
   market movement. FOMC is a timing benchmark, not an instrument for media
   dispersion.

Future tests need purged chronological folds, uncertainty blocked by market
time/event, predeclared comparisons, substantive negative controls, and an
independent human audit of label and window-level shape. Treat 2024-2025 as
previously inspected discovery data unless a genuinely untouched test set is
obtained. No causal or investor-belief claim follows from this atlas.

## First outcome-blind feasibility read

The frozen v1 atlas has 1,577 rows. The stricter relevant/resolved-source gate
leaves 295 accepted-topic cells and 332 sampled-news cells; the earlier pilot's
less selective gate had 574 and 471 respectively. Accepted-topic counts are
Iran-Israel 144, Russia-Ukraine 106, Red Sea-Houthi 32, and COVID 13. No
Israel-Gaza cell passes this gate.

Among accepted-topic cells, there are 104 negative-consensus, 43 downside-
warning, 23 two-sided, 11 neutral-consensus, five upside-warning, two positive-
consensus, and 107 other-mixed cells. The two-sided cells cover about 15
topic/three-session calendar blocks, and neutral-consensus about eight; these
are descriptive overlap diagnostics, **not** independent sample-size estimates.
That contrast is too sparse to designate as the sole confirmatory test now.
Continuous shares and two-sided mass remain better primary candidates, subject
to the label and story audit. The exact-story sensitivity gate retains 292 of
295 accepted-topic cells, but this does not address semantic near-duplicates.

## Visualization outputs

`visualize_shape_atlas.py` renders an offline, filterable explorer and
three static figure pairs (PNG and vector PDF) from the same frozen atlas. The
geometry plot uses negative share on the horizontal axis and positive share on
the vertical axis; neutral share is the remainder, so the data occupy a
triangle. The count plot shows how many eligible rolling cells support each
regime in each topic. These are descriptive figures, not market-outcome plots.
Figures use fixed regime colors and source data; future paper figures should
reuse those colors and state explicitly when windows overlap.

The explorer also shows an A-E-axis gallery: per-regime dots are median class
shares and thick lines are interquartile ranges, with a selectable observed
example nearest the five-class median. Its topic timeline displays A-E shares
as date-positioned stacked columns; missing windows remain gaps. Because
adjacent three-session windows share headlines, columns are not independent
daily observations. The static gallery is `shape_gallery.png`/`.pdf`.
The selected-window A-E axis now plots each deduplicated resolved relevant
headline as a dot, with a scrollable headline/source list and separate status
for unresolved, irrelevant, and unusable rows. Its membership is reconstructed
using the atlas's source/normalized-headline deduplication and validated
against each eligible cell's resolved count. The timeline defaults to an
active topic/month and also supports yearly or full-history views; blank date
spans mean no eligible labeled window, not zero sentiment.

Generated files are in `research/sentiment/artifacts/shape_atlas_v1_figures/`:
`shape_explorer.html`, `shape_geometry.png`/`.pdf`, and
`shape_counts.png`/`.pdf`, and `shape_gallery.png`/`.pdf`. The blinded follow-up review and the limits of this
visual inspection are documented in `SHAPE_ATLAS_AUDIT_V1.md`.

# Language-First Exploration Round 1

Started 2026-12-23 following the project lead's authorization to test ideas,
retain their history, and continue until a promising result, a directional
question, or a justified stopping decision emerges.

## Status

Complete: three primary probes, one targeted empirical follow-up, and an
analytic packaging counterexample. Four agents performed bounded empirical
work; the parent integrated results and counterchecks. The initial protocol
was written before the probes returned. The corpus and many historical
examples were already inspected; this is exploratory, not an untouched
confirmatory experiment or a literature novelty claim.

## Scope and Order

1. I05: relevant-neutral headlines and hidden offsetting channels.
2. I06: headline distributions versus text-repetition-balanced distributions.
3. I07: bounded trajectory feasibility and future-news prediction.

Independent agents own disjoint scripts, tests, artifacts, and branch reports.
The parent researcher integrates results and performs targeted counterchecks.
No market outcomes, paid APIs, new human ratings, or modifications to the
frozen measurement instrument are authorized by this round's protocol.

## Inputs and Safeguards

Use the existing expanded local snapshot and outcome-free language/EDA
artifacts. Prefer the existing representative headline-text parquet, validate
its provenance, and keep the distinction between unique representatives and
record-level topic-window membership explicit. Existing corpus completeness
and date-conflict screens still apply. Read only the market calendar's Date
column if session alignment is required, never prices or outcomes.

Input hashes and complete reproduction commands belong in each branch's
artifacts/report. Outputs use new versioned directories and refuse overwrite.
Relevant C is not irrelevant C; U is not zero. Agent interpretations are not
additional independent human validation of the local model.

## Tests and Decisions

| Branch | Bounded test | Useful exploratory evidence | Countercheck or stopping rule |
|---|---|---|---|
| I05 | Deterministic relevant-C sample, cue-retrieved examples, directional controls; authored text-grounded readings | Explicit opposing channels distinguish some C from nondirectional C | Inspect conjunction false positives, ambiguity, and added facts. Cue matches alone are not success; absent semantic evidence stops packaging claims. |
| I06 | Exact normalized copies plus conservative time-bounded near-copy clusters; fixed primary threshold and one sensitivity | Distribution meaningfully changes beyond exact metadata repeats, with defensible repeated claims | Inspect largest clusters and false merges; restrict the claim to text similarity if event identity is unsupported. No semantic novelty claims from cosine alone. |
| I07 | Fixed nonoverlapping session bins; completeness and contiguous-support checks; baseline versus lagged-change model | Later news-distribution loss improves beyond current-state and climatology baselines | No overlapping target articles or long-gap stitching. Insufficient data stops model fitting; a negative comparison stops tuning. |

## Result Integration

### Completed Checks

- Eighteen existing language, context, EDA, and market-experiment regression
  tests pass before integration of the new probes.
- Five synthetic packaging tests pass. Under the deliberately simplified
  arithmetic-claim assumption, regrouping unchanged claim scores changes
  between-headline variance, and unequal grouping can change the equal-headline
  mean. Total claim variance is recovered by the usual weighted within/between
  identity. This is an analytic counterexample, not empirical validation of
  additive claim scoring. See [the note](PACKAGING_INVARIANCE_NOTE.md).
- The existing feature parquet was fingerprinted before exploration:
  `5b5f1321253812682e5e4f3b8bdb013ccd7f080e414d38eb32d1e9fefae6527b`.
  It contains 26,475 usable representatives in the three conflict topics,
  including 3,344 relevant C, 6,165 adverse, 617 favorable, 2,200 U, and
  14,149 irrelevant C. These scoped denominators differ from all-topic counts.

### I05: Mixed Content Inside Relevant C

The agent read all 48 selected headlines with the selection/rating key masked:
24 random C, 12 cue-retrieved C, and 12 directional controls. Five C titles
received exploratory domain-level two-channel readings: three random, two
retrieved. The mechanisms include fire/containment, seizure/release, troop
withdrawal/continuing assault plans, opposing regional trends, and a weaker
violence/policy-relaxation boundary case. Excluding that last case leaves four.

This is not a corpus prevalence estimate, a calibrated SPY cancellation count,
or proof the labeler internally averaged channels. Twelve C titles instead
received single-development/same-direction readings; these are not proven SPY
label errors. The contrast cues have many false positives. Generic live-blog
titles do not establish anything about unseen article content.

Disposition: advance a limited measurement question about compound content,
outcome qualifications, and chronology; do not mechanically split or relabel
the corpus. See [hidden cancellation](HIDDEN_CANCELLATION_V1.md) and the
[parent counterchecks](ROUND_1_COUNTERCHECKS.md).

### I06: Conservative Repetition Balancing

Reconstructed original source-by-ID membership exactly matches all 1,412
complete eligible three-topic EDA windows. After the date screen, 1,399 remain:
809 Russia, 450 Iran, 140 Red Sea. Fixed time-bounded complete-link grouping
uses exact normalization, primary word/bigram similarity 0.92 plus content
guards, and the sole stricter 0.96 sensitivity. Grouping does not use ratings.
Each present resolved cluster receives total weight one; mixed original
ratings remain visible and raw exposure shares are retained.

Primary reweighting changes 17/1,399 shape categories, versus 15 for exact
normalization alone and 16 for 0.96. Median absolute mean/polarization changes
are zero in each topic. Mean absolute sentiment shifts are approximately
0.00258 Russia, 0.00177 Iran, and 0.00224 Red Sea. The largest mean shift is
0.0857, so isolated cases still need inspection. The parent inspected twelve
illustrative clusters and six additional deterministically selected nonexact
clusters without printing ratings. Most differences are metadata, punctuation,
or truncation. No semantic-paraphrase recall or precision estimate is claimed.

Disposition: retain as a robustness check; do not expand lexical thresholds to
force a stronger result. This narrow probe does not test all information
repetition or show that stories are independent. Population-audit supplements
separate unusable-filter differences from resolved-ID/source differences.
The extended review found a Part I/Part II false merge outside the resolved
population. It remains documented in the frozen output; high lexical
similarity is not verified claim identity. See [news echo](NEWS_ECHO_V1.md).

### I07: Fixed News-Trajectory Forecast

There are 70 training and 196 evaluation topic-bin triplets after chronology,
completeness, coverage, and repeated-ID/text purges. Bins are fixed disjoint
three-session blocks, not overlapping rolling targets. The target is six
A-E/U shares among usable relevant representatives, not narrative truth or a
market outcome. U remains a separate category.

Adding previous-bin changes worsens loss from 0.01190902 to 0.01200249, about
0.78%, relative to the trained current-state/coverage/topic baseline. The
stricter coverage run has only 41 training rows and stops at its fixed support
gate. A post-result descriptive 17-calendar-block check spans both improvement
and deterioration. Do not reinterpret a small Russia-only secondary advantage
as the pooled finding. Historical current-state matching also shows that
numeric trends need not describe escalation or de-escalation in the text.

The original example-selector treated U as zero in a signed diagnostic. This
did not enter forecasts or losses. The versioned `example_review_v2` overlay
instead conditions signed means on resolved A-E, skips all-U comparisons,
and verifies that v1 predictions remain unchanged.

Disposition: stop expansion of this forecast specification. The broader
interpretive trajectory question remains open. See
[narrative trajectories](NARRATIVE_TRAJECTORIES_V1.md).

### Targeted Follow-up Authorized Within This Round

The parent read the masked 48-headline packet before the returned semantic
annotations. Four anchors were chosen by their text, not their labels, to
search for natural bundled-versus-separate coverage within 72 stored hours:
troop withdrawal/Rafah plans, declining proxy attacks/Red Sea escalation,
warships targeted/no harm, and seizure/release of drones. The first two may
describe distinct developments; the latter two qualify an outcome or sequence.
This is a purposive correspondence search, not a random prevalence sample or
a causal packaging experiment. The follow-up retains failures to match both
components of the same episode.

Actual result: 42 candidate titles were read and correspondence judgments
frozen before revealing labels. There is one provisional seizure/release
focus pair, whose labels are B/C against a C bundled anchor. The release title
still mentions seizure and adds intervention; the seizure title already says
briefly. No information-identical disjoint split is established. Four probable
warship-episode matches have B/B/B/C labels against the C anchor, but none
explicitly states the anchor's complete no-harm fact. The two remaining
anchors have no complete counterpart pair within the fixed search.

There are zero strict splits and no matched B/D pair. Do not equate these
results with the synthetic averaging counterexample. Parent source checks
support chronology in the drone episode and distinguish attack/interception
reporting from an explicit no-harm statement; they did not change the frozen
headline judgments or ratings. See [natural counterparts](PACKAGING_PAIRS_V1.md)
and [separate parent checks](ROUND_1_COUNTERCHECKS.md).

## Closing Decision

Stop this round at a concrete measurement lead, not a financial discovery.
Relevant C can accompany different kinds of information, and compatible
same-episode titles can receive B/C labels without any opposing factual
beliefs. It remains unknown how much is justified information difference,
linguistic framing, or labeler instability. This is worth a controlled
fact-preserving benchmark; it is not evidence that aggregation caused the
observed label differences or that neutral titles hide equal economic forces.

The recommended next bounded study separates three manipulations: unchanged
propositions with different emphasis; explicit outcome information added or
removed (a real information change); and the same propositions bundled or
split. Ordinary paraphrases and metadata-only variants are controls. Preserve
the SPY target and old labels; any new native-escalation target requires a
separate measurement decision. No new corpus-wide labeling or large human
audit is triggered by this recommendation.

I06 remains a sensitivity view, not a validated information-novelty estimator.
I07's fixed change-feature forecast is stopped, not tuned further. Topic
weights, source fingerprints, and cross-topic transmission remain queued;
this round supplies no evidence establishing or rejecting them.

## Verification

The focused combined suite passes 88 unit/integration tests across the five
new probes and the existing language, context, EDA, and market-experiment
checks. All four agents completed. Parent fingerprints confirm the saved
local labels, frozen 120-row human reference, prior market results, and source
feature parquet are unchanged. Existing upstream input manifests also pass.
Tracked planning/README edits pass their scoped whitespace check; an unrelated
pre-existing CRLF rater CSV causes a whole-worktree whitespace warning and was
not modified. No paid API call or new market-outcome experiment ran.

```bash
/home/hamid/.pyenv/versions/fnlp/bin/python -m unittest research.sentiment.test_packaging_invariance research.sentiment.test_hidden_cancellation research.sentiment.test_news_echo research.sentiment.test_narrative_trajectories research.sentiment.test_packaging_pairs research.sentiment.test_news_language research.sentiment.test_context_casebook research.sentiment.test_local_snapshot_eda research.sentiment.test_local_snapshot_experiments
```

Branch reports contain reproduction commands, selection rules, original IDs,
authored readings, counterexamples, and versioned artifact hashes. Reproduction
must use new output directories rather than overwrite existing runs.

## Journey

The ongoing [idea ledger](../RESEARCH_JOURNEY.md) records origins, previous
negative findings, and why branches are advanced, queued, or terminated.

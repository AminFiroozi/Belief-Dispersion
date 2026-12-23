# Narrative Trajectories v1

Date: 2026-12-23. Status: bounded exploratory development evidence; model step stopped.

## Decision

Previous-bin changes did not improve the primary forecast of the next news-label
distribution. Six-share MSE was **0.01200249** with changes versus **0.01190902**
for the fitted current-distribution baseline: difference **+0.00009346**, or
**0.78% worse**. This is not a forecast of markets or independently measured
narrative states. No horizon, penalty, split, or topic search followed the result.

## Inputs and Completeness

The existing language exploration and snapshot review were read before coding.
The supplied feature SHA-256 was verified:
`5b5f1321253812682e5e4f3b8bdb013ccd7f080e414d38eb32d1e9fefae6527b`.
All 26,475 feature representatives were reconstructed against the frozen corpus
and labels, checking IDs, headlines, source, UTC date, topic, and rating fields.
There are 10,126 relevant resolved A-E representatives and 2,200 relevant U
representatives, not 13,782 resolved observations from all topics. E is absent
in these three topics. Irrelevant C is never substantive neutral target mass.

Input hashes agree with the snapshot, EDA, and news-language manifests where
available, including labels, corpus, calendar, atlas, and window diagnostics.
Own input/configuration/output hashes are saved. The market panel is read with
`usecols=["Date"]` only; hashing file bytes checks identity, not market outcomes.
No APIs, downloads, reference edits, raw-label edits, or market experiments ran.

Completeness is not inferred from the feature parquet. Every `auto_accept`
corpus record in these topics is mapped to a bin, deduplicated by
`(topic, bin, source, duplicate_group_id)`, consistently with the EDA's
source-ID membership convention. Every expected ID must have a frozen label,
including unusable and irrelevant IDs. `expected_membership.parquet` and
`bins.parquet` expose the membership, saved counts, and missing IDs. This is
complete frozen-corpus labeling, not complete real-world news coverage.

The forecast distribution is a separate **representative-level** measurement:
one feature row per sample ID. Raw record counts are not used as target counts,
and the EDA's rolling eligibility flags are not reused as bin eligibility.
Bins with any explicit publication-year conflict are quarantined. Completeness
is checked before excluding unusable/irrelevant observations from the target.

## Fixed Design

- Calendar sessions are grouped once in nonoverlapping blocks of three, anchored
  at 2020-05-01. UTC publication dates map to the same or next calendar session;
  there is no market-close timing claim. The 1,256-date calendar supplies 418
  full bins; the final two-session fragment is not used.
- Eligible bins require complete labeling, at least five usable relevant A-E/U
  representatives from three stored sources, no year flag, and an end no later
  than the observed snapshot boundary. Missing/sparse bins remain missing,
  never C. This gate includes U and is not the EDA's five-resolved-headline gate.
- A forecast uses exactly bins `t-1,t` and targets `t+1`. All three must pass;
  no eligible-bin compression or gap skipping is allowed. A nine-session
  footprint longer than 21 calendar days is rejected.
- The nominal 2023-01-01 split moves to the first intact bin beginning afterward:
  bin 225, 2023-01-05 through 2023-01-09. Train targets precede that bin;
  evaluation histories begin at or after it. The two boundary-crossing origin
  bins are purged; only one eligible triplet actually intersects this boundary.
- Train triplets sharing any expected ID or normalized representative title with
  evaluation footprints are additionally removed. This is retrospective identity
  hygiene, not a deployable online availability simulation. No train/evaluation
  calendar date, sample ID, or normalized representative title remains shared.
- Baseline: six current shares, fixed topic indicators, log relevant count,
  log relevant source count, and irrelevant fraction among usable representatives.
  Augmentation adds only the six current-minus-previous share changes.
  Both use train-only StandardScaler, intercept, ridge alpha 10, and the same
  Euclidean simplex projection. No text components or model rationales enter.
- Primary loss is the equally weighted topic-bin average of mean squared errors
  over six next-bin A-E/U shares. It is not headline-level Brier loss or returns.
  U is a separate class, not neutral, a signed score, or validated uncertainty.
- Pooled feasibility was fixed at 60 train/30 evaluation rows and 40/20 distinct
  origin bins. Separate topic fits require 30/20 rows. The sole coverage
  sensitivity requires eight relevant representatives and four sources, with
  everything else unchanged. Support rules were set before the run.

## Actual Support

Within the 386 full bins ending by 2024-12-05:

| Topic | Nonempty | Complete | Incomplete | Primary eligible | Train triplets | Evaluation triplets |
|---|---:|---:|---:|---:|---:|---:|
| Russia-Ukraine | 386 | 372 | 14 | 271 | 45 | 117 |
| Iran-Israel | 386 | 375 | 11 | 193 | 25 | 56 |
| Red Sea-Houthi | 226 | 226 | 0 | 48 | 0 | 23 |

Primary support is **70 train rows across 63 origins** and **196 evaluation rows
across 126 origins**. Training origins span 2020-12-02 to 2022-11-23; evaluation
origins span 2023-01-23 to 2024-11-21. The fitted Russia training sample ends
earlier, at origin 2022-04-29. Targets and histories within each partition still
share bins across neighboring forecasts; 196 is not an independent sample size.

The expected-ID purge removes 59 additional train triplets (58 Russia, one
Iran). Five repeated IDs cause this; the recurring Guardian weekly-roundup ID
`DUP-84e29fa98065096f` intersects 53 removed triplets. Four of the five IDs have
unusable labels and do not enter the target. Thus this strict membership-level
purge has a substantial support cost; it is retained, not relaxed after results.

The stricter sensitivity has **41 train/176 evaluation** rows (40/124 origins)
and stops before fitting because 41 is below 60. Its topic counts are Russia
38/117, Iran 3/42, Red Sea 0/17. No sensitivity result was fabricated. Iran and
Red Sea also lack the primary topic-specific training support. Red Sea's pooled
evaluation is transfer to a topic with no training rows, not a trained Red Sea
forecast; its topic climatology falls back to the pooled training mean.

## Forecast Results

| Fixed predictor | Six-share MSE |
|---|---:|
| Training target climatology / intercept | 0.01351014 |
| Training topic target climatology | 0.01276267 |
| Current-share persistence | 0.01911288 |
| 50% persistence + 50% training topic climatology | 0.01258870 |
| **Fitted current distribution + controls** | **0.01190902** |
| Same model + previous-bin share changes | 0.01200249 |

Shrinkage alone recovers much of persistence's loss. Beating persistence is
therefore not evidence for trajectory information. The declared incremental
comparison is against the fitted current-distribution baseline, and it fails.

For transparency, pooled-model current/change MSE is 0.01113639/0.01104609 for
Russia, 0.01418065/0.01427752 for Iran, and 0.01030850/0.01132839 for Red Sea.
The separate Russia-only fit is 0.01188960/0.01164683. These small secondary
differences do not rescue the pooled comparison. Changes are also slightly
worse in both evaluation years, separately: 2023 and 2024.

A post-result descriptive check groups origins into fixed 10-bin calendar
blocks (30 sessions), retaining all topics together, and resamples the 17
nonempty blocks 10,000 times with seed 20261223. The paired change-minus-current
loss interval is **[-0.00052525, +0.00056995]**; changes are worse in 11 blocks
and better in six. This spans zero and is not confirmatory inference: blocks
are few, selected, and may remain dependent. No alternate block lengths were
searched. The failed incremental comparison is preserved, not claimed conclusive.

## Reading the Actual Histories

Corrected examples are in `example_review_v2/historical_examples.json`, with
all relevant headlines, dates, sources, IDs, and six-class shares for each
previous/current/next bin. Selection uses training histories only: same topic,
current-share L1 distance at most .20, disjoint three-bin footprints, opposite
resolved-conditional A-E mean changes of at least .05. It retrieves 30 Russia
pairs, two Iran pairs, and zero Red Sea pairs, then takes the closest current
match per topic. These are illustrative retrieval candidates, not validated
semantic mechanisms or prevalence estimates. No synthetic reversed histories
are scored as forecasts.

**Iran: identical current distribution, different histories and futures.**
Both selected current bins have two B and three C headlines, no U, mean -.20.
The 2022-02-03 to 02-07 bin follows intercepted-missile/visit reporting and an
attack drill; its resolved-conditional mean changes from 0 to -.20. The current
headlines include "Israel begins 'campaign against Iran'" (TV7, February 3,
`DUP-d89b3bfb4e2a068f`) alongside defense agreements and leader discussions.
The next bin, February 8-10, has 12 B items, predominantly a newly unveiled
Iranian missile's claimed range, plus a reported Israeli strike in Syria.

The 2022-09-06 to 09-08 bin instead follows Syria-airport attacks and refueling
tankers; its resolved mean improves from -.3333 to -.20. Its current coverage
includes a military warning and another airport attack, alongside civil-defense
readiness and regional analysis. The next bin, September 9-13, is B=5, C=2,
U=3, with drone/missile claims and stalled nuclear talks. The resolved mean
falls to -.3571, not continued improvement. Opposite past changes do not make
the future text an automatic continuation or reversal of a latent state.
Both current denominators are only five; one headline changes a share by .20.

**Russia: near-matched shares do not imply matched developments.**
The October 26-28, 2021 bin (B=4,C=1,U=1) has a resolved mean improvement of
.10. Headlines nevertheless concern first combat use of Turkish-made drones,
Russian warnings, and a denied missile threat. The next bin mixes more drone
reporting, military-buildup reports, and denials. Calling the numerical rise
"de-escalation" would not follow from these titles.

January 12-14, 2022 has nearby shares (B=18,C=5,D=1,U=5), but the resolved mean
has fallen by .1161 after inconclusive talks. The current text includes NATO's
conflict warning, a cyberattack, and alleged invasion preparations. The next
bin includes both troop movements and renewed diplomatic efforts; B share
falls to 19/46 while C and D increase. It also contains a same-title NYT
metadata pair under separate IDs. Distribution changes mix events, coverage
composition, and label/metadata artifacts. The initial superseded Iran example
also exposed a March 21 title marker under a stored March 3 date; an explicit
year-only quarantine cannot establish full timestamp validity.

These readings use headline wording and stored chronology, not model rationales
as independent evidence. They establish neither correct SPY implications nor
investor beliefs. The selected source/topic corpus is not general news. Target
evaluation is conditional on future bins satisfying retrospective completeness
and coverage gates; it does not forecast whether sufficient news will arrive.

## Correction and Reproduction

The first-run example selector used an auxiliary scalar with U assigned zero.
That scalar must **not** be read as sentiment direction. The initial artifacts
are immutable; the corrected `example_review_v2/` overlay supersedes those
examples only. Its resolved mean is `sum(score_AE * share_AE) / (1 - share_U)`;
all-U bins have no such mean and are skipped. The six-share model, inputs,
predictions, comparison, and first-run metrics are unchanged. Source/test hashes
in the overlay record the later example correction separately from v1 hashes.

```bash
P=/home/hamid/.pyenv/versions/fnlp/bin/python
$P -m unittest research.sentiment.test_narrative_trajectories -v
$P -m unittest research.sentiment.test_narrative_trajectories research.sentiment.test_news_language -v
$P -m research.sentiment.probe_narrative_trajectories --output /tmp/trajectory_reproduction_fresh
$P -m research.sentiment.probe_narrative_trajectories \
  --review-existing research/sentiment/artifacts/narrative_trajectories_v1 \
  --output /tmp/trajectory_review_fresh
```

Both output paths must be absent; existing versions are refused, not overwritten.
Reproduction with corrected source retains forecast metrics but produces the
corrected example selector. Fourteen focused tests pass: bin/date mapping,
missing membership, coverage, year/boundary screens, adjacent-bin enforcement,
long-gap rejection, disjoint split identities/dates, identity purge, no target
lookahead, train-only scaling, constant/absent classes, simplex projection,
sparse support, overwrite refusal, U/C resolved-mean handling, and block grouping.
An artifact audit recomputed all 1,254 bin gates, checked every triplet's
membership/lags/target, verified actual publication-date separation, and exactly
reproduced both frozen predictions and losses with the unchanged specification.
The focused and existing news-language suites together pass 21 tests. An actual
second invocation at the existing output path is also rejected before writing.
Checks and current source hashes are in `example_review_v2/verification.json`.

Owned changes only: `probe_narrative_trajectories.py`,
`test_narrative_trajectories.py`, this report, and
`artifacts/narrative_trajectories_v1/`. Shared plans, README, journey records,
raw data, references, and earlier experiments remain untouched by this task.
No subagent execution interface was available; implementation and the separate
local artifact audit were performed in this session, not independent reviews.

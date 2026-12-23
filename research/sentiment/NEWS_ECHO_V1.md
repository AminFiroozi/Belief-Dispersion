# News Echo v1: Near-Copy Reweighting Sensitivity

Date: 2026-12-23. Status: outcome-free descriptive first pass.

## Result

Near-copy reweighting changes relatively few frozen distributional categories
in this selected three-conflict sample. Of 1,399 date-screened, complete
eligible EDA v2 windows, 17 (1.22%) change category under the predeclared
primary view, versus 15 (1.07%) under exact-only weighting and 16 (1.14%)
under the stricter sensitivity. This is a limited robustness result, not
discovery of unique information, a causal media effect, or a general rejection
of the information-versus-echo research question.

Original labels, exposure distributions, data, references, and earlier market
results remain unchanged. No APIs, downloads, market-outcome experiments, or
model-rationale validation were used.

## Population and Membership

The pinned feature parquet hash is
`5b5f1321253812682e5e4f3b8bdb013ccd7f080e414d38eb32d1e9fefae6527b`.
It contains 26,475 usable, representative headlines, including irrelevant C
and unresolved U. The resolved relevant A-E denominator is 10,126:
Russia-Ukraine 6,590; Iran-Israel 2,673; Red Sea-Houthi 863. The snapshot's
13,782 resolved labels include other topics and are not this denominator.

Representatives are not the full source-record universe. Their IDs link to
26,690 corpus records across all routes, 215 more than the feature rows;
111 have a different source, 153 a different stored timestamp, and 24 a
different topic from the representative. These are metadata differences,
not proven errors. Some titles also differ within an existing duplicate ID.

The comparison therefore reconstructs the original auto-accepted source-by-
duplicate-ID membership, maps each record's own stored date to the same next
calendar session, expands three sessions, and applies the EDA's original
record ordering/deduplication. Expected membership is independently rebuilt
from the corpus, including not-yet-labeled IDs for the completeness check.
Every one of 1,412 complete eligible windows matches frozen EDA counts,
resolved sources, all A-E counts/shares, mean, polarization, and category.
Excluding the existing resolved-representative year flags leaves 809
Russia-Ukraine, 450 Iran-Israel, and 140 Red Sea-Houthi windows. The snapshot's
1,451 complete windows include other topics; that is a different denominator.

**Population clarification:** the initial audit's 1,174 windows with differing
ID membership compare *all* EDA members with *usable*, year-screened feature
representatives. This must not be interpreted as 1,174 date/source errors.
The separate, reproducible population overlay finds:

| Population comparison, all 1,412 windows | Different ID sets | Different source-by-ID sets |
|---|---:|---:|
| All EDA members vs usable feature representatives | 1,174 | 1,193 |
| Usable members vs usable feature representatives | 153 | 300 |
| Resolved relevant A-E only on both sides | 85 | 170 |

There are 98 windows with more resolved source members than distinct resolved
IDs. Of 7,232 window-member appearances whose IDs are absent from the feature
table, 7,206 are unusable; the other 26 are usable but outside that feature
population. Window appearances overlap and are not unique headlines. The
overlay also conditions metadata differences on IDs actually present in the
feature table, avoiding missing-value comparisons being counted as differences.

## Frozen Method

Before seeing effects, the primary cosine threshold was fixed at 0.92 and
the sole sensitivity at 0.96. An exact-only view uses HTML unescaping, NFKC,
case folding, whitespace collapse, and removal of `(Published YYYY)` metadata;
punctuation is not otherwise removed. All views require one topic and a
maximum cluster time diameter of 72 **stored** hours, including exact copies.
Thus the 174 bounded exact representative clusters differ legitimately from
the previous exploration's 189 exact groups without that time bound.

Near-copy similarity uses per-topic, local-library word unigram/bigram TF-IDF,
sublinear term frequency, and no stop-word removal. Nonexact pairs additionally
require at least six tokens each, four shared non-stop words, token-set Jaccard
at least 0.8, identical digit-number multisets, and identical negation-word
sets. These are retrieval safeguards, not validated semantic mechanisms.

The grouping interface receives only node ID, headline, topic, and stored
timestamp. It never receives source, sentiment, relevance, confidence,
rationales, or outcomes. All saved auto-accepted records in the three topics
are grouped, including unusable/I/U records, then original ratings are attached
for analysis. A separate grouping of the supplied feature representatives is
retained for comparison. Record grouping has 29,624 nodes, including 10,221
resolved record rows; these are neither unique representative labels nor a
pooled window-exposure denominator.

Sparse one-day-by-four-day products retrieve candidates; exact time filtering
then enforces 72 hours. The largest actual product is only 89 by 199 for
records and 85 by 189 for representatives, never dense all-corpus NxN.
Chronological greedy grouping uses timestamp/ID tie-breaking, checks every
new member against every existing member, and limits the full time diameter.
It does not merge connected components transitively. Deterministic greedy
partitions need not be optimal or nested across thresholds.

For each fixed window, raw and weighted metrics use exactly the same resolved,
usable, relevant A-E source members. A cluster with k such members **in that
window** gives each weight 1/k; every present resolved cluster contributes
total weight one. I/U/unusable members never dilute that denominator. Mixed
resolved labels are retained equally, never replaced by a majority label or
one representative. The original exposure-based gate is not reapplied to the
weighted view. This is a weighting counterfactual, not a revised sample.

Scores remain A=-1, B=-0.5, C=0, D=0.5, E=1; polarization is
`4 * (p_A + p_B) * (p_D + p_E)`. These are frozen model-implied SPY directions,
not emotional tone, investor beliefs, or independently validated truth.

## Actual Counts and Changes

Repeated candidate clusters include exact groups; the nonexact column counts
clusters containing more than one normalized wording. None counts events.

| Node population | View | Repeated candidate clusters | Members in those clusters | Nonexact near-copy clusters |
|---|---|---:|---:|---:|
| Usable representatives | Exact | 174 | 348 | 0 |
| Usable representatives | Primary 0.92 | 198 | 397 | 25 |
| Usable representatives | Sensitivity 0.96 | 178 | 356 | 4 |
| Saved source records | Exact | 337 | 679 | 0 |
| Saved source records | Primary 0.92 | 380 | 768 | 46 |
| Saved source records | Sensitivity 0.96 | 359 | 725 | 24 |

Primary changes on date-screened, complete eligible windows:

| Topic | Windows | Any cluster downweighting | Category switches | Mean absolute mean change | Mean absolute polarization change |
|---|---:|---:|---:|---:|---:|
| Russia-Ukraine | 809 | 209 | 15 | 0.002577 | 0.001382 |
| Iran-Israel | 450 | 44 | 2 | 0.001767 | 0.001149 |
| Red Sea-Houthi | 140 | 26 | 0 | 0.002236 | 0.000598 |

Across all 1,399 windows, mean absolute mean change is 0.002282 for primary,
0.002080 for exact, and 0.002193 for sensitivity. Corresponding polarization
changes are 0.001229, 0.001203, and 0.001217. Median absolute changes in mean,
polarization, and each A-E share are zero in each topic/view.

The largest primary mean change is 0.085714, and the largest polarization
change 0.079731; both also occur under exact weighting. Maximum absolute
primary A/B/C/D/E share changes are 6.19/17.14/17.14/6.67/0 percentage points.
The unscreened 1,412-window appendix has the same 15/17/16 category-switch
counts for exact/primary/sensitivity. No thresholds were changed after review.

Iran-Israel ending 2022-06-29 illustrates the largest mean effect: seven
resolved source members, B=4/C=3, become five equally weighted clusters,
B=2/C=3. Mean moves from -0.285714 to -0.2; polarization stays zero. One
repeated title appears under AEI and Foreign Policy; another is a tagged/plain
NYT pair about Israeli spies. The following windows overlap this coverage,
so these are not independent replications of an effect.

Russia-Ukraine ending 2022-01-25 illustrates the largest polarization effect:
27 members become 26 clusters, and polarization moves from 0.417010 to
0.337278. The favorable NYT title "U.S. and Russia Take More Measured Stance
in Ukraine Talks" appears with and without a Published suffix. The descriptive
category stays unchanged. These illustrations are chiefly exact-copy effects.

## Candidate Inspection

`candidate_packet.json` contains 12 clusters: four largest, two source-diverse
per topic, and four uniformly selected without replacement from all 380
primary repeated record clusters using seed **20261223**; selections overlap.
Largest-shift windows/members are separate packets. The random four are
illustrative too; neither this packet nor targeted examples estimate precision.
The parent independently inspected the 12 and a deterministic six nonexact
groups; that is an additional reading, not independent sentiment validation.

All 12 packet clusters were read directly, without model rationales:

| Cluster suffix | Selection/reading |
|---|---|
| 03249eb05254941a8bb4 | Diverse: identical Palestinian-rally title at two sources; I+C |
| 126f8c4f4cacbfddb820 | Diverse: Houthis/three ships; apostrophe variation; B |
| 1b4510e408fc222a9da0 | Diverse: identical Iran execution title; I+C |
| 1eeb88ebf79e1a052dcb | Largest/diverse: USSR-collapse title, apostrophe variants; unusable |
| 537b9ba8550a7e835bd2 | Diverse: Iran warship title, case variation, 24 stored hours; B |
| 7198b2746ca6d505ab95 | Largest: sailors title, Published suffix/"the war" variant; I+C |
| 87f27ba80a46d834c591 | Random: NYT civilian-ship strike title, Published suffix; B |
| 886e3a79866eb65de6cc | Largest/diverse: identical martial-law title at three sources; B |
| a7feecebdd31a1e608b8 | Largest: identical sea-drone title at three sources; I+C |
| c11b3be344de28f4b854 | Random: identical Iran missile/spy-base title, 24 stored hours; B |
| d4616dc76cf731595a91 | Random: identical Trump/Biden-call title at two sources; I+C |
| ee0edbe0a53a1b3a6739 | Random: NYT intercepted-calls title, Published suffix; relevant C |

The table omits the `COPY-` prefix; full cluster IDs and all
original record/sample IDs are in the packets. No syndication relationship,
truth value, or article identity is established merely from source/title overlap.

The 46 nonexact groups were also inspected as text candidates; all are saved
in `nonexact_candidate_packet.json`. A concrete merge error is
`COPY-292f544cbae9b32fad47`: "Catherine the Little and Crimean Puppets ... Part I"
and "... Part II" are separate installments merged by lexical similarity.
Both are I+C and do not enter resolved metrics, but the error remains in the
frozen output. Digit safeguards miss Roman numerals. No post-review fix or
threshold tuning was applied to improve the result.

Conversely, the digit guard rejects a West Point Part 1/Part 2 pair with cosine
0.9233; token overlap rejects HRW Russia/Ukraine country reports despite cosine
0.9709. A NYT Ukrainian-police/drone title with and without "Video:" groups I+C
and R+B; only the resolved B enters weights. A Guardian Serb-recruitment pair
groups relevant C and irrelevant C. These demonstrate scope and label-boundary
issues, not misinformation or validated distinct developments.

## Limits and Decision

Keep the original exposure distribution as primary and this conservative
near-copy view as sensitivity. The few additional changes beyond exact
weighting provide little incremental distinction in this first pass. High
lexical thresholds miss paraphrases, differently framed reports, and semantic
updates; template/number/negation safeguards are incomplete. Even perfect text
deduplication would not identify independent information or count developments.

Sources/topics were selected, not sampled from general news. Saved labels and
stored dates are unvalidated, coarse timestamps do not establish simultaneity,
three-session windows overlap, and pooled summaries are not independent tests.
Repeated accurate reporting is not automatically noise or misinformation.
Equal-cluster weighting changes the estimand, not necessarily its correctness.
This branch supports modest distributional robustness to obvious repetition,
not a causal explanation, semantic-mechanism validation, or broad null finding.

## Reproduction and Verification

Run from the repository root with the supplied environment:

```bash
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.probe_news_echo
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.artifacts.news_echo_v1.audit_population
/home/hamid/.pyenv/versions/fnlp/bin/python -m unittest research.sentiment.test_news_echo research.sentiment.test_news_language research.sentiment.test_local_snapshot_eda -v
```

Both generators refuse to overwrite existing outputs. For a fresh main run,
set `--output` to a new directory; the population overlay is deliberately
tied to the preserved v1 artifacts. Existing manifests' label, corpus,
calendar, atlas, EDA, and exploration-code hashes were checked, and feature
metadata/labels/session mapping were reconciled before analysis.

All **26 tests passed**, including 15 echo tests. They cover exact copies,
unrelated generic overlap, numeric/negation safeguards, deterministic grouping,
temporal/similarity bridging, all realized cluster pairs, mixed-label weights,
no I/U dilution, window-local totals, raw-share reconstruction, hashes, and
overwrite refusal. The integration tests were extended after the first run;
the initial summary retains its then-current test-file hash, while final
test/report hashes are recorded separately in `verification.json`. Immutable
analysis-code, data, and first-run artifact hashes still match.

Assigned changes: `probe_news_echo.py`, `test_news_echo.py`, this report, and
`artifacts/news_echo_v1/`. Main outputs include original members, weights,
representative/record clusters, per-window comparisons, review packets,
configuration, input hashes, library versions, membership audits, and manifests.
The population/review overlay adds its own script and manifest without
overwriting the first-run artifacts. Shared planning, README, and journey
files were not edited.

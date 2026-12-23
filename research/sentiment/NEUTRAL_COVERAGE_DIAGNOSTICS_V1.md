# Neutral Coverage Diagnostics v1

Date: 2026-12-23. Status: bounded, outcome-free descriptive audit.

## Result and Scope

Strict relevant-neutral coverage is sparse and often near the coverage gate.
There are **26 / 1,399 windows (1.86%)** with original exposure `q_C >= .8`:
11 Iran-Israel, 15 Russia-Ukraine, and zero Red Sea-Houthi. Only nine survive
the eight-resolved-headline/four-resolved-source support requirement. Adding
irrelevant C would instead make 393 windows appear strict in the **same**
1,399-window universe. That increase is a denominator artifact, not new
evidence of substantive neutrality.

The primary universe selects `view == exact` and `year_screened == True`
from the preserved News Echo comparison table. Each window is counted once;
its original unweighted source-member exposure shares remain primary.
Membership is complete against the frozen expected corpus and meets the
original five-resolved-relevant-headline/three-resolved-source gate. The
three topics have 450, 809, and 140 eligible windows respectively. There is
no extension to incomplete windows or other topics, and no threshold search.

Here, "strict" means the numerical `q_C >= .8` criterion, not the atlas's
`neutral_consensus` name. The original ordered atlas partition calls 18 of
these windows `neutral_consensus` and eight `downside_warning` at the
negative-mass boundary. These original names and all original labels remain
unchanged. A-E are frozen model-implied **SPY directions**, not emotional
tone, investor beliefs, or independently validated truth. Relevant U is
unresolved, never zero; irrelevant I+C is reported separately.

## Census and Support

Counts below are overlapping rolling-window coverage, not independent samples.
Headline and source medians use resolved relevant A-E members only. Source
means the stored source string, not an independently established publisher.

| Topic | Full windows | Strict windows | Median headlines, full / strict | Median sources, full / strict | H8/S4, full / strict |
|---|---:|---:|---:|---:|---:|
| Iran-Israel | 450 | 11 | 9 / 6 | 8 / 5 | 275 / 2 |
| Russia-Ukraine | 809 | 15 | 21 / 7 | 12 / 6 | 756 / 7 |
| Red Sea-Houthi | 140 | 0 | 10.5 / n/a | 10 / n/a | 92 / 0 |
| All | 1,399 | 26 | 16 / 7 | 10 / 6 | 1,123 / 9 |

The strict windows have 5-21 resolved headlines and 4-13 resolved sources;
nine have exactly five resolved headlines. Their 26 distinct ending dates
span 2021-05-20 to 2024-08-26. Counts by ending year are 12 in 2021, two in
2022, eight in 2023, and four in 2024; none is in 2020. These are selected
historical periods, not fresh holdouts.

| Median within-window fraction | Full baseline | Strict |
|---|---:|---:|
| Irrelevant I+C / all saved members | 43.75% | 53.11% |
| Relevant U / (resolved relevant A-E + relevant U) | 15.38% | 21.11% |
| Unusable / all saved members | 8.99% | 7.94% |
| Largest source / resolved relevant A-E | 20.00% | 20.00% |
| Largest two sources / resolved relevant A-E | 36.36% | 40.00% |

Missing expected labels, source strings, sessions, and resolved-member
representative flags are all zero in both selected cohorts. Zero missing
labels follows from the completeness screen; it does not establish full
collection of real-world news or completeness outside this universe. U is
an unresolved label, not a missing saved record. The saved representative
year screen is retained exactly. Own-record year checks find zero flags in
strict windows, but 13 flagged appearances outside strict windows, all
irrelevant; these correspond to six distinct topic/source/duplicate-ID
members. They are disclosed, not silently rescreened or repaired.

### Deoverlap Coverage

For each topic, windows are connected when they share an original
source-by-duplicate-ID member. A second count greedily selects chronological
windows with no members shared with previously selected windows. This is
membership deoverlap, **not** event deoverlap, a maximum packing, or an
independent sample-size estimate. Different member sets can still cover the
same development, and different topics may share calendar periods.

| Topic and cohort | Resolved-member components | Greedy resolved-disjoint windows | All-saved-member components | Greedy all-saved-disjoint windows |
|---|---:|---:|---:|---:|
| Iran, full | 87 | 180 | 83 | 178 |
| Iran, strict | 7 | 7 | 7 | 7 |
| Russia, full | 28 | 274 | 17 | 206 |
| Russia, strict | 11 | 11 | 8 | 8 |
| Red Sea, full | 20 | 52 | 19 | 52 |
| Red Sea, strict | 0 | 0 | 0 | 0 |

Strict windows contain 209 resolved-member appearances but only 161 distinct
topic/source/duplicate-ID resolved members: 45 Iran and 116 Russia. There are
183 relevant-C appearances, representing 139 distinct such members. All
saved membership connects more Russia windows than resolved membership
alone. Even the deoverlapped counts therefore depend on the stated basis.

## Irrelevant-C Counterfactual

For each of the same 1,399 windows, let `n` be resolved relevant A-E count,
`c` its relevant-C count, and `i` usable irrelevant-C count. Compare proper
`p_C = c/n` with erroneous `(c+i)/(n+i)`. Relevant U and unusable records
enter neither denominator. Eligibility is not recalculated using `i`.
The inflation is exactly `i*(1-p_C)/(n+i)`; it is nonnegative by arithmetic.
This calculation diagnoses an incorrect denominator, not a proposed feature
or a valid alternative measurement.

| Topic | Proper strict | Erroneous apparent strict | Newly apparent strict | Median inflation, percentage points |
|---|---:|---:|---:|---:|
| Iran-Israel | 11 | 37 | 26 | 29.88 |
| Russia-Ukraine | 15 | 356 | 341 | 34.93 |
| Red Sea-Houthi | 0 | 0 | 0 | 8.16 |
| All | 26 | 393 | 367 | 31.37 |

Apparent strict coverage rises from 1.86% to 28.09%. Inflation is positive
in 1,355 windows, with mean 31.20 and maximum 88.37 percentage points. The
median proper share is 31.58%, versus 69.09% under the erroneous denominator;
the difference of these medians need not equal median within-window inflation.

## Deletion Sensitivity

Each deletion is a separate counterfactual within an original strict window.
LOSO removes every member of one stored source, including nonresolved members.
The informative LOSO summary below restricts to deletions affecting resolved
relevant A-E membership. One-C deletion removes **one original source-member**,
identified by record ID, not every source appearance of that duplicate ID.
Raw shares, remaining resolved source counts, and the original gate are
recomputed. No label is changed and no replacement member is introduced.

| Perturbation | Resolved-affecting trials | Below original gate | Eligible, still q_C >= .8 | Eligible, no longer strict | Windows with any gate failure | Windows surviving every trial |
|---|---:|---:|---:|---:|---:|---:|
| Leave one source out | 170 | 46 | 124 | 0 | 11 / 26 | 15 / 26 |
| Delete one relevant C | 183 | 37 | 146 | 0 | 9 / 26 | 17 / 26 |

LOSO gate failures affect six Iran and five Russia windows. One-C gate
failures affect five Iran and four Russia windows. The saved LOSO table
also includes 410 irrelevant/unresolved/unusable-only source deletions;
they do not alter the directional denominator. Including them gives 580
trials, 534 still strict and eligible, and 46 below gate. Trial counts are
not independent observations or probabilities of robustness.

Before applying the gate, LOSO can reduce raw p_C to 2/3 and one-C deletion
to .75. Those cases are below coverage, not eligible examples losing strict
neutrality. Thus "no eligible threshold losses" must not be read as
"all windows remain supported."

Exact-copy weights are recomputed after each deletion as `1/k` among the
remaining resolved members of each window-local cluster; I/U never dilute
these weights. The gate remains an unweighted exposure gate. Exact weighting
retains all 26 original strict windows and yields the same deletion-state
counts as raw exposures. It can change a strict window's p_C by up to 1.79
percentage points. Equal-source weighting is saved separately: only 25 of
the original 26 meet .8 under that estimand. Its deletion-state columns must
not be conflated with the raw/exact primary results.

## Retrieval-Only Diagnostics

No semantic cases were authored here; the parent's case packets, figures,
and readers are separate work. The headline-format dictionary is copied
unchanged from the earlier news-language exploration, applied after removing
`(Published YYYY)` metadata. Counts are document matches, not word counts.
Flags are saved model ambiguity/confidence fields joined by sample ID; no
reviewer notes or rationales are read or treated as validation.

The following summaries deduplicate by topic/source/duplicate-ID across the
selected windows. When stored records differ across appearances, the earliest
window's record is retained deterministically for retrieval counts.

| Diagnostic | Full relevant C, n=3,134 | Strict relevant C, n=139 | Strict irrelevant C, n=398 |
|---|---:|---:|---:|
| Saved ambiguity Y | 1,189 (37.94%) | 58 (41.73%) | 10 (2.51%) |
| Saved low confidence L | 41 (1.31%) | 3 (2.16%) | 0 |
| Roundup-template match | 392 (12.51%) | 13 (9.35%) | 7 (1.76%) |
| Conflict-word match | 851 (27.15%) | 34 (24.46%) | 60 (15.08%) |
| Diplomacy/relief-word match | 228 (7.28%) | 9 (6.47%) | 4 (1.01%) |
| Attribution match | 687 (21.92%) | 20 (14.39%) | 33 (8.29%) |

These patterns do not establish that a headline is a roundup, contains
countervailing implications, reports new information, or is substantively
neutral. They retrieve text for subsequent reading only. A narrow dictionary
can miss many formats and can match text without the proposed meaning.

Among the 161 distinct strict resolved members, Guardian supplies 26 (16.15%),
NYT 15 (9.32%), and Reuters 14 (8.70%). In the full baseline's 9,493 distinct
resolved members the corresponding counts are 1,619 (17.05%), 1,120 (11.80%),
and 770 (8.11%). Source spellings are not consolidated into publisher families.
Both appearance-weighted and deoverlapped source profiles, topic strata,
flags, and all six dictionary counts are saved in parquet.

The sole secondary cutoff, `q_C >= .6`, has 163 windows: Iran 32, Russia 126,
Red Sea five; 117 pass H8/S4. This is descriptive only, includes the strict
cohort, and does not replace the strict primary question or trigger a search.

## Verification and Journey

The required News Echo, Shape Atlas, and Local Sentiment Snapshot v2 reports
were read before implementation. Every entry of saved News Echo
`artifact_sha256.json` was checked, including the two primary parquets and
`hash_checks.json`. Saved checks were reconciled with the pinned parent and
upstream manifests; nonmarket files were rehashed before and after analysis.
The first attempt stopped before writing outputs because an exploration-code
hash appeared only in an upstream manifest, not the echo summary. Explicit
upstream reconciliation resolved that bookkeeping issue without relaxing a
hash or changing an input. No partial output directory was created then.

**The diagnostic runner never opens the market panel, even for hashing.** Its
three saved calendar-provenance checks agree with the manifests, but their
underlying market-file bytes were not revalidated by this runner. This
exception is explicit in `input_verification.json`. A subsequent broader
regression run included the existing News Echo integrity test, which rehashes
the market panel as opaque bytes along with its other upstream inputs. That
check matched the saved hash; it did not parse or inspect prices. Thus the
entire verification session cannot be described as never opening that file.
The diagnostics use only existing local label/metadata artifacts; no APIs,
downloads, parsed outcomes, new labels, raw edits, or shared-document edits.
No subagent interface was available in this run; synthetic tests and frozen
artifact reconstruction supplied the executable cross-checks.

All **21 focused tests passed**: 16 synthetic tests plus five artifact tests.
They cover U/I separation, the denominator identity, exact-view/year screens,
both gates, member-level C removal, source loss, mixed-cluster and source
weight recomputation, deterministic scope/deletion order, member-overlap
coverage, unchanged inputs, output hashes, and overwrite refusal. All 26
strict windows' deletion trials are rebuilt from the preserved memberships.
The broader run with the existing News Echo, news-language, and local-EDA
tests also passed: **47 total**, including these 21. Its ancillary market
file hashing is disclosed above, separate from the diagnostic input policy.

Reproduce from the repository root:

```bash
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.audit_neutral_coverage --output research/sentiment/artifacts/neutral_coverage_diagnostics_v1/FRESH_RUN
/home/hamid/.pyenv/versions/fnlp/bin/python -m unittest research.sentiment.test_neutral_coverage -v
```

The generator refuses any existing output directory, including empty ones.
Use a new child name for reproduction; do not overwrite preserved v1 outputs.
Outputs are `window_census.parquet`, `deletion_trials.parquet`,
`overlap_membership.parquet`, `source_profiles.parquet`,
`retrieval_diagnostics.parquet`, `summary.json`, `configuration.json`,
`input_verification.json`, and `artifact_sha256.json`. A separate final
verification records the completed report/test hashes without rewriting the
first-run manifest. Only the assigned script, tests, this report, and
`artifacts/neutral_coverage_diagnostics_v1/` were authored.

## Interpretation Bound

The supported conclusion is narrow: proper strict-neutral coverage is rare,
often coverage-fragile, and easily overstated by mixing irrelevant C into
the resolved denominator. This does not show semantic neutrality, independent
information, agreement among investors, a causal media effect, or a market
forecasting result. Selected topics/sources, overlapping windows, unvalidated
labels, and stored-date provenance remain limitations. No inferential test,
market experiment, or new confirmatory hypothesis is proposed here.

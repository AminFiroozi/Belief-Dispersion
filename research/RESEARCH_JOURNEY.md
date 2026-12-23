# Research Journey and Idea Ledger

Started 2026-12-23. This is the project's decision history, not a claim that
the ideas below were preregistered before the historical data were seen.
Earlier decisions are reconstructed from the existing reports and discussion.

## Working Question

What information is lost when news-implied sentiment is reduced to its mean?
Can that information be measured reliably, interpreted, and, separately,
related to market outcomes?

The current instrument measures headline-implied near-term SPY implications,
not emotional tone, factual truth, investor beliefs, or journalistic intent.
Broad-topic coverage selection remains part of the phenomenon of interest.
Event matching is a diagnostic, not a rule discarding legitimate sub-stories.

## How We Got Here

1. The project lead proposed that neutral consensus and offsetting favorable
   and adverse coverage can share a mean but communicate different realities.
2. Daily and scheduled-event approaches introduced timing, topic conditioning,
   source coverage, and sentiment measurement checks. FOMC was a calendar
   anchor, not a source from which cross-news dispersion could be extracted.
3. The common SPY-implication axis was adopted provisionally. Distinct native
   mechanisms, such as policy tightening and conflict escalation, were not
   assumed to be the same underlying state.
4. The local snapshot grew from 15,885 to 40,430 labels, of which 13,782 are
   relevant/resolved. The expansion is topic-selected, not general-news
   representative. Local-model validation on the frozen human set is deferred.
5. The first screened local-snapshot market tests found no stable incremental
   volatility signal. These tests used delayed daily targets, not immediate
   announcement reactions. The expanded labels have not reversed that result.
6. Language-first exploration and twelve context readings exposed concurrent
   developments, reference points, narrative transitions, repetition, and
   model instability. Case selection was illustrative, not a prevalence sample.
7. On 2026-12-23 the lead requested concrete alternative directions and then
   authorized bounded autonomous exploration with agents and a durable record
   of which ideas survive, remain uncertain, or are dropped.

## Idea Ledger

Statuses describe this project's evidence, not whether an idea is novel in
the literature. A promising exploratory result is not a validated measure or
a confirmed market signal.

| ID | Idea and origin | Current state | Evidence or next discriminator |
|---|---|---|---|
| I01 | Distribution beyond mean; project lead | Descriptively supported; tested market extension negative | Same-mean cases differ in news composition; retain the frozen daily null results. |
| I02 | Historical source-topic tendencies; project lead | Unresolved; earlier adjustment not useful | Old source-history model worsened MSE. Centered autocorrelation does not test the existence of stable source offsets. Need matched-development overlap and later-event validation. |
| I03 | Topic importance/severity and market-learned weights; project lead | Queued, not implemented | Freeze measurement separately from prediction. Market-fit weights are not unbiased truth; severity, exposure, attention, and surprise are distinct. |
| I04 | Framing/reference-point taxonomy; joint discussion | Candidate framework | Separate fact selection, linguistic emphasis, epistemic presentation, and chronology. Compatible facts are not necessarily identical information. |
| I05 | Hidden cancellation and article packaging; assistant proposal | Narrow measurement lead; general cancellation explanation unsupported | Initial five mixed-development readings among 36 sampled C titles do not generalize to all C. Neutral-heavy census has one explicit mixed-development C among 139, alongside description and conditional content. Causal packaging remains unestablished. |
| I06 | Information versus echo; assistant proposal | Lexical sensitivity small; retain as robustness | Near-copy balancing changes 17/1,399 categories versus 15 for exact normalization. Semantic paraphrase/novelty is untested; do not declare the general idea false. |
| I07 | Trajectories instead of static shapes; assistant proposal | Fixed forecast negative; model expansion stopped | Six-share MSE worsens about 0.78%; stricter support inadequate. Interpretation remains open; U-zero story-selection diagnostic corrected in a versioned overlay. |
| I08 | Cross-topic transmission channels; assistant proposal | Queued behind round 1 | Check whether coverage actually traces conflict to shipping/costs/economy. Current topic-selected coverage may be insufficient. |
| I09 | Outcome qualifications versus pure framing; emerged from I05 counterchecks | Semantic-heterogeneity lead retained; natural framing comparison unsupported | Natural transfer has one jointly supported episode among eleven retrieved pairs and no information-equivalent pairs. Stop fixed lexical retrieval, not the general framing idea. Better common-event information is needed before bias/causal claims. |
| I10 | Controlled semantic contrasts; assistant recommendation, approved by project lead | Synthetic feasibility and limited natural reproducibility; no validated taxonomy | Synthetic agents match 24/24; word bags match 20/24. Natural agents agree on joint status-role sets in 22/24 (two empty), with action/purpose granularity differences. Preserve statement/event scope; no new aggregate axis or full-corpus labels. |

## Exploration Rules

- Start with measurement and language, not another market specification search.
- Preserve raw corpus, original ratings, human references, previous artifacts,
  and the earlier market results. New interpretations are separate overlays.
- No paid APIs, new model labeling, or new human audit in round 1.
- Record selection, denominators, hashes, thresholds, failure cases, and test
  decisions. Retrieval scores and model rationales are not semantic ground truth.
- Keep irrelevant C and U separate from relevant resolved A-E distributions.
- A repeated story is not necessarily false or unimportant. Preserve exposure
  and repetition-balanced views rather than declaring one the true distribution.
- Never infer intentional omission from absence in our collected corpus.
- Stop a branch when a fixed test is negative or support is inadequate; do not
  search thresholds/horizons until it appears successful. Inadequate support
  is inconclusive, not proof the idea is false.
- Pursue a promising finding through targeted counterchecks before expanding.
  Ask the lead when further progress requires a new construct, new data, or a
  consequential choice of direction.

## Dated Decisions

### 2026-12-23: Launch Bounded Language-First Round

Run I05 and I06 as the primary measurement probes, with an independent I07
feasibility/development test. Parallel work is for independent questions;
results will be integrated in that priority order. I03 and I08 remain queued.
The parent researcher owns integration, counterchecks, and stopping decisions.

Protocol and results: [Exploration round 1](sentiment/EXPLORATION_ROUND_1.md).

### 2026-12-23: First Results and Bounded Follow-up

I05 supplies a measurement lead, not a financial signal: a single neutral code
can cover explicitly mixed content, qualifications, chronological resolution,
or little recoverable direction. The first 48-title probe includes 24 random C,
12 cue-retrieved C, and 12 directional controls. Its five two-channel readings
are domain-level mixed developments, not quantified adverse/favorable SPY
effects. The parent recorded masked-text counterchecks before seeing these
annotations. Four anchors are receiving a bounded natural-counterpart search.

I06 does not support a major near-identical-text explanation for most shapes
in this selected corpus. Keep the existing exposure view and use the new
weights only as sensitivity analysis; do not expand lexical thresholds to
force a larger result. I07's fixed change-feature model does not improve the
primary news-share forecast. Stop tuning that specification. These are
operational stopping decisions, not universal rejection of repetition or
dynamic narrative hypotheses.

### 2026-12-23: Close Round 1 and Narrow the Lead

The follow-up read 42 candidates around four text-selected anchors. It finds
one provisional drone seizure/release focus pair with B/C labels against a C
bundled anchor, and zero strict information-identical splits. Attack/defense
titles around a warship episode vary B/C but do not all explicitly report the
same no-harm information. Thus natural counterparts do not establish the
synthetic B-plus-D-to-C mechanism. Preserve this negative evidence.

I05 evolves into I09: compound content and outcome qualifications are concrete
measurement questions, while purely linguistic emphasis must be isolated from
real factual additions and event sequence. The recommended next step is a
small controlled benchmark, not additional market optimization or automatic
claim-count weighting. Keep exposure distributions and original labels intact.
Changing from SPY implications to native conflict valence would require an
explicit new measurement decision; these exploratory physical-domain readings
do not make that change implicitly.

Four agents completed and the parent performed separate masked-text readings,
scope audits, an analytic counterexample, and source-context checks. The final
combined suite has 88 passing tests. Local labels, the frozen human reference,
old market results, and the original feature parquet retain their pre-round
hashes. No new paid labeling or human audit was commissioned.

### 2026-12-23: Follow the Neutral-Heavy Window Lead

The lead authorized moving from individual C examples to complete neutral-heavy
distributions. A census, not an illustrative subset, covers all 26 eligible
three-topic windows with resolved relevant C share at least 0.8. There are
15 Russia-Ukraine and 11 Iran-Israel windows, no Red Sea windows; all three
topics remain in denominator/coverage reporting. The 26 windows contain 161
unique resolved records (139 C), plus unresolved titles in the reading packet.

Two masked-topic text readers and a separate coverage-diagnostics worker
support parent integration. Readings are exploratory agents, not additional
human references. Parent joins labels only after readers finish, specifically
checking that illustrative risk evidence belongs to C rather than the B/U
minority. An alternative explanation is legitimate SPY-neutral coverage of
serious events, not a labeling error or hidden economic disagreement.

Protocol and eventual results: [Neutral-heavy windows](sentiment/NEUTRAL_HEAVY_WINDOWS_V1.md).

### 2026-12-23: Neutral-Heavy Census Completed

Both readers froze their interpretations before the label join. All 216 unique
relevant records are covered, including 139 C and 55 U, across all 26 windows.
Among C, overlapping exploratory tags identify description/analysis in 83,
conditional content in 68, and threat/harm in 42; explicit mixed developments
appear in only one. Thus hidden cancellation is not a general account of C.
Legitimate asset-neutral coverage of serious events remains an explanation.

The June 2022 window has 21 resolved headlines and twelve sources, including
explicit bombardment among C. This counterchecks a purely tiny-denominator
explanation. Yet only nine strict windows pass the stronger eight-headline,
four-source gate, and overlapping windows form 18 shared-resolved-ID groups,
not independent events. Source-deletion threshold stability applies only to
trials that retain adequate support.

An exact-shape comparison has four C and one B in both windows but U shares of
16.7% and 58.3%. This is selection among model-resolved implications, not a
measurement of investor uncertainty. Preserve the A-E distribution, accompany
it with U and coverage, and keep irrelevant C out. Do not equate reported
sanctions relief, personal reassurance, military advantage, and de-escalation.

Decision: retain a narrow semantic-heterogeneity/measurement lead, not a new
financial claim. Before scaling, propose a small controlled benchmark for
facts versus forecasts, prevention aims versus achieved outcomes, explicit
limits on harm, and fact-preserving emphasis. This requires an agreed target
and evaluation design; no new scoring axis or labeling campaign is authorized
by the census itself. New casebook, PNG/SVG figures, manifests, and coverage
diagnostics preserve evidence and failures. The combined suite passes 126
tests; raw labels, frozen human reference, prior market results, and original
text-feature parquet retain their earlier hashes.

### 2026-12-23: Controlled Semantic Pilot Approved and Completed

The lead approved the small controlled benchmark recommended after the C-heavy
census. The parent authored 24 synthetic pairs across six families; a separate
agent caught and documented group-scope, aspect, and category-direction issues
before freeze. Those fixes were made before either masked reader was assigned.
Two fresh agent readers then read all pairs without the author key or each
other's output. They are not independent human references or distinct models.

Both readers match all 24 author primary and secondary targets, with no ambiguity
flags. The parent inspected all rationales. However, a fixed word-bag baseline
gets 20/24 primary targets and always-different gets 16/24. This confirms an
easy development instrument, not robust semantic understanding, experienced
framing, or a market signal. Record the ceiling and shortcut evidence alongside
the perfect agent agreement rather than presenting only the favorable score.

I09 now has candidate operational definitions for status, explicit impact limits,
fact selection, and clause-order emphasis. I10 records the controlled benchmark
and its limitation. Next substantive discriminator: transfer to natural text,
with fresh outcome-blind selection and retained ambiguous/unmatched cases.
Current cases are development examples, not held-out natural evidence. Do not
expand synthetic templates, infer source intent, relabel the corpus, commission
another human audit, or restart market optimization from these results.

Protocol, design review, frozen stimuli/readings, scores, shortcut diagnostics,
and reproduction: [Controlled headline benchmark](sentiment/CONTROLLED_HEADLINE_BENCHMARK_V1.md).
The 19 new tests and prior 126 tests pass together. Frozen local labels, human
reference, earlier market results, and text-feature parquet remain unchanged.

### 2026-12-23: Natural-Text Transfer Completed

The lead approved transfer rather than more synthetic examples. Selection uses
only text/metadata within the earlier usable, topic-selected snapshot. Ten
exposure artifacts exclude 1,732 prior source records by ID/text; 24,741 unique
normalized texts remain. The 24-title sample includes four uniform and four
fixed-cue selections per topic. Twelve cue-arm search slots yield eleven pairs
and one zero-overlap failure; no examples or search rules were substituted.

Two masked agent readers agree on claim-status/role sets in 22/24 headlines;
this includes two shared empty sets, leaving 20/22 nonempty matches. Different
segmentation of a protective flooding action and nuclear-deal draft response
explains the two set differences. Both readers avoid inferring achieved success.
Eight headlines receive an ambiguity flag from at least one reader. There are
no explicit-limit examples and only one achieved-interception example, so the
pilot does not establish those roles' transfer reliability or corpus prevalence.

Episode judgments agree for all eleven pairs: one same named development,
six related-topic-only, four unclear. The same-development pair still changes
the explicit facts; jointly equivalent information is zero over both eleven
pairs and twelve slots. Lexical/timing proximity is inadequate for a controlled
framing comparison in this fixed selected sample. This is not a universal
rejection of matching, source framing, or broad-topic perspective selection.
The fixed word-bag rule predicts different for every pair, which is not an
informative semantic benchmark with only one jointly supported episode.

The parent read all masked texts before agent outputs and all resulting
rationales afterward. The separate countercheck overlay preserves uncertainty,
scope problems, and a Sudan-resource question with no explicit link to its
assigned Iran-Israel topic; no article was inspected or routing changed.
Stop this fixed retrieval branch without tuning. Before any new aggregate
semantic vector, distinguish the status of an assertion/vow/risk from completion
of its target event. A causal framing/bias study needs stronger common-information
evidence or additional context, requiring a separate design/data decision.
No original sentiment labels were opened by sampling/evaluation or changed.
No paid API, new human audit, or market test was run.

Full protocol, results, all failure cases and provenance:
[Natural headline transfer](sentiment/NATURAL_HEADLINE_TRANSFER_V1.md).
Eighteen new tests pass with the previous 145 (163 total). Independent directory
reruns reproduce the selected items and analysis outputs byte for byte; original
data and prior results retain their earlier fingerprints.

## Earlier Evidence

- [Research plan](../RESEARCH_PLAN.md)
- [Snapshot and coverage](sentiment/LOCAL_SENTIMENT_SNAPSHOT_V2.md)
- [Frozen market results](sentiment/LOCAL_SNAPSHOT_RESULTS_V1.md)
- [Source persistence test](sentiment/SOURCE_TOPIC_PERSISTENCE_V1.md)
- [Language exploration](sentiment/NEWS_LANGUAGE_EXPLORATION_V1.md)
- [Context close readings](sentiment/CONTEXT_CASE_READINGS_V1.md)

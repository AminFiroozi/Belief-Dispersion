# Natural Headline Transfer v1

Started 2026-12-23 after the synthetic controlled pilot. Exploratory natural-text
transfer, not confirmatory validation, a new sentiment audit, or a market test.

## Questions and Frozen Scope

1. Can the candidate definitions describe explicit claims in natural headlines
   without inventing achieved outcomes, article contents, or equity direction?
2. Do lexically similar same-topic titles describe the same specific development,
   and, if so, is their explicit information equivalent or different?

The original SPY instrument, local labels, and previous financial results remain
unchanged. This is not a test of original-label accuracy, sources' intentions,
causal framing effects, or the main financial hypothesis. There is no independent
gold semantic reference. Agent agreement is a reproducibility diagnostic only.

Use the existing 26,475-row usable three-conflict-topic text-feature snapshot.
It was already conditioned on the earlier model's usability decision and
topic-selected collection. New selection reads only sample/record IDs, original
headline, clean text, source, stored UTC time, and topic. Do not select on
sentiment, relevance, confidence, rationale, shapes, or market outcomes. The
stored corpus is not representative of all news, and all later counts remain
conditional on it. Recompute explicit `(Published YEAR)` conflicts from text
and stored time, exclude those rows, and do not repair dates.

## Sampling and Previously Seen Material

Take eight unique normalized headlines per topic: four hash-selected without
text-cue selection, then four from remaining fixed cue matches (24 total).
The first arm is uniform over the remaining normalized-text units within topic;
topic quotas and the second arm are not population-proportionate. Fixed cues
retrieve modal/question, effort/plan, and impact-limit language; they are not
semantic labels. Seed and rules are fixed before individual selected text is
read. Refuse insufficient support instead of silently lowering quotas.

Exclude saved IDs and normalized text from earlier close-reading packets,
illustrative casebooks, counterpart searches, displayed repeat/opposite-title
examples, and neutral-heavy census readings. Extract only identifier/text
fields from these artifacts, never use their outcomes or labels. Record all
exclusion-input hashes and counts. This conservative ledger does not guarantee
that nobody has ever seen a title: undocumented exposure, near-paraphrases,
and the parent's project knowledge remain. Call this a new outcome-blind sample,
not an independent held-out test. Do not reuse the synthetic answer key as gold.

## Natural Counterpart Retrieval

Use the twelve cue-arm headlines as fixed anchors, one search slot each. In
the remaining eligible pool, retrieve the highest positive word/bigram TF-IDF
cosine candidate of the same broad topic, a different recorded source, and
absolute stored UTC gap at most 72 hours. Other selected single-headline IDs
are excluded as candidates. Deterministic ties: smaller stored gap, then ID.
Fit per-topic text only, using the existing sklearn TF-IDF implementation.
Exclude identical normalized text. Keep repeated counterpart use visible; a
duplicate unordered pair is read once with both search slots recorded.

No fallback search after semantic readings. Empty pools, zero-overlap pools,
and related-topic-only/unclear matches remain failures to obtain a clean
counterpart. One title can summarize several developments. Stored time and
lexical overlap establish neither common events, chronology, publication
availability, nor linguistic equivalence. Do not interpret 72-hour differences
as causal effects of framing or evidence of deliberate omission.

## Masked Tasks

Two separate agent readers receive the same guide and items in different
deterministic orders, with counterbalanced pair sides. Hide sources, dates,
topic metadata, sampling arm, lexical scores, labels, and prior rationales.
Original headline text is preserved, including any embedded names/year strings.
Readers may recognize historical events; they must not consult outside context,
other readers, or the key. These are not distinct models or human references.

For each single headline, extract at most three explicit claims, with a verbatim
span, a short interpretation preserving actor/beneficiary/attribution, and:

- Status: `asserted_event_or_state`, `prospective_or_conditional`, or `unspecified`.
  An ongoing prevention effort is an asserted effort, not an achieved outcome.
- Role: `harm_or_threat`, `prevention_or_recovery_effort`,
  `achieved_prevention_or_recovery`, `explicit_impact_limit`, or `other`.
  Threat language need not assert harm occurred; identify the threat in the
  interpretation. Role precedence is only a coding aid, not a disjoint ontology.
- Attribution: `attributed`, `unattributed`, or `unclear`. An attributed achieved
  outcome can be an asserted report without being independently verified.

Retain `insufficient_content` and `unclear` headline assessments, ambiguity,
and text limits. Do not force a claim from a generic roundup or infer that a
military advantage, sanctions relief, or personal reassurance is de-escalation.
No A-E/U, emotional valence, source bias, or economic importance is requested.
Each extracted claim has one role; distinct nested propositions may share a
text span but need separate readings. Prefer an explicit impact limit over a
general harm role when that is the proposition extracted. Achieved prevention
requires a stated achieved outcome, not a goal or mere temporal association.
Use `other` for military advantage or unspecified relief rather than forcing
it into de-escalation. If more than three claims are present, retain the first
three recoverable claims in headline order and note the cap in `text_limit`.

For every retrieved pair, first judge `same_specific_development`,
`related_topic_only`, or `unclear`. Then judge `same_explicit_information`,
`different_explicit_information`, or `unclear`, with exact quotes from both
sides, rationale, ambiguity, limits, and optional overlapping contrast tags:
`status_change`, `outcome_limit`, `fact_selection`, `emphasis_only`,
`paraphrase`, `other`, `unclear`. Omission/addition is compatible with the
other headline, not necessarily contradiction or intentional selection.
Do not force a clean same-event or pure-framing interpretation.

## Evaluation and Stopping

Freeze both answers and their packet/guide hashes before integration. Validate
exact coverage and quotations first. Report all sampled singles and every
search slot, including unmatched cases. Single-headline exact role/status-set
agreement is descriptive; also show each reader's positive counts and their
intersection/union per role, so all-negative agreement cannot dominate the
report. Claim segmentation need not agree; no per-claim accuracy is computed.
Exact comparisons use sets of `(status, role)` combinations, and separately
`(status, role, attribution)` combinations, not just marginal status/role sets.
Empty claim sets are retained, with agreement on headline insufficiency shown
separately. A zero role union has no defined intersection/union ratio.

For pairs, report each reader's episode/information judgments and the joint
counts where both support a same-development/equivalent-information match.
Agreement is not correctness. Compare fixed word-bag same/different predictions
to reader judgments as a surface-cue diagnostic, not accuracy against gold.
The fixed rule predicts same only for identical lowercase alphanumeric word
multisets, ignoring order; it is not tuned on these readings. Primary pair
information comparisons are conditional on BOTH readers supporting the same
specific development. Report strict equivalent-information yield over unique
pairs and all twelve search slots separately. Technical/data failures are not
semantic rejections. Invalid/missing reader answers stop integration, never
silently disappear or count as agreement.
Disclose repeated titles/IDs and nonindependence. Do not compare selected-arm
or topic rates as population estimates. No significance tests or model rankings.

The parent reads every single and pair rationale, checks all disagreements,
and records limitations in a separate overlay without modifying frozen outputs.
No cherry-picked positive cases, post-answer substitutions, retrieval tuning,
new corpus sentiment labels, paid inference, human audit, or market tests.
If few strict counterparts exist, stop the pure-framing causal interpretation.
If claim definitions prove unstable, narrow them before any larger annotation.
Useful descriptions alone do not authorize a new full-corpus measurement axis.

## Results

Completed 2026-12-23. The pre-answer protocol remains frozen in the selection
bundle's `PROTOCOL.md`; results below were appended afterward. No stimulus,
reading, retrieval, or original sentiment label was repaired after inspection.

### Selection and Exposure Accounting

The fixed source snapshot has 26,475 rows. The conservative exposure ledger
contains 2,375 identifiers and 1,920 normalized texts from ten prior artifacts;
it excludes 1,732 snapshot rows. ID and normalized-text exclusions identify
the same 1,732 rows here. No new explicit publication-year conflicts occur
in this already screened source snapshot. After exclusion and text deduplication,
24,741 normalized-text units remain (24,743 source records).

All six topic/arm quotas were filled: four uniform and four cue-selected titles
per topic, 24 singles total. Fourteen are from 2024, the rest from 2020-2023;
this is not balanced longitudinal coverage. Twelve cue-arm search slots yield
eleven pairs with eleven distinct counterpart IDs. One slot has fourteen
eligible candidates but zero positive lexical overlap; it remains a search
failure, without replacement. Across singles and counterparts there are 35
unique title IDs; anchor reuse across single/pair tasks is not replication.
There are no duplicate unordered pairs or reused counterpart IDs in this run.
Different recorded sources do not establish editorial independence.

The [pre-freeze design review](NATURAL_TRANSFER_DESIGN_REVIEW_V1.md) and its
parent resolutions fix joint status/role scoring, cap handling, retrieval-failure
accounting, and slot denominators. Exposure exclusions reduce known reuse but
do not make this an independent held-out or representative sample. Old example
artifacts were accessed only to extract identifier/text exclusions, not to
select on their sentiments or market context.

### Single-Headline Readings

Both agents covered every item. Exact schemas, ID coverage, quotation evidence,
and hashes passed validation before metadata reveal. They are separate sessions
with shared model-family priors, not independent human references.

| Diagnostic | Result |
|---|---:|
| Headline-assessment agreement | 24/24 |
| Each reader: usable / insufficient content | 22 / 2 |
| Exact `(status, role)`-set agreement | 22/24 |
| Exact `(status, role, attribution)`-set agreement | 22/24 |
| Both empty claim sets | 2 |
| Joint-set agreement among nonempty headlines | 20/22 |
| Claim counts, reader 1 / reader 2 | 30 / 30 |
| Ambiguity flags, reader 1 / reader 2 | 8 / 5 |
| Singles flagged ambiguous by either reader | 8/24 |

These are reproducibility counts, not accuracy. Role-positive counts refer to
headlines with at least one such extracted claim. They are not prevalence
estimates; the two arms and topic quotas are deliberately selected.

| Candidate role | Reader 1 positive | Reader 2 positive | Intersection / union |
|---|---:|---:|---:|
| Harm or threat | 11 | 11 | 11 / 11 |
| Prevention/recovery effort | 6 | 6 | 6 / 6 |
| Achieved prevention/recovery | 1 | 1 | 1 / 1 |
| Explicit impact limit | 0 | 0 | 0 / 0, undefined ratio |
| Other | 8 | 8 | 7 / 9 |

The lack of impact-limit examples and single achieved-outcome example do not
validate those categories. In particular, literal interception is not a
calibrated broad-conflict-relief or favorable-equity measure.

Concrete recoverable distinctions include testing versus successful protection,
defence activation versus interception, a funding wish list versus procurement,
and a claimed sinking risk versus a reported sinking. A question about whether
an embassy bombing was lawful still asserts the bombing; a question mark does
not make every embedded proposition unresolved. No old A-E/U label was opened
or reevaluated to produce these descriptions.

The two joint-set disagreements concern rivers flooded to help save Kyiv and
the Iranian response to a draft nuclear-deal text. One reader keeps action and
purpose together; the other splits action from prospective purpose. Both deny
an established successful protective outcome. Thus the remaining problem is
**claim scope and segmentation**, not necessarily conflicting factual readings.
Also, asserted vows and present risks are not completed attacks or losses.
Their target-event status must not be inferred from the status of the statement.
Do not silently turn these signatures into an aggregate event-completion score.

### Counterpart Feasibility

Both readers classify all eleven episodes identically:

| Episode reading | Pairs |
|---|---:|
| Same specific development | 1 |
| Related topic only | 6 |
| Unclear identity | 4 |

The one named shared development is Zapad-2021. Its deployment/beginning title
and projected military-display title still contain different explicit claims.
Jointly equivalent-information matches are therefore **0/11 retrieved pairs
and 0/12 search slots**, not evidence of equivalent information framed differently.
The same-development yield is 1/11 unique pairs and 1/12 slots; one reader flags
even that comparison as ambiguous. No clean causal framing contrast is established.

The four uncertain matches concern nuclear-deal negotiations, unnamed attacked
ships, a Biden-Putin call, and repeated US/UK/Houthi strike/vow coverage. Similarity
and a 72-hour stored-time rule cannot establish episode identity. The six other
pairs mix distinct sub-stories such as rice-trade exposure and US-Iran talks,
or naval budget requests and an attacked tanker. Such broad-topic coverage can
still be substantively relevant; it is not controlled matched-fact evidence.

Information-relation agreement over all pairs is 10/11, but only one pair has
jointly supported episode identity and both call its information different.
The one disagreement outside that condition concerns whether two unanswered
analytical questions contain different information or insufficient substantive
answers to compare. It does not create a matched framing case.

The fixed word-bag baseline predicts different for all eleven pairs. It agrees
with both readers on the one supported episode. With no equivalent pair and
only one jointly supported episode, this provides no meaningful evidence of
semantic-model performance. It is not scored as accuracy against gold.

### Parent Counterchecks and Decisions

The parent read all masked texts before agent outputs and then all 48 single
and 22 pair rationales. The [countercheck overlay](NATURAL_TRANSFER_PARENT_CHECKS_V1.md)
preserves those initial notes, segmentation differences, ambiguity, and the
unresolved event identities. It does not adjudicate a new gold reference.

One insufficient-content question about Sudan's resources is routed to
`iran_israel` in existing metadata, but the title supplies no explicit link.
This is a headline-context/routing caution, not proof the article is unrelated.
Do not prune peripheral stories, introduce a stricter topic rule from one case,
or relabel the corpus. Article content may contain links unavailable to us.

Retain the language-first lead narrowly: several claim distinctions are usable
on natural headlines, but segmentation and statement-versus-event scope need
explicit treatment before constructing any new vector. Do not claim a validated
universal taxonomy from these 24 items or transfer reliability for absent roles.

**Stop this fixed counterpart-search branch without tuning.** It is poor support
for a headline-only, fact-preserving framing experiment in this selected sample,
not evidence that source framing or good counterparts do not exist. A future
framing/bias claim would require stronger event identity and common-information
evidence, potentially event IDs or article context. That is a new data/design
decision. Descriptive broad-topic coverage remains legitimate, and the original
distributional hypothesis has not been tested or rejected by this pilot.

No paid API, new sentiment-labeling campaign, human audit, or market test was
run. Original labels, frozen human reference, prior market results, and original
text-feature parquet retain their earlier hashes. Eighteen new synthetic-fixture
tests pass with the preceding 145 (163 total). Selection and analysis were
rerun into separate temporary directories: both masked packets, the reading
key, slots, selection counts, and all four analysis outputs reproduce byte for
byte. The living protocol differs only because it now includes results; the
original protocol remains frozen in the initial bundle. Fingerprints and local
documentation links were verified.

### Reproduction and Outputs

```bash
python -m research.sentiment.natural_headline_transfer
python -m research.sentiment.evaluate_natural_headline_transfer
python -m unittest research.sentiment.test_natural_headline_transfer
```

Use the `fnlp` environment. Give new `--output` directories for reruns; outputs
are immutable. Reader answers are frozen research inputs, not generated by the
evaluator. The original protocol snapshot and manifests retain pre-result input
hashes; the living document includes these later findings. No original sentiment
columns are loaded by selection or evaluation.

- [Complete natural-text casebook](artifacts/natural_headline_transfer_v1/analysis_v1/CASEBOOK.md)
- [Frozen pre-answer protocol](artifacts/natural_headline_transfer_v1/PROTOCOL.md)
- [Selection counts](artifacts/natural_headline_transfer_v1/selection_summary.json)
- [All search slots, including failure](artifacts/natural_headline_transfer_v1/retrieval_slots.json)
- [Exposure inventory](artifacts/natural_headline_transfer_v1/exposure_inventory.json)
- [Results and fingerprints](artifacts/natural_headline_transfer_v1/analysis_v1/summary.json)
- [All disagreement/ambiguity IDs](artifacts/natural_headline_transfer_v1/analysis_v1/review_queue.json)

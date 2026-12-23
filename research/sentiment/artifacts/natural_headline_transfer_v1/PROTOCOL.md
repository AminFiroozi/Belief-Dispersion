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

Pending. The initial protocol is copied into the frozen selection bundle.

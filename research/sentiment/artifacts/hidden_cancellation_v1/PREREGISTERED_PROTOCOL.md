# Hidden Cancellation v1

## Preregistered Protocol

Frozen on 2026-12-23 before drawing or reading this task's sample. This is a
bounded exploratory text-only probe, not a sentiment validation or a market
experiment. The earlier news-language report was read as required context;
its selected examples and model rationales are not independent validation.

Hypothesis: some relevant C headlines explicitly package an adverse development
with a favorable development or mitigation, whereas other C headlines do not
assert a directional implication. Even two asserted channels do not establish
equal magnitudes, offsetting SPY effects, or the cause of the frozen C label.

Input: the existing 26,475-row `news_language_v1/headline_text_features.parquet`,
SHA-256 `5b5f1321253812682e5e4f3b8bdb013ccd7f080e414d38eb32d1e9fefae6527b`
(parent-supplied integrity anchor). Also check available upstream manifests and
frozen label/corpus membership. Read only allowlisted columns; never expose
`reviewer_notes`, other model rationales, reference files, or market outcomes.
Keep original text and UTC dates and session metadata, but strip HTML entities,
NFKC/whitespace and `(Published YYYY)` metadata for the retrieval text only.
Exclude explicit publication-year conflicts. Do not repair timestamps.

Sampling configuration, seed `20261223`, no post-reading substitutions:

- 24 random relevant C: eight per topic (`iran_israel`, `red_sea_houthi`,
  `russia_ukraine`), usable Y, relevance R, sentiment C, group relevant_C.
- 12 cue-retrieved relevant C: four per topic, excluding the 24 random IDs.
  Eligibility is any contrast connector (`but`, `yet`, `while`, `despite`,
  `although`, `however`, `even as`), an explicit roundup template (`at a glance`,
  `what we know`, `as it happened`, `war briefing`, `live updates`), or co-occurrence
  of conflict words and relief words. Conflict dictionary: attack/strike/missile
  inflections, killed, bombing, invasion, military, disruption(s), ablaze.
  Relief dictionary: talks, negotiation(s), ceasefire, truce, peace, rescue(s/d),
  reopening/reopen, withdrawal, protect/protects/protection, relief, deal,
  allow/allows/allowed. These are deliberately broad retrieval cues, not semantic
  labels. `as` alone, and war/peace co-occurrence alone, are not cancellation.
- 12 directional controls: four per topic, two relevant adverse A/B and two
  relevant favorable D/E. No irrelevant C, U, unusable, or non-target topic IDs.
- Each arm/topic (controls additionally by frozen direction) allocates its
  quota cyclically across nonempty UTC publication-year strata. Order strata by
  SHA-256 of `seed|arm|topic|year`; within stratum rank IDs by SHA-256 of
  `seed|arm|topic|year|sample_id`, tie-breaking by sample_id. Select without
  replacement, advancing cyclically past exhausted strata. Abort rather than
  silently relax quotas. Input row ordering must not change selection.
- No source balancing or deduplication beyond existing representative IDs;
  report actual source/year coverage and normalized-text repeats. The balanced
  sample is not proportional to corpus composition. C arms are disjoint and
  are not matched pairs; comparisons are descriptive counts, not significance
  tests or corpus prevalence estimates.

Close read every selected whole headline, not mechanically split fragments.
The reading packet omits sentiment, arm, retrieval cues, sources and dates;
the ID-sorted packet contains only opaque sample_id and original/clean text.
The author knows the design and has read prior context: this is limited
masking, not independent blinding. Freeze authored readings before revealing
sample membership/ratings. Preserve source, date, session, arm and label in a
separate reproducible key for subsequent joins.

Each reading records verbatim headline-grounded evidence, asserted channels,
attribution/uncertainty, category, counterevidence and limitations. Categories:
`two_explicit_channels` (two distinct developments of opposing valence in the
stated domain, including threat plus actual/announced mitigation),
`unresolved_attribution` (a claim/question/expectation prevents establishing
the proposed pair), `one_fact_restated` (contrast without two developments),
`nondirectional` (generic/update/context without explicit directional content),
`single_directional` (only one stated development or same-direction bundle),
and `unconfirmed` (insufficient headline evidence). Military gain for one side
is not automatically economic relief; direction on the SPY axis stays
unestablished. A speech act can be asserted while its promised result is not.
Roundup/live format is an additional exploratory packaging tag, never proof
that the unseen article contains offsetting channels.

Decision rule: an actual well-grounded two-channel example makes packaging
worth a follow-up measurement study; absence in this bounded sample leaves it
not established, not disproved. Report counterexamples and arm counts even
if retrieval fails. No calibration, article-content inference, causal claim,
or market claim. All authored annotations are `EXPLORATORY`, made by an agent,
not human references or new frozen labels. No paid API or downloads.

Only Task A files and `artifacts/hidden_cancellation_v1/` may be written.
The runner refuses any existing output directory. Capture input/script/test/
preregistration hashes, config, pool/stratum sizes, packet hashes and environment.
Focused tests cover reproducibility, year/topic/direction quotas, contamination,
metadata normalization, masking, hash checks and overwrite refusal.


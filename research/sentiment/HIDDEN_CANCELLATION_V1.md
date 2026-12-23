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

## Results

Run on 2026-12-23. **Promising as a headline-packaging distinction; hidden
SPY cancellation is not established.** Every sampled whole headline received
an authored reading before the selection/label key was opened. These are
single-agent `EXPLORATORY` interpretations, not human-reference labels. No
subagent-spawning tool was exposed within this task; no independent agreement
claim is made. The masked packet was supplied to the parent for separate reading.

### Integrity and Sample

The feature hash exactly matched the parent-supplied anchor. Available
news-language, EDA, and snapshot manifests matched their inherited input
hashes. The 26,475 feature rows also matched frozen label membership and
representative headline/source/UTC date/topic/timestamp-precision metadata.
The parent-supplied feature hash anchors this derived parquet: the older
news-language summary does not contain its output hash. Hashing the inherited
market-calendar file checked bytes only; no outcomes were parsed. Sessions
were preserved, not rederived or validated as publication timing.

The pool has 3,344 relevant C, 6,165 adverse, 617 favorable, 2,200 U, and
14,149 irrelevant C. No irrelevant C, U, unusable, or explicit year-conflict
row entered the sample. All 48 preregistered quotas were filled without
relaxation or substitution: each topic supplies eight random C, four retrieved
C, two adverse controls, and two favorable controls. There are 30 distinct
stored source strings, no repeated normalized sampled headlines, and no
missing sampled sources or sessions. Al Jazeera and The Guardian each supply
five of 48; no source balancing or publisher-independence claim is made.

| Arm | 2020 | 2021 | 2022 | 2023 | 2024 | Total |
|---|---:|---:|---:|---:|---:|---:|
| Random C | 3 | 5 | 5 | 5 | 6 | 24 |
| Retrieved C | 1 | 3 | 2 | 2 | 4 | 12 |
| Adverse controls | 3 | 0 | 2 | 1 | 0 | 6 |
| Favorable controls | 1 | 1 | 0 | 2 | 2 | 6 |

Every random-C topic spans all five years. Four retrieved titles per topic
and two controls per topic/direction cannot cover all five years. Red Sea
retrieval has only 2021/2023/2024 eligible strata after random-C exclusion, so
the cyclic rule samples 2024 twice. `strata.json` records every available
stratum, including zero selected counts, pool sizes and allocation order.

### Authored Counts

| Primary reading category | Random C (24) | Retrieved C (12) | Adverse (6) | Favorable (6) |
|---|---:|---:|---:|---:|
| Two explicit channels, domain-level only | 3 | 2 | 0 | 0 |
| Unresolved attribution/forecast/intention | 1 | 3 | 0 | 5 |
| One fact qualified or reappraised | 3 | 2 | 0 | 0 |
| Nondirectional event/context | 2 | 0 | 0 | 1 |
| Single development or same-direction bundle | 8 | 4 | 6 | 0 |
| Unconfirmed opposite-valence interpretation | 7 | 1 | 0 | 0 |

The two-channel counts are 3/24 versus 2/12, not an estimated retrieval gain.
These are small, balanced, disjoint arms, not matched pairs or proportional
samples. No significance test, prevalence estimate, or label-accuracy score is
appropriate. The 12 single-direction C readings refer to concrete event-domain
content, not demonstrated adverse SPY effects; they are not proven label errors.
Five favorable controls concern expectations or intentions, illustrating why
favorable labels cannot independently certify achieved mitigation.

### Concrete Examples and Boundaries

- `DUP-07e5a516c87ba05d`, random C, The Guardian, 2023: "Blaze at Russian fuel
  depot in Crimea put out after suspected drone strike." Both the damaging
  event and extinguishing are asserted. The cause alone is suspected. This is
  a clear physical-threat/containment package, with no stated damage magnitude,
  supply effect, or reason to assume extinguishing cancels all prior harm.
- `DUP-6275ff798ae13142`, random C, Eurasia Review, 2022: "Iran Navy Destroyer
  Seizes US Maritime Drones In Red Sea, Releases Them In 'Safe Area'" (quote
  typography normalized here). Seizure and release are explicit sequential
  actions, not inferred fragments. Release reverses custody, not necessarily
  geopolitical tension or a quantified equity effect.
- `DUP-45b895eb56507376`, retrieved C, PBS, 2024: "Israel withdraws some troops
  from southern Gaza, but plan to assault Hamas in Rafah remains." Actual
  partial disengagement coexists with a continuing planned assault. The plan
  is not treated as an accomplished assault; withdrawal is not comprehensive
  de-escalation. This is the clearest retrieved mixed-action example.
- `DUP-b27be3566f6c93e5`, random C, Politico, 2024: attacks on U.S. troops in
  Iraq/Syria "drop off as Red Sea heats up." Opposed geographical trends are
  explicit, but the second is qualitative. No common magnitude or causal
  transfer between theaters is established.
- `DUP-4d28a092855c55c9`, retrieved C, ABC, 2021: "Despite wave of violence,
  US to lift terrorist designation ... after warnings of humanitarian crisis."
  Violence and announced policy relaxation are explicit. This is a weaker
  domain-level candidate: humanitarian improvement is not asserted and must
  not be inferred from de-designation. Excluding this boundary case would
  leave one rather than two retrieved two-channel readings.

Counterexamples prevent equating contrast language with cancellation:

- `DUP-8f048f288331c8e8`, random C: a missile attack "said to have minor impact
  on Aramco" qualifies one attack. `DUP-fafe67777f0e105f`, random C: targeting
  warships with "no harm" similarly limits the outcome of that event. Neither
  states a separate repair, rescue, or recovery. A less-bad-than-feared account
  can matter without being two independent developments.
- `DUP-da06efd00517221c`, retrieved C: an incursion "changed the narrative"
  but "is a high-risk strategy." These are appraisals of one operation, not
  two economic channels. `DUP-51f2dcc79e1960fb`, retrieved C: Libya's oil
  industry "kicks into gear, yet again" has recurrence, not a genuine contrast.
  Its frozen Iran-Israel assignment also illustrates residual topic ambiguity;
  this probe does not reassign the topic or assume frozen R proves relevance.
- `DUP-d22bfb292c06d26c`, random C: Saudi Arabia "urges US restraint" while
  ships are attacked. The appeal is not evidence that the U.S. complied.
  `DUP-c74c3901a6fafb6d`, retrieved C: a preference for diplomacy while retaining
  unilateral capacity is a conditional posture, not two realized outcomes.
- `DUP-648726e29d324fca`, random C: testing a missile-defense system amid
  tensions does not establish protection or reduced tensions. Arms support,
  battlefield progress, and intercepted weapons likewise cannot simply be
  coded as favorable economic effects.

Three retrieved C titles are explicit roundup/live formats: two "as it
happened" titles and "What We Know About the Oil Tanker Stuck in the Red Sea."
None supplies a two-channel headline in these readings. The titles do not
reveal all article contents. Thus multi-development headline packaging has
actual examples, but **the stronger proposition that generic article/live-blog
packaging hides offsetting article content remains not established**.

### Retrieval Diagnostics Only

The broad rule retrieves 46/569 relevant C in Iran-Israel, 18/222 in Red Sea,
and 523/2,553 in Russia-Ukraine before random-C exclusion: 587/3,344 overall.
Roundup-template matches alone number 6, 6, and 387. Those counts describe
dictionary matches, not discovered mechanisms or semantic precision. The rule
does not retrieve the clear random fire-containment and drone-release examples;
the randomized arm is therefore important. Of 12 retrieved titles, ten did not
receive the two-channel primary reading. No cue tuning followed these results.

### Decision and Limits

**Promising for a follow-up measurement study; not established as SPY
cancellation.** Some C titles really state a threat and a distinct reversal,
containment, or continued threat alongside withdrawal. Other C titles are
nondirectional, single-event appraisals, forecasts, or insufficiently specified
on a common economic axis. Neither a frozen C nor two explicit facts proves
the model internally netted adverse and favorable SPY channels. There are no
fragment-level scores or artificial calibrated sentiment labels here.

The selected topic/source snapshot, small balanced sample, sparse early Red
Sea strata, uncertain publication timing, and subjective single-agent readings
limit generalization. Masking conceals arm/source/date/rating in the reading
packet, not design awareness, prior contextual reading, or recognizable events.
No human reference, raw data, frozen label, prior research result, or shared
report/ledger was edited. No paid API, downloads, or market-outcome experiment
was used. Parent-independent readings, if performed, are separate evidence and
are not presumed to agree with this report.

### Reproduction and Files

From the repository root, using the requested environment:

```bash
/home/hamid/.pyenv/versions/fnlp/bin/python -m unittest research.sentiment.test_hidden_cancellation research.sentiment.test_news_language -v
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.probe_hidden_cancellation sample --output research/sentiment/artifacts/hidden_cancellation_v1/rerun
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.probe_hidden_cancellation finalize --output research/sentiment/artifacts/hidden_cancellation_v1/rerun --annotations research/sentiment/artifacts/hidden_cancellation_v1/authored_annotations.jsonl
```

The `rerun` directory must not already exist. Replaying the saved authored
readings reproduces their joins/counts, not an independent annotation exercise.
The default sample/finalize commands refuse already existing version outputs.
All 10 new focused tests and seven existing language tests passed. A pandas
warning in the deliberately invalid-date test and a matplotlib temporary-cache
notice from the existing suite did not affect results. Actual-data checks also
recreated the exact 48 IDs and blind packet from shuffled input, rechecked all
recorded artifact hashes and quotes, and exercised both CLI overwrite refusals.

Owned changes: `probe_hidden_cancellation.py`, `test_hidden_cancellation.py`,
this report, and `artifacts/hidden_cancellation_v1/`. That directory contains
the immutable preregistration (SHA-256
`7171a05d84d6545f7efb03c48bfb41a716c1b42994507774970f4c882101304b`),
`manifest.json`, masked `sample_packet_blind.jsonl`, separate
`sample_key.jsonl/.parquet`, `strata.json`, `sample_coverage.json`,
`retrieval_diagnostics.json`, authored and frozen annotation JSONL,
`annotated_packet.jsonl`, complete ID/evidence-bearing `READINGS.md`,
`reading_summary.json`, and final `verification.json`.

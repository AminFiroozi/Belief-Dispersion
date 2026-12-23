# Controlled Headline Benchmark v1

Started 2026-12-23 after the neutral-heavy census. This is a synthetic,
development-only construct-feasibility pilot, not preregistered confirmatory
research, a new SPY sentiment instrument, or a market experiment.

## Question and Scope

Can text readers distinguish a changed explicit proposition from a change in
emphasis, and separate a prospective action from a reported achieved outcome?
This is a prerequisite for interpreting neutral-heavy coverage, not a direct
test that these constructs explain C labels or improve market forecasts.

Use 24 deliberately authored pairs (48 synthetic headlines), four per family:

1. Forecast versus asserted event.
2. Prevention/recovery aim versus achieved outcome.
3. Explicit outcome limit added to an otherwise unchanged event account.
4. Fact omitted from a compound headline.
5. Same explicit propositions with foreground/background order changed.
6. Same explicit propositions with a conservative paraphrase.

Only families 5 and 6 are intended to preserve explicit information. The
other families change a proposition; they are not pure framing interventions.
Order changes operationalize emphasis narrowly, not every form of rhetorical
framing. Synthetic statements concern hypothetical scenarios, not real events.
The source cases and author answer key must be frozen before reader outputs.
Their shared-claim ledgers contain exact evidence in both versions, but that
is an auditable authoring aid, not automated proof of semantic equivalence.

## Tasks and Protocol

Two agents separately read all 24 masked pairs. They receive the same guide
and headline text, but different deterministic pair orders. Side A/B is
counterbalanced (12 reversals) and shared across readers for comparison.
Opaque IDs hide family and expected answer. Neither reader may open the
author key, source cases, other reader output, original news/labels, prior
casebooks, sources, dates, model rationales, or market data. Readers know this
is a designed pilot; masking is not independence from model-family priors.

Primary task: `same_explicit_information`, `different_explicit_information`,
or `unclear`. Same means the explicit substantive claims agree, including
attribution, temporal status, scope, beneficiary, and numerical qualifiers.
Different does not mean contradictory: omission or a compatible added fact
also changes what the headline tells us.

Secondary diagnostic: `status_change`, `outcome_limit_added`, `fact_omitted`,
`emphasis_only`, `paraphrase`, or `unclear`. The first two author families
both use `status_change`; do not manufacture a clean distinction where they
overlap. Status includes ongoing attempts versus claimed achievement, not
just future versus past tense. Contrast types are direction-independent: an
explicit limit added or removed is `outcome_limit_added`, whichever side
contains it. Prefer that specific type to `fact_omitted`; the latter covers
other clause additions/removals. This precedence is an author convention,
not evidence that semantic mechanisms are disjoint.
A reader can flag ambiguity and explain competing readings. Neither
task asks for A-E/U, economic direction, emotional tone, factual verification,
or a causal effect on a reader.

Each answer requires exact quotes from both versions, a rationale, an ambiguity
flag, and a confound note. A changed world/fact is not interpreted as bias.
An attributed achieved outcome is a reported outcome, not independently
verified truth; a vow to prevent harm is not proof of prevention.

## Scoring and Stopping Rules

Freeze both answers and their packet/output hashes before opening the author
key. Validate exact pair coverage, field domains, and quote substrings first.
Report per reader and per family primary agreement with author intent,
secondary agreement, uncertainty, and ambiguity. Report reader-to-reader
agreement separately. Same/different has a 8/16 designed class balance;
report both class recalls rather than raw accuracy alone. Treat `unclear`
as not matching the intended relation, while retaining it as a valid response.
Pair families share authoring conventions; headline counts are not independent
real events. No significance tests, model rankings, or generalization claims.
The obvious wording edits and clause additions allow surface-pattern shortcuts;
recovering the key does not establish robust semantic generalization.

Review every author disagreement or ambiguity. Do not repair stimuli or
answers in place, remove difficult items, or tune a prompt after results.
A versioned erratum can explain why an intended answer is questionable.
Agreement only establishes that readers recover our designed contrasts; it
cannot validate a taxonomy's natural-news prevalence, causal framing effects,
or SPY implications. If even these examples are ambiguous, narrow the
construct before scaling. Otherwise retain a candidate definition and reserve
fresh natural cases for a separately designed generalization study. Do not
automatically start another full-corpus labeling run or human audit.

## Implementation and Provenance

`controlled_headline_cases_v1.json` contains the authored cases, fixed targets,
and shared-claim evidence. `controlled_headline_benchmark.py build` creates
masked packets, guide, author key, and a manifest in a new directory.
`controlled_headline_benchmark.py evaluate` checks frozen reader outputs and
creates separate result artifacts. Both commands refuse output overwrite.
No corpus labels, credentials, API clients, market files, or web access are
needed. Agent content readings do not alter the existing sentiment rubric.

## Results

Completed 2026-12-23. The pre-answer version of this document remains frozen
as `artifacts/controlled_headlines_v1/PROTOCOL.md`; its original source hash
is in the bundle manifest. Results below were added afterward. Source cases,
masked packets, author key, guide, and reader answers have not been revised.

### Pre-Freeze Design Review

A separate agent reviewed the author cases, not the masked reader answers.
Its [design critique](CONTROLLED_BENCHMARK_DESIGN_REVIEW_V1.md) identified a
group-scope shift, event/state aspect ambiguity, and overlapping secondary
codes under A/B reversal. Before freeze, the release pair's determiner and
the road pair's aspect were aligned. Receipt-versus-granting permission had
also been corrected during authoring. The guide now specifies direction-
independent diagnostic codes, with explicit impact limits taking precedence
over generic omissions. This is a coding convention, not discovery of
disjoint natural categories. All earlier critique and resolutions are retained.

### Masked Reader Results

Both readers covered all 24 pairs. Packet, guide, answer hashes, exact quotes,
schemas, and declarations of masking passed validation before key joining.
They were separate agent sessions, not independent human raters or a comparison
of different models. No SPY, emotional-tone, or investor-belief labels were
requested or inferred.

| Measure | Agent 1 | Agent 2 |
|---|---:|---:|
| Primary matches to author intent | 24/24 | 24/24 |
| Same-information recall | 8/8 | 8/8 |
| Different-information recall | 16/16 | 16/16 |
| Secondary-code matches to author convention | 24/24 | 24/24 |
| Unclear primary answers | 0 | 0 |
| Ambiguity flags | 0 | 0 |

Each family has four matching primary and secondary answers from each reader.
Reader-to-reader primary and secondary agreement are both 24/24. This is
recovery of deliberately designed answers, **not 100% validated accuracy on
news**. The parent inspected all 48 rationales and confound notes, not just
the empty disagreement queue. They preserve key limits: reported success is
not verified success; lack of a limit clause does not assert an unlimited
outcome; reopening a terminal does not reopen a different refinery; clause
order alone does not establish a different event sequence. No post-result
stimulus repair, exclusions, or answer changes were made.

### Surface-Shortcut Countercheck

The protocol already warned about conspicuous edits. A supplementary audit,
not an original primary endpoint, makes that limitation concrete. Before
reader scores were opened, a fixed lowercase alphanumeric word-multiset rule
was implemented: predict same only if both bags of words are identical.
No fitting, thresholds, or search over rules was used.

- Always predicting different matches 16/24 author targets (66.7%).
- The word-bag rule matches 20/24 (83.3%): all 16 different-information pairs
  and all four clause-order pairs. It misses all four paraphrase controls.
- Its different-information recall is 100%, same-information recall 50%.

Thus high raw agreement is easy on this pilot. The agents' four additional
matches are conservative paraphrases, not a demonstration of deeper economic
interpretation. Word bags themselves do not preserve meaning: exchanging who
attacks whom can leave the same word bag. This audit is a test of benchmark
difficulty, not a proposed semantic classifier or a statistical comparison.

### What We Can Now Use

The following are candidate operational distinctions for the next text study:

| Contrast | Example or rule | Interpretation limit |
|---|---|---|
| Effort vs achievement | Working to foil an attack vs reporting it foiled | Neither confirms the speaker's truth; achievement need not imply broad de-escalation. |
| Possibility vs asserted event | Bridge at risk of collapse vs reported collapsed | This is changed information, not pure framing. |
| Harm vs bounded impact | Depot damage, with or without a reported supply-impact limit | Absence of the limit does not assert supply disruption. |
| Selection vs emphasis | Omit stalled talks vs reorder both retained clauses | Compatible extra facts still change information; order alone does not measure a reader's reaction. |

The pilot supports these definitions being usable in clear synthetic cases.
It does not establish their prevalence in C, their independence, an emotional
valence axis, source bias, framing effects, or improved market prediction.
We have not evaluated the local DeepSeek sentiment model on these pairs, and
the earlier deferred human-reference test remains deferred. Do not apply
these synthetic answer targets as new labels to the real corpus.

### Next Decision

Do not expand the synthetic benchmark or optimize it for a perfect score.
The next substantive discriminator is transfer to a modest, outcome-blind
sample of natural headlines: can the same definitions describe explicit
claims and their status without inventing unseen outcomes, and distinguish
fact selection from fact-preserving emphasis in genuine counterpart pairs?
Existing casebook examples are development material, not held-out evidence.
That next study should preserve ambiguous/unmatchable items and compare
against simple surface cues. A high transfer yield is not assumed. No new
full-dataset labels, paid inference, human audit, or market test was started.

### Reproduction and Outputs

```bash
python -m research.sentiment.controlled_headline_benchmark build
python -m research.sentiment.controlled_headline_benchmark evaluate \
  --reader agent_1=research/sentiment/artifacts/controlled_headlines_v1/reader_1 \
  --reader agent_2=research/sentiment/artifacts/controlled_headlines_v1/reader_2
python -m research.sentiment.controlled_headline_shortcuts
python -m unittest research.sentiment.test_controlled_headline_benchmark \
  research.sentiment.test_controlled_headline_shortcuts
```

Use the `fnlp` environment. Give new `--output` directories to reproduce a
run; existing output directories cannot be overwritten. For an exact rebuild,
use the frozen `PROTOCOL.md` snapshot via the Python `build_bundle` function;
the living document now includes these results. Reader answers are frozen
inputs, not regenerated by the evaluator. `--reader` order corresponds to
packet 1 then packet 2; swapping them fails packet-hash validation.

- [Frozen protocol](artifacts/controlled_headlines_v1/PROTOCOL.md)
- [Masked reader packet](artifacts/controlled_headlines_v1/reader_1_packet.json)
- [Author cases and shared-claim ledger](controlled_headline_cases_v1.json)
- [Results and provenance](artifacts/controlled_headlines_v1/results_v1/summary.json)
- [All scored answers](artifacts/controlled_headlines_v1/results_v1/scored_answers.json)
- [Review queue](artifacts/controlled_headlines_v1/results_v1/REVIEW_QUEUE.md)
- [Shortcut audit](artifacts/controlled_headlines_v1/shortcut_audit_v1/summary.json)

Nineteen new tests and 126 preceding probe/regression tests pass together
(145 total). Checks include side counterbalance, masking, quote validity,
complete ID coverage, class-specific scoring, uncertainty handling, immutable
artifacts, validation before opening the key, and the shortcut's failure modes.
Original labels, frozen human reference, prior market results, and original
text-feature parquet retain their pre-pilot hashes.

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

Pending. This protocol is frozen into the built packet before reader answers.

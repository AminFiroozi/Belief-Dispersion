# Natural Transfer Design Review v1

Reviewed 2026-12-23, pre-freeze. Scope: `NATURAL_HEADLINE_TRANSFER_V1.md`
only; no corpus headlines, market panels, secrets, sampler/evaluator code, or
reader outputs inspected. No labeling performed. These are design risks, not
observed implementation defects. This is an exploratory pilot, not validation.

## Findings and Suggested Fixes

1. **Status/role mapping needs an explicit scoring contract.** Threats, plans,
   ongoing efforts, and attributed outcomes can be confused even with the
   current cautions. Role precedence is mentioned but not specified, nor is
   whether a claim permits multiple roles. Before freezing, specify cardinality,
   precedence if used, and that status describes what the quoted claim asserts,
   independently of attribution and verification. Preserve actor, beneficiary,
   negation, and outcome scope. Define exact agreement on sets of `(status,
   role)` combinations, not separate marginal sets that lose their association.
   Keep headline-level insufficiency/uncertainty distinct from claim status
   `unspecified`; define empty-set and three-claim-cap handling.

2. **Exposure exclusions can silently leave a contaminated natural sample.**
   Hashes document the inputs but do not establish completeness. Require an
   explicit inventory of expected exclusion artifacts, readable required fields,
   and the same normalization for exclusions and sampling; stop on missing or
   unreadable required inputs. Report exclusion counts and overlaps by reason,
   with ID/text exclusions applied before both sampling and retrieval. Preserve
   the existing warning about undocumented exposure and near-paraphrases:
   outcome-blind selection is not independent holdout validation.

3. **Retrieval failure and technical failure must remain distinguishable.**
   Log all twelve anchor slots with separate outcomes for no eligible candidate,
   no positive overlap, and successful retrieval. Treat invalid timestamps,
   empty TF-IDF vocabulary, missing source/topic, and computation errors as
   explicit data/implementation issues, not semantic nonmatches. Freeze TF-IDF
   parameters, fitting population, normalization, source-identity rules, and
   tie-breaking before readings. Keep semantic rejection/uncertainty after
   retrieval separate from search failure; neither permits replacement searches.

4. **Agreement denominators need to be fixed before outputs arrive.** Report
   counts and denominators for 24 sampled singles, twelve search slots, unique
   retrieved pairs, and pairs jointly accepted as the same development. Define
   information judgments as conditional on a supported same-development reading;
   retain related-topic/unclear cases outside that conditional comparison and
   visibly in the full accounting. Show joint strict-match yield over all slots
   as well as over unique pairs. Do not mix these units. For each role, show both
   readers' positive counts and intersection/union counts; zero union is N/A for
   an intersection/union ratio. Specify invalid/missing-answer treatment before
   scoring, never silently drop cases or count missingness as agreement.

5. **Repeated titles can make apparent replication misleading.** Report slot
   reuse and unique title/ID/pair counts alongside agreement. A counterpart
   appearing in several pairs is not several independent pieces of evidence;
   different recorded sources also do not establish editorial independence.
   Keep arm/topic summaries descriptive, without prevalence or precision claims.

6. **Surface diagnostics and parent review can invite overclaim.** Freeze the
   word-bag prediction rule before reading answers; do not tune it to agreement.
   Keep frozen-reader results separate from the parent's interpretive overlay,
   without treating reconciliation as gold. Define the strict-counterpart count
   used in reporting, but no count can establish a pure framing effect: natural
   titles can differ in facts, scope, attribution, and timing. Report feasibility,
   observed ambiguity, and reproducibility only, not semantic accuracy, causal
   effects, corpus-wide validity, or authorization for scaled measurement.

No protocol/code changes made. Parent owns local sampler/evaluator implementation.

## Parent Resolution Before Freeze

The guide specifies one role per extracted claim, precedence for explicit
limits, achieved-outcome requirements, and recording the three-claim cap.
The protocol now fixes joint status/role (and attribution) sets, empty-set and
zero-union handling, strict pair/slot denominators, and the word-bag baseline.
The sampler requires all inventoried exclusion files to contain supported
ID/text fields, records separate ID/text overlap counts, and logs data/technical
retrieval issues separately. Integration rejects invalid or missing answers.
The exposure, source-independence, and lack-of-gold limitations remain.

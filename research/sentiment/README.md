# General-News Sentiment Validation

## Current Exploration

For a new collaborator, start with the [student handoff](../STUDENT_HANDOFF.md)
and [shared labeled-data guide](../../data/SENTIMENT_DATA.md). The
[presentation](presentations/neutrality_and_natural_headlines_v1/README.md)
summarizes the evidence and its limits with the original figures.

For the language-first phase, start with the
[research journey and idea ledger](../RESEARCH_JOURNEY.md) and
[exploration round 1](EXPLORATION_ROUND_1.md). They distinguish new exploratory
questions from frozen measurement decisions and the previous negative market
results. The original validation history below is retained.

Completed round-1 probes: [compound neutral headlines](HIDDEN_CANCELLATION_V1.md),
[repetition sensitivity](NEWS_ECHO_V1.md),
[news trajectories](NARRATIVE_TRAJECTORIES_V1.md), and
[natural packaging counterparts](PACKAGING_PAIRS_V1.md).
[Parent counterchecks](ROUND_1_COUNTERCHECKS.md) and the
[analytic packaging note](PACKAGING_INVARIANCE_NOTE.md) distinguish empirical
readings, synthetic examples, limitations, and the stopping decisions.

The [neutral-heavy-window follow-up](NEUTRAL_HEAVY_WINDOWS_V1.md) is complete:
all 26 qualifying windows have masked text readings joined back to unchanged
labels, [coverage diagnostics](NEUTRAL_COVERAGE_DIAGNOSTICS_V1.md), and
[parent counterchecks](NEUTRAL_WINDOW_COUNTERCHECKS_V1.md). Start with the
[complete casebook](artifacts/neutral_heavy_windows_v1/analysis_v1/EVIDENCE_CASEBOOK.md)
or the [identical-shape/U-coverage figure](artifacts/neutral_heavy_windows_v1/analysis_v1/matched_shape_unresolved.png).
These are exploratory measurement findings, not new market signals.

The subsequent [controlled headline pilot](CONTROLLED_HEADLINE_BENCHMARK_V1.md)
contains 24 synthetic pairs, a pre-freeze design review, two masked readings,
and a surface-shortcut audit. Both readers recover all author targets, while
a word-bag rule gets 20/24 primary targets. Treat this as a basic definition
check, not validated real-news accuracy. The report links all frozen stimuli,
answers, provenance, and reproduction commands.

[Natural-headline transfer](NATURAL_HEADLINE_TRANSFER_V1.md) follows with 24
newly sampled titles and all twelve counterpart-search slots, retaining one
retrieval failure and ten unconfirmed/unmatched episodes. Readers agree on
claim status-role sets for 22/24 titles but obtain no information-equivalent
natural pair. Read the [complete casebook](artifacts/natural_headline_transfer_v1/analysis_v1/CASEBOOK.md)
and [parent counterchecks](NATURAL_TRANSFER_PARENT_CHECKS_V1.md) for segmentation
limits and the decision to stop fixed lexical retrieval without tuning.

This package measures a headline's implied near-term direction for the
S&P 500/SPY under the rubric in `GENERAL_NEWS_RATER_GUIDE.md`. The reference
asset remains provisional; a different asset requires a new validation rubric
and labels.

## Files

- `data/general_sentiment_v1_rater_1.csv` and `..._rater_2.csv`: completed,
  independently rated and differently ordered human sheets.
- `data/general_sentiment_v1_agent_adjudication.csv`: reasoned decisions for
  all 96 rater disagreements, approved as the working adjudication.
- `data/general_sentiment_v1_reference.csv`: 240-row working reference, built
  from 144 agreements and 96 adjudications without opening the hidden key.
- `research/sentiment/GENERAL_NEWS_ADJUDICATION_V1.md`: adjudication scope and
  limitations.
- `research/sentiment/DEVELOPMENT_BENCHMARK_V1.md`: development-only model
  comparison and current decision.
- `research/sentiment/HOLDOUT_PROTOCOL_V1.md` and `HOLDOUT_RESULT_V1.md`:
  frozen DeepSeek-only test and its failed measurement gate.
- `research/sentiment/GENERAL_NEWS_RATER_GUIDE_V2.md` and
  `UC_BOUNDARY_REVIEW_V2.md`: post-hoc `U`/`C` rule and review.
- `data/general_sentiment_v2_reference.csv`: 240-row exploratory label
  overlay; it does not change the frozen v1 reference.
- `research/sentiment/build_reference_v2.py`: reproducibly applies the v2
  `U`/`C` review to the hashed v1 reference without reading model outputs.
- `research/sentiment/VALIDATION_PROTOCOL_V2.md`, `V2_HUMAN_REFERENCE.md`, and
  `V2_VALIDATION_RESULT.md`: frozen fresh-test design, final human reference,
  and independent DeepSeek v3 result.
- `data/general_sentiment_v2_validation_rater_1.csv` and `..._rater_2.csv`:
  completed independent human sheets for the fresh 120-headline test.
- `data/general_sentiment_v2_validation_adjudication.csv` and
  `..._reference.csv`: all 38 blinded core-label decisions and the frozen
  120-row reference.
- `data/general_sentiment_v2_validation_model_input.csv`: blinded input held
  for DeepSeek v3 after the human reference is frozen.
- `research/prompts/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md`: approved-rule
  machine prompt; v3 preserves the history of the earlier failed v2 prompt.
- `build_production_input.py`, `run_production.py`, and
  `assemble_production_labels.py`: frozen unique-headline input, concurrent
  resumable API labeling, and validated record-level assembly.
- `PRODUCTION_LABELING_STATUS.md`: current completion, hashes, provider
  throughput limitation, and exact resume command.
- `FEATURE_REGISTRY_V1.md`, `PHASE4_COVERAGE_DECISION.md`, and
  `build_distribution_features.py`: pre-outcome feature definitions,
  three-session coverage decision, and tested feature implementation.
- `data/general_sentiment_v1_frontier_input.csv`: separate blank sheet for a
  fresh frontier-model session.
- `data/general_sentiment_v1_key.csv`: local hidden key with record IDs,
  source, date, topic route, and development/holdout split. Never send to raters.
- `artifacts/general_sentiment_v1_sample_manifest.json`: sample design, route
  counts, hashes, and blinding record.
- `research/prompts/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT.md`: machine rubric.
- `research/prompts/FRONTIER_GENERAL_NEWS_RATER_PROMPT.md`: fresh-session handoff.

The 240 rows comprise 80 from each route: accepted substantive topic,
substantive topic awaiting review, and retained `other_unclear`. Each route has
40 development and 40 holdout records. Sampling uses topic, year, and origin
strata, excludes the prior 180-headline topic audit, and selects unique
duplicate groups. The split and strata are hidden from raters. The design is
deliberately balanced for measurement; its class or source proportions are not
estimates of the full news population.

## Human Rating

Give each human rater only their own blank sheet and the guide. Do not send the
hidden key, the other rater's sheet, existing sentiment labels, model responses,
or market outcomes. Keep IDs and headlines unchanged. After both sheets are
complete, checksum them, measure agreement before adjudication, then open the
key. Keep the holdout split sealed until prompts and model choice are fixed.

Validate each completed file against its original blank sheet before analysis:

```bash
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.validate_ratings COMPLETED.csv ORIGINAL_BLANK.csv
```

The generator refuses to overwrite an edited sheet.

Build a new version after any approved adjudication change with
`python -m research.sentiment.build_reference_labels --output NEW_PATH.csv`.
The builder requires an explicit decision for every disagreement and refuses
to overwrite an existing output.

The FOMC 150-headline audit remains separate. It tests a narrower event sample
with an FOMC relevance field and cannot substitute for this broad-news audit.

## Benchmark Runs

All commands are previews by default:

```bash
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.build_validation_sample
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.run_benchmarks deepseek --input data/general_sentiment_v1_development_input.csv --limit 8
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.run_benchmarks frontier --input data/general_sentiment_v1_development_input.csv --limit 8
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.run_benchmarks finbert --input data/general_sentiment_v1_development_input.csv --limit 8
```

Pass `--live` to run a bounded batch; live runs require an explicit `--input`
path. DeepSeek and the frontier backend use `AVALAI_TOKEN` (or
`AVALAI_API_KEY`) from `.env`, the persisted prompt, and an append-only
raw-response audit. DeepSeek uses temperature zero; the Claude frontier
backend omits temperature for API compatibility. FinBERT uses
`ProsusAI/finbert`, records its
resolved model revision, and outputs all three class probabilities, their
positive-minus-negative expected tone, and entropy. The benchmark is textual
financial sentiment, so those probabilities are not calibrated probabilities
of A-E market implication. Both runners resume from completed sample IDs.

A two-headline DeepSeek smoke test completed on 2026-10-30 and wrote valid
ratings plus a raw-response audit log. These two machine ratings are a software
check only; no human comparison or model-quality claim follows from them.
The later 120-headline development benchmark completed for DeepSeek v1,
DeepSeek v2, Claude Sonnet 5.5, and FinBERT. See
`DEVELOPMENT_BENCHMARK_V1.md`; the earlier
two-headline smoke outputs are separate and are not part of that comparison.

The default outputs and audit logs are local ignored JSONL files in `data/`.
The manifest hashes define the frozen input package.

## Model Decision

Final measurement choice (2026-11-20): use `deepseek-v4.1-flash` with the
frozen v3 prompt as the scalable headline labeler. On the fresh independently
rated test it produced 94/116 exact usable-headline labels (81.0%), nominal
kappa 0.667, and `C` versus non-`C` balanced accuracy 84.8%; it passed every
applicable predeclared gate. Sonnet 5.5 and the model cascade remain deferred,
and FinBERT remains a text-tone diagnostic. The older v1 holdout failure is
preserved in `HOLDOUT_RESULT_V1.md`; the revised rule and fresh v2 test, not a
reinterpretation of that result, support the new decision. No market outcome
entered the measurement stage. This closes manual sentiment auditing; the next
work is production labeling, feature construction, and outcome-blind coverage
checks.

The FinBERT checkpoint's [model card](https://huggingface.co/ProsusAI/finbert)
documents its positive, negative, and neutral outputs and Financial PhraseBank
training target.

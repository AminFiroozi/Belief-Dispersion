# General-news sentiment: DeepSeek v1 holdout protocol

Frozen before opening the 120-headline holdout model results on 2026-11-13.
This is a measurement validation exercise, not a test of market predictiveness.

## Instrument and inputs

- Sole tested instrument: AvalAI `deepseek-v4.1-flash`, temperature `0`, batch
  size `8`, up to `3` attempts per batch, using only blinded `sample_id` and
  `headline`. No Sonnet, FinBERT, cascade, topic metadata, dates, sources,
  reference labels, or market outcomes enter the rating request.
- Prompt: `research/prompts/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT.md`, SHA-256
  `7c149b78ad31551b76566c8508be9a35f2b9cfd7519b784cde9071ff7d576911`.
- Runner and parser: `research/sentiment/run_benchmarks.py`, SHA-256
  `4b005a79488374d3ef771183c94281e1cdd391f0c7c6abc2134ce941a7302cc6`.
- Holdout evaluator: `research/sentiment/evaluate_holdout.py`, SHA-256
  `6781aeceb8e1c524f258e0119b2d232b5c2a0d2b12dab7647073cf7a32b21c06`.
- Working reference: `data/general_sentiment_v1_reference.csv`, SHA-256
  `fa3a677172e827e52e44b17c1b1b7646608bb73f731b39ff367473504bbcf141`.
  The reference combines 144 human agreements with 96 project-lead-approved
  agent adjudications; it is not an independent third-human gold standard.
- Development input SHA-256:
  `eb1d806d6b04e65d6fab681e6e9e0531d4c38edc36a72fb2f4cbc986acf6f46f`.
  The development result was 72/120 exact (60.0%), nominal kappa 0.423,
  reference-`U` recall 52.4%, and reference-`U` precision 89.2%.

Generate the holdout input with `build_development_input --split holdout`.
The split is selected using the local hidden key; the resulting model input
must contain exactly 120 rows and only `sample_id,headline`. The runner must
write to new holdout-only JSONL and audit paths, and refuse an output/audit
resume whose input/model/prompt hashes differ. Do not change the frozen files
after this point for the primary holdout evaluation.

## Predeclared decision rule

All of these conditions must hold for the instrument to pass the *working
measurement gate* on this deliberately balanced sample:

1. All 120 IDs receive exactly one schema-valid A-E/U response. No unresolved
   parse or API failure, missing ID, duplicate ID, or cross-split ID.
2. Exact A-E/U agreement with the working reference is at least 60%.
3. Exact agreement exceeds the same holdout's always-`U` accuracy by at least
   5 percentage points. This guards against apparent success driven only by
   the frequent `U` class.
4. Nominal Cohen's kappa is at least 0.40.
5. Recall on reference `U` is at least 50%, and precision of predicted `U`
   is at least 80%. A metric undefined because a class is absent fails its
   corresponding gate.

These are pragmatic development-anchored operating thresholds, not a power
calculation or proof of latent sentiment validity. Report every metric, the
full confusion matrix, reference/model class counts, and non-`U` accuracy even
if a gate fails. No threshold or label may be changed after seeing holdout
results. Report uncertainty and the sample's intentional route balancing;
do not extrapolate these class proportions to the full news population.

## Stability and scope

Before broad production labeling, perform a separate repeatability audit on
20 holdout headlines selected by ascending SHA-256 of `sample_id`, without
using their labels. With the same model/prompt/temperature in a fresh run,
require at least 18/20 identical A-E/U labels. Record model-reported version
and timestamps where available. This is a secondary production gate and must
not be used to tune or reinterpret the primary holdout result.

Passing the measurement gate only supports using DeepSeek v1 as a provisional
scalable instrument. It does not establish that sentiment dispersion predicts
returns, volatility, or any other market outcome.

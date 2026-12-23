# General-news sentiment: development benchmark

Status: development only. No holdout labels, market outcomes, or article bodies
were used. The development input has 120 blinded headlines, selected by
`build_development_input.py` from the frozen 240-row sample. It contains only
`sample_id` and `headline`; the input SHA-256 is
`eb1d806d6b04e65d6fab681e6e9e0531d4c38edc36a72fb2f4cbc986acf6f46f`.
The working reference is the approved two-rater-plus-agent adjudication;
see `GENERAL_NEWS_ADJUDICATION_V1.md`. The development reference has
`U=63`, `B=27`, `C=25`, `D=5`, and no `A` or `E`.

## Results

| Benchmark | Exact match | Nominal kappa | Reference `U` recall | Reference `U` precision | Notes |
| --- | ---: | ---: | ---: | ---: | --- |
| DeepSeek v1 prompt | 72/120 (60.0%) | 0.423 | 33/63 (52.4%) | 33/37 (89.2%) | 39/57 exact on reference non-`U` |
| Claude Sonnet 5.5 | 58/120 (48.3%) | 0.327 | 9/63 (14.3%) | 9/9 (100%) | 49/57 exact on reference non-`U` |
| DeepSeek v2 prompt | 51/120 (42.5%) | 0.220 | 12/63 (19.0%) | 12/21 (57.1%) | 39/57 exact on reference non-`U` |
| DeepSeek `U`, else Sonnet | 80/120 (66.7%) | 0.516 | 35/63 (55.6%) | 35/39 (89.7%) | Exploratory post-hoc cascade; 45/57 exact on reference non-`U` |
| Always `U` | 63/120 (52.5%) | 0 | 63/63 | 63/120 | Trivial class-frequency baseline |
| FinBERT argmax | Not comparable | Not comparable | Cannot abstain | Cannot abstain | 30/57 (52.6%) on determinate reference after mapping negative/neutral/positive to B/C/D |

For DeepSeek v1, 30 of 63 reference-`U` items received a definite prediction:
23 `C` and 7 `B`. Its other exact matches were `B=23`, `C=14`, `D=2`.
Accuracy by hidden development sampling route was 47.5% auto-accept,
75.0% model-review, and 57.5% retained other/unclear (40 per route). These
strata are small and the sample is balanced by design; neither the overall
class rates nor route accuracies estimate population performance. Agreement
was 73.9% on the 73 development items where both human raters initially
agreed, but only 38.3% on the 47 requiring agent adjudication. This reflects
reference difficulty as well as model behavior.

The v2 prompt was a single development-stage attempt to clarify `C` versus
`U` and avoid unsupported risk extrapolation. It predicted `C` for 81/120
items and `U` for only 21/120, so it **worsened** the intended boundary. V1
was correct and v2 wrong on 39 paired items; v2 was correct and v1 wrong on
18. An exploratory exact paired binomial test gives p=0.0075. V1 remains the
better candidate of these two prompts; v2 should not replace it.

FinBERT (`ProsusAI/finbert`, revision
`0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031`, transformers 4.39.3)
produced negative/neutral/positive **text-tone** probabilities. Its argmax
predicted mapped `B=53`, `C=51`, `D=16`. On the 63 reference-`U` items its
mean maximum class probability was 0.783, but those probabilities are not
calibrated market-implication confidence. It has no `U` output and does not
measure A/E intensity, so it is a diagnostic baseline, not an interchangeable
replacement for the intended labeler.

Claude Sonnet 5.5 was run through AvalAI with the same v1 LLM prompt and
blinded input as DeepSeek. The request omitted `temperature` for Claude API
compatibility. It was very good on the determinate reference: all 27 `B`
items and 49/57 non-`U` items were labeled exactly. But it called only 9/63
reference-`U` items `U`; 45 became `C` and 9 became `B`. Thus Sonnet alone is
not a better base labeler for the current six-class task. DeepSeek alone was
correct and Sonnet wrong on 28 paired items; the reverse occurred on 14
(exploratory paired p=0.0436).

An exploratory cascade uses DeepSeek's label only when it is `U`; otherwise
it uses Sonnet's label. This reaches 80/120 exact matches, versus 72/120 for
DeepSeek alone. It is a **post-hoc rule chosen on development data**, not
confirmatory evidence. The decision must be frozen before evaluating it on
holdout. Do not report the paired p-value for this selected rule as an
unbiased test of improvement.

## Decision and limits

Working choice (2026-11-13): proceed with DeepSeek v1 as the **sole** scalable
labeler for the next measurement phase. Sonnet and the post-hoc cascade are
deferred alternatives, not part of the current labeling or holdout protocol.
This is a provisional development-based choice, not validation of the final
instrument. DeepSeek's gain over always-`U` is only 9/120 on this sample,
and its `U` recall is low. The reference
incorporates agent adjudication approved by the project lead, not a third
independent human rating. Freeze the v1 model ID, prompt, scoring rules, and
holdout success criteria before opening holdout results. No market
predictiveness follows from these measurement results.

The benchmark was run with `--live`, development input, and separate output
and audit paths for each model/prompt. The runner resumes by sample ID. On a
fresh worktree, create the blinded development input; after model outputs
exist, reproduce the metrics with:

```bash
python -m research.sentiment.build_development_input
python -m research.sentiment.evaluate_development
python -m research.sentiment.evaluate_development --deepseek data/general_sentiment_v1_development_deepseek_v2.jsonl
```

The JSONL outputs and API audit logs are local ignored files. Their audit
records preserve input hash, model, prompt hash, timestamps, requests, and
raw responses. V1 prompt SHA-256:
`7c149b78ad31551b76566c8508be9a35f2b9cfd7519b784cde9071ff7d576911`.
V2 prompt SHA-256:
`26bf57b5d74c0359a4033ff1eaceae5b0bb7d8752f2f05e11c9d9ecdc929f097`.
Sonnet used the v1 prompt hash and model ID `claude-sonnet-5-5`.

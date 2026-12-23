# General-news sentiment v2 human reference

Status: final human audit completed and frozen on 2026-11-20 before the
DeepSeek v3 candidate was run.

## Pre-adjudication agreement

Both completed sheets passed the frozen schema and headline-integrity checks.
Two accidental headline-string edits in rater 1's file were restored exactly
from the blinded key before measuring agreement; no rating was changed.

| Measure | Result |
| --- | ---: |
| Usability | 115/120 (95.8%) |
| Relevance, jointly usable | 91/115 (79.1%) |
| Exact A-E/U sentiment, jointly usable | 88/115 (76.5%) |
| Nominal sentiment kappa | 0.595 |
| `C`/`U`, when both selected `C` or `U` | 53/56 (94.6%) |

The frozen human gate required at least 70% exact sentiment agreement and
kappa of at least 0.50. Both conditions passed.

## Adjudication

There were 38 disagreements in usability, relevance, or sentiment. They were
resolved from headline text and the frozen guide only, without access to the
DeepSeek v3 output or market outcomes. Most arose because rater 1 allowed a
more remote market channel for local or company-specific news while rater 2
more strictly applied the near-term broad-SPY standard. The final decisions
apply the latter standard while retaining `U` for consequential questions
whose outcome is genuinely unresolved.

The final reference contains 116 usable and four unusable headlines. Among
usable headlines it contains `B=28`, `C=71`, `D=11`, and `U=6`. It contains
no `A` or `E`, so the independent test does not establish performance on
extreme-intensity labels.

## Frozen artifacts

- Rater 1: `7e74e70e1eda200e96bb80abf255d6f4375d9c98393c8038197c0a82493d7fd7`
- Rater 2: `33b48fab39ab4300b6f4627495b388d009849b56c35fab6d65fbaea097509896`
- Adjudication: `c868a0eeae1905b88a4a1a357465d33eae0eae1150b53e93d7ce904a42b02179`
- Reference: `8e1f6063fc498ea96c5b4649daca72b09edd6d61b7c8c92adc568688c01ec1d8`

`data/general_sentiment_v2_validation_adjudication.csv` preserves both raw
ratings and a reason for each decision. The immutable model comparison target
is `data/general_sentiment_v2_validation_reference.csv`.

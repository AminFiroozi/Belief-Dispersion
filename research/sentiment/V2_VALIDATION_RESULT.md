# General-news sentiment v2 validation result

Status: final independent measurement result, completed 2026-11-20. DeepSeek
v3 passed every applicable predeclared gate. This closes the manual sentiment
audit phase.

## Human reference

The two raters agreed exactly on 88/115 jointly usable sentiment labels
(76.5%), with nominal kappa 0.595. Both exceeded the frozen human gate of 70%
and 0.50. All 38 core disagreements were adjudicated from headline text and
the frozen guide before any model output was obtained. The reference contains
116 usable and four unusable headlines; usable labels are `B=28`, `C=71`,
`D=11`, and `U=6`.

## Predeclared decision

| Gate | Result | Threshold | Pass |
| --- | ---: | ---: | :---: |
| Schema-valid unique responses | 120/120 | 120/120 | Yes |
| Usability accuracy | 118/120 (98.3%) | Descriptive when fewer than 5 reference unusable | n.a. |
| Exact A-E/U, reference usable | 94/116 (81.0%) | >=65% | Yes |
| Gain over always-`C` | +19.8 pp | >=5 pp | Yes |
| Nominal kappa | 0.667 | >=0.40 | Yes |
| `C` versus non-`C` balanced accuracy | 84.8% | >=65% | Yes |
| `U` recall / precision | 83.3% / 55.6% | Descriptive unless both sides have >=10 `U` | n.a. |

The overall decision is **pass**. Passing validates a provisional scalable
headline-implication instrument. It does not validate the dispersion
hypothesis, establish causality, or establish prediction of market outcomes.

## Supporting metrics

- Exact sentiment 95% Wilson interval: 73.0-87.1%.
- Always-`C` baseline: 71/116 (61.2%; 95% CI 52.1-69.6%).
- Kappa 95% bootstrap interval: 0.537-0.782.
- `C` versus non-`C` balanced-accuracy bootstrap interval: 77.8-91.3%.
- Relevance agreement on 114 jointly usable rows: 96/114 (84.2%; 95% CI
  76.4-89.8%).
- Directional agreement where both labels were determinate: 91/104 (87.5%;
  95% CI 79.8-92.5%).
- `U` recall: 5/6 (83.3%; 95% CI 43.6-97.0%).
- `U` precision: 5/9 (55.6%; 95% CI 26.7-81.1%).

## Confusion matrix

Rows are the human reference and columns are DeepSeek predictions on the 116
reference-usable headlines. `N` means DeepSeek marked the headline unusable.

| Reference | A | B | C | D | E | U | N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| B | 2 | 18 | 5 | 0 | 0 | 3 | 0 |
| C | 0 | 6 | 62 | 0 | 0 | 1 | 2 |
| D | 0 | 0 | 2 | 9 | 0 | 0 | 0 |
| E | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| U | 0 | 0 | 1 | 0 | 0 | 5 | 0 |

The lack of reference `A` and `E` cases means this test does not validate
extreme-intensity labels. The small `U` sample also makes its precision and
recall estimates uncertain. These are declared limitations, not reasons for a
post-result relabeling or another audit.

## Reproducibility

- Frozen reference SHA-256:
  `8e1f6063fc498ea96c5b4649daca72b09edd6d61b7c8c92adc568688c01ec1d8`.
- Frozen DeepSeek output SHA-256:
  `caeac8beb9bb06523f47a29c360319ccb26b357e366bd373a31609884fb80ce8`.
- Append-only API audit SHA-256:
  `be23072b198de1c91f4b0461dcf911674d2ada200165ca77917b5bf16d9ddd81`.
- Prompt and model-input hashes remain those recorded in
  `VALIDATION_PROTOCOL_V2.md`.

Reproduce the metrics with:

```bash
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.evaluate_validation_v2
```

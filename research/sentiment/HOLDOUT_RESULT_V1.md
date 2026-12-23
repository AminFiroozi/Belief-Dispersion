# General-news sentiment: DeepSeek v1 holdout result

The evaluation followed `HOLDOUT_PROTOCOL_V1.md`, frozen before the 120
blinded holdout headlines were rated. The run used only DeepSeek v1, with no
prompt or threshold change after opening results. All 120 model responses
passed schema and ID-order validation across 15 batches. No market outcomes
were used.

## Measurement result

| Predeclared check | Result | Threshold | Pass |
| --- | ---: | ---: | :---: |
| Complete, valid labels | 120/120 | 120/120 | Yes |
| Exact A-E/U agreement | 79/120 (65.8%) | >=60% | Yes |
| Gain over always-`U` | 15.8 percentage points | >=5 points | Yes |
| Nominal Cohen's kappa | 0.491 | >=0.40 | Yes |
| Reference-`U` recall | 40/60 (66.7%) | >=50% | Yes |
| Predicted-`U` precision | 40/51 (78.4%) | >=80% | **No** |

**Overall predeclared gate: failed.** The precision miss is one item relative
to the 41/51 needed to clear 80%, but the threshold must not be relaxed after
seeing the result. The 95% Wilson interval for exact agreement is 57.0-73.7%;
for predicted-`U` precision it is 65.4-87.5%. These intervals convey sampling
uncertainty, not a change to the decision rule.

The holdout reference contains 60 `U`, 32 `C`, 21 `B`, and 7 `D` labels.
DeepSeek predicted 51 `U`, 32 `C`, 29 `B`, 7 `D`, and 1 `A`.
Non-`U` exact accuracy was 39/60 (65.0%); coverage on determinate reference
items was 49/60 (81.7%).

| Reference \\ Prediction | A | B | C | D | E | U |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 0 | 0 | 0 | 0 | 0 | 0 |
| B | 1 | 18 | 1 | 0 | 0 | 1 |
| C | 0 | 4 | 16 | 2 | 0 | 10 |
| D | 0 | 0 | 2 | 5 | 0 | 0 |
| E | 0 | 0 | 0 | 0 | 0 | 0 |
| U | 0 | 7 | 13 | 0 | 0 | 40 |

Most false predicted-`U` labels are reference `C` (10/11), while most
missed reference-`U` labels became `C` (13/20). That identifies the `U`/`C`
boundary as a measurement issue for follow-up, not permission to revise this
holdout's reference or rerun a tuned prompt as if it were a fresh test.

## Interpretation and next step

DeepSeek v1 improved on the always-`U` baseline and held up reasonably on
exact agreement, but it did not satisfy every predeclared quality criterion.
Do not present it as a fully validated production sentiment instrument. A
blinded human review of `U`/`C` disputes and a versioned rubric or prompt
revision may be warranted; any revised instrument needs a **new** independent
test set or a clearly labeled exploratory analysis. The separate 20-item
repeatability audit in the protocol was not run because the primary gate
failed. These results do not test the dispersion hypothesis or market utility.

## Provenance

- Holdout input SHA-256:
  `496aa45f70c7a5db5b0ca25c4281b78f967deaf1044b8cd5a42d64ac6a562686`.
- Local ignored ratings JSONL SHA-256:
  `26c9659b5a17586b9d4568645311c27cf7752c2db22ede536522ad85eb8351fc`.
- Local ignored raw-response audit JSONL SHA-256:
  `45aafec92d163541f889f9d449b40f1162ba1c5e080f2ea29464c858ee539022`.
- Prompt, parser, evaluator, and working-reference hashes are recorded in
  `HOLDOUT_PROTOCOL_V1.md` and matched at evaluation time.

# Compact-prompt equivalence result v2

Date: 2026-11-20

## Decision

Do not use either compact prompt for the 3,000-item teacher sample. The v2
prompt passes the broad original validation gates, but its loss of the `U`
category changes the sentiment distribution that this study intends to test.
The project has reached its current API credit limit; no further paid labels
are available for this phase.

## Design

- Same frozen 120-item blinded input and human reference as the full v3 check.
- Same `deepseek-v4.1-flash` model and temperature zero.
- Two requests of 96 and 24 items; both succeeded with 120 schema-valid labels.
- Compact v2 preserves the full v3 decision rubric but returns four fields
  instead of seven. Comparison with v3 is descriptive: the prompt and run
  differed, and this is only one set of 120 headlines.

## Results

| Metric | Full v3 | Compact v1 | Compact v2 |
|---|---:|---:|---:|
| Exact sentiment accuracy | 81.0% | 75.9% | 78.4% |
| Nominal kappa | 0.667 | 0.586 | 0.605 |
| C/non-C balanced accuracy | 84.8% | 79.5% | 77.5% |
| Determinate directional accuracy | 87.5% | 80.0% | 82.7% |
| Jointly usable relevance accuracy | 84.2% | 81.0% | 83.6% |
| Usability accuracy | 98.3% | 96.7% | 98.3% |
| `U` predictions | 9 | 0 | 0 |

Compact v2 agrees with full v3 on sentiment for 91 of 120 items (75.8%) and
has 29 sentiment disagreements. It assigns 37 items `B` versus 24 for full
v3. The original minimum accuracy gates were not designed as an equivalence
test and do not override the lost `U` category.

## Available data and next work

The 1,872 completed full-v3 labels are all from the `auto_accept` topic route
and all dated 2020-05-01 through 2020-08-05. Of these, 1,117 have the primary
topic `covid_pandemic`; 320 are `russia_ukraine`; 263 are `iran_israel`.
This is a convenience slice, not a representative sample across routes or
years. A local classifier trained on it may be developed as an exploratory
baseline, but its full-corpus output cannot substitute for validated sentiment
labels. Keep direct-label and model-derived analyses distinct and do not make
paper claims from an unvalidated student model.

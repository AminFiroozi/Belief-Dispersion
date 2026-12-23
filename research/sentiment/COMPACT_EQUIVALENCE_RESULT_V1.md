# Compact-prompt equivalence result v1

Date: 2026-11-20

## Decision

The first compact instrument is not accepted for the budgeted teacher run. It
passes the original minimum validation gates, but its degradation relative to
the validated full v3 instrument is material for a study centered on sentiment
distributions. No 1,000- or 3,000-item purchase is authorized from this result.

## Design

- Same frozen 120-item blinded input and human reference used for v3 validation.
- Same `deepseek-v4.1-flash` model and temperature zero.
- Two API requests: 96 and 24 items.
- Compact output retained usability, relevance, and sentiment but removed
  confidence, ambiguity, and rationale.
- All 120 responses were present and schema-valid.

## Results

| Metric | Full v3 | Compact v1 | Change |
|---|---:|---:|---:|
| Exact sentiment accuracy | 81.0% | 75.9% | -5.2 pp |
| Nominal kappa | 0.667 | 0.586 | -0.081 |
| C/non-C balanced accuracy | 84.8% | 79.5% | -5.2 pp |
| Determinate directional accuracy | 87.5% | 80.0% | -7.5 pp |
| Jointly usable relevance accuracy | 84.2% | 81.0% | -3.2 pp |
| Usability accuracy | 98.3% | 96.7% | -1.7 pp |

The compact and full instruments agreed on sentiment for 75.0% of all 120
items (nominal kappa 0.644). Compact v1 produced no `U` labels, whereas full v3
produced nine. Compact v1 also shifted strongly toward `B` (43 predictions
versus 24 under full v3).

## Interpretation and next test

Compact v1 changed both the output schema and the rubric wording, so this test
does not isolate whether explanations themselves improve ratings. Compact v2
therefore restores the validated v3 decision rubric verbatim and removes only
the three output-heavy fields. A second two-request equivalence test is the
maximum justified next expenditure. The larger teacher run remains blocked
until compact v2 is acceptably close to full v3 and the human reference.

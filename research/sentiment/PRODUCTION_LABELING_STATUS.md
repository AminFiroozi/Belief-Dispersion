# Production sentiment labeling status

Status as of 2026-11-20: the full-corpus paid run is paused for budget control;
1,872 of 171,355 unique normalized headlines have schema-valid DeepSeek v3
ratings. The separate 3,000-headline full-v3 event-window run is complete and
its strict-lag exploratory pilot has been run. The full-corpus run remains paused.

## Frozen inputs

- Selective topic corpus SHA-256:
  `1670001577309a14a4d2a971aedac8d31973490853b38f8f09cf3bb46c5b7fc2`.
- DeepSeek v3 prompt SHA-256:
  `60526606ccf86c2ffbde05759125ac65b48ea6820982b093926be3dae05058b2`.
- Blinded production input SHA-256:
  `01c85ac70007a7a77ed427b36c0aa1011b48859d3d9650bdbd523e2876dba1c3`.

The input has only `sample_id` and `headline`. It contains 171,355 unique
normalized headlines representing 172,039 source records. Groups needed by
accepted topic assignments occur first, followed by model-review and retained
`other_unclear` groups. Topic, source, date, route, and market outcomes are not
shown to the model.

## Current output

The completed rows contain no duplicate IDs or schema violations. These are
early accepted-route rows and must not be interpreted as corpus-wide class
prevalence. Production parsing accepts a response whose complete unique ID set
matches the request even when the provider changes item order; the parser
restores frozen input order before writing. The independent validation path
remains strict about response order.

AvalAI sustained roughly one completed headline per second in the bounded
tests and intermittently returned Cloudflare 502 errors. The runner now uses
explicit timeouts, slower exponential retries, append-only success and failure
audits, and ID-based resumption. At observed throughput, the full run is a
multi-hour to multi-day operation rather than an interactive command.

## Budgeted event-window run

The 1,872 completed full-schema labels are retained. A first prepared
3,000-headline sample allocated 1,000 to each selective route. Before buying
labels, an outcome-blind coverage check found that this sample would add at
most four topic-window cells meeting the five-headline/three-source gate.
It was therefore superseded, with no successful API labels attached to it.

The frozen sample allocates 2,000 to accepted topic families (900
Russia-Ukraine, 900 Iran-Israel, 150 Red Sea-Houthi, 50 Israel-Gaza), plus
500 model-review and 500 other/unclear headlines. It selects disjoint
three-session blocks by topic, year, and source coverage, and samples headlines
by stable hash. It uses only market-session dates, never returns or volatility.
If every sampled headline is usable and directional, it could provide 446
eligible topic-window cells on its own or 610 with existing labels. Realized
coverage with all 4,872 direct labels is 574 topic cells and 471 sampled-news
aggregate cells at the five-directional-headline/three-source gate. This is an event-window
sample, not a representative cross-section of all news.

The completed run used model `deepseek-v4.1-flash` with the validated full
seven-field v3 rubric. "Full v3" refers to the prompt and response schema,
not a larger DeepSeek model; no larger-model comparison was run.
Twelve-headline batches were the most reliable under current provider latency;
48-item batches failed or timed out. The runner recorded successes and failures
separately and resumed by unique headline ID. The API audit does not contain
billed token usage; pricing estimates cannot be treated as actual cost.
The 3,000-row label file SHA-256 is
`c7bd3f3cae588f03536ea97865e1449135755d22e4b93fcae1dbc7d94c8319d3`.
All 3,000 IDs were unique and schema-valid. The sample spans 2020-2025;
2,821 titles are usable, 179 unusable. Of usable titles, 1,310 are rated
market-relevant and 1,511 irrelevant. Label counts are C=1,870, B=684,
U=184, D=74, A=8, E=1, and blank=179 (unusable). These are sample counts,
not population prevalences.

The 2026-11-20 compact-v1 equivalence check is complete. It used two requests
and all 120 responses were schema-valid, but exact human-reference accuracy
fell from 81.0% to 75.9%, kappa from 0.667 to 0.586, and C/non-C balanced
accuracy from 84.8% to 79.5%. It also produced no `U` labels. Compact v1 is
therefore rejected for the teacher run despite passing the broad minimum gates.
Compact v2 restored the full validated rubric while retaining the four-field
response. Its two-request equivalence check returned all 120 labels, but exact
accuracy was 78.4%, C/non-C balanced accuracy 77.5%, and `U` predictions again
numbered zero. Neither compact instrument is approved for the teacher sample.

The existing 1,872 full-v3 labels all belong to the `auto_accept` route and
span only 2020-05-01 to 2020-08-05. Any local classifier built from these
labels is exploratory until it passes evaluation on other routes and years.
See `COMPACT_EQUIVALENCE_RESULT_V2.md` for the comparison.

The exploratory direct-label pilot has been run. To reproduce it with a new
output path, run:

```bash
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.evaluate_budgeted_event_pilot \
  --output tmp/budgeted_event_pilot_recheck.json
```

The pilot compares mean-only and mean-plus-variance models on one-session
absolute returns and five-session realized volatility beginning after the next
complete market session. This conservative lag prevents same-day after-close
headlines from overlapping the target. Selected event windows and overlapping
three-session features limit generalization; no paper-level inference is made
from this pilot alone.

On a pre-2024 training / 2024-2025 test split with a six-feature-session
embargo, the accepted-topic model has 412 training and 141 test cells. Adding
variance to mean, headline count, source count, past realized volatility, VIX,
and topic indicators reduces five-session realized-volatility RMSE from 0.02150
to 0.02097 (incremental OOS R-squared versus mean-only: 0.0492). One-session
absolute-return RMSE falls from 0.01308 to 0.01280 (0.0428). The sampled-news
aggregate has 335 training and 126 test cells; its corresponding incremental
OOS R-squared values are 0.0307 and 0.0264. The full machine-readable result
is in `artifacts/budgeted_event_pilot_results.json`.

These are exploratory error comparisons, not significance tests or causal
effects. Topic cells and forward five-session outcomes overlap; the selected
window sample is nonrepresentative; and labels have not been independently
human-audited on this new sample. Future tests must assess blocked uncertainty,
year/source sensitivity, and whether the gain survives broader coverage.

## Archived full-run command

Run bounded chunks so progress and API cost remain observable:

```bash
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.run_production \
  --batch-size 48 --workers 8 --max-batches 100 --timeout 120 \
  --retry-backoff 20 --live
```

Rerunning the same command skips every completed ID, but this command is
archived and must not be resumed under the current budget decision.

After all 171,355 IDs are complete:

```bash
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.assemble_production_labels
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.build_distribution_features
```

The assembler deliberately refuses a partial output. The feature builder then
creates the pre-registered three-session all-news and accepted-topic cells.

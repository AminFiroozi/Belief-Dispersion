# General-news sentiment v2: independent validation protocol

Status: frozen design prepared 2026-11-20 after project-lead approval of the
v2 `C`/`U` revisions. The human reference was frozen later that day, before
the DeepSeek v3 run. No market outcomes are used. The old 240 headlines are
development material for this rubric and cannot provide new holdout evidence.

## Sample and blinding

The new test contains 120 fresh headlines: 40 each from automatic substantive
topic assignments, substantive assignments awaiting review, and retained
`other_unclear`. Selection is deterministic and balanced across topic, year,
and origin within route. It excludes every record ID and duplicate group in
the v1 sentiment sample and prior topic audit. There is no development split:
all 120 rows are one independent test.

Two humans rate independently from headline text using
`GENERAL_NEWS_RATER_GUIDE_V2.md`. They see no source, date, topic, route,
other rating, machine output, or market outcome. DeepSeek uses the blinded
model input and `GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md`; v3 is named to
preserve the earlier failed prompt-v2 experiment.

Frozen artifacts:

- Rater guide SHA-256:
  `22895e8ee9f2ffb147008bf81081806d874660e1c53c82d1ef1c1413cb20d706`.
- DeepSeek v3 prompt SHA-256:
  `60526606ccf86c2ffbde05759125ac65b48ea6820982b093926be3dae05058b2`.
- Blinded model input SHA-256:
  `8662b039d032d65f9ea5b878b250410a700f448f7813c18b55f444c9cf88f4e0`.
- Rater 1 blank SHA-256:
  `e29436b380a2a7a9352aaebb96fb8b743e9379e6eaedc52595c5de253a257683`.
- Rater 2 blank SHA-256:
  `4221f03a5167040c90a22e84a108d04bcfa9007cbf03f200384721735ba30272`.

Do not run the model before measuring pre-adjudication human agreement and
freezing the human reference. The exact runner code may receive bug fixes, but
the prompt, schema, input, and decision thresholds above must not change after
human reference labels are opened without creating a new protocol version.

Frozen human artifacts:

- Completed rater 1 SHA-256:
  `7e74e70e1eda200e96bb80abf255d6f4375d9c98393c8038197c0a82493d7fd7`.
- Completed rater 2 SHA-256:
  `33b48fab39ab4300b6f4627495b388d009849b56c35fab6d65fbaea097509896`.
- Blinded adjudication SHA-256:
  `c868a0eeae1905b88a4a1a357465d33eae0eae1150b53e93d7ce904a42b02179`.
- Final human reference SHA-256:
  `8e1f6063fc498ea96c5b4649daca72b09edd6d61b7c8c92adc568688c01ec1d8`.

The reference was frozen with 116 usable and four unusable headlines. Its
usable sentiment counts are `B=28`, `C=71`, `D=11`, and `U=6`; there are no
`A` or `E` examples in this test. This limits what the test can establish
about extreme-intensity classification and is reported rather than repaired
with another post hoc sample.

## Reference construction

Measure human agreement before adjudication for headline usability, market
relevance, exact A-E/U sentiment on jointly usable rows, and the `C`/`U`
boundary. Adjudicate every disagreement using headline text only. The
adjudicated reference must preserve both raw ratings and reasons. If exact
human sentiment agreement on jointly usable rows is below 70% or nominal
kappa is below 0.50, stop and revisit the rubric before treating the machine
comparison as confirmatory.

Observed before adjudication: usability agreement 115/120 (95.8%); relevance
agreement 91/115 (79.1%) on jointly usable rows; exact sentiment agreement
88/115 (76.5%); nominal sentiment kappa 0.595; and exact `C`/`U` agreement
53/56 (94.6%) when both raters selected either `C` or `U`. The predeclared
human gate therefore passed. All 38 core disagreements were adjudicated from
the headline and frozen guide without model output or market outcomes.

## Predeclared DeepSeek gate

The candidate passes only if all applicable conditions hold:

1. All 120 IDs receive exactly one schema-valid response with no unresolved
   API, parse, missing-ID, duplicate-ID, or cross-sample failure.
2. Headline-usability accuracy is at least 95%. If fewer than five reference
   headlines are unusable, report this descriptively rather than using it as
   a pass/fail condition.
3. Exact A-E/U agreement on usable rows is at least 65%.
4. Exact agreement exceeds the same test set's always-`C` accuracy by at least
   five percentage points.
5. Nominal Cohen's kappa on usable A-E/U labels is at least 0.40.
6. Balanced accuracy for `C` versus non-`C` is at least 0.65.

Report the full confusion matrix, class counts, relevance agreement,
directional accuracy, and all uncertainty intervals regardless of pass/fail.
Report `U` precision and recall but do not gate on them unless the reference
and model each contain at least ten `U` labels; if both do, each must be at
least 60%. Do not change thresholds, labels, prompt, or reference after seeing
machine results. Passing validates a provisional measurement instrument, not
the dispersion hypothesis or any market prediction.

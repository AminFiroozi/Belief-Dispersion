# Shape Atlas Audit v1

Status: outcome-blind diagnostic packet, 2026-11-20. This is **not** an
independent human validation result and does not change any labels or topic
assignments. It uses only the frozen atlas, headline text, rating metadata,
source/topic metadata, and the market **date calendar**.

## What the first pass found

- 295 eligible accepted-topic rolling cells. They are overlapping observations,
  not 295 independent events.
- 12 distinct high-similarity headline pairs within topic windows, appearing
  in 29 rolling cells. Their titles suggest repeated underlying stories, but
  fuzzy matching alone cannot certify that. A separate 19 cells have exact
  normalized-headline groups repeated across sources; the atlas counts these
  per source, and the exact-story sensitivity gate retains 292 cells.
- Nine cells have an absolute difference over 0.2 between headline-weighted
  and equally source-weighted two-sided polarization.
- The example packet contains 24 outcome-blind selected windows and 385
  window-headline appearances. These examples illustrate the shapes; they are
  not a random sample for estimating label accuracy.

The example windows show why the construct needs care. COVID two-sided cells
can combine reopening and renewed outbreaks. Geopolitical two-sided cells can
combine attacks, negotiations, and ceasefire possibilities. Some apparently
neutral-consensus cells still contain security developments, but their current
labels imply no clear near-term SPY direction. Those are interpretations of
the model labels, not independently verified facts about market reactions.

## Review files and order

1. Rate all rows in `data/shape_atlas_v1_blind_review.csv` using
   `GENERAL_NEWS_RATER_GUIDE_V2.md`. It has 90 unique headlines from six
   complete windows: two-sided, neutral-consensus, and downside-warning
   examples from Iran-Israel and Russia-Ukraine. It deliberately omits model
   labels, dates, sources, and topic/window identifiers. Fill usability,
   relevance, A-E/U, confidence H/M/L, ambiguity Y/N, and brief notes. Leave
   sentiment and relevance blank only for unusable titles.
2. Separately review `data/shape_atlas_v1_story_review.csv`. For each of the
   12 candidate pairs, mark `same_underlying_story` as `Y`, `N`, or `U` and add
   a short reason. This sheet includes source names because it audits story
   duplication, not blinded sentiment.
3. Only after the blinded ratings are complete, use
   `artifacts/shape_atlas_v1_blind_window_key.json` to reconstruct the six
   windows and compare human versus model shape measures. The other files
   `artifacts/shape_atlas_audit_v1_examples.jsonl` and
   `artifacts/shape_atlas_audit_v1_near_duplicate_candidates.jsonl` expose
   model ratings and must not be opened by the headline rater first.

This small, deliberately targeted review can reveal severe window-level
measurement errors. It cannot establish population-wide headline accuracy.
The latter needs a separately drawn stratified random sample across topics,
years, sources, and label classes. No shape/outcome association should be
treated as confirmatory until those validity and dependence checks are done.

## Next locked-design decision

The atlas suggests that a seven-state categorical regression would be too
sparse. The likely primary candidate is continuous two-sided mass
`4*p_negative*p_positive`, always conditional on the mean and relevant-news
count. Ordinal variance is a secondary benchmark, not a privileged measure.
Before locking the exact model, inspect the completed human audit, quantify
near-story duplication beyond exact headline groups, and decide whether the
available independent windows can support a useful estimate. The previously
inspected 2024-2025 pilot remains discovery data.

# Natural Packaging Counterparts V1

Date: 2026-12-23. Bounded exploratory follow-up, **agent-authored, not human
validation**. Result: **one provisional natural focus pair, zero strict splits**.
No sentiment labels, original IDs, or corpus text were changed.

## Fixed Search

The parent supplied exactly four anchors from masked text, not labels, after
`ROUND_1_COUNTERCHECKS.md` and `PACKAGING_INVARIANCE_NOTE.md`. The input is the
26,475-row `artifacts/news_language_v1/headline_text_features.parquet`, SHA256
`5b5f1321253812682e5e4f3b8bdb013ccd7f080e414d38eb32d1e9fefae6527b`.
Selection reads only ID, original headline, clean text, stored publication time,
selective primary topic, and source. Source is preserved, not ranked.

Candidates must share the stored topic and be within **72 absolute stored
hours**, inclusive. Two fixed component-query TF-IDF rankings are interleaved,
deduplicated by original sample ID, and capped at 12 per anchor. Positive cosine
retrieves candidates; it never establishes correspondence. Ties use absolute
hours then sample ID. No alternative query run or widened search was performed.

The text packet/config/hash manifest preceded close reading. All 42 candidate
judgments were authored and frozen at **15:50:39 UTC**, before label reveal at
**15:50:52 UTC**. The freeze remains unchanged. Only the existing usability,
relevance, and equity-sentiment fields were subsequently joined for 46 unique
anchor/candidate IDs. Model rationales were never read. These local checkpoints
document execution order; they are not independent certification of blinding.

## Results

All four anchors have existing labels **Y/R/C**. Counts below describe retrieved
candidates, not independent episodes or prevalence. Full IDs are in the packet.

| Anchor ID suffix | Eligible / read | Factual correspondence before labels | Existing labels after freeze |
|---|---:|---|---|
| `45b895eb56507376` | 74 / 12 | No withdrawal or Rafah-plan counterpart. Iran-consulate, retaliation, and broad Gaza overlap are negatives. | No matched comparison. |
| `b27be3566f6c93e5` | 33 / 12 | No Iraq/Syria proxy-attack-decline title. Red Sea trend/attack overlaps cannot identify the anchor's episode. | No matched comparison. |
| `fafe67777f0e105f` | 6 / 6 | Four probable same-attack titles; none explicitly reports no harm to vessels/personnel. Three report interception/defense, not equivalent to no harm. | In packet order, probable matches are **B/B/B/C**, versus anchor **C**. No complete component pair. |
| `6275ff798ae13142` | 15 / 12 | Nine probable same-sequence titles, including one provisional seizure/release focus pair. | Frozen focus pair **B/C**, versus anchor **C**; another bundled title is **C**. |

The provisional pair is `DUP-16f310ec6cffb260`, "Iran's Navy Says It Briefly
Seized U.S. Drones In Red Sea" (**B**), and `DUP-6c2a00b7a61ffadf`, "Iran releases
drones seized in Red Sea after U.S. Navy intervenes" (**C**). Both have stored
September 2, 2022 times, 48 hours before the anchor. Actor, object, location,
and date support probable same-episode correspondence, not independent verification.
Both are Y/R. The release title retains seizure background and adds intervention;
it omits the anchor's safe-area detail. "Briefly" already bounds seizure duration.
This is a **temporal sequence**, not contemporaneous independent channels.

Among the nine probable drone matches: seven seizure-focused titles are **4 B,
3 C**; the release-focused title and other bundled title are both **C**. These
redundant titles are not nine independent comparisons. Warship attack-only title
`DUP-61473c32a4ae34af` is **B**; the three defensive-action titles are **B/B/C**.
No probable match in either episode has label D or E. Across all 46 revealed rows,
including negatives: **13 B, 22 C, 3 D, 8 U**; all are usable, 38 relevant and
8 irrelevant. The three D rows are not judged episode matches.

## Interpretation And Limits

The B/C focus contrast and warship B/C variation are **consistent with possible
packaging sensitivity**, but do not isolate it causally. They do not reproduce
the synthetic opposite-polarity split: there is **no matched B/D relationship**.
Attribution, wording, omitted details, timing and repeated source coverage remain
confounded; identical C labels do not establish information equivalence either.
No claim-count weighting, numeric sentiment averaging, new ratings, or market
outcomes are used. The no-harm clause qualifies one attack, not a second shock.

Same-episode matches remain title-based inferences. Stored times often have
day-level precision and are not event timestamps. Same-topic blocking, fixed
queries, and the 12-title cap can miss real counterparts; each failed anchor
search is informative only within its own bounded retrieval. Parent context
checks reported after the freeze remain separate: no external article content
was fetched or incorporated into these judgments or headline labels.

## Files And Verification

`probe_packaging_pairs.py` implements `packet`, `freeze`, and `reveal` stages;
`test_packaging_pairs.py` supplies 26 passing tests. Run with
`/home/hamid/.pyenv/versions/fnlp/bin/python -m unittest research.sentiment.test_packaging_pairs -v`.
Tests cover both 72-hour edges, timezones, topic/ID guards, deterministic caps,
text-only projection, no rationale reads, missing/tampered freeze rejection,
empty support, immutable hashes, and exact frozen-packet reproduction.

Artifacts are confined to `artifacts/packaging_pairs_v1/`: `selection_config.json`,
`text_only_packet.jsonl`, `packet_manifest.json`, `authored_judgments.json`,
`judgment_freeze.json`, `revealed_labels.json`, `comparison_summary.json`,
`label_reveal_manifest.json`, and `test_results.json`. Creation refuses overwrite.
Do not rerun creation stages into the frozen directory. No APIs, downloads,
market outcomes, raw edits, or shared research-plan/journey edits were made.

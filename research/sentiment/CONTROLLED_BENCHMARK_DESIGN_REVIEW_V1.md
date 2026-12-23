# Controlled Benchmark Design Review v1

Pre-freeze review, 2026-12-23. Scope: the protocol and 24 authored pairs only;
no sentiment labeling, independent gold validation, reader outputs, builder or
evaluator inspection, external sources, or market data. Findings concern author
intent and plausible readings, not adjudicated labels. Source files unchanged.

## Findings

1. **Medium: event/state ambiguity in `paraphrase_road`.** "Floodwater closes
   the northern road" presents a closure event; "The northern road is closed
   by floodwater" permits a resulting-state reading. An eventive passive reading
   also supports the intended equivalence, so this is not an established wrong
   key. Nevertheless, temporal status is explicitly part of the primary task,
   making this an avoidable ambiguity in a same-information control. Before
   freeze, align aspect explicitly, for example "Floodwater has closed the
   northern road" / "The northern road has been closed by floodwater", retaining
   the unchanged southern-road claim. Otherwise preserve the ambiguity and do
   not interpret an explained disagreement as demonstrated reader error.

2. **Medium: potential group-scope shift in `paraphrase_release`.** "12 detained
   sailors" becomes "the 12 detained sailors". Both preserve the reported count
   and officials' attribution, but the definite form can introduce a salient,
   bounded group and suggest its complete release; the first need not mean all
   members of that group. Neither headline establishes the total number detained,
   so do not equate this with a definite numerical contradiction. Use the same
   determiner on both sides before freeze, or explicitly retain this as a
   presupposition/scope ambiguity rather than a clean paraphrase failure.

3. **Medium: secondary categories overlap, and direction is counterbalanced.**
   `limit_drone`, `limit_border`, `limit_cyber`, and `limit_embassy` all add a
   compatible fact; reading the longer headline toward the shorter also omits
   that fact. This overlaps `omit_shipping`, `omit_talks`, `omit_oil`, and
   `omit_prisoners`. A reader can correctly identify changed information yet
   choose a different secondary label, especially after A/B reversal. Before
   freeze, make the guide explicit about direction-independent classification
   and any precedence of `outcome_limit_added` over `fact_omitted`, or allow
   overlapping diagnostics. Otherwise secondary agreement measures recovery of
   author conventions, not separation of disjoint semantic mechanisms. The
   primary different-information targets are not undermined by this overlap.

## Preserved Limits

- **Resolved, not outstanding: `paraphrase_access`.** The inspected version uses
  "have not yet received permission" on both sides, with only "say" / "report"
  changing. The parent's planned receipt-versus-granting correction is present;
  this review does not reopen it or assume access was exercised.
- **Low, acknowledged overlap:** `forecast_bridge` changes "warn" to "report";
  `forecast_talks` changes "expects" to "says". Speaker identity is retained,
  but speech-act/epistemic presentation also changes. These are valid authored
  information changes, not isolated causal manipulations of tense. Keeping both
  forecast and aim families under `status_change`, as specified, is appropriate.
  `aim_attack` and `aim_inspection` describe ongoing efforts, so the umbrella
  construct should include ongoing attempts, not only prospective actions.
- **Evaluation ceiling:** the eight intended same-information cases are all
  clause reorderings or conservative paraphrases; the other sixteen contain
  conspicuous edits or clause additions/deletions. Agreement is compatible with
  surface-pattern strategies and does not by itself establish robust semantic
  competence, experienced emphasis, or framing effects. Preserve the protocol's
  development-only status, class recalls, separate reader agreement, ambiguity
  review, and prohibition on significance tests, rankings, and generalization.
  Per-family results have four pairs each and are descriptive diagnostics only.
  Author-key agreement is not independent validation; no sentiment-taxonomy or
  market inference follows. No expansion of this bounded pilot is required.

## Parent Resolution Before Freeze

Both release versions now use the same definite group; both road versions
use perfect aspect for the closure. The protocol and reader guide explicitly
make diagnostic types direction-independent and give outcome-limit coding
precedence over generic omission. Ongoing attempts are included under status.
Surface-cue shortcuts and shared-model priors remain limitations. The review
above is preserved as the pre-freeze critique, not erased by these changes.

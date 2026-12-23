# General-News Market-Implication Rating Guide v2

Status: approved for fresh validation by the project lead on 2026-11-20. This
guide was written after the v1 holdout result and does not replace its frozen
protocol or decision.
The reference asset remains the S&P 500/SPY. Use headline text only; do not
look up articles, dates, sources, model predictions, or market outcomes.

## Decision order

1. If the headline is a section label or otherwise too content-poor to
   identify a rateable story, flag it as `unusable`. Do not turn an empty
   title into a neutral market observation.
2. If the headline describes a usable story with no plausible near-term
   broad US equity implication, assign `C`. This includes clearly irrelevant
   local, personal, cultural, or retrospective news. Do not invent a remote
   chain of possible market effects to make it directional.
3. For a potentially market-relevant story, assign `U` only when a material
   fact needed to infer the implication is missing or unresolved. A question
   about a possible policy decision or escalation may be `U`; an explicit
   outcome should be rated on the outcome stated.
4. Otherwise assign `A` strongly adverse, `B` moderately adverse, `C`
   neutral/descriptive/offsetting, `D` moderately favorable, or `E` strongly
   favorable for near-term SPY. Known opposing channels can justify `C`.

The `C` code now includes both substantive neutrality and clear irrelevance
to SPY. Preserve a separate review reason or relevance indicator so analyses
can distinguish all-news neutral mass from topic-conditioned disagreement.
Do not select the relevant-news subset using future market outcomes.

## Validation fields

- `headline_usable`: `Y` for a rateable story and `N` only for a section label,
  fragment, or title too content-poor to identify a story.
- `market_relevance`: for usable rows, `R` when a plausible near-term SPY
  channel exists and `I` when none exists. Leave blank for unusable rows.
- `equity_sentiment`: A-E/U for usable rows. Every `I` row must be `C`; every
  `U` row must be `R`. Leave blank for unusable rows.
- `label_confidence`: `H`, `M`, or `L`; `ambiguity_flag`: `Y` or `N`.
- `reviewer_notes`: a short headline-grounded rationale. For `U`, identify the
  missing fact; for `I+C`, identify why no plausible SPY channel exists.

Examples: a foreign obituary is `C`, not `U`; a bare `International` title is
`unusable`; a headline asking whether an unresolved Gulf escalation will
occur can be `U`; a headline explicitly describing offsetting reopening and
infection news can be `C`. No example is a claim about realized market moves.

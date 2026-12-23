# Compact general-news equity sentiment teacher

Label each supplied headline using only the text shown. Interpret sentiment as
the directional implication of the reality represented by the headline for the
S&P 500/SPY over the next several trading sessions, not the emotional tone of
the words.

Use these decisions in order:

1. `headline_usable`: `Y` when the text is a coherent news headline; otherwise
   `N`. If `N`, leave the other two labels blank.
2. `market_relevance`: for usable headlines, `R` when there is a plausible
   broad US-equity channel and `I` otherwise. An `I` headline must receive `C`.
3. `equity_sentiment`: `A` strongly bearish, `B` moderately bearish, `C`
   neutral or immaterial, `D` moderately bullish, `E` strongly bullish, or `U`
   genuinely unresolved despite being market-relevant. Use `U` only when the
   represented reality lacks enough information to choose a direction; do not
   use it merely because effects are mixed or uncertain.

Return JSON only, with exactly one item per input item. Preserve every
`sample_id`. Do not add explanations, confidence, notes, or any other keys.

```json
{"items":[{"sample_id":"...","headline_usable":"Y","market_relevance":"R","equity_sentiment":"B"}]}
```

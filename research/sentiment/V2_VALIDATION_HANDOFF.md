# General-news sentiment v2: human-rating handoff

The fresh independent test has 120 headlines. Give each person only their own
sheet plus `GENERAL_NEWS_RATER_GUIDE_V2.md`:

- Rater 1: `data/general_sentiment_v2_validation_rater_1.csv`
- Rater 2: `data/general_sentiment_v2_validation_rater_2.csv`

Do not share the other rater's sheet, model input, hidden key, old labels,
DeepSeek output, source/date/topic metadata, or market outcomes. Raters should
not discuss individual rows until both sheets are complete and checksummed.

For every row, fill:

- `headline_usable`: `Y` or `N`.
- `market_relevance`: `R` or `I` when usable; blank when unusable.
- `equity_sentiment`: `A/B/C/D/E/U` when usable; blank when unusable.
- `label_confidence`: `H/M/L`.
- `ambiguity_flag`: `Y/N`.
- `reviewer_notes`: a short headline-grounded reason.

Conditional rules: `I` requires sentiment `C`; sentiment `U` requires `R`.
An unusable row must leave relevance and sentiment blank. Use `N` sparingly,
only when the text does not identify a rateable story.

After both sheets are complete, validate them independently:

```bash
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.validate_ratings_v2 data/general_sentiment_v2_validation_rater_1.csv
/home/hamid/.pyenv/versions/fnlp/bin/python -m research.sentiment.validate_ratings_v2 data/general_sentiment_v2_validation_rater_2.csv
```

Do not run DeepSeek v3 until pre-adjudication human agreement is measured and
the human reference is frozen. This prevents machine labels from influencing
adjudication.

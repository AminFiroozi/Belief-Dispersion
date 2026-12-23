# Offline Sentiment Snapshot Review

The saved rows pass schema, ID uniqueness, input/prompt provenance,
successful-audit coverage, and original batch request-hash checks.
This is a partial run; no market outcomes were inspected.

- Saved labels: 15,885 of 171,355.
- Relevant resolved A-E labels: 5,110.
- Usable irrelevant C labels: 9,026.
- Relevant unresolved U labels: 814.
- Unusable labels: 935.
- Date range: 2020-05-01 through 2022-07-08.
- Failed IDs still missing: 5.

## Topic Coverage

| Topic | Unique headlines | Relevant resolved | Eligible rolling cells |
|---|---:|---:|---:|
| russia_ukraine | 7039 | 2322 | 250 |
| covid_pandemic | 4444 | 1092 | 15 |
| iran_israel | 2319 | 754 | 171 |
| inflation_prices | 515 | 229 | 0 |
| labor_markets | 238 | 126 | 0 |
| growth_recession | 191 | 119 | 0 |
| market_performance | 160 | 79 | 0 |
| monetary_policy | 159 | 101 | 0 |
| trade_tariffs | 154 | 73 | 0 |
| red_sea_houthi | 145 | 61 | 4 |
| energy_oil_gas | 143 | 93 | 0 |
| climate_transition | 138 | 6 | 0 |
| israel_gaza | 111 | 19 | 3 |
| fiscal_tax_debt | 40 | 9 | 0 |
| us_china_relations | 27 | 15 | 0 |
| banking_credit | 26 | 9 | 0 |
| corporate_earnings_deals | 18 | 1 | 0 |
| technology_ai_chips | 18 | 2 | 0 |

Eligible cells require five relevant resolved headlines from three sources.
Cells overlap in time and share outcomes across topics. They are coverage
diagnostics, not independent observations. This input prefix prioritizes
accepted topics and cannot represent general-news sentiment.

## Hosted-model Agreement

| Earlier file | Overlapping IDs | Sentiment agreement | Relevance agreement |
|---|---:|---:|---:|
| general_sentiment_production_deepseek.jsonl | 1872 | 84.1% | 84.7% |
| general_sentiment_budgeted_event_full_v3.jsonl | 727 | 77.9% | 77.9% |

Agreement compares two model runs; it does not establish accuracy. The local
served model identifier differs from the hosted identifier. Keep their labels
as separate measurement versions until differences have been assessed.

Full counts, class confusion tables, failure messages, input-prefix gaps,
and historical human-reference overlap are recorded in summary.json.

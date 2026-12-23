# Offline Sentiment Snapshot Review

The saved rows pass schema, ID uniqueness, input/prompt provenance,
successful-audit coverage, and original batch request-hash checks.
This is a partial run; no market outcomes were inspected.

- Saved labels: 40,430 of 171,355.
- Relevant resolved A-E labels: 13,782.
- Usable irrelevant C labels: 20,906.
- Relevant unresolved U labels: 2,567.
- Unusable labels: 3,175.
- Date range: 2020-05-01 through 2024-12-06.
- Failed IDs still missing: 75.

## Topic Coverage

| Topic | Unique headlines | Relevant resolved | Eligible rolling cells |
|---|---:|---:|---:|
| russia_ukraine | 21097 | 6591 | 855 |
| iran_israel | 6924 | 2676 | 484 |
| covid_pandemic | 4693 | 1151 | 15 |
| israel_gaza | 2132 | 520 | 21 |
| inflation_prices | 1265 | 501 | 0 |
| red_sea_houthi | 1258 | 864 | 143 |
| monetary_policy | 535 | 344 | 0 |
| growth_recession | 483 | 289 | 0 |
| labor_markets | 428 | 196 | 0 |
| market_performance | 298 | 154 | 0 |
| energy_oil_gas | 291 | 184 | 0 |
| trade_tariffs | 272 | 127 | 0 |
| climate_transition | 262 | 9 | 0 |
| fiscal_tax_debt | 156 | 36 | 0 |
| banking_credit | 154 | 93 | 3 |
| technology_ai_chips | 92 | 14 | 0 |
| us_china_relations | 49 | 26 | 0 |
| corporate_earnings_deals | 41 | 7 | 0 |

Eligible cells require five relevant resolved headlines from three sources.
Cells overlap in time and share outcomes across topics. They are coverage
diagnostics, not independent observations. This input prefix prioritizes
accepted topics and cannot represent general-news sentiment.

## Hosted-model Agreement

| Earlier file | Overlapping IDs | Sentiment agreement | Relevance agreement |
|---|---:|---:|---:|
| general_sentiment_production_deepseek.jsonl | 1872 | 84.1% | 84.7% |
| general_sentiment_budgeted_event_full_v3.jsonl | 1636 | 74.4% | 77.5% |

Agreement compares two model runs; it does not establish accuracy. The local
served model identifier differs from the hosted identifier. Keep their labels
as separate measurement versions until differences have been assessed.

Full counts, class confusion tables, failure messages, input-prefix gaps,
and historical human-reference overlap are recorded in summary.json.

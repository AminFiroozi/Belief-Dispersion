# Phase 4 outcome-blind coverage decision

Status: primary broad-news window frozen before sentiment completion and
before inspecting market outcomes.

The selective-topic coverage calculation uses only the 44,991 records accepted
by the pre-existing score >=0.28 and margin >=0.05 topic gate. It does not use
the 19,356 model-review records or force the 107,692 `other_unclear` records
into a substantive topic.

## Window choice

At the primary minimum of five headlines and three sources, summed across
topic families:

| Completed sessions | Eligible topic-session cells | Share of all topic-session cells |
| ---: | ---: | ---: |
| 1 | 1,810 | 8.0% |
| 3 | 2,844 | 12.6% |
| 5 | 3,091 | 13.7% |

Three sessions is the primary window. It adds 1,034 eligible cells over one
session, while extending to five sessions adds only 247 further cells and
increases overlap and the age of included information. One- and five-session
windows remain predeclared robustness checks.

## Coverage limitation

Coverage is highly uneven. At three sessions, Russia-Ukraine has 1,256
eligible cells and Iran-Israel has 1,208. Red Sea-Houthi has 236, COVID has
76, Israel-Gaza has 64, banking has 3, and climate transition has 1. The other
accepted topic families have no cells meeting five headlines and three
sources.

Therefore the primary topic-conditioned test is principally a repeated
geopolitical-discourse design. It must not be described as equally
representative of monetary policy, inflation, labor, technology, earnings, or
all financial news. Total-news distribution features remain broader, but they
answer a different question and include `other_unclear` and irrelevant `C`
headlines.

Source: `research/topic_discovery/artifacts/topic_window_coverage_v3.csv`,
generated without returns, volatility, VIX, or volume.

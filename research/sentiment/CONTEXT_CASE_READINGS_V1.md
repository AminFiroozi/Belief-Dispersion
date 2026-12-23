# News Shapes in Market Context: Individual Case Readings

Date: 2026-12-23. Status: exploratory agent close reading, not a hypothesis test.

## Overall Impression

Market context helps constrain what we can reasonably say about a shape.
It has not supplied a unique decoder or demonstrated a predictive signal.
The useful discoveries here concern competing news, severity versus change,
chronology, implicit comparisons, and errors in interpreting headline language.

In particular, a plausible-looking combination of dispersion and market stress
can be an attribution trap: the stress may coincide with a different story.
Conversely, an adverse news environment with rising prices does not establish
that the news is irrelevant or that investors are irrational.

## What Was Examined

All nine previous language cases were retained. Three additional cases were
chosen from their news content: the Wagner episode, Iran's April 2024 attack,
and declining Red Sea attacks alongside severe-incident reports. They were
not selected by return or volatility. Eleven have complete labeled membership;
the Wagner case is incomplete and contains an existing date-year flag.

I read the case headlines, other contemporaneous labeled topics, daily market
paths, and additional financial-context candidates from the raw corpus,
including records not yet labeled or retained as other_unclear. The latter
keyword retrieval was added during close reading to investigate missing
context. It is not a comprehensive or validated classification of market news.
I also checked three primary-source pages to clarify an ambiguous article
and the dates/content of two macro events. Article text was not fed back into
the frozen headline-only sentiment instrument.

The observations and proposed explanations below are authored readings,
not interpretations produced by the packet-building code. No models were
fitted, no p-values calculated, and no market-based relabeling was performed.
Historical outcomes are visible; these cases are not a pristine holdout.

## Three Clocks and Data Limits

- **Before:** five- and twenty-session returns, trailing annualized RMS
  realized volatility, and VIX through the close before the first news session.
- **During:** the three-session close-to-close index return, daily returns,
  VIX changes, and headline distribution by mapped session.
- **After:** the next session and next five closes, explicitly visible hindsight.

All price and VIX numbers come from the supplied local `data/market_panel.csv`
as stored. Its acquisition/provider provenance remains unresolved. Volume is
not verified SPY turnover. The zero cached volume on 2023-05-24 invalidates
the Wagner case's preceding-volume comparison; it is not treated as calm
trading. No original data were repaired in this exploration.

News is mapped using stored dates, not verified original publication times.
Some precise-looking timestamps are after the regular US cash-session close,
and date-only records cannot establish ordering. During-window observations
must not be described as exact event reactions. Subsequent returns do not
validate an ex ante interpretation merely because they fit a story.

## Snapshot of the Cases

Returns are percentages. VIX changes are index points. P is the existing
polarization measure, not a probability of conflict or market instability.
These observations overlap in news/time and are not independent samples.

| Topic / window ending | Resolved n | Mean | P | Prior 20-session return | VIX before | Window return | VIX change |
|---|---:|---:|---:|---:|---:|---:|---:|
| Iran / 2021-04-06 | 8 | -0.125 | 0.938 | +4.01 | 19.40 | +2.54 | -1.28 |
| Iran / 2024-05-22 | 8 | -0.125 | 0.000 | +6.77 | 11.99 | +0.07 | +0.30 |
| Russia / 2021-04-23 | 43 | +0.140 | 0.787 | +4.93 | 18.68 | +1.09 | -1.35 |
| Russia / 2022-02-24 | 125 | -0.496 | 0.082 | -1.12 | 27.75 | -1.38 | +2.57 |
| Iran / 2023-03-10 | 8 | 0.000 | 0.562 | -3.03 | 19.59 | -3.13 | +5.21 |
| Iran / 2024-05-07 | 11 | -0.227 | 0.694 | -1.61 | 14.68 | +2.44 | -1.45 |
| Iran / 2024-10-17 | 14 | -0.071 | 0.714 | +4.03 | 19.70 | -0.31 | -0.59 |
| Red Sea / 2023-12-20 | 45 | -0.267 | 0.429 | +4.68 | 12.28 | -0.44 | +1.39 |
| Red Sea / 2024-08-28 | 6 | 0.000 | 0.444 | +3.21 | 15.86 | -0.75 | +1.25 |
| Russia / 2023-06-26, incomplete | 34 | -0.191 | 0.235 | +4.13 | 13.20 | -0.84 | +1.05 |
| Iran / 2024-04-15 | 54 | -0.269 | 0.336 | -0.28 | 15.80 | -1.91 | +3.43 |
| Red Sea / 2024-06-04 | 7 | -0.214 | 0.327 | +4.33 | 14.47 | +1.07 | -1.31 |

## 1. Iran, April 2021: Different Developments in a Broader Rally

Five adverse headlines concern attacks/military capabilities, while three
favorable headlines concern nuclear negotiations. This is a credible example
of simultaneous competing developments, not inherently contradictory beliefs.

The preceding index trend was already positive. During the window the index
rose 2.54% and VIX fell 1.28 points. Crucially, the April 5 session contributes
a 1.44% index gain but contains no newly mapped resolved relevant Iran
headline in our labels. Parallel coverage includes US hiring growth, vaccine
progress, and a tech-led rally.

My reading: the shape describes the Iran discourse, while much of the index
path may belong to a broader recovery story. Neither the rising market nor
the offsetting headlines prove that investors resolved Iran-specific risks.
This example shows why an aggregated window return can create a misleading
impression of a direct reaction to that window's sentiment distribution.

## 2. Iran, May 2024: Neutral Implication Is Not Unimportant News

This window matches the earlier mean, count, and source count but has six C
and two B observations. It describes deaths in a helicopter crash, denials
of Israeli involvement, and limited expected policy change, rather than a
balance of bullish and bearish developments. The C items are concentrated
on May 20; the B minority appears on May 22.

The index had risen 6.77% over the preceding twenty sessions, with VIX 11.99.
It is almost unchanged over the news window, then falls 1.35% over the next
five sessions. It would be easy to manufacture a delayed bearish story from
that sequence, but the corpus also contains Fed minutes and Nvidia earnings.

The Nvidia earnings titles are retained as other_unclear, outside the labeled
topic context, and have stored timestamps after 16:00 New York time on May 22.
That is a real coverage/timing issue, not evidence that the Iranian news caused
the subsequent index movement. The matched-mean pair establishes different
news structures, not an isolated comparison of their market effects.

## 3. Russia, April 2021: A Favorable Transition Does Not Dictate the Index

The discourse moves from military buildup and warnings toward troop pullbacks.
About 75% of the rolling score variance is between sessions. The market
window is up 1.09% with VIX down, apparently consistent with de-escalation.

The daily view complicates that reading. April 22 has thirteen D headlines
and a positive daily mean of 0.344, yet the index falls 0.92% and VIX rises
1.21 points. April 23 then has thirteen D headlines and a 1.09% index gain.
The raw corpus also contains an April 22 tax-increase proposal headline,
retained as other_unclear, and related reporting the next day.

My reading: narrative direction can be coherent even when a broad index does
not follow it each day. The tax proposal is a plausible competing explanation,
not an established cause of the fall. One source title also ends in 2026 under
a stored 2021 date, illustrating that the existing Published-year heuristic
does not exhaust timestamp/page-update concerns.

## 4. Russia, February 2022: Severity and Price Change Can Diverge

The rolling distribution is overwhelmingly adverse: twenty A, 87 B, fifteen C,
and three D. VIX was already 27.75 before the window, and the index had fallen
1.58% over the preceding five sessions. The three-session return is -1.38%.

But the daily closes are -1.01% on February 22, -1.84% on February 23, and
**+1.50% on February 24**, despite forty adverse observations that last day.
VIX declines 0.70 points on February 24 while remaining above 30.

This is the strongest illustration here that descriptions of an adverse
reality and changes in asset prices are different objects. Anticipation,
relative outcomes, policy responses, positioning, and other news are possible
explanations. The preceding decline is consistent with anticipation but does
not prove that the invasion had been fully priced in. The subsequent five-
session gain of 1.74% must not become a post hoc buy-bad-news rule.

A D headline about the EU not blocking SWIFT access also reads negatively
for Ukraine while the model reasons that it reduces financial disruption.
This reminds us that the target is SPY implication, not moral approval or
which side of a conflict benefits.

## 5. Iran, March 2023: A Plausible-Looking False Attribution

The rolling mean is zero, with three B, two C and three D observations.
The news evolves from military activity toward Iran-Saudi normalization.
The index falls 3.13% and VIX rises 5.21 points in the same window.

A shape-plus-stress story could sound persuasive until one reads the other
headlines: Silicon Valley Bank's collapse and banking instability are covered
prominently, alongside employment/Fed news. The California regulator confirms
SVB's March 10 closure and appointment of the FDIC as receiver.
[California DFPI announcement](https://dfpi.ca.gov/press_release/california-financial-regulator-takes-possession-of-silicon-valley-bank/).

On March 10 itself, the Iran score mean is positive, 0.30, while the index
falls 1.45%. My reading is not that Iran optimism was somehow secretly bearish.
This is a warning that market context can reflect another information stream.
It is not a clean case for learning a market meaning of Iran dispersion.

## 6. Iran, May 2024: Deteriorating Conflict Coverage During a Rally

Three favorable observations on May 3 give way to adverse military/conflict
coverage on May 6-7. The rolling mean is -0.227 and P is 0.694. Yet the index
rises 2.44% and VIX falls 1.45 points. On May 6, the daily news mean is -0.50
while the index rises 1.03%.

Parallel headlines explicitly discuss hiring slowing and renewed rate-cut
hopes. The May 3 BLS release reports 175,000 added payroll jobs and was
available at 08:30 ET, before the regular cash session.
[BLS release](https://www.bls.gov/news.release/archives/empsit_05032024.htm).

My reading: a macro/rates narrative is an obvious competing channel. The
rally does not show that military escalation became economically favorable,
nor prove that investors ignored it. This is a useful candidate for studying
which narrative is salient, but the index alone cannot identify salience.

## 7. Iran, October 2024: The Counterfactual Is Inside the Wording

The same stored date contains military-strike headlines labeled B and
military-but-not-oil-or-nuclear-target headlines labeled D. These claims are
compatible. Their implied comparisons differ: an attack versus restraint
relative to a potentially more disruptive attack.

The index had risen 4.03% over the preceding twenty sessions, while VIX was
19.70. During the window the index slips 0.31% and VIX declines 0.59 points.
On October 15, when five D items appear, the index falls 0.76%. The following
five-session return is -0.54%, not a dramatic resolution of the apparent
polarization.

This is a strong linguistic framing example, not a demonstrated market regime.
Knowing oil/rates/sector behavior might constrain its economic interpretation,
but those series are not in this packet. A rising index trend and an elevated
VIX can coexist; neither should be substituted for an observed consensus
about this particular topic.

## 8. Red Sea, December 2023: Threat and Protection, Without a Stable Price Sign

Attacks, rerouting and costs coexist with announced naval protection. The
index was already up 4.68% over twenty sessions and VIX was 12.28. During
the window it rises 0.45% and 0.59%, then falls 1.47%, for a net -0.44%.

Adverse news dominates all three days, and the score mean is similar on
December 18 and 20 (-0.304 and -0.273). That does not explain why the price
sign differs. The index then gains 1.81% over the next five sessions.
I did not find evidence in this packet that isolates the last-day drop to
Red Sea news, so I leave its attribution unresolved.

My reading: threat versus mitigation is a meaningful news structure even
without an immediate market decoding. The relevant risk may also be more
visible in freight, oil, or affected industries than in a broad index; that
is a question for additional data, not a result of this case.

## 9. Red Sea, August 2024: Small Sample, Shared Fact, Different Ratings

The six resolved observations split two B, two C and two D, with one additional
U. The Reuters/Guardian/AP reports of tanker-salvage access receive C/D/U.
Some of the shape may concern attribution or channel emphasis, and some may
be measurement instability rather than genuinely different information.

The index falls 0.75% across the window and VIX rises 1.25 points. That does
not resolve which of those label explanations is right. Broader coverage
includes other regional risks, Ukraine attacks, and Nvidia earnings.

The stored Nvidia earnings timestamps on August 28 are after the regular
cash close. On that timing, the reports are not eligible to explain an earlier
close-to-close move as already-public realized earnings news. Original release
times still need verification; an updated article timestamp need not be the
first time information was public. Expectations ahead of a release are a
different claim, requiring different evidence. I cannot isolate the tanker
story's effect here.

## 10. Wagner, June 2023: The Market Clock Misses Much of the Story

The packet mixes armed-rebellion headlines, commentary about weakened
leadership, a march being called off, and speculation about the war's future.
Much of that transition is dated June 24-25, the weekend, and maps into the
June 26 cash-session bucket. A static distribution therefore mixes crisis
and resolution before the next cash close, rather than observing the market
trading every stage of the narrative.

The cached window return is -0.84%, followed by +2.93% over five sessions.
Neither number establishes an ex ante tradable resolution signal. The case
also has incomplete labels, one date-year flag, and unavailable valid volume
context because of the earlier zero cached volume. I retain it as a useful
clock/coverage example, not evidence for a shape-market relationship.

## 11. Iran, April 2024: The Most Plausible Joint Risk Case Also Contains a Semantic Error

The headlines move from warnings to an attack, successful interceptions,
questions about retaliation, and diplomatic restraint. The index falls 1.91%
and VIX rises 3.43 points. This is a plausible candidate for a shared regional-
risk interpretation, although inflation/rates news is also present and the
packet cannot identify causal contributions.

The sequence matters: the index is already down 1.46% on April 12 amid
warnings, before the weekend's attack coverage. The April 15 bucket contains
41 resolved observations, many discussing the same event. Coverage saturation
should not be interpreted as forty-one independent investor beliefs.

There is a specific semantic problem. The model labels **The Israeli-Iranian
Shadow War Is Over** D, reasoning that an end to the shadow war reduces risk.
The original commentary instead describes a transition to direct confrontation
and increased danger of a wider conflict. Its use of an ending concerns the
previous covert form, not the end of hostilities.
[Original Carnegie commentary](https://carnegieendowment.org/middle-east/diwan/2024/04/the-israeli-iranian-shadow-war-is-over).

This contradicts the model's stated rationale, without proving a unique
correct SPY label. It is an article-assisted diagnostic, distinct from the
original headline-only rating task. I flag it and leave the stored D intact.
Market stress should not be used to retroactively decide its correct rating.

## 12. Red Sea, June 2024: Event Severity Versus a Changing Rate

One headline recounts a near-fatal missile incident. Another reports that
attacks declined in the preceding week. They can both be true: the severity
of a particular event and a change in event frequency are different facts.
The carrier's extended deployment adds a third dimension, the response.

The seven-item distribution remains adverse on average, while the index gains
1.07% and VIX falls 1.31 points during the window. Parallel coverage includes
inflation releases, prospective interest-rate cuts, and contrasting OPEC
headlines about continued curbs versus gradual unwinding.

My reading: event level versus direction of change is a promising distinction
that word clusters may miss. It helps explain the news mixture, but it does
not establish that the broad index rallied because shipping risk was easing.

## What These Readings Suggest, Without Formalizing Yet

1. **Severity and change are different.** Bad conditions can coexist with
   improving news or rising prices. None alone identifies expectations.
2. **The comparison base matters.** Avoiding oil targets differs from avoiding
   an attack altogether. End-of-shadow-war differs from end-of-war.
3. **Another story can dominate the joint picture.** SVB, employment/rate news,
   taxes, and large-company earnings are visible alternatives, not statistical
   residuals we may simply attribute to sentiment dispersion.
4. **Chronology is part of the phenomenon.** Sparse topic-news days, weekend
   crisis/resolution sequences, and post-close headlines can change the reading
   of an otherwise identical window distribution.
5. **Market data can challenge an explanation, not certify a label.** They can
   expose a simplistic fear/polarization interpretation but cannot distinguish
   source framing, reporting selection, and model errors on their own.

The next useful discussion is which of these distinctions merits another
batch of close readings. I would not yet construct a shape-by-indicator rule
table or launch a large interaction search. Preserve the earlier null results
and the provisional labels while using these cases to improve our questions.

## Files and Reproduction

```bash
python -m research.sentiment.prepare_context_casebook
python -m unittest research.sentiment.test_context_casebook
```

Use a fresh `--output` directory to preserve previous runs. This script
assembles facts, not the authored interpretations in this document.

The [full case packet](artifacts/context_casebook_v1/CASEBOOK.md) contains
all relevant headlines for each selected topic-window, parallel labeled
coverage, the additional raw-context candidates, and daily shape/price tables.
`cases.json`, `context_summary.json`, `market_traces.parquet`, `selection.json`,
and `manifest.json` retain the values, IDs, limitations, and input hashes.
Four `context_traces_*.png/.pdf` files show each case's preceding and subsequent
index/VIX path with the news window shaded. The original sentiment exports,
topic corpus, human references, and frozen experiment artifacts are unchanged.

# News Language and Distribution Shapes: Exploration v1

Date: 2026-12-16. Status: exploratory corpus characterization and close reading.

## Decision and Research Question

The project lead requested a natural-language-first phase before further
market-prediction work. The immediate question is:

> What information structures in the headlines produce different sentiment
> distributions, including distributions with the same mean?

Market prediction is deferred, not discarded. The existing outcome results
remain frozen. This phase asks about concurrent developments, coverage
selection, emphasis, attribution, temporal narrative change, and measurement
artifacts without using returns, volatility, volume, or future price reactions.

The broad-topic definition is unchanged. Different sub-stories are legitimate
parts of a continuing discourse, not automatically noise to be removed.
Conversely, an off-topic Russian-language item or a Red Sea coral story is
not conflict coverage simply because the same geographic words occur.

The existing A-E/U labels mean headline-implied SPY direction, not emotional
tone, support for one side of a conflict, or directly observed investor beliefs.
This linguistic phase does not silently redefine that measurement axis.

## What Was Run

- 26,475 usable representative headlines from Russia-Ukraine, Iran-Israel,
  and Red Sea-Houthi in the 40,430-label local snapshot, after excluding
  explicit publication-year flags. Irrelevant C is retained as a separate
  group for corpus characterization, never merged into relevant neutral mass.
- Binary headline-level unigram/bigram contrasts: favorable versus adverse,
  and unresolved versus resolved. Terms require five-document support and
  at least three foreground documents. Smoothed log odds describe enrichment;
  there are no significance tests or held-out sentiment-accuracy claims.
- Six TF-IDF/NMF components per broad topic, fitted on headline text alone.
  Neither labels, model rationales, sources, dates, nor market data enter the
  text fit. Highest-weight component assignment is an exploratory summary,
  not a validated event identity or probability.
- Similar-wording adverse/favorable pairs from different sources within
  72 stored hours, with TF-IDF cosine at least 0.30. At most 12 disjoint
  illustrative pairs per topic are retained. Similarity is candidate retrieval,
  not proof that the facts, times, or underlying events are identical.
- Nine deliberately selected complete topic-windows, containing 268 resolved
  headline-source observations and 310 A-E/U observations including unresolved
  items. All relevant headlines are in the casebook. Cases may overlap and
  repeat a headline; these are not independent samples.
- Rhetorical cue counts, normalized repeated-text diagnostics, and manual
  close reading of the casebook and retrieved contrast pairs.

No paid API, new sentiment model, downloads, or market-outcome analysis were
used. The existing market calendar supplies session dates only to reconstruct
the previously defined windows. No human-reference labels were changed and
no additional human audit was commissioned.

## Finding 1: Competing Developments Can Create Opposing Implications

The Iran-Israel window ending 2021-04-06 has five B and three D observations,
mean -0.125 and polarization 0.9375. Reading the headlines explains the split:

- Favorable coverage concerns indirect nuclear negotiations, a roadmap agreed
  in Vienna, and hopes of a nuclear-deal breakthrough.
- Adverse coverage concerns an Iranian ship attacked in the Red Sea, maritime
  escalation, and improvements to Houthi missiles/drones.

These are different developments inside the broad Iran-related discourse.
They need not represent contradictory beliefs about the same proposition.
They are nevertheless part of the project's intended coverage-dispersion
construct: a reader encounters simultaneous diplomatic progress and conflict.

The window ending 2024-05-22 has the identical mean, eight resolved items,
and seven sources, but six C and two B observations. Its neutral majority
concerns the Iranian president/foreign minister's helicopter-crash deaths,
denials of Israeli involvement, and limited expected policy change; the
adverse minority concerns military restrictions and conflict analysis.
Here C denotes the model's lack of a net SPY direction, not an emotionally
neutral or inconsequential event. This case is also temporally mixed: the C
items are concentrated on May 20 and the B items on May 22.

The contrast supports a descriptive claim that equal means conceal different
information structures. It does not show that the market treats them
differently. These cases were deliberately chosen for illustration.

## Finding 2: Emphasis Can Change Implication Without Incompatible Facts

On the stored date 2024-10-15:

- Haaretz reports that Israel will strike Iranian military targets before
  the U.S. election; the existing label is B.
- The Washington Post reports military targets, explicitly not nuclear or
  oil targets; the existing label is D.

The statements can both be true. One emphasizes an impending attack; the
other emphasizes avoidance of a more disruptive alternative. The model's
rationales explicitly invoke escalation for the former and avoided oil/nuclear
risk for the latter. Those rationales explain its decision, but are not
independent corroboration of its correctness.

This is a promising framing example and a measurement warning. A favorable
label can mean "less bad than an implied counterfactual," rather than
"favorable relative to no attack." At headline level these comparison bases
may remain unstated. A difference between labels therefore does not, by
itself, establish different factual beliefs, intentional bias, or inconsistent
reporting by the outlets.

## Finding 3: Threats and Their Responses Are Often Co-Present

Red Sea-Houthi, window ending 2023-12-20: 31 B, seven C, seven D; 45 resolved
observations from 26 sources. Only 1.8% of its score variance is between
sessions, so a simple sequence of bad days followed by good days does not
explain most of this mixture.

Adverse headlines describe attacks, rerouted vessels, halted oil shipments,
insurance costs, and supply-chain disruption. Favorable headlines emphasize
an international naval mission and protection of shipping. Reuters combines
both channels in "US launches Red Sea force as ships reroute to avoid attacks"
and receives C.

This is a threat/mitigation mixture, not necessarily a divided assessment of
whether the attacks occurred. Nor does an announced protective force establish
that the threat has actually declined. Some favorable labels incorporate an
anticipated response benefit rather than a demonstrated outcome.

The August 2024 tanker case provides an especially clear boundary issue:

- Reuters: rescuers will be allowed access to a tanker the Houthis set ablaze
  -> C.
- The Guardian: access permitted amid fears of an oil spill -> D.
- AP: Iran claims rescuers will be allowed access -> U.

The model may be reacting to offsetting channels or attribution strength, but
the third label could also reflect U/C/D inconsistency. Headline-only reading
does not establish which explanation is correct. The artifact preserves the
actual wording and labels without forcing a common new rating.

## Finding 4: Some Shapes Are Narrative Transitions

Russia-Ukraine, window ending 2021-04-23: 14 B, three C, 26 D. Approximately
75.0% of score variance is between sessions. Earlier headlines concern military
buildup and warnings; later headlines report troop pullbacks. Calling this
only "opinion polarization" would miss the changing news sequence.

Iran-Israel, window ending 2023-03-10: three B, two C, three D, mean zero.
About 80.0% of variance is between sessions. The adverse items concern
military activity on March 8-9; favorable items concern Iran-Saudi diplomatic
normalization on March 10. No individual mapped session contains both
directional sides in this case.

This distinction remains meaningful without market prices: the distribution
can encode a transition, concurrently offsetting developments, or both.
Session mapping and coarse timestamps do not prove precise simultaneity.

## Finding 5: U Is Strongly Associated With Question Form

After the date-year exclusions:

| Topic | Question mark among U | Question mark among relevant resolved A-E |
|---|---:|---:|
| Russia-Ukraine | 344/1,301 = 26.4% | 93/6,590 = 1.4% |
| Iran-Israel | 191/814 = 23.5% | 56/2,673 = 2.1% |
| Red Sea-Houthi | 18/85 = 21.2% | 11/863 = 1.3% |

Hedging markers such as could, might, whether, uncertain, and unclear are
also more common among U than among adverse labels in all three topics.
Lexical contrasts retrieve scenarios, considering, and weighs-response
language among unresolved items.

This is consistent with the guide's missing-fact concept, but it is not an
independent validation. It may also reveal sensitivity to the way a title is
posed. A question mark need not mean a genuinely unknown outcome, and a
declarative warning can still refer to unresolved risks. U share should not
be presented as a direct estimate of real-world or investor uncertainty.

## Finding 6: Repeated Text Exposes Internal Rating Instability

After only HTML/NFKC/whitespace/case normalization and removal of appended
`(Published YYYY)` metadata, 378 of the analyzed rows form 189 repeated-text
groups. There are 37 groups with different sentiment labels. None contains
both adverse A/B and favorable D/E labels; the differences concern neutrality,
relevance, unresolved status, or intensity rather than direct sign reversals.

173 groups are same-source pairs within three stored days, all NYT and each
containing one metadata-tagged and one untagged version. Among those pairs:

- 34 have different sentiment labels.
- 24 have different relevance labels: the tagged version is I and the plain
  version R in 17 pairs; the reverse occurs in seven.
- The tagged versions contain 99 R ratings versus 109 for the plain versions.

For example, the substantive title "Israel Planned Bigger Attack on Iran,
but Scaled It Back to Avoid War" receives I+C with a publication-year suffix,
and R+D without it. The respective rationales characterize it as retrospective
versus de-escalatory. Because these are not randomized paired prompts and
their batch contexts differ, the suffix is not proven to cause the change.
Still, this is a concrete internal measurement issue, not competing human
perspectives on the news. These selected repeated-text groups do not estimate
the error rate of the entire corpus.

One Red Sea case also contains the same NYT title with and without a Published
2023 suffix under separate IDs. Such copies should be included in a documented
duplicate-sensitivity view, not interpreted as independent narratives.
The current analysis flags them; it does not alter the raw corpus or labels.
Repeated headlines separated by longer periods can be genuine republications.

## Finding 7: Lexical Clusters Are Not Yet a Narrative Atlas

The simple unsupervised baseline identifies a useful Iran nuclear-deal/talks
component, but many components primarily separate names, attack terminology,
or editorial templates. A Russia component dominated by "at a glance / what
we know / day" contains 394 headlines: 248 I+C, 141 relevant C, two B, one D,
and two U. This is largely a headline-format cluster, not a substantive
consensus about what happened inside the corresponding articles.

Highest-weight examples also expose retrieval contamination, including
"Six Juicy Russian Chassidic Expressions" and a Red Sea coral-reef title.
These examples already receive I+C and do not enter resolved topic shapes.
They show why naive word clustering can confuse names/geography with a
continuing conflict discourse. This is not a reason to reject legitimate
humanitarian, diplomatic, or other sub-stories inside the adopted broad topic.

NMF is retained as an interpretable retrieval baseline, not declared to have
discovered six validated narrative mechanisms. English stop words and sparse
word overlap are additional limitations for multilingual or paraphrased titles.

## Finding 8: Some Headlines Already Describe Market Reactions

The cases include oil prices rising, stock markets falling, and oil markets
shrugging off an attack. These are stated responses, not solely news events
from which a response must be inferred. For example, "Oil Markets Shrug Off
Iran's Attack on Israel" receives D while other attack/concern coverage
receives B.

Such reporting belongs in a natural-language inventory, but a later forecasting
design should distinguish reaction-reporting from event or expectation
reporting. Its use is not automatically look-ahead leakage if it was available
at the forecast origin; however, contemporaneous market descriptions cannot
independently validate that news sentiment anticipated those same reactions.

## Next Language-First Work

1. Keep all existing sentiment labels frozen. Add a documented analytical view
   for obvious same-source, metadata-only text duplicates and compare shape
   stability. Do not silently overwrite IDs or reclassify the 37 disagreements.
2. Organize cases by mechanisms that can coexist: distinct developments,
   threat/mitigation, differing emphasis or counterfactuals, temporal change,
   speculation/attribution, and label/metadata instability. These are explanatory
   tags, not replacement topic families or newly validated numeric axes.
3. Use a predeclared source/year-balanced sample of windows and agent-assisted
   close reading to examine how often these mechanisms appear. Contrast nearby
   and separated windows with similar means. Do not estimate prevalence from
   the nine deliberately selected examples or tune the sample to market fit.
4. Only after these measurement distinctions are understood, revisit whether
   interpretable news states persist, evolve, or add information about markets.
   Preserve the earlier null results; a linguistic insight does not reverse them.

This phase can establish whether a shape has an intelligible meaning in the
news, even if it never produces a profitable forecast. It cannot alone prove
source bias, investor disagreement, or a causal media effect.

## Reproduction and Files

```bash
python -m research.sentiment.explore_news_language
python -m unittest research.sentiment.test_news_language
```

The script refuses to overwrite an existing output directory. Set `--output`
to a fresh directory for a new exploratory version. Snapshot and EDA paths
are also configurable. All inputs are hashed and checked against the validated
snapshot/EDA manifests. The raw server output, topic assignments, human
references, sentiment labels, and previous market-result artifacts are intact.

Outputs under `research/sentiment/artifacts/news_language_v1/`:

- `CASEBOOK.md` and `casebook.jsonl`: complete relevant headline lists and IDs
  for nine illustrative windows; original model rationales remain separate
  in the JSONL, not presented as independent evidence.
- `lexical_contrasts.json`, `text_components.json`, and
  `similar_opposite_pairs.json`: text-based retrieval and profile diagnostics.
- `normalized_text_repeats.json`: all repeated normalized-text groups,
  original titles, dates, sources, ratings, and disagreement flags.
- `headline_text_features.parquet`, `language_cues.json`, and
  `language_cues.png/.pdf`: reproducible headline features and descriptive figure.
- `summary.json`: configuration, provenance, sample definitions, and case metrics.

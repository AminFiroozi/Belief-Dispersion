# Round 1 Counterchecks

Date: 2026-12-23. Parent-agent adversarial readings and software review.
These are not independent human references or estimates of corpus prevalence.

## Hidden Cancellation: Before Reading Agent Annotations

The parent read all 48 rows in `hidden_cancellation_v1/sample_packet_blind.jsonl`
before the branch's authored annotations or selection key. The design and
earlier project reports were already known, so masking is limited. The eight
examples below were chosen for interpretive ambiguity after reading the
packet, not drawn randomly. No sentiment ratings are proposed or changed.

| ID suffix | Headline evidence | Countercheck |
|---|---|---|
| 45b895eb56507376 | Withdraws some troops; planned Rafah assault remains | Two explicit military developments, but different realized/planned stages. Not evidence of equal or offsetting SPY effects. |
| b27be3566f6c93e5 | Proxy attacks drop off; Red Sea heats up | Opposing trends in different theaters. Supports a mixed regional situation, not contradictory accounts of one event. |
| fafe67777f0e105f | Warships targeted; no harm to vessels/personnel | Attack plus bounded outcome. A qualification of the same episode, not necessarily two independently adverse/favorable developments. |
| 2c56b0ea511563bf | Approving Hezbollah truce; will focus on Iran | Regional relief and a stated redirection. The second clause is a future intention; actual new escalation is not established by the title. |
| 2fcb87a32bf8ed35 | Sanctions lending network; boost maritime protections | Two response measures, not opposing channels merely because the title contains while. Their net efficacy is unknown. |
| 319e368941aa7dcb | Inflammatory rhetoric; unlikely to attack | Contrast of rhetoric with a prediction. Not an observed escalation followed by an observed decline. |
| da06efd00517221c | Incursion changed narrative; high-risk strategy | Evaluative qualification. Changed narrative alone does not assert a favorable economic consequence. |
| 6275ff798ae13142 | Seizes drones; releases them in safe area | A stated sequence of seizure and release. It can produce a mixed title without contemporaneous disagreement or two independent shocks. |

### Implication

Keep at least these distinctions visible: separate developments, threat plus
its outcome, threat plus proposed remedy, and chronological sequence. A
two-channel retrieval or reading tag must not imply arithmetic cancellation,
factual disagreement, source bias, or investor uncertainty. The empirical
packaging hypothesis remains open until the returned readings are examined.

## Text Repetition: Parent Review

The EDA population reconstruction matches all 1,412 complete eligible
three-topic windows exactly; 1,399 pass the representative-year screen.
The feature parquet contains usable representatives, whereas original window
members also include unusable titles. Their full-ID membership differences
must not be described as publication-metadata errors without a resolved-only
comparison. This clarification was sent to the branch author.

The parent read all 12 illustrative cluster packets without printing their
sentiment labels. Four were fixed-seed random selections and the rest were
large/source-diverse examples. These examples largely repeat identical titles
or change punctuation and publication metadata. They are not a representative
precision study and do not establish original reporting or independent claims.

To inspect beyond exact repeats, the parent additionally selected six of the
46 nonexact record clusters by ascending SHA-256 of
`parent-20261223-` plus cluster ID, again printing text but not labels:

| Cluster suffix | Difference | Reading |
|---|---|---|
| b4f64595520d01efbb28 | WWII title with/without infographic suffix | Presentation difference; no new substantive claim visible. |
| 61f8b8ae5dbe492c7247 | Kharkiv postal-centre strike with/without Ukraine section suffix | Same stated event and casualty count; stored dates differ. |
| 8d4d4bb2000eac50c376 | Kherson title with typographic versus straight apostrophes | Orthographic near-copy. |
| bc2afe595f4b488bc0d9 | Putin/Xi title with typographic versus straight quotation marks | Orthographic near-copy. |
| e21d6015bc51e60f09aa | Nuland anniversary remarks title truncated before Invasion of Ukraine | Likely same remarks, but the shorter title loses information; not a fact-preserving paraphrase benchmark. |
| 126f8c4f4cacbfddb820 | Houthi three-ships claim with alternate apostrophe | Orthographic near-copy; attributed claim remains attributed. |

No obvious different-event merge appears in these six. Conversely, their
near-copy character means this probe says little about paraphrased reporting
of the same development. Lexical robustness is not semantic information
novelty. The main 0.92 weighting changes 17/1,399 descriptive categories; exact
normalization alone changes 15. Most continuous changes are small. Preserve
this as a robustness check, not as evidence that echo is absent generally.

The branch author additionally inspected all 46 nonexact groups and found a
Part I/Part II installment merge (`COPY-292f544cbae9b32fad47`). The numeric
guard checks digits, not Roman numerals. Both members are irrelevant C, so
the error does not enter resolved shape metrics; it still invalidates any
claim that the grouping is semantically exact. The frozen result is retained,
not repaired after inspecting its effects. This error is outside the parent's
six-group countercheck, which must not be presented as a precision estimate.

## Trajectory Review

The primary fixed comparison uses 70 training and 196 evaluation topic-bin
triplets. Adding class-share changes increases six-share MSE from
0.0119090 to 0.0120025, approximately 0.78%. The trained current-state baseline
also beats raw persistence, so apparent persistence improvement alone would
not have established trajectory value. The stricter-coverage run is below
its predeclared training-support gate and is not fitted.

The parent identified an example-selection diagnostic assigning U a numeric
zero. This does not affect the six-share forecast or its loss, but it does
conflate missing information with neutral direction in the selected stories.
The branch author was asked to retain v1 and version a resolved-conditional
example-selection correction, with a specific U/C regression test. Do not
use the v1 signed-change examples as evidence of favorable/adverse direction.

Disposition: stop expansion of this fixed lag-change forecast; retain the
broader interpretive trajectory question. A small negative development result
does not prove no trajectories exist and must not motivate penalty/horizon
searches until a positive result appears.

## Natural Counterparts: Separate Context Verification

The parent read the follow-up text-only packet and its frozen correspondence
judgments before the label reveal. The title-level assessment is appropriately
narrow: one provisional seizure/release focus pair, no strict disjoint
information-identical splits, and three unsuccessful anchor searches. The Gaza
anchor's Iran-Israel assignment limits its same-topic search; this failure is
not evidence that the broader corpus lacks withdrawal/Rafah coverage.

The parent then checked outside sources for chronology and episode identity,
not to change headline labels or the frozen correspondence judgments:

- The [U.S. Navy statement dated 2022-09-02](https://www.navy.mil/Press-Office/Press-Releases/display-pressreleases/Article/3148765/us-navy-statement-on-iranian-incident-in-red-sea/)
  describes seizure of two drones in the Red Sea on September 1 and their
  release on September 2. It distinguishes an earlier unsuccessful seizure
  in the Arabian Gulf. This supports a sequence interpretation, not a market
  implication or the equivalence of every candidate's factual content.
- Original [Stars and Stripes reporting dated 2024-09-27](https://www.stripes.com/theaters/middle_east/2024-09-27/navy-houthis-red-sea-missiles-drones-15325212.html)
  connects the complex barrage/interception accounts with the Pentagon's
  no-damage/no-injury statement. It also reports uncertainty about the
  intended target. This illustrates why related titles need not supply
  identical facts or attribution.
- A [reprint of the Pentagon's 2024-09-27 briefing transcript](https://www.globalsecurity.org/military/library/news/2024/09/mil-240927-dod01.htm)
  corroborates the distinction between the spokesman's stated lack of harm
  and uncertainty about intended targeting. The reprint is identified as
  such, not represented as a separately verified official-host transcript.

These are attributed contemporaneous accounts, not proof of unbiased truth.
Article content was not provided to the sentiment instrument. These checks
occurred after the counterpart judgments were frozen and must not be used
to claim the original headline-only matching had more evidence than it did.

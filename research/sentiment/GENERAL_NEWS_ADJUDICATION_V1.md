# General-news sentiment adjudication v1

The source ratings are `data/general_sentiment_v1_rater_1.csv` and
`data/general_sentiment_v1_rater_2.csv`. Both contain 240 completed ratings.
Six altered headline strings in rater 2's file were restored to the original
sample text before validation; no rating, confidence, ambiguity, or note was
changed. Both sheets pass `validate_ratings.py` against the committed blank
inputs.

`data/general_sentiment_v1_agent_adjudication.csv` records an **agent review**
of all 96 rater disagreements: 46 `U`/`C`, 40 `U`/directional, and 10 `B`/`C`.
The project lead reviewed most initial decisions and approved using the full
agent adjudication as the working reference. It is not a third independent
human rating or an independent reliability estimate. The raw ratings remain
unchanged. `build_reference_labels.py` combines the 96 decisions with the 144
agreed labels to generate `data/general_sentiment_v1_reference.csv`. The
generated sheet has no hidden split or outcome information.

The review used only headline text and the v1 SPY rubric. `C` means the
headline is descriptive, balanced, or has no defensible broad near-term US
equity direction. `U` means the market mapping depends on a material fact
the headline does not provide, such as whether a feared event occurred or
whether a question-style explainer contains a new development. Directional
labels require an identifiable economic channel in the stated or implied
reality, without looking up the article or later market moves. Geographic
distance alone does not force `C` or `U`; an international macro event can be
directional when a plausible transmission channel is evident.

The first 86 decisions were `C=45`, `U=32`, `B=5`, `D=4`; none were `A` or
`E`. They matched rater 1 in 28 rows, rater 2 in 48, and neither in 10.
The additional ten `B`/`C` decisions are nine `C` and one `U`. The reference
is suitable for the next measurement benchmark under this approved rubric,
but does not replace the pre-adjudication agreement statistics. Keep the
development/holdout key sealed until prompt and model selection procedures
are fixed, and never use market outcomes to revise these labels.

# Student Research Handoff

Checkpoint: 2026-12-23. Suggested assignments, not authorization for paid calls,
new corpus labeling, or a new human audit. Coordinate the choice of research
track with the project lead before starting new experiments.

## Research Question and Current Evidence

Does the distribution of news-implied sentiment contain information beyond its
mean? The original reference asset is SPY/S&P 500. We are currently investigating
measurement and natural language before resuming market prediction.

- The latest local-model snapshot has 40,430 labels, including 13,782 relevant
  resolved headlines. It is selected-topic, incomplete coverage, not all news.
- Earlier daily market experiments used the 15,885-label snapshot. They found
  no stable incremental volatility signal under their tested specifications.
  This is not a general rejection of the research question.
- All 26 qualifying neutral-heavy windows were examined. A neutral-heavy
  resolved histogram can coexist with threatening content, questions, and a
  substantial unresolved U share. Conditional neutrality does not mean calm.
- The controlled synthetic pilot has 24 pairs. Agents recover author targets,
  but a word-bag baseline gets 20/24: success is not proof of semantic skill.
- The natural pilot has 24 singles and 12 counterpart-search slots (11 pairs).
  Claim status-role sets agree on 22/24 singles, including two empty readings.
  Neither reader supports an information-equivalent pair. Agreement is not
  accuracy, and this low retrieval yield does not disprove source framing.

## Reading Order

1. [Presentation and PDF](sentiment/presentations/neutrality_and_natural_headlines_v1/README.md).
2. [Research plan](../RESEARCH_PLAN.md) and [idea ledger](RESEARCH_JOURNEY.md).
3. [Shared labeled-data guide](../data/SENTIMENT_DATA.md) and [v2 rating guide](sentiment/GENERAL_NEWS_RATER_GUIDE_V2.md).
4. [Neutral-heavy report](sentiment/NEUTRAL_HEAVY_WINDOWS_V1.md) and its linked evidence casebook.
5. [Natural-transfer report](sentiment/NATURAL_HEADLINE_TRANSFER_V1.md),
   [complete casebook](sentiment/artifacts/natural_headline_transfer_v1/analysis_v1/CASEBOOK.md),
   and [parent counterchecks](sentiment/NATURAL_TRANSFER_PARENT_CHECKS_V1.md).
6. [Earlier market results](sentiment/LOCAL_SNAPSHOT_RESULTS_V1.md), to understand
   what was actually tested and why it is not the current main claim.

## Task S1: Reproduce the Checkpoint First

Use a new branch. Record the starting Git commit, OS, Python and package versions.
Existing setup uses `pyenv activate fnlp`; a new machine can use Python 3.11 and
a virtual environment. For offline research tests, install only the relevant
stack initially, rather than the old notebook-era TensorFlow dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install pandas numpy scipy matplotlib scikit-learn statsmodels pyarrow requests openai python-dotenv
sha256sum -c research/SHARED_DATA_SHA256SUMS
MPLCONFIGDIR=/tmp/belief-dispersion-mpl python -m unittest discover -s research -t . -p 'test_*.py'
python -m unittest research.sentiment.offline_labeler.test_label_offline
```

The starting environment passed 246 discovered tests and five additional
offline-labeler tests. Record actual results, warnings, and dependency versions;
this short install list is not a pinned cross-platform environment guarantee.
Some command-line API tools need additional packages from `requirements.txt`;
do not install or invoke them just to read saved results. No API key is needed.

Run the partial-snapshot validator in the data guide, then reproduce the natural
pilot evaluation without rerunning readers or overwriting frozen outputs:

```bash
python -m research.sentiment.evaluate_natural_headline_transfer --output /tmp/belief-dispersion-natural-student
```

Use a fresh output directory for each run. Compare substantive fields in the
generated `summary.json` with the saved `analysis_v1/summary.json`; do not demand
byte equality of timestamps or output-location metadata. Check all 24 singles,
12 search slots, 11 retrieved pairs, and zero jointly equivalent pairs.

Deliverables: `research/student_work/S1_REPRODUCTION.md`, environment versions,
commands, substantive comparisons, and any failing test with a minimal example.
Acceptance: totals reconcile, no frozen file changed, and all differences explained.

## Task S2: Clarify Claim Scope (Recommended Main Track)

Start from the two known segmentation disagreements: the river-flooding/Kyiv
headline and the Iran nuclear-deal draft headline in the parent counterchecks.
Treat them as development examples, not a new held-out test.

Draft a small schema separating the asserted speech/action/state from the
status of its underlying target outcome. Preserve actor, affected party,
attribution, negation, modality, and purpose versus achievement. Define the
claim unit and how to represent nested clauses, shared spans, and insufficient
content. A statement that someone vows an attack does not assert that the
promised attack occurred. Avoid adding SPY direction to this semantic schema.

Deliverables: `research/student_work/S2_CLAIM_SCOPE_PROPOSAL.md` plus a small
synthetic fixture and validation tests. Cover vows, reported achievements,
questions that presuppose events, protective purposes, and offsetting claims.
Mark invented examples synthetic. Document whether this needs a new measurement
axis; do not silently replace the existing status/role labels.
Acceptance: quote-grounded examples, explicit cardinality/scope rules, and a
pre-written scoring/stopping proposal. Ask the lead before sampling fresh natural
text or scaling annotation; do not request another human audit by default.

## Task S3: Assess Event-Matching Feasibility (Optional Separate Track)

Inventory why each of the 12 existing search slots failed or succeeded in
identifying a specific development. Distinguish technical retrieval failure,
same broad topic, uncertain event identity, and same event with different facts.
Propose one bounded method using explicit event/actor/object identifiers or
article context. State what extra data is needed before implementing it.

Deliverables: `research/student_work/S3_EVENT_MATCHING_FEASIBILITY.md` and an
all-slots diagnostic table. Define a fresh, fixed sample, retrieval rule, failure
accounting, and stopping rule before any new search. No repeated threshold/query
tuning on the current eleven pairs. Acceptance: a feasible protocol or a clear
recommendation to stop, not an obligation to find positive framing examples.

Broad-topic coverage remains valid for distributional analysis. Same-event and
information-equivalence requirements apply to pure-framing/causal claims, not
to all topic membership or source-coverage comparisons.

## Task S4: Metadata and Coverage Audit (Optional Separate Track)

Using existing metadata only, inventory source aliases, date-only versus timed
records, explicit publication-year conflicts, duplicate-group expansion, and
windows affected by missing labels. Preserve flags in a new overlay and show
how denominators change. Do not repair dates or topics automatically. An unusual
topic/title combination is a context warning, not proof of misclassification.

Deliverables: `research/student_work/S4_METADATA_AUDIT.md`, a versioned diagnostic
table, and tests for each rule. Acceptance: every exclusion is traceable, raw
records are preserved, and no market outcomes drive inclusion decisions.

## Working Agreement

- Complete S1, then choose S2, S3, or S4 with the lead. One careful track is
  preferable to several unfinished searches. Keep a dated decision log.
- Submit a small pull request per task with inputs, hashes, commands, results,
  limitations, and a continue/stop/question recommendation.
- Write new outputs under `research/student_work/` or a new versioned artifact
  directory. Never overwrite snapshots, human references, reader answers, or
  prior results to make agreement look cleaner.
- Do not infer investor beliefs, factual truth, or deliberate source bias from
  A-E labels or agent agreement. Market-fitting weights are not bias-free truth.
- No market feature/horizon fishing, paid inference, corpus-wide relabeling,
  or resumed offline inference without explicit lead approval. The local-model
  human-reference comparison is deferred, not already passed.
- Keep credentials and employer model files out of Git. Third-party news rights
  are separate from the software license; confirm before public redistribution.

First meeting: review S1, choose one track, and decide whether headline-only
evidence is sufficient or whether article context is a necessary new data step.

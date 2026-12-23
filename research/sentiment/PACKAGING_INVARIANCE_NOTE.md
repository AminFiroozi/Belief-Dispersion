# Article Packaging: An Analytic Counterexample

Date: 2026-12-23. Synthetic demonstration, not an empirical finding or a new
sentiment measurement instrument.

## Question

Could splitting the same information into articles change a sentiment shape
even before source preference or differing beliefs enter the picture?

## Counterexample

Assume, for this example only, that an article's score is the arithmetic mean
of its hypothetical claim scores. Two claims have scores -0.5 and +0.5.

- Separate articles: headline scores -0.5 and +0.5; mean 0, variance 0.25.
- Combined article: headline score 0; mean 0, variance 0.

The information and claim scores are identical. Their variance has moved
from between articles to inside an article. The ordinary variance identity
recovers total claim variance as claim-count-weighted between-article
variance plus claim-count-weighted within-article variance.

Unequal packaging can also change the equal-headline mean. The three claims
-0.5, +0.5, +0.5 have mean 1/6 if reported separately. Reporting the two
favorable claims together leaves two article scores, -0.5 and +0.5, whose
equal-article mean is 0. Claim-count weighting preserves 1/6 in this example.

## What This Does Not Establish

The actual A-E/U labeler is not known to average propositions. Claims can
differ in importance, interact, depend on one another, or require unstated
facts. Reweighting fragments by claim count is not an empirically validated
remedy. In particular, relevant C must not be automatically interpreted as
equal adverse and favorable components.

The example establishes a possible unit-of-observation problem under an
explicit additive assumption. The hidden-cancellation close readings must
independently determine whether real headlines contain distinguishable
offsetting channels. A later packaging experiment would need fact-preserving
rewrites and a separately evaluated implication instrument.

## Reproduction

```bash
python -m research.sentiment.probe_packaging_invariance
python -m unittest research.sentiment.test_packaging_invariance
```

Outputs are versioned in `artifacts/packaging_invariance_v1/`. The command
refuses to overwrite them. No corpus, ratings, references, or market data are
read or modified.

# S1: Checkpoint Reproduction

Run date: 2026-12-31. Task: S1 in [the student handoff](../STUDENT_HANDOFF.md).

## Outcome

The saved data and the natural-headline results reproduce exactly. All 98 shared
checksums match, the validator agrees with the saved validation on every field
except its timestamp, and all five natural-pilot output files are byte-identical.

The test suite does not fully pass on a new machine. With the handoff's install
command, 241 of 246 discovered tests pass, and all 5 offline-labeler tests pass.
The five failures have three causes: absolute paths saved in frozen files (2),
a time-unit assumption that breaks under pandas 3 (2), and last-digit rounding
that changes with the scikit-learn version (1). With the package versions
recorded in the repository and the original directory path simulated, all 246
pass. No code or data was changed.

## Environment

| Item | Value |
|---|---|
| Starting commit | `43714cc` on `main` |
| Branch | `feat/s1-reproduction` |
| OS | Debian GNU/Linux 13 (trixie), kernel 6.12.115, x86_64 |
| Python | 3.11.17, in a Git-ignored `.venv` |
| Installer | uv 0.12.23 |

The environment was made with `uv` rather than `python -m venv` and `pip`,
because Python 3.11 was not installed on the system. The package list is the
handoff's, without version pins. It resolved to:

```text
annotated-types==0.9.0 anyio==4.17.0 certifi==2026.11.20
charset-normalizer==3.5.3 cloudpickle==3.1.3 contourpy==1.3.3 cycler==0.12.1
fonttools==4.69.1 formulaic==1.2.2 h11==0.16.0 httpcore2==2.18.4 httpx2==2.18.4
idna==3.22 interface-meta==2.0.1 jiter==0.21.0 joblib==1.6.0 kiwisolver==1.5.1
matplotlib==3.11.2 narwhals==2.31.0 numpy==2.4.6 openai==3.77.0 packaging==26.4
pandas==3.1.2 patsy==1.0.3 pillow==13.0.0 pyarrow==27.0.0 pydantic==2.14.4
pydantic-core==2.50.5 pyparsing==3.3.4 python-dateutil==4.0.0
python-dotenv==1.2.5 requests==2.34.2 scikit-learn==1.9.1 scipy==1.17.1
sniffio==1.3.1 statsmodels==0.15.0 threadpoolctl==3.8.0 truststore==0.10.5
typing-extensions==4.16.0 typing-inspection==0.4.5 tzdata==2026.6 urllib3==2.8.1
wrapt==2.5.2
```

The repository does not record the full baseline environment, but
`news_echo_v1/summary.json` records Python 3.12.4, pandas 2.2.2, numpy 1.26.4,
scipy 1.11.3, and scikit-learn 1.4.2. These are called the recorded versions below.

## Inputs

`sha256sum -c research/SHARED_DATA_SHA256SUMS` reported 98 of 98 files OK, both
before the runs and after them. Main hashes (SHA-256):

| File | Hash |
|---|---|
| `research/SHARED_DATA_SHA256SUMS` | `c6678ba66f496163eba9eecccc3cee352debba09a03eed0e24744e6338ff33d1` |
| `data/general_sentiment_production_input.csv` | `01c85ac70007a7a77ed427b36c0aa1011b48859d3d9650bdbd523e2876dba1c3` |
| Snapshot v2 `labels.jsonl` | `e291641d55b066dbdf545365a3b9b7baa986643714bbcfd69db4b7250fc12213` |
| Snapshot v2 `audit.jsonl` | `12604cb1bfe40a2fe692c272e3f1ac5fbe8e4bd85707d5429809b97879efc532` |
| Natural pilot `manifest.json` | `824ec23a38331a05df74216c8de6879cf8d23625f89570beeb8416498b46005e` |
| Reader 1 `answers.json` | `c434b070d425e555d4ce155ffc8c3f7f3a385705126b552cd73d7742d91b8349` |
| Reader 2 `answers.json` | `a179ce0101c4293fa28a570729903ce76f1d178a0bac4e185427eb2abd155096` |

## Commands

Run from the repository root. `$OUT` was a new, empty directory outside the
repository, and `$MPL` was the temporary Matplotlib cache named in the handoff.

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python pandas numpy scipy matplotlib \
  scikit-learn statsmodels pyarrow requests openai python-dotenv
source .venv/bin/activate

sha256sum -c research/SHARED_DATA_SHA256SUMS
MPLCONFIGDIR=$MPL python -m unittest discover -s research -t . -p 'test_*.py'
python -m unittest research.sentiment.offline_labeler.test_label_offline

unshare -rn python -m research.sentiment.validate_offline_labels \
  --labels tmp/sentiment_labels_review_v2/labels.jsonl \
  --audit tmp/sentiment_labels_review_v2/audit.jsonl \
  --run-manifest tmp/sentiment_labels_review_v2/run_manifest.json \
  --allow-partial --output $OUT/validation.json
unshare -rn python -m research.sentiment.evaluate_natural_headline_transfer --output $OUT/natural
```

`unshare -rn` runs a command without network access, so the last two commands
could not have made an API call. It is optional.

## Results Against the Baseline

### Partial-snapshot validator

Compared with the `validation` block in
`tmp/sentiment_labels_review_v2/summary.json`, only `validated_at_utc` differs.

| Quantity | Saved | Reproduced |
|---|---:|---:|
| Input rows | 171,355 | 171,355 |
| Labeled rows, all unique | 40,430 | 40,430 |
| Missing rows | 130,925 | 130,925 |
| Successful / failed audit batches | 6,854 / 131 | 6,854 / 131 |

The label categories were also recounted from `labels.jsonl` and match the data
guide: 13,782 relevant and resolved, 20,906 irrelevant (C), 2,567 relevant and
unresolved (U), and 3,175 unusable, for a total of 40,430.

### Natural pilot

`summary.json`, `CASEBOOK.md`, `review_queue.json`, `word_bag_predictions.json`,
and `output_sha256.json` are byte-identical to the files in `analysis_v1`.

| Quantity | Saved | Reproduced |
|---|---:|---:|
| Single headlines | 24 | 24 |
| Status-role set agreement | 22 | 22 |
| Both readers' claim sets empty | 2 | 2 |
| Search slots | 12 | 12 |
| Retrieved pairs | 11 | 11 |
| Pairs both readers call the same development | 1 | 1 |
| Jointly equivalent pairs | 0 | 0 |

The slot without a pair is recorded as `zero_lexical_overlap`. The SHA-256 of
`summary.json` is `59533bd0995cbf1e0d09a137db71fef0127690ecb73f9dcba46175b1f001a2d1`.

### Tests

| Environment | Discovered tests passing | Offline-labeler tests passing |
|---|---:|---:|
| Baseline stated in the handoff | 246 / 246 | 5 / 5 |
| Handoff install command (main run) | 241 / 246 | 5 / 5 |
| Same, with only pandas changed to 2.2.2 | 243 / 246 | not run |
| Recorded versions, on Python 3.11 | 244 / 246 | 5 / 5 |
| Main environment, original path simulated | 243 / 246 | not run |
| Recorded versions, original path simulated | 246 / 246 | not run |

The path was simulated in a private mount namespace, where the unchanged
checkout also appeared at `/home/hamid/src/Belief-Dispersion`.

There was one warning, a pandas `UserWarning` from
`probe_hidden_cancellation.py` line 82 about falling back to `dateutil` for date
parsing. It also appears with the recorded versions.

## Failing Tests

### 1. Absolute paths in frozen files (2 errors)

- `test_neutral_coverage.NeutralCoverageArtifactTests.test_saved_upstream_hashes_and_inputs_unchanged_without_market_access` (`KeyError`)
- `test_news_echo.NewsEchoArtifactTests.test_recorded_artifacts_and_analysis_inputs_are_unchanged` (`FileNotFoundError`)

`news_echo_v1/summary.json` and `hash_checks.json` use absolute paths under
`/home/hamid/src/Belief-Dispersion` to identify their inputs. The tests look
those paths up directly, so they fail in any other directory. Both pass with the
path simulated, so the inputs themselves match their saved hashes.

```python
import json
from pathlib import Path
saved = json.load(open("research/sentiment/artifacts/news_echo_v1/summary.json"))
print([p for p in saved["input_sha256"] if not Path(p).exists()])  # not empty elsewhere
```

### 2. Time units under pandas 3 (2 failures)

- `test_news_echo.NewsEchoTests.test_temporal_chain_does_not_bridge` (1 cluster, expected 2)
- `test_news_echo.NewsEchoTests.test_exact_72_hour_boundary_and_topic_separation` (2 clusters, expected 3)

`probe_news_echo.py` line 162 converts timestamps to integers and later compares
their difference with 72 hours in nanoseconds. Under pandas 3.1.2 the test's
timestamps are stored in microseconds, so differences are 1,000 times too small
and the 72-hour limit has almost no effect. Changing only pandas to 2.2.2 fixes
both tests.

```python
import pandas as pd
t = pd.Series([pd.Timestamp("2024-01-01", tz="UTC") + pd.Timedelta(hours=h) for h in (0, 72)])
print(t.dtype, t.astype("int64").diff().iloc[1])
# pandas 2.2.2: datetime64[ns, UTC] 259200000000000.0
# pandas 3.1.2: datetime64[us, UTC] 259200000000.0
```

This is a real portability defect in the code, not only a test problem. It does
not cast doubt on the saved news-echo results, which record pandas 2.2.2. The
frozen feature file still loads in nanoseconds under pandas 3.1.2, but the
news-echo analysis was not rerun, so its behaviour there is untested.

### 3. Rounding under newer scikit-learn (1 failure)

- `test_packaging_pairs.FrozenArtifactTests.test_original_feature_hash_and_text_selection_reproduction`

The test requires exact equality of saved cosine similarities. Thirty values
differ, by at most 1.1e-16. Every other field, including the selected
candidates and their order, is identical. With numpy 1.26.4 and scipy 1.11.3
held fixed, scikit-learn 1.4.2 gives no differences and 1.6.1 gives all thirty.
With scikit-learn 1.4.2, numpy 2.4.6 and scipy 1.17.1 also give none. The change
therefore comes from scikit-learn, somewhere between 1.4.2 and 1.6.1.

```bash
python -m unittest research.sentiment.test_packaging_pairs.FrozenArtifactTests.test_original_feature_hash_and_text_selection_reproduction
```

## Limitations

- This shows that saved outputs can be regenerated from saved inputs. It does
  not test whether the labels or the readers' interpretations are correct.
- The readers, the labeling model, and the earlier market experiments were not
  rerun. Only the validator and the natural-pilot evaluation were reproduced.
- The recorded versions were tested on Python 3.11.17, not the original 3.12.4.
  Packages whose original versions are not recorded were chosen for compatibility.
- The scikit-learn change was not traced to a specific release or code change.

## Recommendation

Continue. The totals reconcile, no frozen file changed, and every difference has
a tested explanation, so S1 does not block the choice of the next track.

Questions for the project lead:

1. Should the offline tests have a pinned requirements file? Pinning
   `pandas==2.2.2` and `scikit-learn==1.4.2` removes three of the five failures.
2. May the tests resolve saved paths relative to the repository root? That would
   fix the other two without editing the frozen files.
3. Should `probe_news_echo.py` convert to nanoseconds explicitly, so that the
   72-hour limit holds under pandas 3?

## Additions

These notes were added after the original reproduction. The results above are
unchanged and describe the starting commit.

**2026-12-31, pyarrow version.** `news_echo_v1/summary.json` also records pyarrow
22.0.0, which the list of recorded versions above leaves out. The S1 runs labeled
"recorded versions" used pyarrow 19.0.1. The full test suite has since also passed
with 22.0.0, on the branch `fix/test-portability`.

**2026-12-31, news-echo analysis.** The limitations above say that the news-echo
analysis was not rerun. It has since been rerun offline, with the recorded
versions and with pandas 3.1.2. All result tables have exactly the same values as
the saved ones. Under the newest packages, two cosine values in a list of rejected
pairs differ by about 1.1e-16. The unmodified code gives the same results under
pandas 3.1.2, so the time-unit defect did not affect the saved findings.

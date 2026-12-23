# Offline Full-Corpus Sentiment Run Guide

This guide is written for running the full frozen headline dataset on a
Rocky Linux machine with the DeepSeek model already installed locally. It
assumes the bundle's default OpenAI-compatible API interface. No internet
access, pip install, or project repository is required on the model server.

The model must expose a local endpoint compatible with
POST /v1/chat/completions. The exact base URL and served model identifier must
come from the server administrator. Do not guess the port, model name, or
authentication settings.

## What is in the bundle

- input/headlines.csv: 171,355 unique headline IDs and headline strings.
- prompt/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md: the approved full v3 rubric.
- label_offline.py: a Python-standard-library-only client.
- manifest.json and SHA256SUMS: frozen input/prompt provenance and checksums.
- README.md: quick-start instructions.

Only IDs and headline text are sent to the model. The client does not send
source, dates, topics, route assignments, or market outcomes. Do not add them.
The response preserves the seven-field v3 format, including the unresolved U
category. Do not replace the prompt with a compact version.

## A. Transfer and verify

On the machine that has the archive, record its checksum:

    sha256sum deepseek_local_sentiment_bundle_v1.tar.gz

Transfer the archive to the Rocky server only through the employer-approved
method. On the server, calculate the checksum again and confirm it is exactly
the same. Then extract and verify the included files:

    mkdir -p ~/sentiment_labeling
    tar -xzf deepseek_local_sentiment_bundle_v1.tar.gz -C ~/sentiment_labeling
    cd ~/sentiment_labeling/deepseek_local_sentiment_bundle_v1
    sha256sum -c SHA256SUMS
    python3 --version
    python3 -m py_compile label_offline.py

All checksum lines should report OK. Python 3 is required; no packages need
installation. If checksums or compilation fail, stop and transfer a fresh
archive rather than editing the files.

## B. Get endpoint details

Ask the server administrator for:

1. The local API base URL ending in /v1, such as
   http://127.0.0.1:8000/v1.
2. The exact model identifier accepted in the API request. The client defaults
   to deepseek.v4-flash, but the server may use a different alias.
3. Whether a local API key is required.
4. Confirmation that POST /v1/chat/completions accepts temperature and
   max_tokens fields.

The client appends /chat/completions to the base URL. For example, pass
http://127.0.0.1:8000/v1, not a URL that already ends with /chat/completions.
The endpoint should resolve to the model on the offline server or a trusted
internal service. Do not use a public API endpoint.

If authentication is required, enter the key without placing it in shell
history:

    read -s -p "Local API key: " LOCAL_LLM_API_KEY
    export LOCAL_LLM_API_KEY
    echo

If the API has no authentication, leave this variable unset. The key is not
stored in the bundle, output labels, audit log, or progress file.

If the server does not provide an OpenAI-compatible chat-completions route,
stop here. Do not install an adapter or change the client on the employer's
server without approval. The client can be adapted and repackaged once the
server interface is known.

## C. Run the pilot

The pilot sends two batches of eight headlines each. It checks API
connectivity, model naming, response parsing, schema validity, output writing,
and progress/resume behavior. It is an integration check, not a sufficient
test of sentiment accuracy or coverage across the full dataset.

Run in a persistent terminal session if available:

    tmux new -s sentiment-labeling

Inside that session, run:

    python3 label_offline.py \
      --base-url http://127.0.0.1:8000/v1 \
      --model deepseek.v4-flash \
      --max-batches 2

Replace the example URL and model identifier with the administrator's exact
values. The defaults write to output/labels.jsonl,
output/audit.jsonl, output/run_manifest.json, and output/progress.json.
After the two batches, 16 rows should be present:

    wc -l output/labels.jsonl
    head -n 5 output/labels.jsonl
    cat output/progress.json

Check that the items look like plausible headline-grounded judgments and
contain all seven fields. The client already rejects invalid codes and
inconsistent combinations such as I with a directional label, U with
irrelevance, or an unusable title with nonblank sentiment. This schema check
does not prove that the judgments are accurate.

If the pilot succeeds, remain in the same directory and keep the same output
paths, prompt, model identifier, and endpoint. Starting the full command below
will detect the 16 completed IDs and continue at the next unlabeled headline.

If the pilot fails, do not start the full run. See Troubleshooting below.

## D. Run all headlines

Use the same command, omitting --max-batches:

    python3 label_offline.py \
      --base-url http://127.0.0.1:8000/v1 \
      --model deepseek.v4-flash

The defaults use batches of eight and one request at a time to avoid
overloading the local model server. The remaining full run is about 21,418
requests after the 16-row pilot. Do not start a second copy of the runner
against the same output files.

Keep the process in tmux. Detach with Ctrl-B then D; the program continues
running. Reconnect later with:

    tmux attach -t sentiment-labeling

If tmux is unavailable, the run can be launched with nohup:

    nohup python3 label_offline.py \
      --base-url http://127.0.0.1:8000/v1 \
      --model deepseek.v4-flash > sentiment_run.log 2>&1 &
    echo $!

Save the printed process ID. Follow the log with:

    tail -f sentiment_run.log

Use the same values that were used for the pilot, including endpoint and
model. Changing the input or prompt is blocked by the run manifest. Changing
the endpoint or model is also blocked to prevent an untraceable mixture of
labels.

## E. Monitor progress and resume

In an interactive terminal, the progress bar refreshes after each batch and
shows:

- labeled rows out of 171,355 and percent complete;
- current-session throughput in headlines per second;
- an ETA based on current throughput;
- batch position and failed-batch attempts recorded.

The same information is atomically saved to output/progress.json after each
batch. Check it at any time:

    cat output/progress.json
    wc -l output/labels.jsonl

Every successful batch is appended to the label and audit JSONL files and
flushed to disk before progress advances. To pause normally, press Ctrl-C and
wait for the process to exit. To continue, rerun the full command with the
same paths; completed IDs are skipped and pending or failed IDs are retried.
An interrupted in-flight request is not counted as complete unless a valid
response was saved.

Do not delete or hand-edit labels, audit records, run_manifest.json, or
progress.json. If the machine loses power during a write and the client reports
a malformed final JSONL line, preserve the files and ask the project maintainer
to inspect them before changing anything.

The runner retries each request. If all attempts for a batch fail, it records
the failure and continues with later batches. The process exits nonzero if any
batch failed. Rerunning the same command retries IDs that do not yet have
valid saved labels. A failed-batch record may remain in the audit even if a
later retry succeeds; that is expected.

## F. Check and return the results

When the progress file says completed_rows is 171355 and remaining_rows is 0,
check the row count and generate checksums:

    wc -l output/labels.jsonl
    sha256sum input/headlines.csv \
      prompt/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md \
      output/labels.jsonl output/audit.jsonl \
      output/run_manifest.json output/progress.json

The label file must have exactly 171,355 lines. Package the result files for
the approved return transfer:

    tar -czf deepseek_local_sentiment_results.tar.gz \
      output/labels.jsonl output/audit.jsonl \
      output/run_manifest.json output/progress.json
    sha256sum deepseek_local_sentiment_results.tar.gz

Return the result archive and its checksum. Keep a second copy of the output
directory on the server until the project-side validation succeeds.

After copying the files into the project data directory, validate them from
the project root:

    python3 -m research.sentiment.validate_offline_labels \
      --input data/general_sentiment_production_input.csv \
      --prompt research/prompts/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md \
      --labels data/general_sentiment_local_full.jsonl \
      --audit data/general_sentiment_local_full_audit.jsonl \
      --run-manifest data/general_sentiment_local_full_run_manifest.json

The project validator checks all 171,355 IDs, response schema, duplicate
absence, successful-batch audit coverage, and input/prompt/model provenance.
Do not use the labels in analysis until this passes.

## Troubleshooting

- Connection refused: confirm the local model service is running and that the
  host and port are correct.
- 404 or route not found: confirm the base URL ends at /v1 and that the server
  implements /chat/completions under that base.
- 401 or 403: ask the administrator whether authentication is required; set
  LOCAL_LLM_API_KEY only through the approved secret channel.
- Model not found: use the exact served model identifier, not necessarily the
  model's display name.
- Request field rejected: the endpoint may not support temperature or
  max_tokens as expected. Stop and ask the administrator for the supported
  request schema before adapting the client.
- Timeout or memory pressure: rerun with a smaller batch, for example
  --batch-size 4 and --timeout 1800. Resume uses saved IDs and may use a
  different batch size without changing the model or frozen inputs.
- Invalid/truncated JSON response: the client retries and then records the
  failed batch. Reduce batch size or increase max_tokens only after checking
  the model server's limits. Rerun to retry failed/unlabeled IDs.
- Run manifest mismatch: the endpoint, model, input, or prompt changed.
  Do not remove the manifest to bypass the check; preserve the output and
  resolve the intended provenance before continuing.

For any other issue, save the full error message, output/progress.json, and
the last relevant audit entries. Never send or include an API key in a log.

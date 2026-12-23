# Offline Sentiment Labeler Bundle

This bundle labels the frozen, blinded headline input with the full seven-field
v3 sentiment rubric. It needs Python 3 and a local model endpoint that accepts
OpenAI-compatible POST requests to /v1/chat/completions. It has no third-party
Python dependencies and does not call an internet service. The endpoint can be
on this server or a trusted internal host; headlines leave the machine only if
the configured endpoint sends them elsewhere.

For the full transfer, pilot, monitoring, resume, and return procedure, read
RUN_GUIDE.md.

The bundle intentionally uses only sample_id and headline. Do not add source,
dates, topics, route, market data, or model outcomes. Do not use the compact
prompt: it was not approved because it removed the U label.

## 1. Inspect the bundle

Extract the archive into a working directory and verify its checksum:

    tar -xzf deepseek_local_sentiment_bundle_v1.tar.gz
    cd deepseek_local_sentiment_bundle_v1
    sha256sum -c SHA256SUMS

The frozen input has 171,355 unique headline IDs. The manifest contains the
input and prompt checksums. No API key or credential is included.

## 2. Verify local endpoint

The endpoint must expose a chat-completions API under a base URL ending in
/v1, for example http://127.0.0.1:8000/v1. Confirm with the model-serving
administrator that the model identifier and request fields are accepted.
If the server does not offer an OpenAI-compatible interface, use its approved
local gateway/adapter; this bundle does not install or download a serving
runtime.

For an endpoint requiring authentication, export a credential provided by
the server administrator. Do not put credentials in the archive or command
history:

    export LOCAL_LLM_API_KEY='provided-through-approved-secret-channel'

For an unauthenticated loopback endpoint, leave it unset.

## 3. Run a small pilot

Start with two batches and inspect the resulting labels and audit log:

    python3 label_offline.py \
      --base-url http://127.0.0.1:8000/v1 \
      --model deepseek.v4-flash \
      --max-batches 2

The default batch size is 8, one request at a time. If the pilot is valid,
continue with the same output paths and no --max-batches option:

    python3 label_offline.py \
      --base-url http://127.0.0.1:8000/v1 \
      --model deepseek.v4-flash

The program resumes by ID, retries failed requests, validates every response
against the full v3 schema, and appends successful labels and audit records.
After every batch it updates a terminal progress bar with the labeled count,
percentage, current throughput, ETA, batch number, and failed-batch count. It
also atomically writes output/progress.json with the latest checkpoint.
Successful labels and audit records are flushed to disk batch by batch; if the
process stops, rerun with the same input, prompt, model identifier, and output
paths to continue from the saved labels.
Do not edit or truncate a partially completed JSONL file except to repair a
clearly identified damaged final line; rerun validation afterward.

To see the planned work without contacting the model:

    python3 label_offline.py \
      --base-url http://127.0.0.1:8000/v1 \
      --model deepseek.v4-flash \
      --dry-run

## 4. Return the results

After completion, verify the files before transfer:

    sha256sum input/headlines.csv prompt/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md \
      output/labels.jsonl output/audit.jsonl output/run_manifest.json \
      output/progress.json
    wc -l output/labels.jsonl

The label file must contain exactly 171,355 unique rows. Return output/labels.jsonl,
output/audit.jsonl, output/run_manifest.json, output/progress.json, and the reported checksums
through the approved secure transfer channel. After copying these files into
the project data directory, run the project-side validator:

    python3 -m research.sentiment.validate_offline_labels \
      --labels data/general_sentiment_local_full.jsonl \
      --audit data/general_sentiment_local_full_audit.jsonl \
      --run-manifest data/general_sentiment_local_full_run_manifest.json

The validator verifies IDs, schema, completeness, model and prompt provenance
before the labels can be used.

## Runtime and throughput

At 8 headlines per request, the full run is about 21,420 requests. Runtime
depends on server throughput and response latency. The pilot should measure
latency, memory pressure, truncation, and schema-validity before committing
to the full run. Increase batch size only after successful tests. The client
uses a single sequential worker by default to avoid overloading a shared GPU.

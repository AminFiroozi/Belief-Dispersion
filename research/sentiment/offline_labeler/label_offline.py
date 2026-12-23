#!/usr/bin/env python3
"""Resumable, standard-library client for an OpenAI-compatible local model."""

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

EXPECTED_FIELDS = {
    "sample_id", "headline_usable", "market_relevance", "equity_sentiment",
    "label_confidence", "ambiguity_flag", "reviewer_notes",
}


def sha256_bytes(value):
    return hashlib.sha256(value).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_input(path):
    rows = []
    seen = set()
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != ["sample_id", "headline"]:
            raise ValueError("Input must have exactly the columns sample_id,headline")
        for row in reader:
            sample_id, headline = row["sample_id"], row["headline"]
            if not sample_id or not headline or sample_id in seen:
                raise ValueError("Input contains a blank ID/headline or duplicate ID")
            seen.add(sample_id)
            rows.append({"sample_id": sample_id, "headline": headline})
    if not rows:
        raise ValueError("Input contains no headlines")
    return rows


def parse_response(content):
    fence = chr(96) * 3
    cleaned = content.strip()
    if cleaned.startswith(fence + "json"):
        cleaned = cleaned[7:]
    elif cleaned.startswith(fence):
        cleaned = cleaned[3:]
    if cleaned.strip().endswith(fence):
        cleaned = cleaned.strip()[:-3]
    return json.loads(cleaned.strip())


def validate_items(payload, expected_ids, allow_reorder=True):
    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        raise ValueError("Response must be a JSON object with an items array")
    items = payload["items"]
    if len(items) != len(expected_ids):
        raise ValueError("Response item count differs from request")
    by_id = {}
    for item in items:
        if not isinstance(item, dict) or set(item) != EXPECTED_FIELDS:
            raise ValueError("Response item has unexpected or missing fields")
        if any(not isinstance(value, str) for value in item.values()):
            raise ValueError("Every response field must be a string")
        sample_id = item["sample_id"]
        if sample_id in by_id:
            raise ValueError("Response contains a duplicate ID")
        by_id[sample_id] = item
    if set(by_id) != set(expected_ids):
        raise ValueError("Response IDs do not exactly match the request")
    if not allow_reorder and [item["sample_id"] for item in items] != expected_ids:
        raise ValueError("Response order differs from request")

    ordered = []
    for sample_id in expected_ids:
        item = by_id[sample_id]
        usable = item["headline_usable"]
        relevance = item["market_relevance"]
        sentiment = item["equity_sentiment"]
        if usable not in ("Y", "N"):
            raise ValueError("Invalid headline_usable code")
        if item["label_confidence"] not in ("H", "M", "L"):
            raise ValueError("Invalid label_confidence code")
        if item["ambiguity_flag"] not in ("Y", "N"):
            raise ValueError("Invalid ambiguity_flag code")
        if not item["reviewer_notes"].strip():
            raise ValueError("reviewer_notes must not be blank")
        if usable == "N":
            if relevance or sentiment:
                raise ValueError("Unusable headlines require blank relevance and sentiment")
        else:
            if relevance not in ("R", "I"):
                raise ValueError("Usable headlines require R/I relevance")
            if sentiment not in tuple("ABCDEU"):
                raise ValueError("Usable headlines require A-E/U sentiment")
            if relevance == "I" and sentiment != "C":
                raise ValueError("Irrelevant headlines must receive sentiment C")
            if sentiment == "U" and relevance != "R":
                raise ValueError("Sentiment U is reserved for relevant headlines")
        ordered.append(item)
    return ordered


def request_batch(base_url, model, api_key, prompt, batch, timeout, max_tokens):
    endpoint = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": prompt},
            {
                "role": "user",
                "content": json.dumps({"items": batch}, ensure_ascii=False),
            },
        ],
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = "Bearer " + api_key
    request = Request(
        endpoint,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urlopen(request, timeout=timeout) as response:
        response_body = response.read()
    decoded = json.loads(response_body.decode("utf-8"))
    content = decoded["choices"][0]["message"]["content"]
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Completion response has blank message content")
    items = validate_items(parse_response(content), [row["sample_id"] for row in batch])
    return items, content


def append_jsonl(path, row):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def append_labels(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def load_completed(path, known_ids):
    completed = set()
    if not os.path.exists(path):
        return completed
    with open(path, "r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
                sample_id = item["sample_id"]
                validate_items({"items": [item]}, [sample_id])
            except Exception as error:
                raise ValueError("Invalid output row at line %d: %s" % (line_number, error))
            if sample_id not in known_ids:
                raise ValueError("Existing output contains an ID outside the input")
            if sample_id in completed:
                raise ValueError("Existing output contains duplicate ID %s" % sample_id)
            completed.add(sample_id)
    return completed


def validate_run_manifest(path, expected, output_path):
    if os.path.exists(path):
        actual = json.loads(Path(path).read_text(encoding="utf-8"))
        if actual != expected:
            raise ValueError(
                "Existing run manifest differs from input, prompt, model, or endpoint"
            )
    elif os.path.exists(output_path) and os.path.getsize(output_path):
        raise ValueError("Existing labels lack run_manifest.json; refusing unsafe resume")
    else:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(expected, indent=2) + "\n", encoding="utf-8")


def append_audit(path, **values):
    row = {"logged_at_utc": datetime.now(timezone.utc).isoformat()}
    row.update(values)
    append_jsonl(path, row)


def elapsed_label(seconds):
    seconds = max(0, int(seconds))
    if seconds < 60:
        return "%ds" % seconds
    minutes, seconds = divmod(seconds, 60)
    if minutes < 60:
        return "%dm%02ds" % (minutes, seconds)
    hours, minutes = divmod(minutes, 60)
    if hours < 48:
        return "%dh%02dm" % (hours, minutes)
    days, hours = divmod(hours, 24)
    return "%dd%02dh" % (days, hours)


def progress_line(completed, total, session_labeled, started, batch_number, batch_total, failures):
    elapsed = max(time.monotonic() - started, 0.001)
    rate = session_labeled / elapsed
    remaining = max(total - completed, 0)
    percent = 100.0 * completed / total if total else 100.0
    eta = elapsed_label(remaining / rate) if rate > 0 else "estimating"
    width = 24
    filled = int(width * percent / 100)
    bar = "[" + "#" * filled + "-" * (width - filled) + "]"
    return (
        "%s %s/%s (%.1f%%) | %.2f headlines/s | ETA %s | "
        "batch %s/%s | failed batches %s"
    ) % (
        bar, format(completed, ","), format(total, ","), percent, rate, eta,
        format(batch_number, ","), format(batch_total, ","), failures,
    )


def show_progress(line):
    if sys.stdout.isatty():
        width = shutil.get_terminal_size((120, 20)).columns
        sys.stdout.write("\r" + line[:max(width - 1, 1)].ljust(max(width - 1, 1)))
        sys.stdout.flush()
    else:
        print(line, flush=True)


def save_progress(path, state):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def prior_failure_count(path):
    if not os.path.exists(path):
        return 0
    failures = 0
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip() and json.loads(line).get("status") == "error":
                failures += 1
    return failures


def run(args):
    rows = read_input(args.input)
    ids = [row["sample_id"] for row in rows]
    prompt_bytes = Path(args.prompt).read_bytes()
    prompt = prompt_bytes.decode("utf-8")
    input_hash = sha256_file(args.input)
    prompt_hash = sha256_bytes(prompt_bytes)
    run_manifest = {
        "input_sha256": input_hash,
        "prompt_sha256": prompt_hash,
        "model": args.model,
        "base_url": args.base_url,
    }
    if not args.dry_run:
        validate_run_manifest(args.run_manifest, run_manifest, args.output)
    completed = load_completed(args.output, set(ids))
    pending = [row for row in rows if row["sample_id"] not in completed]
    batches = [
        pending[offset: offset + args.batch_size]
        for offset in range(0, len(pending), args.batch_size)
    ]
    if args.max_batches is not None:
        batches = batches[:args.max_batches]

    print(json.dumps({
        "model": args.model, "base_url": args.base_url,
        "input_sha256": input_hash, "prompt_sha256": prompt_hash,
        "input_rows": len(rows), "completed_rows": len(completed),
        "pending_rows_this_run": sum(len(batch) for batch in batches),
        "batches_this_run": len(batches), "batch_size": args.batch_size,
        "workers": 1, "dry_run": args.dry_run,
    }, indent=2))
    if args.dry_run:
        return 0

    api_key = os.environ.get(args.api_key_env, "")
    failures = prior_failure_count(args.audit)
    newly_completed = 0
    total_rows = len(rows)
    total_batches = len(batches)
    run_started = time.monotonic()
    started_at = datetime.now(timezone.utc).isoformat()

    def persist_and_show(batch_number):
        total_completed = len(completed) + newly_completed
        line = progress_line(
            total_completed, total_rows, newly_completed, run_started,
            batch_number, total_batches, failures,
        )
        elapsed = max(time.monotonic() - run_started, 0.001)
        rate = newly_completed / elapsed
        remaining = max(total_rows - total_completed, 0)
        state = {
            "updated_at_utc": datetime.now(timezone.utc).isoformat(),
            "run_started_at_utc": started_at,
            "model": args.model,
            "base_url": args.base_url,
            "input_sha256": input_hash,
            "prompt_sha256": prompt_hash,
            "total_rows": total_rows,
            "completed_rows": total_completed,
            "remaining_rows": remaining,
            "percent_complete": round(100.0 * total_completed / total_rows, 4),
            "headlines_per_second_this_session": round(rate, 4),
            "eta_seconds_at_current_rate": int(remaining / rate) if rate > 0 else None,
            "batches_this_session": total_batches,
            "last_batch_number": batch_number,
            "failed_batch_attempts_recorded": failures,
        }
        save_progress(args.progress, state)
        show_progress(line)

    persist_and_show(0)
    for batch_number, batch in enumerate(batches, 1):
        request_hash = sha256_bytes(
            json.dumps(batch, ensure_ascii=False, sort_keys=True).encode("utf-8")
        )
        started = datetime.now(timezone.utc).isoformat()
        last_error = None
        raw = ""
        for attempt in range(args.retries):
            try:
                items, raw = request_batch(
                    args.base_url, args.model, api_key, prompt, batch,
                    args.timeout, args.max_tokens,
                )
                append_labels(args.output, items)
                append_audit(
                    args.audit, status="ok", model=args.model, base_url=args.base_url,
                    started_at_utc=started,
                    completed_at_utc=datetime.now(timezone.utc).isoformat(),
                    input_sha256=input_hash, prompt_sha256=prompt_hash,
                    request_sha256=request_hash,
                    response_sha256=sha256_bytes(raw.encode("utf-8")),
                    sample_ids=[row["sample_id"] for row in batch],
                    item_count=len(items), attempts=attempt + 1,
                )
                newly_completed += len(items)
                last_error = None
                break
            except (HTTPError, URLError, TimeoutError, ValueError, KeyError, OSError) as error:
                last_error = error
                if attempt + 1 < args.retries:
                    time.sleep(min(args.retry_backoff * (2 ** attempt), 120))
        if last_error is not None:
            failures += 1
            append_audit(
                args.audit, status="error", model=args.model, base_url=args.base_url,
                started_at_utc=started,
                completed_at_utc=datetime.now(timezone.utc).isoformat(),
                input_sha256=input_hash, prompt_sha256=prompt_hash,
                request_sha256=request_hash,
                sample_ids=[row["sample_id"] for row in batch],
                error_type=type(last_error).__name__,
                error=str(last_error)[:1000], attempts=args.retries,
            )
            print(
                "failed batch %d/%d after %d attempts: %s" % (
                    batch_number, len(batches), args.retries, last_error
                ),
                file=sys.stderr,
                flush=True,
            )
        persist_and_show(batch_number)
    if sys.stdout.isatty():
        sys.stdout.write("\n")
    print(
        "run finished: %s labeled in this session; %s/%s total labeled; "
        "%s failed batch attempts recorded" % (
            format(newly_completed, ","), format(len(completed) + newly_completed, ","),
            format(total_rows, ","), failures,
        )
    )
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="input/headlines.csv")
    parser.add_argument("--prompt", default="prompt/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md")
    parser.add_argument("--output", default="output/labels.jsonl")
    parser.add_argument("--audit", default="output/audit.jsonl")
    parser.add_argument("--run-manifest", default="output/run_manifest.json")
    parser.add_argument("--progress", default="output/progress.json")
    parser.add_argument("--base-url", required=True, help="Local OpenAI-compatible API base ending in /v1")
    parser.add_argument("--model", default="deepseek.v4-flash")
    parser.add_argument("--api-key-env", default="LOCAL_LLM_API_KEY")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--retry-backoff", type=float, default=5)
    parser.add_argument("--timeout", type=float, default=900)
    parser.add_argument("--max-tokens", type=int, default=8000)
    parser.add_argument("--max-batches", type=int)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.batch_size < 1 or args.retries < 1 or args.timeout <= 0 or args.max_tokens < 1:
        parser.error("batch-size, retries, timeout, and max-tokens must be positive")
    if args.retry_backoff < 0:
        parser.error("retry-backoff cannot be negative")
    if args.max_batches is not None and args.max_batches < 1:
        parser.error("max-batches must be positive")
    return run(args)


if __name__ == "__main__":
    sys.exit(main())

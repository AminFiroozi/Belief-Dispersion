#!/usr/bin/env python3
"""Run resumable concurrent DeepSeek v3 production sentiment labeling."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from pathlib import Path
from threading import local
from typing import Any

import pandas as pd

from research.sentiment.run_benchmarks import (
    MODEL,
    completed_ids,
    request_llm,
    validate_input,
    validate_resume,
)
from research.topic_discovery.avalai_neutralize import BASE_URL, append_jsonl, json_hash
from research.topic_discovery.build_corpus import sha256_file


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = ROOT / "data/general_sentiment_production_input.csv"
DEFAULT_PROMPT = ROOT / "research/prompts/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md"
DEFAULT_OUTPUT = ROOT / "data/general_sentiment_production_deepseek.jsonl"
DEFAULT_AUDIT = ROOT / "data/general_sentiment_production_deepseek_audit.jsonl"
THREAD_STATE = local()


def batches(rows: list[dict[str, str]], size: int) -> list[list[dict[str, str]]]:
    return [rows[offset: offset + size] for offset in range(0, len(rows), size)]


def worker_client(token: str, timeout: float):
    if not hasattr(THREAD_STATE, "client"):
        from openai import OpenAI
        THREAD_STATE.client = OpenAI(
            api_key=token,
            base_url=BASE_URL,
            timeout=timeout,
            max_retries=0,
        )
    return THREAD_STATE.client


def label_batch(
    token: str,
    model: str,
    prompt: str,
    batch: list[dict[str, str]],
    retries: int,
    timeout: float,
    retry_backoff: float,
    rating_schema: str,
) -> tuple[list[dict[str, str]], str, str, str]:
    started = datetime.now(timezone.utc).isoformat()
    items, raw = request_llm(
        worker_client(token, timeout), model, prompt, batch, retries, 0, rating_schema,
        retry_backoff, True,
    )
    return items, raw, started, datetime.now(timezone.utc).isoformat()


def append_result(
    args: argparse.Namespace,
    batch: list[dict[str, str]],
    result: tuple[list[dict[str, str]], str, str, str],
    input_hash: str,
    prompt_hash: str,
) -> int:
    items, raw, started, completed = result
    append_jsonl(args.audit, [{
        "started_at_utc": started,
        "completed_at_utc": completed,
        "model": args.model,
        "base_url": BASE_URL,
        "temperature": 0,
        "prompt_sha256": prompt_hash,
        "input_sha256": input_hash,
        "request_sha256": json_hash({"items": batch}),
        "sample_ids": [item["sample_id"] for item in batch],
        "raw_response": raw,
        "raw_response_sha256": hashlib.sha256(raw.encode("utf-8")).hexdigest(),
        "status": "ok",
    }])
    append_jsonl(args.output, items)
    return len(items)


def run_concurrent(
    args: argparse.Namespace,
    pending_batches: list[list[dict[str, str]]],
    token: str,
    prompt: str,
    input_hash: str,
    prompt_hash: str,
) -> None:
    completed = 0
    failures: list[str] = []
    iterator = iter(enumerate(pending_batches, 1))
    in_flight: dict[Future, tuple[int, list[dict[str, str]]]] = {}
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        for _ in range(min(args.workers * 2, len(pending_batches))):
            number, batch = next(iterator)
            future = executor.submit(
                label_batch, token, args.model, prompt, batch, args.retries,
                args.timeout, args.retry_backoff, args.rating_schema,
            )
            in_flight[future] = (number, batch)
        while in_flight:
            done, _ = wait(in_flight, return_when=FIRST_COMPLETED)
            for future in done:
                number, batch = in_flight.pop(future)
                try:
                    completed += append_result(
                        args, batch, future.result(), input_hash, prompt_hash
                    )
                    print(
                        f"production completed {completed}/{sum(map(len, pending_batches))} "
                        f"in this run (batch {number}/{len(pending_batches)})",
                        flush=True,
                    )
                except Exception as error:
                    failures.append(f"batch {number}: {error}")
                    append_jsonl(args.audit, [{
                        "started_at_utc": None,
                        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
                        "model": args.model,
                        "base_url": BASE_URL,
                        "temperature": 0,
                        "prompt_sha256": prompt_hash,
                        "input_sha256": input_hash,
                        "request_sha256": json_hash({"items": batch}),
                        "sample_ids": [item["sample_id"] for item in batch],
                        "raw_response": "",
                        "raw_response_sha256": hashlib.sha256(b"").hexdigest(),
                        "status": "error",
                        "error": str(error)[:1000],
                    }])
                    print(f"production failed {failures[-1]}", flush=True)
                try:
                    next_number, next_batch = next(iterator)
                except StopIteration:
                    continue
                next_future = executor.submit(
                    label_batch, token, args.model, prompt, next_batch, args.retries,
                    args.timeout, args.retry_backoff, args.rating_schema,
                )
                in_flight[next_future] = (next_number, next_batch)
    if failures:
        raise RuntimeError(f"{len(failures)} batches failed; rerun to resume. First: {failures[0]}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--prompt", type=Path, default=DEFAULT_PROMPT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--audit", type=Path, default=DEFAULT_AUDIT)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--batch-size", type=int, default=24)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=180)
    parser.add_argument("--retry-backoff", type=float, default=20)
    parser.add_argument("--rating-schema", choices=["v2", "compact"], default="v2")
    parser.add_argument("--max-batches", type=int)
    parser.add_argument("--live", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if min(args.batch_size, args.workers, args.retries, args.timeout, args.retry_backoff) < 1:
        raise ValueError("Batch size, workers, retries, timeout, and retry backoff must be positive")
    if args.max_batches is not None and args.max_batches < 1:
        raise ValueError("max-batches must be positive")
    frame = pd.read_csv(args.input, dtype=str, keep_default_na=False)
    validate_input(frame)
    input_hash = sha256_file(args.input)
    prompt = args.prompt.read_text(encoding="utf-8")
    prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    validate_resume(args.audit, args.output, input_hash, args.model, prompt_hash)
    done = completed_ids(args.output)
    if done - set(frame.sample_id):
        raise ValueError("Existing output contains IDs outside the frozen input")
    pending = frame.loc[~frame.sample_id.isin(done)]
    pending_batches = batches(pending.to_dict("records"), args.batch_size)
    if args.max_batches is not None:
        pending_batches = pending_batches[:args.max_batches]
    print(json.dumps({
        "model": args.model,
        "input_sha256": input_hash,
        "prompt_sha256": prompt_hash,
        "rows": len(frame),
        "completed": len(done),
        "pending_this_run": sum(map(len, pending_batches)),
        "batches_this_run": len(pending_batches),
        "batch_size": args.batch_size,
        "workers": args.workers,
        "timeout_seconds": args.timeout,
        "retry_backoff_seconds": args.retry_backoff,
        "rating_schema": args.rating_schema,
        "live": args.live,
    }, indent=2))
    if not args.live or not pending_batches:
        return
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    token = os.getenv("AVALAI_TOKEN") or os.getenv("AVALAI_API_KEY")
    if not token:
        raise RuntimeError("AVALAI_TOKEN or AVALAI_API_KEY is required for --live")
    run_concurrent(args, pending_batches, token, prompt, input_hash, prompt_hash)


if __name__ == "__main__":
    main()

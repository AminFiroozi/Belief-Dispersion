import contextlib
import csv
import io
import json
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from research.sentiment.offline_labeler import label_offline
from research.sentiment.offline_labeler.label_offline import (
    progress_line,
    request_batch,
    save_progress,
    validate_items,
)


def rated(sample_id):
    return {
        "sample_id": sample_id,
        "headline_usable": "Y",
        "market_relevance": "R",
        "equity_sentiment": "B",
        "label_confidence": "M",
        "ambiguity_flag": "N",
        "reviewer_notes": "The stated event poses a moderate risk to equities.",
    }


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.body


class OfflineLabelerTests(unittest.TestCase):
    def test_reorders_valid_items_to_input_order(self):
        result = validate_items({"items": [rated("b"), rated("a")]}, ["a", "b"])
        self.assertEqual([row["sample_id"] for row in result], ["a", "b"])

    def test_rejects_irrelevant_directional_sentiment(self):
        item = rated("a")
        item["market_relevance"] = "I"
        with self.assertRaises(ValueError):
            validate_items({"items": [item]}, ["a"])

    def test_openai_compatible_local_request(self):
        batch = [{"sample_id": "sample-1", "headline": "A test headline"}]
        content = json.dumps({"items": [rated("sample-1")]})
        body = json.dumps({"choices": [{"message": {"content": content}}]}).encode()
        with patch.object(label_offline, "urlopen", return_value=FakeResponse(body)) as post:
            items, raw = request_batch(
                "http://127.0.0.1:8000/v1", "test-model", "",
                "Use the test rubric.", batch, 5, 1000,
            )
        self.assertEqual(items[0]["sample_id"], "sample-1")
        self.assertEqual(json.loads(raw)["items"][0]["equity_sentiment"], "B")
        request = post.call_args.args[0]
        self.assertTrue(request.full_url.endswith("/v1/chat/completions"))
        self.assertEqual(json.loads(request.data)["model"], "test-model")

    def test_progress_snapshot_and_display(self):
        state = {"completed_rows": 12, "total_rows": 100}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "output" / "progress.json"
            save_progress(path, state)
            self.assertEqual(json.loads(path.read_text()), state)
            self.assertFalse(path.with_name("progress.json.tmp").exists())
        line = progress_line(12, 100, 12, time.monotonic() - 3, 2, 10, 1)
        self.assertIn("12/100 (12.0%)", line)
        self.assertIn("batch 2/10", line)
        self.assertIn("failed batches 1", line)

    def test_batch_checkpoints_resume_by_id(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            input_path = root / "input.csv"
            with input_path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=["sample_id", "headline"])
                writer.writeheader()
                writer.writerows([
                    {"sample_id": "id-1", "headline": "First"},
                    {"sample_id": "id-2", "headline": "Second"},
                ])
            prompt_path = root / "prompt.md"
            prompt_path.write_text("Test prompt", encoding="utf-8")
            output = root / "output" / "labels.jsonl"
            audit = root / "output" / "audit.jsonl"
            args = SimpleNamespace(
                input=str(input_path), prompt=str(prompt_path),
                output=str(output), audit=str(audit),
                run_manifest=str(root / "output" / "run_manifest.json"),
                progress=str(root / "output" / "progress.json"),
                base_url="http://127.0.0.1:8000/v1", model="test-model",
                api_key_env="MISSING_LOCAL_TEST_KEY", batch_size=1,
                retries=1, retry_backoff=0, timeout=5, max_tokens=100,
                max_batches=1, dry_run=False,
            )
            calls = []

            def fake_post(request, timeout):
                payload = json.loads(request.data)
                user = json.loads(payload["messages"][1]["content"])
                item = rated(user["items"][0]["sample_id"])
                content = json.dumps({"items": [item]})
                calls.append(item["sample_id"])
                body = json.dumps({
                    "choices": [{"message": {"content": content}}]
                }).encode()
                return FakeResponse(body)

            with patch.object(label_offline, "urlopen", side_effect=fake_post):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(label_offline.run(args), 0)
                    args.max_batches = None
                    self.assertEqual(label_offline.run(args), 0)
                    self.assertEqual(label_offline.run(args), 0)
            self.assertEqual(calls, ["id-1", "id-2"])
            self.assertEqual(len(output.read_text().splitlines()), 2)
            self.assertEqual(json.loads(Path(args.progress).read_text())["completed_rows"], 2)


if __name__ == "__main__":
    unittest.main()

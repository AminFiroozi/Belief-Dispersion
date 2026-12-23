import csv
import json
import tempfile
import unittest
from pathlib import Path

from research.sentiment.offline_labeler.label_offline import sha256_file
from research.sentiment.validate_offline_labels import validate_run


def label(sample_id):
    return {
        "sample_id": sample_id,
        "headline_usable": "Y",
        "market_relevance": "R",
        "equity_sentiment": "C",
        "label_confidence": "M",
        "ambiguity_flag": "N",
        "reviewer_notes": "The headline describes a neutral market implication.",
    }


class ValidateOfflineRunTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.input_path = self.root / "headlines.csv"
        self.prompt_path = self.root / "prompt.md"
        self.labels_path = self.root / "labels.jsonl"
        self.audit_path = self.root / "audit.jsonl"
        self.run_path = self.root / "run.json"
        with self.input_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["sample_id", "headline"])
            writer.writeheader()
            writer.writerows([
                {"sample_id": "id-1", "headline": "First headline"},
                {"sample_id": "id-2", "headline": "Second headline"},
            ])
        self.prompt_path.write_text("Test prompt", encoding="utf-8")
        input_hash = sha256_file(self.input_path)
        prompt_hash = sha256_file(self.prompt_path)
        self.run_path.write_text(json.dumps({
            "input_sha256": input_hash,
            "prompt_sha256": prompt_hash,
            "model": "local-model",
            "base_url": "http://127.0.0.1:8000/v1",
        }), encoding="utf-8")
        self.labels_path.write_text(
            "".join(json.dumps(label(sample_id)) + "\n" for sample_id in ("id-1", "id-2")),
            encoding="utf-8",
        )
        self.audit_path.write_text(json.dumps({
            "status": "ok",
            "input_sha256": input_hash,
            "prompt_sha256": prompt_hash,
            "model": "local-model",
            "base_url": "http://127.0.0.1:8000/v1",
            "sample_ids": ["id-1", "id-2"],
            "item_count": 2,
        }) + "\n", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_accepts_complete_provenanced_run(self):
        result = validate_run(
            self.input_path, self.prompt_path, self.labels_path,
            self.audit_path, self.run_path,
        )
        self.assertEqual(result["labeled_rows"], 2)
        self.assertEqual(result["sentiment_counts"], {"C": 2})

    def test_rejects_incomplete_output(self):
        self.labels_path.write_text(json.dumps(label("id-1")) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            validate_run(
                self.input_path, self.prompt_path, self.labels_path,
                self.audit_path, self.run_path,
            )

    def test_partial_run_still_requires_exact_successful_audit_coverage(self):
        self.labels_path.write_text(json.dumps(label("id-1")) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "audit IDs"):
            validate_run(
                self.input_path, self.prompt_path, self.labels_path,
                self.audit_path, self.run_path, allow_partial=True,
            )
        audit = json.loads(self.audit_path.read_text())
        audit.update(sample_ids=["id-1"], item_count=1)
        self.audit_path.write_text(json.dumps(audit) + "\n", encoding="utf-8")
        result = validate_run(
            self.input_path, self.prompt_path, self.labels_path,
            self.audit_path, self.run_path, allow_partial=True,
        )
        self.assertFalse(result["complete"])
        self.assertEqual(result["missing_rows"], 1)


if __name__ == "__main__":
    unittest.main()

"""Frozen checks and new outputs must work in any checkout, under pandas 2 and 3."""

import argparse
import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from research.sentiment import (
    audit_neutral_coverage, audit_shape_atlas, inspect_offline_snapshot, probe_hidden_cancellation,
    probe_news_echo, probe_packaging_pairs,
)
from research.sentiment.probe_news_echo import cluster_views
from research.sentiment.provenance import (
    RECORDED_ROOT, REVISIONS, ROOT, record_path, recorded_version, resolve_recorded, sha256,
)


class TimestampUnitTests(unittest.TestCase):
    def test_72_hour_limit_holds_for_every_stored_unit(self):
        start = pd.Timestamp("2024-01-01", tz="UTC")
        # The third headline is one second past 72 hours; the near copies reach build_graph's limit.
        cases = {"exact": ["Talks resume"] * 3,
                 "near": ["Officials say peace talks between Russia and Ukraine resume in Istanbul today" + end
                          for end in ("", "!", "?")]}
        for unit in ("s", "ms", "us", "ns"):
            for name, texts in cases.items():
                with self.subTest(unit=unit, texts=name):
                    times = pd.Series([start, start + pd.Timedelta(hours=72), start + pd.Timedelta(hours=72, seconds=1)])
                    frame = pd.DataFrame({"node_id": ["a", "b", "c"], "headline": texts,
                                          "published_utc": times.dt.as_unit(unit),
                                          "selective_primary_topic": "russia_ukraine"})
                    self.assertEqual(str(frame.published_utc.dtype), "datetime64[%s, UTC]" % unit)
                    assignments, diagnostics, _ = cluster_views(frame)
                    groups = assignments.near_primary_092
                    self.assertEqual(groups.iloc[0], groups.iloc[1])
                    self.assertNotEqual(groups.iloc[0], groups.iloc[2])
                    if name == "near":
                        self.assertEqual(diagnostics["accepted_nonexact_edges_at_092"], 2)


class RecordedPathTests(unittest.TestCase):
    def test_recorded_path_resolves_inside_any_checkout(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "data/input.csv"
            target.parent.mkdir()
            target.write_text("x")
            # Old absolute form, then the relative form written now.
            self.assertEqual(resolve_recorded(str(RECORDED_ROOT / "data/input.csv"), root=directory), target)
            self.assertEqual(resolve_recorded(record_path(target, root=directory), root=directory), target)

    def test_missing_file_and_foreign_paths_fail_clearly(self):
        with tempfile.TemporaryDirectory() as directory:
            for path in (str(RECORDED_ROOT / "data/absent.csv"), "data/absent.csv"):
                with self.subTest(path=path), self.assertRaisesRegex(FileNotFoundError, "missing from this checkout"):
                    resolve_recorded(path, root=directory)
        for path in ("/etc/hostname", str(ROOT / "data/market_panel.csv"), str(RECORDED_ROOT / "../other/file"),
                     str(RECORDED_ROOT) + "-copy/file", str(RECORDED_ROOT), "", "../data/market_panel.csv",
                     "external:market_panel.csv", "external:012345678901/market_panel.csv",
                     "C:/data/market_panel.csv", "data\\market_panel.csv"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "outside the recorded repository"):
                resolve_recorded(path)


class RecordPathTests(unittest.TestCase):
    def test_inside_and_outside_paths_never_reveal_the_machine(self):
        self.assertEqual(record_path(ROOT / "data/market_panel.csv"), "data/market_panel.csv")
        self.assertEqual(record_path(ROOT / "data/../data/market_panel.csv"), "data/market_panel.csv")
        with contextlib.chdir(ROOT / "data"):
            self.assertEqual(record_path("market_panel.csv"), "data/market_panel.csv")
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory) / "a/summary.json", Path(directory) / "b/summary.json"
            for path in (first, second):
                path.parent.mkdir()
                path.write_text(path.parent.name)
            self.assertEqual(record_path(first), "external:" + sha256(first)[:12] + "/summary.json")
            self.assertNotEqual(record_path(first), record_path(second))
            self.assertEqual(record_path(first.parent), "external:a")


class WriterTests(unittest.TestCase):
    """Run each writer into a directory outside the repository and search what it saved."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.outside = Path(temporary.name).resolve()
        self.output = self.outside / "output"

    def quietly(self, function, *args, **kwargs):
        with contextlib.redirect_stdout(io.StringIO()):
            return function(*args, **kwargs)

    def external_copy(self, path):
        copy = self.outside / Path(path).name
        shutil.copyfile(path, copy)
        return copy, "external:" + sha256(copy)[:12] + "/" + copy.name

    def assert_portable(self):
        files = [p for p in self.output.rglob("*") if p.suffix in (".json", ".jsonl", ".md", ".csv")]
        self.assertTrue(files)
        machine = [str(ROOT), str(self.outside), str(Path(sys.executable).parent), "/home/", "/Users/"]
        for path in files:
            text = path.read_text(encoding="utf-8")
            for value in machine:
                self.assertNotIn(value, text, path.name)

    def saved(self, name):
        return json.loads((self.output / name).read_text())

    def test_news_echo(self):
        real_load = probe_news_echo.load_inputs

        def few_windows(*args):
            features, labels, corpus, sessions, diagnostics, checks, paths = real_load(*args)
            chosen = diagnostics.loc[diagnostics.topic_family.isin(probe_news_echo.TOPICS) & diagnostics.complete
                                     & diagnostics.eligible_h5_s3_relevant.eq(1)].head(60)
            return features, labels, corpus, sessions, chosen, checks, paths

        def singletons(blind):
            assignments = blind[["node_id"]].copy()
            for view in probe_news_echo.VIEWS:
                assignments[view] = "COPY-" + assignments.node_id
            return assignments, {}, []

        args = argparse.Namespace(
            output=self.output, snapshot=ROOT / "tmp/sentiment_labels_review_v2",
            features=probe_news_echo.HERE / "artifacts/news_language_v1/headline_text_features.parquet",
            eda=probe_news_echo.HERE / "artifacts/local_snapshot_eda_v2")
        with patch.object(probe_news_echo, "load_inputs", few_windows), \
                patch.object(probe_news_echo, "cluster_views", singletons):
            self.quietly(probe_news_echo.run, args)
        self.assert_portable()
        summary = self.saved("summary.json")
        self.assertEqual(summary["runtime"]["executable"], Path(sys.executable).name)
        for name, expected in summary["input_sha256"].items():
            self.assertEqual(sha256(resolve_recorded(name)), expected, name)
        for check in self.saved("hash_checks.json"):
            self.assertEqual(sha256(resolve_recorded(check["path"])), check["sha256"], check["path"])

    def test_neutral_coverage(self):
        self.quietly(audit_neutral_coverage.run, output=self.output)
        self.assert_portable()
        recorded = self.saved("input_verification.json")
        frozen = json.loads((audit_neutral_coverage.DEFAULT_OUTPUT / "input_verification.json").read_text())
        old = {resolve_recorded(name): value for name, value in frozen["verified_before_and_after"].items()}
        new = {resolve_recorded(name): value for name, value in recorded["verified_before_and_after"].items()}
        self.assertEqual(new, old)
        self.assertEqual([item["path"] for item in recorded["saved_market_provenance_not_reopened"]],
                         ["data/market_panel.csv"] * 3)

    def test_hidden_cancellation_sample_and_finalize(self):
        module = probe_hidden_cancellation
        args = argparse.Namespace(
            input=module.DEFAULT_INPUT, output=self.output, seed=module.SEED,
            protocol=module.HERE / "HIDDEN_CANCELLATION_V1.md",
            upstream=module.HERE / "artifacts/news_language_v1/summary.json",
            eda=module.HERE / "artifacts/local_snapshot_eda_v2/summary.json",
            snapshot=ROOT / "tmp/sentiment_labels_review_v2/summary.json",
            annotations=module.DEFAULT_OUTPUT / "authored_annotations.jsonl")
        self.quietly(module.run_sample, args)
        self.assert_portable()
        self.assertIn("research/sentiment/probe_hidden_cancellation.py", self.saved("manifest.json")["input_sha256"])
        self.quietly(module.run_finalize, args)
        self.assertEqual((self.output / "READINGS.md").read_bytes(), (module.DEFAULT_OUTPUT / "READINGS.md").read_bytes())
        # The same manifest in the old absolute form can be finalized in this checkout too.
        for name in ("annotations_frozen.jsonl", "annotated_packet.jsonl", "READINGS.md", "reading_summary.json"):
            (self.output / name).unlink()
        manifest = self.saved("manifest.json")
        manifest["input_sha256"] = {str(RECORDED_ROOT / name): value for name, value in manifest["input_sha256"].items()}
        (self.output / "manifest.json").write_text(json.dumps(manifest))
        with patch.object(module, "write_jsonl", side_effect=RuntimeError("inputs verified")), \
                self.assertRaisesRegex(RuntimeError, "inputs verified"):
            self.quietly(module.run_finalize, args)
        # Its integrity check is as strict as before.
        manifest["input_sha256"][str(RECORDED_ROOT / "data/market_panel.csv")] = "0" * 64
        (self.output / "manifest.json").write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "Input hash mismatch"):
            self.quietly(module.run_finalize, args)

    def test_packaging_pairs_inside_and_outside_input(self):
        outside, recorded = self.external_copy(probe_packaging_pairs.FEATURES)
        for source, expected in ((probe_packaging_pairs.FEATURES,
                                  "research/sentiment/artifacts/news_language_v1/headline_text_features.parquet"),
                                 (outside, recorded)):
            with self.subTest(expected=expected):
                self.quietly(probe_packaging_pairs.make_packet, source, self.output)
                self.assert_portable()
                self.assertEqual(self.saved("packet_manifest.json")["input_path"], expected)
                shutil.rmtree(self.output)

    def test_shape_atlas_audit_inside_and_outside_input(self):
        calendar, recorded = self.external_copy(audit_shape_atlas.CALENDAR)
        names = ("summary", "examples", "pairs", "blind-review", "story-review", "window-key")
        argv = ["audit", "--calendar", str(calendar)]
        for name in names:
            argv += ["--" + name, str(self.output / (name + (".csv" if "review" in name else ".json")))]
        with patch.object(audit_shape_atlas, "audit", return_value=({}, [], [])), \
                patch.object(audit_shape_atlas, "review_packages", return_value=(pd.DataFrame(), pd.DataFrame(), [])), \
                patch("sys.argv", argv):
            self.quietly(audit_shape_atlas.main)
        self.assert_portable()
        inputs = self.saved("summary.json")["inputs_sha256"]
        self.assertEqual(inputs[recorded], sha256(calendar))
        self.assertIn("data/topic_family_v2_selective_assignments.parquet", inputs)
        self.assertEqual(len(inputs), 5)

    def test_snapshot_inspection_inside_and_outside_source(self):
        snapshot = ROOT / "tmp/sentiment_labels_review_v2"
        archive = self.outside / "labels.zip"
        with zipfile.ZipFile(archive, "w") as handle:
            for name in ("labels.jsonl", "audit.jsonl", "run_manifest.json", "progress.json"):
                handle.write(snapshot / name, "output/" + name)
        atlas = pd.read_parquet(snapshot / "shape_atlas.parquet")
        outside = "external:" + sha256(archive)[:12] + "/labels.zip"
        for source, expected in ((snapshot, ("tmp/sentiment_labels_review_v2", None)), (archive, (outside, outside))):
            with self.subTest(expected=expected), \
                    patch.object(inspect_offline_snapshot, "build_atlas", return_value=atlas):
                self.quietly(inspect_offline_snapshot.inspect, source, self.output)
                self.assert_portable()
                summary = self.saved("summary.json")
                self.assertEqual((summary["source"], summary["archive"]), expected)
                shutil.rmtree(self.output)

    def test_source_code_neither_hardcodes_nor_saves_machine_paths(self):
        # audit_population.py is a frozen artifact: it writes only into its own, already complete, directory.
        frozen = {"research/sentiment/artifacts/news_echo_v1/audit_population.py"}
        rule = re.compile(r"/home/(?!hamid/src/Belief-Dispersion\"\)$)|/Users/|\"executable\": sys\.executable"
                          r"|\{str\(p(?:ath)?\): sha256|'(?:input|output)_path':str\(", re.M)
        sources = [p for p in (ROOT / "research").rglob("*.py") if p != Path(__file__).resolve()]
        for path in sources + [ROOT / "phase3_llm_validation.ipynb"]:
            if path.relative_to(ROOT).as_posix() in frozen:
                continue
            with self.subTest(path=path.name):
                self.assertIsNone(rule.search(path.read_text(encoding="utf-8")))


class RevisedCodeTests(unittest.TestCase):
    def test_declared_revisions_keep_recorded_and_current_bytes_pinned(self):
        for name, entry in json.loads(REVISIONS.read_text()).items():
            with self.subTest(name=name):
                self.assertEqual(sha256(ROOT / name), entry["current_sha256"])
                self.assertEqual(sha256(recorded_version(ROOT / name, entry["recorded_sha256"])), entry["recorded_sha256"])

    def test_undeclared_edit_fails_and_unrevised_file_checks_itself(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            code, plain, revisions = root / "code.py", root / "plain.py", root / "revisions.json"
            code.write_text("declared")
            plain.write_text("plain")
            revisions.write_text(json.dumps({"code.py": {"recorded_copy": "old.txt", "current_sha256": sha256(code)}}))
            self.assertEqual(recorded_version(code, "0" * 64, root, revisions), root / "old.txt")
            self.assertEqual(recorded_version(code, sha256(code), root, revisions), code)
            self.assertEqual(recorded_version(plain, "0" * 64, root, revisions), plain)
            code.write_text("edited")
            with self.assertRaisesRegex(ValueError, "Undeclared change"):
                recorded_version(code, "0" * 64, root, revisions)


if __name__ == "__main__":
    unittest.main()

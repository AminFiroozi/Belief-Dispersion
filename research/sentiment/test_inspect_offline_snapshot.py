import tempfile
import unittest
import zipfile
from pathlib import Path

from research.sentiment.inspect_offline_snapshot import copy_snapshot_source


class SnapshotSourceTests(unittest.TestCase):
    def test_directory_and_zip_copy_only_fixed_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            source.mkdir()
            names = ("labels.jsonl", "audit.jsonl", "run_manifest.json", "progress.json")
            for name in names:
                (source / name).write_bytes(name.encode("ascii"))
            (source / "unrelated.txt").write_text("leave out", encoding="ascii")
            archive = root / "export.zip"
            with zipfile.ZipFile(archive, "w") as handle:
                for name in names:
                    handle.write(source / name, "output/" + name)
                handle.writestr("../outside.txt", "leave out")
            for index, input_path in enumerate((source, archive)):
                target = root / ("review-" + str(index))
                copy_snapshot_source(input_path, target)
                self.assertEqual({path.name for path in target.iterdir()}, set(names))
                for name in names:
                    self.assertEqual((target / name).read_bytes(), (source / name).read_bytes())
                with self.assertRaises(FileExistsError):
                    copy_snapshot_source(input_path, target)
            self.assertFalse((root / "outside.txt").exists())

    def test_missing_export_file_does_not_create_review(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            source.mkdir()
            target = root / "review"
            with self.assertRaisesRegex(ValueError, "Missing export file"):
                copy_snapshot_source(source, target)
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Package the frozen full-corpus input for offline local-model labeling."""

import argparse
import hashlib
import io
import json
import tarfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "data/general_sentiment_production_input.csv"
PROMPT = ROOT / "research/prompts/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md"
SOURCE_MANIFEST = ROOT / "research/sentiment/artifacts/general_sentiment_production_manifest.json"
CLIENT = Path(__file__).parent / "offline_labeler/label_offline.py"
README = Path(__file__).parent / "offline_labeler/README.md"
GUIDE = Path(__file__).parent / "OFFLINE_LABELER_RUN_GUIDE.md"
DEFAULT_OUTPUT = ROOT / "tmp/deepseek_local_sentiment_bundle_v1.tar.gz"


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--prompt", type=Path, default=PROMPT)
    parser.add_argument("--source-manifest", type=Path, default=SOURCE_MANIFEST)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    if args.output.exists():
        raise FileExistsError("Refusing to overwrite existing bundle: %s" % args.output)
    source_manifest = json.loads(args.source_manifest.read_text(encoding="utf-8"))
    expected_input = source_manifest["output_sha256"]
    expected_prompt = source_manifest["inputs"][
        "research/prompts/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md"
    ]
    actual_input = sha256_file(args.input)
    actual_prompt = sha256_file(args.prompt)
    if actual_input != expected_input:
        raise ValueError("Production input checksum differs from frozen manifest")
    if actual_prompt != expected_prompt:
        raise ValueError("Rating prompt checksum differs from frozen manifest")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "bundle_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "frozen offline input; no credentials included",
        "model_default": "deepseek.v4-flash",
        "rating_instrument": "full seven-field v3 rubric",
        "input_rows": source_manifest["unique_normalized_headlines"],
        "input_file": "input/headlines.csv",
        "input_sha256": actual_input,
        "prompt_file": "prompt/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md",
        "prompt_sha256": actual_prompt,
        "client": "label_offline.py; Python standard library only",
        "api_requirement": "OpenAI-compatible POST /v1/chat/completions",
    }
    manifest_bytes = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    checksum_lines = [
        "%s  input/headlines.csv" % actual_input,
        "%s  prompt/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md" % actual_prompt,
        "%s  label_offline.py" % sha256_file(CLIENT),
        "%s  README.md" % sha256_file(README),
        "%s  RUN_GUIDE.md" % sha256_file(GUIDE),
        "%s  manifest.json" % hashlib.sha256(manifest_bytes).hexdigest(),
    ]
    checksum_bytes = ("\n".join(checksum_lines) + "\n").encode("ascii")
    root = "deepseek_local_sentiment_bundle_v1"
    with tarfile.open(args.output, "w:gz") as archive:
        archive.add(args.input, arcname=root + "/input/headlines.csv")
        archive.add(
            args.prompt,
            arcname=root + "/prompt/GENERAL_NEWS_DEEPSEEK_RATER_PROMPT_V3.md",
        )
        archive.add(CLIENT, arcname=root + "/label_offline.py")
        archive.add(README, arcname=root + "/README.md")
        archive.add(GUIDE, arcname=root + "/RUN_GUIDE.md")
        for name, payload in (
            ("manifest.json", manifest_bytes),
            ("SHA256SUMS", checksum_bytes),
        ):
            info = tarfile.TarInfo(root + "/" + name)
            info.size = len(payload)
            info.mtime = 0
            archive.addfile(info, io.BytesIO(payload))
    print(json.dumps({
        "bundle": str(args.output),
        "bundle_sha256": sha256_file(args.output),
        "manifest": manifest,
    }, indent=2))


if __name__ == "__main__":
    main()

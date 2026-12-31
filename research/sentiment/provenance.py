"""Record file paths portably, and locate recorded files without relaxing hash checks."""

import hashlib
import json
import os
import re
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
# Older frozen records name files by their absolute path in the checkout that wrote them.
RECORDED_ROOT = PurePosixPath("/home/hamid/src/Belief-Dispersion")
EXTERNAL = "external:"
# Code whose exact bytes a frozen record pins, but which has since been changed.
REVISIONS = Path(__file__).resolve().parent / "frozen_code/revisions.json"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def record_path(path, root=ROOT):
    """Name a file for an output record without revealing where this machine keeps it.

    Inside the repository: the POSIX path relative to its root. Outside: "external:",
    then for a file the first 12 digits of its SHA-256 and "/", then the bare name.
    """
    root, path = Path(root).resolve(), Path(path)
    for candidate in (Path(os.path.abspath(path)), path.resolve()):
        if candidate.is_relative_to(root):
            return candidate.relative_to(root).as_posix()
    path = path.resolve()
    return EXTERNAL + (sha256(path)[:12] + "/" if path.is_file() else "") + path.name


def resolve_recorded(path, root=ROOT):
    """Map a recorded path, repository-relative or old absolute, to this checkout.

    Never guess or skip a file: anything that is not inside the repository fails.
    """
    text = str(path)
    recorded = PurePosixPath(text)
    if recorded.is_relative_to(RECORDED_ROOT):
        recorded = recorded.relative_to(RECORDED_ROOT)
    if (recorded.is_absolute() or ".." in recorded.parts or not recorded.parts
            or text.startswith(EXTERNAL) or "\\" in text or re.match(r"[A-Za-z]:", text)):
        raise ValueError("Recorded path is outside the recorded repository: " + text)
    resolved = Path(root) / recorded
    if not resolved.is_file():
        raise FileNotFoundError("Recorded file %s is missing from this checkout: %s" % (path, resolved))
    return resolved


def recorded_version(path, expected, root=ROOT, revisions=REVISIONS):
    """Return the file to check against a recorded hash; the caller still compares hashes.

    That is the live file, unless it differs from the record and has a declared
    revision: then it is the preserved original. The live file must match its
    declared hash in that case, so an undeclared edit fails.
    """
    path = Path(path).resolve()
    if sha256(path) == expected:
        return path
    entry = json.loads(Path(revisions).read_text()).get(path.relative_to(root).as_posix())
    if entry is None:
        return path
    if sha256(path) != entry["current_sha256"]:
        raise ValueError("Undeclared change to revised code: " + str(path))
    return Path(revisions).parent / entry["recorded_copy"]

#!/usr/bin/env python3
"""Emit only the exact public #828 composite input; no fabrication/install."""
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys

MANIFEST = "docs/design/optional-expedition-materials-sources.json"
MANIFEST_SHA = "5609fa6eef6d3c035b26bf7874b3679a3c5ea84480ef3e636a5eabca9d31e171"
SOURCE_REF = "8092332284b3faab126ae69407aef72603890783"
INPUT_SHA = "55fca2c06d83a9650c67436db78e3a6ca1ff402c07195fcbec59e4d79dba2fe0"
INPUT_BYTES = 84801
COMPILERS = (
    ("tools/compose-author-material-pack.py", "84a961f710fbdbd2edadc3235e66fbf76964c5b6db5d5c92fb4229ac4735ca1f"),
    ("tools/build-author-structure-pack.py", "00f5e009838110ea39b99973e4a68790a39881f602edf4c87ddf0f69012f541e"),
    ("tools/build-expedition-notebook-pack.py", "2c9b5ae9fa5929c1f1b43bd961dc88a5ad3b3a8c46093f0e8fef45ec9928242d"),
)
PATHS = (
    "docs/design/expedition-hall-relative-plan.json",
    "docs/design/footpath-rise-relative-plan.json",
    "docs/design/short-open-crossing-relative-plan.json",
    "docs/design/route-repair-relative-plans.json",
    "docs/design/home-garden-relative-plan.json",
    "docs/design/cartography-notebook-source.json",
)


def require(ok):
    if not ok:
        raise ValueError("optional materials input refused")


def read_exact(root, relative, digest, limit, exact_size=None):
    # Only the literal public checkout paths above or in the pinned manifest.
    # This is not a generic composer/path selector. No network, other files,
    # archives, source normalization or replacement source is accepted.
    part = PurePosixPath(relative)
    require(not part.is_absolute() and ".." not in part.parts and "\\" not in relative
            and part.as_posix() == relative)
    path = root.joinpath(*part.parts)
    require(path.resolve(strict=True) == path)
    for parent in path.parents:
        parent_state = parent.lstat()
        require(stat.S_ISDIR(parent_state.st_mode) and not stat.S_ISLNK(parent_state.st_mode))
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and 0 < before.st_size <= limit and (exact_size is None or before.st_size == exact_size))
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        opened = os.fstat(stream.fileno())
        require(stat.S_ISREG(opened.st_mode) and opened.st_nlink == 1 and os.path.samestat(before, opened)
                and opened.st_size == before.st_size)
        raw = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
        require(os.path.samestat(opened, after) and os.path.samestat(after, path.lstat())
                and after.st_nlink == 1 and len(raw) == after.st_size == before.st_size)
    require(hashlib.sha256(raw).hexdigest() == digest)
    return raw


def main():
    require(os.name == "posix" and hasattr(os, "O_NOFOLLOW") and len(sys.argv) == 1)
    root = Path(__file__).absolute().parent.parent
    require(root.resolve(strict=True) == root)
    manifest_bytes = read_exact(root, MANIFEST, MANIFEST_SHA, 8192)
    manifest = json.loads(manifest_bytes.decode("utf-8", "strict"))
    require(manifest["ref"] == SOURCE_REF and manifest["composite_input_sha256"] == INPUT_SHA
            and manifest["composite_input_bytes"] == INPUT_BYTES and manifest["structures"] == 6
            and manifest["cells"] == 781 and manifest["recipes"] == 1)
    rows = manifest["inputs"]
    require(type(rows) is list and tuple(row["path"] for row in rows) == PATHS)
    for relative, digest in COMPILERS:
        read_exact(root, relative, digest, 64 * 1024)
    items = []
    for i, row in enumerate(rows):
        kind = "notebook" if i == 5 else "structure"
        require(row["kind"] == kind and type(row["bytes"]) is int and row["bytes"] > 0)
        limit = 32 * 1024 if kind == "notebook" else 256 * 1024
        raw = read_exact(root, PATHS[i], row["sha256"], limit, row["bytes"])
        items.append({"kind": kind, "source_base64": base64.b64encode(raw).decode("ascii"),
                      "source_sha256": row["sha256"]})
    # This is the deterministic input format of the already pinned composer.
    # All checks precede any stdout bytes; no file/pack/world is written here.
    composite = (json.dumps({"schema": 1, "inputs": items}, ensure_ascii=True,
                            sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")
    require(len(composite) == INPUT_BYTES and hashlib.sha256(composite).hexdigest() == INPUT_SHA)
    sys.stdout.buffer.write(composite)
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, UnicodeError, RecursionError, OverflowError):
        print("TLC_OPTIONAL_MATERIALS_INPUT_REFUSED", file=sys.stderr)
        raise SystemExit(2)

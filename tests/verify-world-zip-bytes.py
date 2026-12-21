"""Check actual stopped Minecraft world content before/after ZIP transfer."""
import argparse
import hashlib
import json
from pathlib import Path
import stat
import sys


def inventory(world):
    if not world.is_dir() or world.is_symlink():
        raise ValueError("world directory missing or not plain")
    manifest = {}
    for entry in world.rglob("*"):
        mode = entry.lstat().st_mode
        if stat.S_ISDIR(mode):
            continue
        if not stat.S_ISREG(mode):
            raise ValueError("non-ordinary world entry")
        name = entry.relative_to(world).as_posix()
        with entry.open("rb") as source:
            manifest[name] = hashlib.file_digest(source, "sha256").hexdigest()
    for title, condition in (
        ("level.dat", "level.dat" in manifest),
        ("Overworld region sample", any(p.startswith("region/") and p.endswith(".mca") for p in manifest)),
        ("command storage marker", "data/command_storage_tlc_lab03.dat" in manifest),
        ("Sable physical storage", any(p.endswith((".slvls", ".slvl")) for p in manifest)),
    ):
        if not condition:
            raise ValueError("missing required sample: " + title)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["snapshot", "compare"])
    parser.add_argument("world", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        actual = inventory(args.world)
        if args.action == "snapshot":
            with args.manifest.open("x", encoding="utf-8") as out:
                json.dump(actual, out, sort_keys=True)
        else:
            expected = json.loads(args.manifest.read_text(encoding="utf-8"))
            if expected != actual:
                raise ValueError("world byte inventory mismatch")
            print(f"ZIP QA: exact hashes match for {len(actual)} files, including level, region, marker and Sable storage samples.")
    except (OSError, ValueError) as err:
        reason = str(err) if isinstance(err, ValueError) else "world bytes or snapshot unavailable"
        print("ZIP restore inconclusive: " + reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

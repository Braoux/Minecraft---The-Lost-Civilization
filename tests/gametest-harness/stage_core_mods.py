"""Place already-downloaded, locked Core bytes in a fresh test game directory."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat

LOCK = Path(__file__).resolve().parents[2] / "pack/core.index.json"


def stage(lock, source, game_dir):
    if (lock.get("formatVersion") != 1 or lock.get("game") != "minecraft"
            or lock.get("dependencies") != {"minecraft": "1.21.1", "neoforge": "21.1.268"}):
        raise ValueError("unexpected Core lock format or runtime")
    entries = lock["files"]
    if len(entries) != 3:
        raise ValueError("expected exactly three Core mod entries")
    if game_dir.exists() or game_dir.is_symlink() or not game_dir.parent.is_dir():
        raise ValueError("game directory must be absent under an existing parent")
    verified = {}
    for entry in entries:
        given = entry["path"]
        if not re.fullmatch(r"mods/[A-Za-z0-9._+-]+\.jar", given):
            raise ValueError("invalid Core path")
        name = given.removeprefix("mods/")
        if name in verified or entry["env"] != {"client": "required", "server": "required"}:
            raise ValueError("duplicate or non-Core mod")
        path = source / name
        info = path.lstat()  # do not follow a symlink outside the staging input
        size = entry["fileSize"]
        if (not stat.S_ISREG(info.st_mode) or type(size) is not int
                or not 1 <= size <= 64 * 1024 * 1024 or info.st_size != size):
            raise ValueError(f"{name}: not a matching ordinary file")
        with path.open("rb") as stream:
            data = stream.read(size + 1)
        if len(data) != size or any(
            hashlib.new(algo, data).hexdigest() != entry["hashes"][algo] for algo in ("sha1", "sha512")
        ):
            raise ValueError(f"{name}: size/hash mismatch")
        verified[name] = data
    # Retain exactly the validated bytes; do not reread mutable source files.
    game_dir.mkdir(mode=0o700, exist_ok=False)
    try:
        mods = game_dir / "mods"
        mods.mkdir(mode=0o700)
        for name, data in verified.items():
            with (mods / name).open("xb") as stream:
                stream.write(data)
    except OSError:
        shutil.rmtree(game_dir)
        raise
    return tuple(sorted(verified))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="directory with already downloaded Core JARs")
    parser.add_argument("--game-dir", type=Path, required=True, help="absent, disposable GameTest working directory")
    args = parser.parse_args()
    try:
        names = stage(json.loads(LOCK.read_text(encoding="utf-8")), args.source, args.game_dir)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Core staging refused: {exc}\n")
    print("Verified/staged only: " + ", ".join(names))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

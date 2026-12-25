#!/usr/bin/env python3
"""Build a bounded generic author structure library, never install/place it."""
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import types
import zipfile

COMPILER = ("tools/build-author-structure-pack.py",
            "00f5e009838110ea39b99973e4a68790a39881f602edf4c87ddf0f69012f541e")
# Each independently reviewed public plan: path, exact digest, namespace,
# (keys and exact authored placement counts). No source provided by a caller.
PLANS = (
    ("expedition-hall-relative-plan.json", "3c05c26b703128ee79ff0fac5a157ea4a13bab6c19541b91f0727611a0887d7b", "tlc_expedition_hall", (("open_workshop", 327),)),
    ("footpath-rise-relative-plan.json", "43b8df1566ccdcfb514d1c872d885ae29c2cfe593ad0b1b6ec083b80bdb6b26b", "tlc_footpath_rise", (("two_block_rise", 135),)),
    ("short-open-crossing-relative-plan.json", "eee7802896424f67ebf8e8bb11a467ce47fd4706c40ac3bb234e3b201efe8dc0", "tlc_footpath_crossing", (("short_open_crossing", 185),)),
    ("route-repair-relative-plans.json", "268f6f1abca8304d13da0cc0ca16f86288196658b61a76438aa4e8bd123d980b", "tlc_route_patterns", (("passage_wood", 45), ("passage_stone", 45))),
    ("home-garden-relative-plan.json", "b14c1e8c2b07479939e04c0d134205816047620cf9af2f452f2b0641fd7e951a", "tlc_home_garden", (("garden_paths", 44),)),
    ("lateral-preparation-bay-relative-plan.json", "0fb8c9b89c71b469cbeccab9d1f06df03206558c010046f42a453ed3f7c881ed", "tlc_lateral_preparation", (("lateral_preparation_bay", 115),)),
    ("camp-shelters-relative-plans.json", "76d02382fcfbe8bc431ab636723f4fc6b32ac809668bc18ce5aed4b0a1ba899a", "tlc_camp_shelters", (("shelter_solo", 40), ("shelter_group", 59))),
)
MAX_BYTES = 262144


def require(condition):
    if not condition:
        raise ValueError("structure library refused")


def pinned(root, relative, digest, limit):
    path = root / relative
    require(path.is_absolute() and path.resolve(strict=True) == path)
    for p in (path, *path.parents):
        require(not stat.S_ISLNK(p.lstat().st_mode))
    require(stat.S_ISREG(path.stat().st_mode))
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(0 < len(raw) <= limit and hashlib.sha256(raw).hexdigest() == digest)
    return raw


def compiler(root):
    name, digest = COMPILER
    module = types.ModuleType("tlc_pinned_author_structure_compiler")
    module.__file__ = str(root / name)
    exec(compile(pinned(root, name, digest, 65536), module.__file__, "exec"),
         module.__dict__)
    return module


def compile_library(root):
    build = compiler(root)
    files = {"pack.mcmeta": b'{"pack":{"description":"TLC - bibliotheque auteur de structures v1","pack_format":48}}\n'}
    total = assets = 0
    for filename, digest, namespace, expected in PLANS:
        raw = pinned(root, "docs/design/" + filename, digest, MAX_BYTES)
        source = json.loads(raw.decode("utf-8", "strict"))
        require(source["namespace"] == namespace and
                tuple((item["key"], len(item["cells"])) for item in source["structures"]) == expected)
        blob, count, cells = build.compile_pack(raw)
        require(type(blob) is bytes and 0 < len(blob) <= MAX_BYTES and
                count == len(expected) and cells == sum(n for _, n in expected))
        total += cells
        assets += count
        paths = {f"data/{namespace}/structure/{key}.nbt" for key, _ in expected}
        # Only archives produced by the pinned compiler; no caller ZIP or extraction.
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            members = archive.infolist()
            names = [entry.filename for entry in members]
            require(set(names) == paths | {"pack.mcmeta"} and
                    len(names) == len(set(names)) and not archive.comment)
            for entry in members:
                require(not entry.is_dir() and entry.create_system == 3 and
                        stat.S_ISREG(entry.external_attr >> 16) and
                        stat.S_IMODE(entry.external_attr >> 16) == 0o600 and
                        not entry.extra and not entry.comment and
                        entry.compress_type == zipfile.ZIP_STORED and
                        0 < entry.file_size <= MAX_BYTES)
            require(sum(entry.file_size for entry in members) <= MAX_BYTES and
                    archive.testzip() is None)
            meta = json.loads(archive.read("pack.mcmeta").decode("utf-8"))
            require(type(meta["pack"]["pack_format"]) is int and meta["pack"]["pack_format"] == 48)
            for entry in members:
                name = entry.filename
                if name == "pack.mcmeta":
                    continue
                require(name in paths and name not in files)
                # Retain exact compiler-generated NBT, not a reconstruction.
                files[name] = archive.read(entry)
    require(assets == 9 and total == 995 and len(files) == 10)
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, value in sorted(files.items()):
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o600) << 16
            archive.writestr(entry, value, compress_type=zipfile.ZIP_STORED)
    data = output.getvalue()
    require(len(data) <= MAX_BYTES)
    return data


def main():
    require(len(sys.argv) == 1 and os.name == "posix")
    script = Path(__file__).absolute()
    require(script.resolve(strict=True) == script)
    data = compile_library(script.parent.parent)
    os.umask(0o077)
    directory = Path(tempfile.mkdtemp(prefix="tlc-expedition-structure-library-v1-", dir="/tmp"))
    with (directory / "candidate.zip").open("xb") as stream:
        stream.write(data)
    print("TLC_EXPEDITION_STRUCTURE_LIBRARY_BUILT assets=9 placements=995 members=10"
          f" bytes={len(data)} sha256={hashlib.sha256(data).hexdigest()}"
          " activated=0 world_write=0")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, zipfile.BadZipFile):
        print("TLC_EXPEDITION_STRUCTURE_LIBRARY_REFUSED", file=sys.stderr)
        raise SystemExit(2)

"""Compose a bounded PRIVATE data-only v2 candidate from exact reviewed author inputs.

This is not the installer or an authority to place, activate, disclose or
upgrade any world. Reuses pinned author compilers; never accepts ZIPs or a
world path supplied by a caller. The output is uninstalled staging material.
"""
import argparse
import base64
import binascii
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import types
import zipfile

HEX = re.compile(r"[a-f0-9]{64}")
NAMESPACE = re.compile(r"tlc_[a-z0-9_]{1,39}")
ENTRY = re.compile(r"data/(tlc_[a-z0-9_]{1,39})/(recipe|structure)/([a-z0-9_]{1,40})\.(json|nbt)")
MAX_INPUT = 512 * 1024
MAX_OUTPUT = 384 * 1024
MAX_PARTS = 6
MAX_RECIPES = 8
MAX_STRUCTURES = 8
MAX_CELLS = 4096
COMPILERS = {
    "notebook": ("build-expedition-notebook-pack-v2.py", "887929fa0c22ff909b68430831a53735b8521e6bc87ead5c7af0f43f5ddcee18", 32 * 1024),
    "structure": ("build-author-structure-pack.py", "00f5e009838110ea39b99973e4a68790a39881f602edf4c87ddf0f69012f541e", 256 * 1024),
}


def require(ok):
    if not ok:
        raise ValueError("composition refused")


def exact_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def load_json(raw):
    return json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=exact_pairs,
                      parse_constant=lambda _: require(False))


def shape(obj, keys):
    require(type(obj) is dict and obj.keys() == set(keys.split()))


def load_compiler(kind):
    name, pin, _ = COMPILERS[kind]
    path = Path(__file__).absolute().parent / name
    require(path.resolve(strict=True) == path)
    for component in (path, *path.parents):
        st = component.lstat()
        require(not stat.S_ISLNK(st.st_mode))
    with path.open("rb") as stream:
        raw = stream.read(64 * 1024 + 1)
    require(len(raw) <= 64 * 1024 and hashlib.sha256(raw).hexdigest() == pin)
    # Execute exact trusted sibling bytes, not a sys.path/import-cache search.
    module = types.ModuleType("tlc_author_compiler_" + kind)
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def compile_composite(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_INPUT)
    source = load_json(raw)
    shape(source, "schema inputs")
    require(type(source["schema"]) is int and source["schema"] == 1)
    inputs = source["inputs"]
    require(type(inputs) is list and 1 <= len(inputs) <= MAX_PARTS)
    files = {"pack.mcmeta": b'{"pack":{"description":"TLC - materiel facultatif candidat v2","pack_format":48}}\n'}
    namespaces, ingredient_sets = set(), set()
    recipes = structures = cells = 0
    loaded = {}
    for part in inputs:
        shape(part, "kind source_sha256 source_base64")
        kind, digest, encoded = part["kind"], part["source_sha256"], part["source_base64"]
        require(type(kind) is str and kind in COMPILERS)
        require(type(digest) is str and HEX.fullmatch(digest) is not None)
        require(type(encoded) is str and len(encoded) <= (COMPILERS[kind][2] + 2) // 3 * 4)
        source_bytes = base64.b64decode(encoded, validate=True)
        require(0 < len(source_bytes) <= COMPILERS[kind][2]
                and base64.b64encode(source_bytes).decode("ascii") == encoded
                and hashlib.sha256(source_bytes).hexdigest() == digest)
        obj = load_json(source_bytes)
        require(type(obj) is dict and type(obj.get("namespace")) is str
                and NAMESPACE.fullmatch(obj["namespace"]) is not None)
        ns = obj["namespace"]
        require(ns not in namespaces)
        namespaces.add(ns)
        if kind not in loaded:
            loaded[kind] = load_compiler(kind)
        result = loaded[kind].compile_pack(source_bytes)
        blob, count = result[:2]
        if kind == "notebook":
            recipes += count
        else:
            structures += count
            cells += result[2]
        require(recipes <= MAX_RECIPES and structures <= MAX_STRUCTURES and cells <= MAX_CELLS)
        # Read back only resources produced by trusted compilers. No opaque
        # third-party or caller-supplied zip is admitted, no paths extracted.
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            members = archive.infolist()
            require(len(members) == count + 1 and len({m.filename for m in members}) == len(members)
                    and not archive.comment and archive.testzip() is None)
            meta = load_json(archive.read("pack.mcmeta"))
            require(meta["pack"]["pack_format"] == 48)
            for member in members:
                if member.filename == "pack.mcmeta":
                    continue
                match = ENTRY.fullmatch(member.filename)
                require(match is not None and not member.is_dir() and not member.extra
                        and not member.comment and member.compress_type == zipfile.ZIP_STORED
                        and member.filename not in files and match[1] == ns)
                require((match[2], match[4]) == (("recipe", "json") if kind == "notebook" else ("structure", "nbt")))
                content = archive.read(member)
                if kind == "notebook":
                    recipe = load_json(content)
                    # Even distinct resource IDs can have identical ingredients.
                    # Exclude ambiguous shapeless recipes across the entire pack.
                    ingredients = tuple(sorted(x["item"] for x in recipe["ingredients"]))
                    require(ingredients not in ingredient_sets)
                    ingredient_sets.add(ingredients)
                files[member.filename] = content
    require(len(files) == 1 + recipes + structures)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as archive:
        for path, data in sorted(files.items()):
            info = zipfile.ZipInfo(path, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_STORED)
    blob = out.getvalue()
    require(len(blob) <= MAX_OUTPUT)
    return blob, recipes, structures, cells


class QuietParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("arguments refused")


def main():
    p = QuietParser(description="Compose reviewed, private source material in fresh staging only.")
    p.add_argument("--source-sha256", required=True)
    args = p.parse_args()
    require(type(args.source_sha256) is str and HEX.fullmatch(args.source_sha256) is not None)
    raw = sys.stdin.buffer.read(MAX_INPUT + 1)
    require(hashlib.sha256(raw).hexdigest() == args.source_sha256)
    blob, recipes, structures, cells = compile_composite(raw)
    require(os.name == "posix")
    parent = Path(tempfile.mkdtemp(prefix="tlc-author-composite-v2-", dir="/tmp")).absolute()
    require(parent.parent == Path("/tmp") and parent.resolve(strict=True) == parent)
    before = parent.lstat()
    require(stat.S_ISDIR(before.st_mode) and before.st_uid == os.getuid() and not before.st_mode & 0o077)
    target = parent / "candidate.zip"
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "wb") as stream:
        st = os.fstat(stream.fileno())
        require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == os.getuid()
                and not st.st_mode & 0o077 and os.path.samestat(st, target.lstat())
                and os.path.samestat(before, parent.lstat()))
        stream.write(blob)
        stream.flush()
        os.fsync(stream.fileno())
        require(os.path.samestat(st, target.lstat()) and os.path.samestat(before, parent.lstat()))
    print(f"TLC_AUTHOR_COMPOSITE_V2_BUILT recipes={recipes} structures={structures} cells={cells} bytes={len(blob)} installed=0 stage={parent.name}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, UnicodeError, OSError, RecursionError,
            OverflowError, binascii.Error, zipfile.BadZipFile):
        print("TLC_AUTHOR_COMPOSITE_V2_REFUSED", file=sys.stderr)
        raise SystemExit(2)

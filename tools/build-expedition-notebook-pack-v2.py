"""Build a private, recipe-only Minecraft 1.21.1 notebook add-on v2 (flat text codec).

This generator does not read or write a world, activate a pack, install a mod,
run a command in Minecraft, or approve an author's content. Only a deliberate
local caller with independently approved source bytes may build a new artifact.
"""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import unicodedata
import zipfile

MAX_SOURCE = 32 * 1024
MAX_RECIPES = 8
MAX_ZIP = 64 * 1024
HEX = re.compile(r"[a-f0-9]{64}")
NAMESPACE = re.compile(r"tlc_[a-z0-9_]{1,39}")
KEY = re.compile(r"[a-z0-9_]{1,40}")
BASE = ("minecraft:book", "minecraft:feather", "minecraft:ink_sac")
# A distinct additional material keeps the ordinary Vanilla recipe available.
# A player never has to recraft an existing writable (possibly filled) book.
EXTRA = {"minecraft:paper", "minecraft:string", "minecraft:stick"}


def require(ok):
    if not ok:
        raise ValueError("notebook pack refused")


def unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out)
        out[key] = value
    return out


def plain(value, limit):
    require(type(value) is str and 0 < len(value) <= limit and value == value.strip())
    require(all(unicodedata.category(c)[0] != "C" and unicodedata.category(c) not in {"Zl", "Zp"}
                for c in value))
    return value


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf-8")


def flat_component(text):
    # DataComponents.CUSTOM_NAME and ItemLore on exact 1.21.1 use
    # ComponentSerialization.FLAT_CODEC: a JSON string containing the
    # serialized component, NOT an inline component object. Inputs have
    # already passed the same strict plain-text admission as v1.
    return json.dumps({"text": text, "italic": False}, ensure_ascii=False,
                      sort_keys=True, separators=(",", ":"), allow_nan=False)


def compile_pack(raw):
    """Only editable plain-text writable books from ordinary Vanilla materials."""
    require(type(raw) is bytes and 0 < len(raw) <= MAX_SOURCE)
    source = json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=unique_pairs,
                        parse_constant=lambda _: require(False))
    require(type(source) is dict and set(source) == {"schema", "namespace", "recipes"})
    require(type(source["schema"]) is int and source["schema"] == 1)
    ns = source["namespace"]
    require(type(ns) is str and NAMESPACE.fullmatch(ns) is not None)
    recipes = source["recipes"]
    require(type(recipes) is list and 1 <= len(recipes) <= MAX_RECIPES)
    files = {"pack.mcmeta": canonical({"pack": {"pack_format": 48,
                                                    "description": "TLC — carnet facultatif v2"}})}
    seen_keys, seen_materials = set(), set()
    for entry in recipes:
        require(type(entry) is dict and set(entry) == {"key", "label", "lore", "extra", "pages"})
        key = entry["key"]
        require(type(key) is str and KEY.fullmatch(key) is not None and key not in seen_keys)
        seen_keys.add(key)
        label = None if entry["label"] is None else plain(entry["label"], 48)
        lore = entry["lore"]
        require(type(lore) is list and len(lore) <= 3)
        labels = [plain(line, 72) for line in lore]
        extra = entry["extra"]
        require(type(extra) is list and 1 <= len(extra) <= 3
                and all(type(x) is str and x in EXTRA for x in extra))
        material = tuple(sorted(extra))
        require(material not in seen_materials)
        seen_materials.add(material)
        pages = entry["pages"]
        require(type(pages) is list and 1 <= len(pages) <= 8)
        for page in pages:
            require(type(page) is str and 0 < len(page) <= 240 and page.count("\n") <= 10)
            require(all(c == "\n" or (unicodedata.category(c)[0] != "C"
                        and unicodedata.category(c) not in {"Zl", "Zp"}) for c in page))
        components = {"minecraft:writable_book_content": {"pages": [{"raw": page} for page in pages]}}
        if label is not None:
            components["minecraft:custom_name"] = flat_component(label)
        if labels:
            components["minecraft:lore"] = [flat_component(line) for line in labels]
        recipe = {
            "type": "minecraft:crafting_shapeless", "category": "misc",
            "ingredients": [{"item": item} for item in (*BASE, *material)],
            "result": {"id": "minecraft:writable_book", "count": 1,
                       "components": components}
        }
        files[f"data/{ns}/recipe/{key}.json"] = canonical(recipe)
    value = io.BytesIO()
    with zipfile.ZipFile(value, "w", compression=zipfile.ZIP_STORED) as archive:
        for path, data in sorted(files.items()):
            info = zipfile.ZipInfo(path, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_STORED)
    blob = value.getvalue()
    require(len(blob) <= MAX_ZIP)
    return blob, len(recipes)


class QuietParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("arguments refused")


def main():
    p = QuietParser(description="Build one private data-only candidate from reviewed source.")
    p.add_argument("--source-sha256", required=True)
    args = p.parse_args()
    require(HEX.fullmatch(args.source_sha256) is not None)
    raw = sys.stdin.buffer.read(MAX_SOURCE + 1)
    require(hashlib.sha256(raw).hexdigest() == args.source_sha256)
    blob, count = compile_pack(raw)
    require(os.name == "posix")
    # The caller cannot select a destination. This tool is authoring only;
    # it never opens any world or accepts a datapacks directory as an output.
    parent = Path(tempfile.mkdtemp(prefix="tlc-notebook-v2-candidate-", dir="/tmp")).absolute()
    require(parent.parent == Path("/tmp") and parent.resolve(strict=True) == parent)
    target = parent / "candidate.zip"
    for path in (target.parent, *target.parent.parents):
        st = path.lstat()
        require(stat.S_ISDIR(st.st_mode) and not stat.S_ISLNK(st.st_mode)
                and not (getattr(st, "st_file_attributes", 0) & 0x400))
    parent_before = target.parent.stat()
    require(os.name == "posix" and parent_before.st_uid == os.getuid()
            and not parent_before.st_mode & 0o077)
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "wb") as stream:
        opened = os.fstat(stream.fileno())
        require(stat.S_ISREG(opened.st_mode) and opened.st_nlink == 1
                and not opened.st_mode & 0o077 and opened.st_uid == os.getuid())
        require(os.path.samestat(parent_before, target.parent.stat())
                and os.path.samestat(opened, target.lstat()))
        stream.write(blob)
        stream.flush()
        os.fsync(stream.fileno())
        require(os.path.samestat(parent_before, target.parent.stat())
                and os.path.samestat(opened, target.lstat()))
    # Aggregate counts and opaque, new staging basename only. No author text/pin.
    print(f"TLC_NOTEBOOK_V2_PACK_BUILT recipes={count} bytes={len(blob)} recipe_only=1 world_write=0 activated=0 stage={parent.name}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, UnicodeError, OSError, TypeError, RecursionError, OverflowError, zipfile.BadZipFile):
        print("TLC_NOTEBOOK_V2_PACK_REFUSED", file=sys.stderr)
        raise SystemExit(2)

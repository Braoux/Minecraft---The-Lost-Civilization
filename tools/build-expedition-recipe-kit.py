#!/usr/bin/env python3
"""Build a single *uninstalled* generic expedition recipe kit.

The kit selects exactly two reviewed public notebook sources and the existing
three-marker author factory. No arbitrary archive, path, input or world is
accepted. All earlier author material and its compilers remain unchanged.
"""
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

PINS = {
    "tools/build-expedition-notebook-pack-v2.py": (
        "887929fa0c22ff909b68430831a53735b8521e6bc87ead5c7af0f43f5ddcee18", 65536),
    "tools/build-expedition-marker-pack.py": (
        "5103eab428e45da00592f3c23447f0ae590fd0ca74ddfbad7a90843935cf5fb6", 65536),
    "docs/design/cartography-notebook-source.json": (
        "ec6eff974e20eb56d52bcab78ae2bc2c43c35f747c131b6f272a7eada45df9ec", 32768),
    "docs/design/crew-maintenance-notebook-recipe-source.json": (
        "1ee049a6b9f5282710c8837c623f4c3b24631083645266fe4f70d9d1ce11f66f", 32768),
}
EXPECTED = (
    frozenset({"data/tlc_cartography/recipe/carnet_cartes.json"}),
    frozenset({"data/tlc_crew_maintenance/recipe/intervention.json"}),
    frozenset("data/tlc_expedition_markers/recipe/" + k + ".json"
              for k in ("return", "review", "detour")),
)
RESULTS = {
    "data/tlc_cartography/recipe/carnet_cartes.json": "minecraft:writable_book",
    "data/tlc_crew_maintenance/recipe/intervention.json": "minecraft:writable_book",
    "data/tlc_expedition_markers/recipe/return.json": "minecraft:blue_banner",
    "data/tlc_expedition_markers/recipe/review.json": "minecraft:yellow_banner",
    "data/tlc_expedition_markers/recipe/detour.json": "minecraft:orange_banner",
}
MAX_BLOB = 65536


def require(condition):
    if not condition:
        raise ValueError("expedition kit refused")


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result)
        result[key] = value
    return result


def decode(raw):
    return json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=pairs,
                      parse_constant=lambda _: require(False))


def pinned(root, name):
    digest, limit = PINS[name]
    path = root / name
    require(path.is_absolute() and path.resolve(strict=True) == path)
    for component in (path, *path.parents):
        require(not stat.S_ISLNK(component.lstat().st_mode))
    require(stat.S_ISREG(path.stat().st_mode))
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(0 < len(raw) <= limit and hashlib.sha256(raw).hexdigest() == digest)
    return raw


def compiler(root, name):
    raw = pinned(root, name)
    module = types.ModuleType("tlc_pinned_" + name.replace("/", "_"))
    module.__file__ = str(root / name)
    exec(compile(raw, module.__file__, "exec"), module.__dict__)
    return module


def compile_kit(root):
    # This function is called with the script's exact checkout root only.
    notebook = compiler(root, "tools/build-expedition-notebook-pack-v2.py")
    markers = compiler(root, "tools/build-expedition-marker-pack.py")
    inputs = []
    for name in ("docs/design/cartography-notebook-source.json",
                 "docs/design/crew-maintenance-notebook-recipe-source.json"):
        blob, count = notebook.compile_pack(pinned(root, name))
        require(count == 1)
        inputs.append(blob)
    inputs.append(markers.build())
    files = {"pack.mcmeta": b'{"pack":{"description":"TLC - trousse expedition facultative v1","pack_format":48}}\n'}
    multisets = set()
    for blob, expected in zip(inputs, EXPECTED, strict=True):
        require(type(blob) is bytes and 0 < len(blob) <= MAX_BLOB)
        # Read only the trusted compilers' outputs; no extract or caller ZIP.
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            members = archive.infolist()
            names = [entry.filename for entry in members]
            require(set(names) == expected | {"pack.mcmeta"} and
                    len(names) == len(set(names)) and not archive.comment)
            for entry in members:
                require(not entry.is_dir() and entry.create_system == 3 and
                        stat.S_ISREG(entry.external_attr >> 16) and
                        stat.S_IMODE(entry.external_attr >> 16) == 0o600 and
                        not entry.extra and not entry.comment and
                        entry.compress_type == zipfile.ZIP_STORED and
                        0 < entry.file_size <= MAX_BLOB)
            require(sum(entry.file_size for entry in members) <= MAX_BLOB and
                    archive.testzip() is None)
            meta = decode(archive.read("pack.mcmeta"))
            require(type(meta["pack"]["pack_format"]) is int and
                    meta["pack"]["pack_format"] == 48)
            for entry in members:
                name = entry.filename
                if name == "pack.mcmeta":
                    continue
                require(name in expected and name not in files)
                content = archive.read(entry)
                recipe = decode(content)
                require(recipe["type"] == "minecraft:crafting_shapeless")
                raw_ingredients = recipe["ingredients"]
                require(type(raw_ingredients) is list and 4 <= len(raw_ingredients) <= 9 and
                        all(type(i) is dict and set(i) == {"item"} and
                            type(i["item"]) is str and i["item"].startswith("minecraft:")
                            for i in raw_ingredients))
                ingredients = tuple(sorted(i["item"] for i in raw_ingredients))
                require(ingredients not in multisets)
                multisets.add(ingredients)
                require(recipe["result"]["id"] == RESULTS[name] and
                        type(recipe["result"]["count"]) is int and recipe["result"]["count"] == 1)
                # Preserve exact bytes, rather than decode/re-encode components.
                files[name] = content
    require(set(files) == set(RESULTS) | {"pack.mcmeta"} and len(multisets) == 5)
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, value in sorted(files.items()):
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o600) << 16
            archive.writestr(entry, value, compress_type=zipfile.ZIP_STORED)
    data = output.getvalue()
    require(len(data) <= MAX_BLOB)
    return data


def main():
    require(len(sys.argv) == 1 and os.name == "posix")
    script = Path(__file__).absolute()
    require(script.resolve(strict=True) == script)
    data = compile_kit(script.parent.parent)
    os.umask(0o077)
    directory = Path(tempfile.mkdtemp(prefix="tlc-expedition-recipe-kit-v1-", dir="/tmp"))
    with (directory / "candidate.zip").open("xb") as stream:
        stream.write(data)
    print("TLC_EXPEDITION_RECIPE_KIT_BUILT recipes=5 members=6"
          f" bytes={len(data)} sha256={hashlib.sha256(data).hexdigest()}"
          " activated=0 world_write=0")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, zipfile.BadZipFile):
        print("TLC_EXPEDITION_RECIPE_KIT_REFUSED", file=sys.stderr)
        raise SystemExit(2)

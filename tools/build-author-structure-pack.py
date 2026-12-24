"""Private authoring compiler for small, inert Minecraft 1.21.1 structures.

Produces local structure-only candidate archives; never installs or places them.
No author text, commands, entities, block entities, loot or world paths accepted.
The caller must hold a reviewed, independently pinned relative source.
"""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import tempfile
import zipfile

HEX = re.compile(r"[0-9a-f]{64}")
KEY = re.compile(r"[a-z0-9_]{1,40}")
NAMESPACE = re.compile(r"tlc_[a-z0-9_]{1,39}")
MAX_SOURCE = 256 * 1024
MAX_CELLS = 4096
MAX_ASSETS = 8
MAX_ZIP = 256 * 1024
# Deliberately small palette; excludes redstone, gravity blocks, fluids,
# functional blocks, block entities, portals, commands and unknown mod blocks.
STONE = frozenset("stone smooth_stone stone_bricks cracked_stone_bricks mossy_stone_bricks chiseled_stone_bricks cobblestone mossy_cobblestone andesite polished_andesite diorite polished_diorite granite polished_granite deepslate cobbled_deepslate deepslate_bricks cracked_deepslate_bricks chiseled_deepslate polished_deepslate deepslate_tiles cracked_deepslate_tiles tuff polished_tuff tuff_bricks chiseled_tuff chiseled_tuff_bricks calcite bricks sandstone red_sandstone cut_sandstone smooth_sandstone cut_red_sandstone smooth_red_sandstone copper_block cut_copper exposed_copper exposed_cut_copper weathered_copper weathered_cut_copper oxidized_copper oxidized_cut_copper iron_block quartz_block smooth_quartz basalt smooth_basalt polished_basalt blackstone polished_blackstone polished_blackstone_bricks cracked_polished_blackstone_bricks chiseled_polished_blackstone glass terracotta white_wool white_concrete gray_concrete light_gray_concrete white_terracotta".split())
WOODS = ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry")
PLANKS = frozenset(w + "_planks" for w in WOODS)
LOGS = frozenset(prefix + wood + suffix for prefix in ("", "stripped_")
                 for wood in WOODS for suffix in ("_log", "_wood"))
# Some names in the stone family have no slab variant. List exact known variants.
SLABS = frozenset(("stone smooth_stone stone_brick mossy_stone_brick cobblestone mossy_cobblestone andesite polished_andesite diorite polished_diorite granite polished_granite cobbled_deepslate polished_deepslate deepslate_brick deepslate_tile tuff polished_tuff tuff_brick brick sandstone red_sandstone cut_sandstone smooth_sandstone cut_red_sandstone smooth_red_sandstone cut_copper exposed_cut_copper weathered_cut_copper oxidized_cut_copper quartz smooth_quartz blackstone polished_blackstone polished_blackstone_brick").split()) | frozenset(WOODS)
SLABS = frozenset(s + "_slab" for s in SLABS)


def require(ok):
    if not ok:
        raise ValueError("author structure refused")


def pairs(value):
    d = {}
    for key, v in value:
        require(key not in d)
        d[key] = v
    return d


def shape(obj, fields):
    require(type(obj) is dict and set(obj) == set(fields.split()))


def vec(value, low, high):
    require(type(value) is list and len(value) == 3 and all(type(n) is int and low <= n <= high for n in value))
    return tuple(value)


def block(value):
    shape(value, "name properties")
    name, p = value["name"], value["properties"]
    require(type(name) is str and name.startswith("minecraft:") and type(p) is dict)
    name = name.removeprefix("minecraft:")
    if name in STONE or name in PLANKS:
        require(not p)
    elif name in LOGS:
        require(set(p) == {"axis"} and p["axis"] in ("x", "y", "z"))
    elif name in SLABS:
        require(set(p) == {"type", "waterlogged"} and p["type"] in ("top", "bottom", "double")
                and p["waterlogged"] == "false")
    else:
        require(False)
    require(all(type(k) is str and type(v) is str for k, v in p.items()))
    return ("minecraft:" + name, tuple(sorted(p.items())))


def u16str(s):
    data = s.encode("ascii")
    return struct.pack(">H", len(data)) + data


def i32(n):
    return struct.pack(">i", n)


def tag(kind, name, payload):
    return bytes([kind]) + u16str(name) + payload


def compound(*tags):
    return b"".join(tags) + b"\x00"


def listing(kind, items):
    return bytes([kind]) + i32(len(items)) + b"".join(items)


def nbt(size, cells):
    palette = sorted({state for _, state in cells})
    index = {state: n for n, state in enumerate(palette)}
    entries = []
    for name, props in palette:
        fields = [tag(8, "Name", u16str(name))]
        if props:
            fields.append(tag(10, "Properties", compound(*(tag(8, k, u16str(v)) for k, v in props))))
        entries.append(compound(*fields))
    blocks = [compound(tag(9, "pos", listing(3, [i32(x) for x in pos])),
                       tag(3, "state", i32(index[state]))) for pos, state in sorted(cells)]
    root = compound(tag(3, "DataVersion", i32(3955)),
                    tag(9, "size", listing(3, [i32(n) for n in size])),
                    tag(9, "palette", listing(10, entries)),
                    tag(9, "blocks", listing(10, blocks)),
                    tag(9, "entities", listing(10, [])))
    raw = tag(10, "", root)
    out = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0) as stream:
        stream.write(raw)
    return out.getvalue()


def compile_pack(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_SOURCE)
    value = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=pairs,
                       parse_constant=lambda _: require(False))
    shape(value, "schema namespace structures")
    require(type(value["schema"]) is int and value["schema"] == 1)
    namespace = value["namespace"]
    require(type(namespace) is str and NAMESPACE.fullmatch(namespace) is not None)
    structures = value["structures"]
    require(type(structures) is list and 1 <= len(structures) <= MAX_ASSETS)
    files = {"pack.mcmeta": b'{"pack":{"description":"TLC - materiel auteur inactif","pack_format":48}}\n'}
    seen, total = set(), 0
    for item in structures:
        shape(item, "key size cells")
        key = item["key"]
        require(type(key) is str and KEY.fullmatch(key) is not None and key not in seen)
        seen.add(key)
        size = vec(item["size"], 1, 32)
        require(type(item["cells"]) is list and 1 <= len(item["cells"]) <= MAX_CELLS - total)
        cells, positions = [], set()
        for cell in item["cells"]:
            shape(cell, "pos state")
            pos = vec(cell["pos"], 0, 31)
            require(all(x < n for x, n in zip(pos, size)) and pos not in positions)
            positions.add(pos)
            cells.append((pos, block(cell["state"])))
        total += len(cells)
        files[f"data/{namespace}/structure/{key}.nbt"] = nbt(size, cells)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as archive:
        for path, data in sorted(files.items()):
            member = zipfile.ZipInfo(path, (1980, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = (stat.S_IFREG | 0o600) << 16
            archive.writestr(member, data, compress_type=zipfile.ZIP_STORED)
    blob = out.getvalue()
    require(len(blob) <= MAX_ZIP)
    return blob, len(structures), total


class QuietParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("arguments refused")


def main():
    p = QuietParser(description="Create inert private structure templates in a fresh staging directory.")
    p.add_argument("--source-sha256", required=True)
    args = p.parse_args()
    require(HEX.fullmatch(args.source_sha256) is not None)
    raw = sys.stdin.buffer.read(MAX_SOURCE + 1)
    require(hashlib.sha256(raw).hexdigest() == args.source_sha256)
    blob, count, cells = compile_pack(raw)
    require(os.name == "posix")
    parent = Path(tempfile.mkdtemp(prefix="tlc-author-structure-", dir="/tmp")).absolute()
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
    print(f"TLC_AUTHOR_STRUCTURE_BUILT assets={count} cells={cells} bytes={len(blob)} installed=0 stage={parent.name}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, UnicodeError, OSError, TypeError, RecursionError, OverflowError, zipfile.BadZipFile):
        print("TLC_AUTHOR_STRUCTURE_REFUSED", file=sys.stderr)
        raise SystemExit(2)

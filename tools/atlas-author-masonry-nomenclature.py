"""Author-only finished-block nomenclature for two generic masonry references.

Read one pinned structure source on stdin. The sibling, independently pinned
author compiler supplies validators only; never build a pack or read a world.
Results describe drawing cells, not resource recipes, inventory, funding or work.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import stat
import sys
import types

COMPILER_SHA256 = "00f5e009838110ea39b99973e4a68790a39881f602edf4c87ddf0f69012f541e"
PALETTE = {
    "minecraft:stone": (),
    "minecraft:stone_bricks": (),
    "minecraft:polished_andesite": (),
    "minecraft:stone_brick_slab": (("type", "bottom"), ("waterlogged", "false")),
    "minecraft:polished_andesite_slab": (("type", "bottom"), ("waterlogged", "false")),
}


def need(ok):
    if not ok:
        raise ValueError("author nomenclature refused")


def compiler(path):
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and path.resolve(strict=True) == path
         and 0 < before.st_size <= 128 * 1024)
    with path.open("rb") as stream:
        raw = stream.read(128 * 1024 + 1)
    need(hashlib.sha256(raw).hexdigest() == COMPILER_SHA256)
    module = types.ModuleType("_pinned_structure_validators")
    exec(compile(raw, "build-author-structure-pack.py", "exec"), module.__dict__)
    return module


def load(raw, expected_sha, v):
    need(0 < len(raw) <= v.MAX_SOURCE and v.HEX.fullmatch(expected_sha)
         and hashlib.sha256(raw).hexdigest() == expected_sha)
    data = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=v.pairs,
                      parse_constant=lambda _: need(False))
    v.shape(data, "schema namespace structures")
    need(type(data["schema"]) is int and data["schema"] == 1
         and type(data["namespace"]) is str and v.NAMESPACE.fullmatch(data["namespace"]))
    assets = data["structures"]
    need(type(assets) is list and len(assets) == 1)
    asset = assets[0]
    v.shape(asset, "key size cells")
    need(type(asset["key"]) is str and v.KEY.fullmatch(asset["key"]))
    size = v.vec(asset["size"], 1, 32)
    need(type(asset["cells"]) is list and 1 <= len(asset["cells"]) <= v.MAX_CELLS)
    cells = {}
    for cell in asset["cells"]:
        v.shape(cell, "pos state")
        pos = v.vec(cell["pos"], 0, 31)
        need(pos not in cells and all(a < b for a, b in zip(pos, size)))
        name, props = v.block(cell["state"])
        need(name in PALETTE and props == PALETTE[name])
        cells[pos] = name
    return size, cells


def stock_hypothesis(raw, v):
    if raw is None:
        return None
    need(len(raw) <= 1024)
    stock = json.loads(raw, object_pairs_hook=v.pairs, parse_constant=lambda _: need(False))
    need(type(stock) is dict and set(stock) == set(PALETTE)
         and all(type(n) is int and 0 <= n <= 100000 for n in stock.values()))
    return stock


def count(size, cells, stock):
    width, height, length = size
    bill = Counter(cells.values())
    below, central, sides = Counter(), Counter(), Counter()
    tops, columns = [], {}
    for (x, y, z), name in cells.items():
        columns.setdefault((x, z), []).append((y, name))
    for z in range(length):
        row = []
        for x in range(width):
            col = sorted(columns.get((x, z), []))
            if not col:
                row.append(None)
                continue
            y, name = col[-1]
            row.append(2 * y + (1 if name.endswith("_slab") else 2))
            below.update(n for _, n in col[:-1])
            (sides if x in (0, width - 1) else central).update([name])
        tops.append(row)
    need(sum(below.values()) + sum(central.values()) + sum(sides.values()) == len(cells))
    result = {
        "schema": "tlc-author-masonry-nomenclature-v1",
        "scope": "RELATIVE_FINISHED_CELLS_ONLY_NO_WORLD",
        "shape_width_height_length": list(size),
        "nominal_cells": len(cells),
        "unwritten_cells": width * height * length - len(cells),
        "bill_finished_cells": dict(bill),
        "cross_sections_z": [
            dict(Counter(n for (x, y, zz), n in cells.items() if z == zz))
            for z in range(length)],
        "layers_y": [
            dict(Counter(n for (x, yy, z), n in cells.items() if y == yy))
            for y in range(height)],
        "top_heights_halfblocks_relative_by_z_then_x": tops,
        "below_column_top": dict(below),
        "central_column_tops": dict(central),
        "side_column_tops": dict(sides),
        "stock_hypothesis": (
            None if stock is None else {
                "scope": "DECLARED_HYPOTHESIS_NOT_OBSERVED",
                "finished_stock": stock,
                "missing_finished_cells": {n: max(0, bill[n] - stock[n]) for n in PALETTE}
            }),
        "site_authority": False,
        "resource_recipe": None,
        "duration": None
    }
    return result


class QuietParser(argparse.ArgumentParser):
    def error(self, _message):
        raise ValueError("author nomenclature refused")


def main():
    parser = QuietParser(description=__doc__)
    parser.add_argument("--source-sha256", required=True)
    parser.add_argument("--stock-json", help="explicit hypothetical finished stock; absent means unknown")
    args = parser.parse_args()
    v = compiler(Path(__file__).absolute().with_name("build-author-structure-pack.py"))
    size, cells = load(sys.stdin.buffer.read(v.MAX_SOURCE + 1), args.source_sha256, v)
    result = count(size, cells, stock_hypothesis(args.stock_json, v))
    print(json.dumps(result, sort_keys=True, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, UnicodeError, RecursionError, TypeError):
        print("AUTHOR_NOMENCLATURE_REFUSED", file=sys.stderr)
        sys.exit(2)

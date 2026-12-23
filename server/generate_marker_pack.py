"""Offline bytes-only generator for a guarded marker in Minecraft 1.21.1."""
import hashlib
import json
import re

AIR = "minecraft:air"
BLOCKS = {AIR, *(f"minecraft:{name}" for name in (
    "stone", "stone_bricks", "chiseled_stone_bricks", "polished_andesite",
    "waxed_weathered_cut_copper", "smooth_stone_slab[type=bottom,waterlogged=false]",
))}
V2_EXTRA = {f"minecraft:{name}" for name in (
    "smooth_sandstone", "cut_sandstone", "chiseled_sandstone", "sandstone",
    "smooth_sandstone_slab[type=bottom,waterlogged=false]",
)}
GUARD_BLOCKS = BLOCKS | {"minecraft:sand", "minecraft:sandstone"}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def shape(obj, fields):
    return type(obj) is dict and obj.keys() == fields


def pos(value):
    need(type(value) is list and len(value) == 3 and all(type(v) is int for v in value), "position")
    x, y, z = value
    need(abs(x) <= 29_999_984 and -64 <= y <= 319 and abs(z) <= 29_999_984, "position-range")
    return x, y, z


def entries(raw, maximum, may_be_air, extras=frozenset()):
    need(type(raw) is list and 1 <= len(raw) <= maximum, "list-bound")
    result = {}
    for entry in raw:
        need(shape(entry, {"pos", "state"}), "entry-schema")
        location, state = pos(entry["pos"]), entry["state"]
        need(isinstance(state, str) and state in ((GUARD_BLOCKS if may_be_air else BLOCKS - {AIR}) | extras), "block-state")
        need(location not in result, "duplicate-position")
        result[location] = state
    return result


def generate(plan):
    need(shape(plan, {"schema", "namespace", "anchor", "guards", "writes", "footprint"})
         and type(plan["schema"]) is int and plan["schema"] in (1, 2), "plan-schema")
    schema = plan["schema"]
    ns = plan["namespace"]
    need(isinstance(ns, str) and re.fullmatch(r"tlc_[a-z0-9_]{1,24}", ns), "namespace")
    anchor = pos(plan["anchor"])
    extras = V2_EXTRA if schema == 2 else frozenset()
    guards = entries(plan["guards"], 256 if schema == 2 else 128, True, extras)
    writes = entries(plan["writes"], 32 if schema == 2 else 16, False, extras)
    need(all(guards.get(point) == AIR for point in writes), "write-not-air-guarded")
    need(shape(plan["footprint"], {"min", "max"}), "footprint")
    low, high = (pos(plan["footprint"][key]) for key in ("min", "max"))
    dimensions = tuple(upper - lower for lower, upper in zip(low, high))
    limits = (4, 3, 4) if schema == 2 else (2, 2, 2)
    need(all(0 <= axis <= limit for axis, limit in zip(dimensions, limits)), "footprint-bound")
    need(all(all(a <= p <= b for a, p, b in zip(low, point, high)) for point in writes), "write-outside-footprint")
    footprint_cells = ((x, y, z) for x in range(low[0], high[0] + 1)
                       for y in range(low[1], high[1] + 1)
                       for z in range(low[2], high[2] + 1))
    need(all(guards.get(point) == AIR for point in footprint_cells), "footprint-not-air-guarded")
    chunk = lambda point: (point[0] // 16, point[2] // 16)
    need(all(chunk(point) == chunk(anchor) for point in [*guards, low, high]), "cross-chunk")

    canonical = [schema, ns, anchor, sorted(guards.items()), sorted(writes.items()), low, high]
    plan_id = hashlib.sha256(json.dumps(canonical, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
    identity = f'schema:{schema},plan:"{plan_id}"'
    state = f"{ns}:state"
    target = lambda name: f"{ns}:{name}"
    coords = lambda point: " ".join(map(str, point))
    anchored = coords(anchor)
    selector = (f"@e[x={low[0]},y={low[1]},z={low[2]},"
                f"dx={dimensions[0]},dy={dimensions[1]},dz={dimensions[2]},limit=1]")
    stored = lambda value: f'{state} {{controller:{{{identity},phase:"{value}"}}}}'
    phase = lambda value: f'data modify storage {state} controller.phase set value "{value}"'
    schedule = f"schedule function {target('poll')} 20t replace"
    load = [
        f'execute unless data storage {state} controller run data modify storage {state} controller set value {{{identity},phase:"disabled"}}',
        f'execute if data storage {stored("placing")} run {phase("held_partial")}',
        f'execute if data storage {stored("armed")} run {schedule}',
    ]
    arm = [
        f'execute unless data storage {stored("disabled")} run return 0',
        phase("armed"),
        schedule,
    ]
    poll = [
        f'execute unless data storage {stored("armed")} run return 0',
        f'execute in minecraft:overworld if loaded {anchored} run function {target("attempt")}',
        f'execute if data storage {stored("armed")} run {schedule}',
    ]
    attempt = [
        f'execute unless data storage {stored("armed")} run return 0',
        'execute unless dimension minecraft:overworld run return 0',
        f'execute unless loaded {anchored} run return 0',
        f'data modify storage {state} controller.geometry set value 1b',
        *(f'execute unless block {coords(point)} {block} run data modify storage {state} controller.geometry set value 0b'
          for point, block in sorted(guards.items())),
        f'execute unless data storage {state} {{controller:{{geometry:1b}}}} run {phase("held_geometry")}',
        f'execute unless data storage {stored("armed")} run return 0',
        f'execute if entity {selector} run return 0',
        phase("placing"),
        *(f'execute if block {coords(point)} {AIR} run setblock {coords(point)} {block} keep'
          for point, block in sorted(writes.items(), key=lambda item: (item[0][1], item[0][0], item[0][2]))),
        f'data modify storage {state} controller.postflight set value 1b',
        *(f'execute unless block {coords(point)} {block} run data modify storage {state} controller.postflight set value 0b'
          for point, block in sorted((guards | writes).items())),
        f'execute unless data storage {state} {{controller:{{postflight:1b}}}} run {phase("held_partial")}',
        f'execute if data storage {stored("placing")} run {phase("installed")}',
    ]
    def packed(value):
        return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()
    return {
        "pack.mcmeta": packed({"pack": {"pack_format": 48, "description": "Guarded additive marker controller"}}),
        "data/minecraft/tags/function/load.json": packed({"values": [target("load")]}),
        **{f"data/{ns}/function/{name}.mcfunction": ("\n".join(lines) + "\n").encode()
           for name, lines in (("load", load), ("arm", arm), ("poll", poll), ("attempt", attempt))},
    }

"""Private, read-only author preview of a group of separately prepared works.

No registry, world, player, permission, order of execution or CLI. The owner
must supply independently selected plans, observations, pins and bills.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import types

COMPILER_SHA256 = "e6c247a9f7c8fd2d8f1c024d3acced3e716a29a9c2aa1babd6a1008323571ca9"
PIN = re.compile(r"[0-9a-f]{64}")
DIMENSION = re.compile(r"[a-z0-9_]{1,32}:[a-z0-9_./-]{1,64}")
MASONRY = frozenset(("minecraft:stone", "minecraft:cobblestone",
                     "minecraft:stone_bricks", "minecraft:polished_andesite"))
AIR = "minecraft:air"
MAX_PLANS = 8
MAX_CELLS = 4096
MAX_ENTRY_BYTES = 786432  # bounded private API, includes original submitted plan
FIELDS = {"observed", "request", "submitted", "expected_digest", "expected_bill"}


def need(ok):
    if not ok:
        raise ValueError("work group preview refused")


def _stamp(info):
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
         and not getattr(info, "st_file_attributes", 0) & 0x400
         and type(info.st_ino) is int and info.st_ino > 0
         and 0 < info.st_size <= 65536)
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_mode, info.st_nlink)


def _compiler():
    # Trusted checkout only, no input-defined code path. Read and execute the
    # exact pinned bytes, never execute a second read or a supplied module.
    path = Path(__file__).absolute().with_name("atlas-construction-plan.py")
    need(path.resolve(strict=True) == path)
    for item in (path, *path.parents):
        info = item.lstat()
        need(not stat.S_ISLNK(info.st_mode)
             and not getattr(info, "st_file_attributes", 0) & 0x400)
    before = _stamp(path.lstat())
    if os.name == "posix":
        need(hasattr(os, "O_NOFOLLOW"))
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0))
        try:
            stream = os.fdopen(fd, "rb")
        except Exception:
            os.close(fd)
            raise
    else:
        need(os.name == "nt")
        stream = path.open("rb")
    with stream:
        if os.name == "posix":
            need(_stamp(os.fstat(stream.fileno())) == before)
        raw = stream.read(65537)
        if os.name == "posix":
            need(_stamp(os.fstat(stream.fileno())) == before)
        need(len(raw) == before[2] and _stamp(path.lstat()) == before
             and hashlib.sha256(raw).hexdigest() == COMPILER_SHA256)
    module = types.ModuleType("_tlc_group_pinned_compiler")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def _bill(value):
    need(type(value) is dict and 1 <= len(value) <= len(MASONRY)
         and all(type(k) is str and k in MASONRY
                 and type(v) is int and 1 <= v <= 512
                 for k, v in value.items())
         and sum(value.values()) <= 512)
    return dict(sorted(value.items()))


def _proposal(compiler, row, scope):
    need(type(row) is dict and row.keys() == FIELDS)
    # Caller supplies JSON data under exclusive custody. An upper input bound
    # complements the exact existing compiler limits; no untrusted parser/CLI.
    need(len(json.dumps(row, ensure_ascii=True, separators=(",", ":"), allow_nan=False)) <= MAX_ENTRY_BYTES)
    expected = row["expected_digest"]
    need(type(expected) is str and PIN.fullmatch(expected) is not None)
    bill = _bill(row["expected_bill"])
    obs, request = row["observed"], row["request"]
    plan = compiler.revalidate(obs, request, row["submitted"])
    need(plan["authority"] == "none" and plan["fingerprint"] == expected
         and plan["worldPin"] == scope["worldPin"] and plan["dimension"] == scope["dimension"]
         and plan["materials"] == bill)
    # Restricted first use: simple one-cell masonry additions only, no
    # removals, replacement, complex blocks, or inferred strength/clearance.
    need(all(edit["before"] == AIR and edit["final"] in MASONRY
             and request["palette"].get(edit["final"]) == edit["final"]
             for edit in request["edits"]))
    need(all(guard["state"] in MASONRY for guard in request["foundations"]))
    need(all(guard["state"] == AIR for guard in request["clearance"]))
    reads = {tuple(cell["at"]): cell["state"] for cell in obs["cells"]}
    writes = {tuple(op["at"]) for op in plan["operations"]}
    need(0 < len(writes) == len(plan["operations"]) == sum(bill.values()) <= len(reads) <= 512)
    need(all(op["before"] == AIR and op["final"] in MASONRY and op["material"] == op["final"]
             for op in plan["operations"])
         and writes <= reads.keys())
    return expected, bill, reads, writes


def prepare(entries, *, expected_scope):
    """Compare declared source observations and edits of 2–8 actual plans.

    The caller retains independent authority, origin, exact revision and
    observation freshness. A matching group is not an executable batch.
    Any plan must be independently revalidated at its eventual action point.
    """
    try:
        need(type(entries) is list and 2 <= len(entries) <= MAX_PLANS)
        need(type(expected_scope) is dict and expected_scope.keys() == {"worldPin", "dimension"}
             and type(expected_scope["worldPin"]) is str and PIN.fullmatch(expected_scope["worldPin"])
             and type(expected_scope["dimension"]) is str and DIMENSION.fullmatch(expected_scope["dimension"]))
        compiler = _compiler()
        seen_pins = set()
        observed = {}
        all_writes = set()
        materials = {}
        sample_count = 0
        for row in entries:
            pin, bill, reads, writes = _proposal(compiler, row, expected_scope)
            need(pin not in seen_pins)
            # Even an extra observed cell, not an explicit plan guard, is
            # bound by the source digest. Writing another plan's read set
            # invalidates its snapshot; do not make a sequential promise.
            need(not writes.intersection(observed) and not all_writes.intersection(reads))
            need(all(at not in observed or observed[at] == value for at, value in reads.items()))
            seen_pins.add(pin)
            sample_count += len(reads)
            need(sample_count <= MAX_CELLS)
            observed.update(reads)
            all_writes.update(writes)
            for item, amount in bill.items():
                materials[item] = materials.get(item, 0) + amount
        need(sum(materials.values()) == len(all_writes) <= MAX_CELLS)
        return {"schema": "tlc-work-group-preview-v1",
                "status": "declared-disjoint-writes",
                "plans": len(seen_pins),
                "materials": dict(sorted(materials.items())),
                "planned_placements": len(all_writes),
                "distinct_observed_cells": len(observed),
                "shared_read_occurrences": sample_count - len(observed),
                "execution_authorized": False}
    except Exception:
        # Never disclose a private scope, position, state, pin or partial
        # material estimate from a rejected group.
        raise ValueError("work group preview refused") from None

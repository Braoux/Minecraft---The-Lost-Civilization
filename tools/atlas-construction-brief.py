"""Private author-side work footprint summary. No placement, world I/O or public output.

Call only on an independently authorized, already disclosed work plan and trusted
current observations. The ledger witness is supplied independently by its owner.
A matching fingerprint is a binding, not permission or proof of the real world.
"""
import hashlib
import importlib.util
import re
from pathlib import Path

COMPILER_SHA256 = "e6c247a9f7c8fd2d8f1c024d3acced3e716a29a9c2aa1babd6a1008323571ca9"
PIN = re.compile(r"[a-f0-9]{64}")
RESOURCE = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+")
CAP = 512  # existing compiler domain limit, not a game-placement allowance


def need(ok):
    if not ok:
        raise ValueError("work footprint unavailable")


def _compiler():
    source = Path(__file__).resolve().with_name("atlas-construction-plan.py")
    need(source.is_file() and source.resolve() == source)
    raw = source.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == COMPILER_SHA256)
    spec = importlib.util.spec_from_file_location("tlc_pinned_work_compiler", source)
    need(spec is not None and spec.loader is not None)
    module = importlib.util.module_from_spec(spec)
    # Execute only the exact, already pinned repository source bytes just checked;
    # no second file read, external input or submitted payload execution.
    exec(compile(raw, str(source), "exec"), module.__dict__)
    return module


def _bill(value):
    need(type(value) is dict and 1 <= len(value) <= 32)
    need(all(type(k) is str and len(k) <= 128 and RESOURCE.fullmatch(k)
             and type(v) is int and 1 <= v <= 4096 for k, v in value.items()))
    need(sum(value.values()) <= 4096)
    return dict(sorted(value.items()))


def prepare(current, trusted_request, submitted, *, expected_plan_digest, expected_bill):
    """Returns a PRIVATE bridge object; it is NOT a player UI DTO or permit.

    Reuse the exact compiler's revalidation, never summarize a submitted plan
    without its trusted request/observations and existing independently selected
    ledger binding. Empty/no-funding plans do not fabricate a ledger.
    """
    need(type(expected_plan_digest) is str and PIN.fullmatch(expected_plan_digest))
    bill = _bill(expected_bill)
    plan = _compiler().revalidate(current, trusted_request, submitted)
    need(plan["authority"] == "none" and plan["fingerprint"] == expected_plan_digest
         and _bill(plan["materials"]) == bill)
    kinds = {"before": 0, "already-final": 0, "foundation": 0, "clearance": 0}
    for guard in plan["guards"]:
        need(guard["kind"] in kinds)
        kinds[guard["kind"]] += 1
    placements = 0
    removals = 0
    for operation in plan["operations"]:
        if operation["material"] is None:
            need(operation["final"] == "minecraft:air")
            removals += 1
        else:
            need(operation["material"] in bill and operation["final"] != "minecraft:air")
            placements += 1
    protected = len(trusted_request["protected"])
    total = placements + removals + kinds["already-final"] + kinds["foundation"] + kinds["clearance"] + protected
    need(placements == sum(bill.values()) and placements + removals == kinds["before"]
         and 1 <= total <= CAP)
    # Binding fields stay PRIVATE and must be checked by the board's trusted
    # owner before rendering. No coordinates, raw states, source/request digest,
    # world pin, dimension, work/actor identity, palette or hidden destinations.
    return {"schema": "tlc-work-footprint-v1", "fingerprint": expected_plan_digest,
            "bill": bill, "placements": placements, "removals": removals,
            "already_final": kinds["already-final"], "foundations": kinds["foundation"],
            "clearance": kinds["clearance"], "protected": protected}

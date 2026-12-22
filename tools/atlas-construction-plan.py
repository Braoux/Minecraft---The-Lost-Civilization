"""Deterministic conditional works compiler; no authorization, inventory or world writes."""
import hashlib
import json
import re
import sys
from collections import Counter

CAP, MAX_INPUT = 512, 262144
ID = re.compile(r"[a-z0-9_]{1,32}:[a-z0-9_./-]{1,64}")
PROP = re.compile(r"[a-z0-9_]{1,32}=[a-z0-9_-]{1,32}")
AIR = "minecraft:air"
AIRLIKE = (AIR, "minecraft:cave_air", "minecraft:void_air")
WORLD_PIN = re.compile(r"[0-9a-f]{64}")


def need(ok):
    if not ok:
        raise ValueError("invalid or stale construction input")


def keys(o, names):
    need(type(o) is dict and o.keys() == set(names.split()))


def position(p):
    need(type(p) is list and len(p) == 3 and all(type(v) is int for v in p))
    x, y, z = p
    need(-30000000 <= x <= 30000000 and -64 <= y <= 319 and -30000000 <= z <= 30000000)
    return tuple(p)


def state(s):
    need(type(s) is str and len(s) <= 256)
    base, sep, props = s.partition("[")
    need(ID.fullmatch(base) is not None)
    if sep:
        need(base not in AIRLIKE and props.endswith("]"))
        entries = props[:-1].split(",")
        names = [e.partition("=")[0] for e in entries]
        need(all(PROP.fullmatch(e) is not None for e in entries) and names == sorted(set(names)))
    return s


def rows(seq, fields, parser):
    need(type(seq) is list and len(seq) <= CAP)
    out = {}
    for row in seq:
        keys(row, fields)
        at = position(row["at"])
        need(at not in out)
        out[at] = parser(row)
    return out


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=True,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def compile_plan(obs, request):
    keys(obs, "version worldPin dimension cells")
    keys(request, "version worldPin dimension palette edits foundations clearance protected")
    for o in (obs, request):
        need(type(o["worldPin"]) is str and WORLD_PIN.fullmatch(o["worldPin"]) is not None)
        need(type(o["dimension"]) is str and ID.fullmatch(o["dimension"]) is not None)
    scope = {k: obs[k] for k in ("worldPin", "dimension")}
    need(all(request[k] == v for k, v in scope.items()))
    palette = request["palette"]
    need(type(palette) is dict and len(palette) <= CAP)
    need(all(type(b) is str and ID.fullmatch(b) is not None and b not in AIRLIKE
             and type(i) is str and ID.fullmatch(i) is not None and i not in AIRLIKE
             for b, i in palette.items()))
    need(all(type(o["version"]) is int and o["version"] == 1 for o in (obs, request)))
    observed = rows(obs["cells"], "at state", lambda r: state(r["state"]))
    edits = rows(request["edits"], "at before final", lambda r: (state(r["before"]), state(r["final"])))
    foundations = rows(request["foundations"], "at state", lambda r: state(r["state"]))
    clearance = rows(request["clearance"], "at state", lambda r: state(r["state"]))
    protected = rows(request["protected"], "at", lambda _: True)
    need(bool(edits) and len(edits)+len(foundations)+len(clearance)+len(protected) <= CAP)
    groups = (edits, foundations, clearance, protected)
    need(sum(map(len, groups)) == len(set().union(*groups)))
    need(all(x not in AIRLIKE for x in foundations.values()))
    need(all(x == AIR for x in clearance.values()))
    need(all(at in observed for group in groups for at in group))
    guards, operations, quote = [], [], Counter()
    for kind, group in (("foundation", foundations), ("clearance", clearance)):
        for at, required in group.items():
            need(observed[at] == required)
            guards.append({"at": list(at), "state": required, "kind": kind})
    for at, (before, final) in sorted(edits.items()):
        block = final.partition("[")[0]
        need(block == AIR or block in palette)
        actual = observed[at]
        need(actual == before or actual == final)
        guards.append({"at": list(at), "state": actual, "kind": "already-final" if actual == final else "before"})
        if actual != final:
            material = None if block == AIR else palette[block]
            operations.append({"at": list(at), "before": actual, "final": final, "material": material})
            if material is not None:
                quote[material] += 1
    plan = {"version": 1, **scope,
            "source": digest({**scope, "cells": [{"at": list(at), "state": x} for at, x in sorted(observed.items())]}),
            "request": digest({**scope, "palette": palette, "edits": sorted(edits.items()), "foundations": sorted(foundations.items()),
                               "clearance": sorted(clearance.items()), "protected": sorted(protected)}),
            "guards": sorted(guards, key=lambda g: g["at"]), "operations": operations,
            "materials": dict(sorted(quote.items())), "authority": "none"}
    return {**plan, "fingerprint": digest(plan)}


def revalidate(current, trusted_request, submitted):
    """Report exact-match only. A server transaction must still CAS observation before writes."""
    expected = compile_plan(current, trusted_request)
    need(digest(expected) == digest(submitted))
    return expected


def unique(items):
    result = {}
    for k, v in items:
        need(k not in result)
        result[k] = v
    return result


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT+1)
        need(len(raw) <= MAX_INPUT)
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        keys(obj, "observed request")
        print(json.dumps(compile_plan(obj["observed"], obj["request"]), sort_keys=True))
    except (ValueError, RecursionError):
        print("invalid construction input", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Bounded off-game audit of one exact v2 round trip. Never grants authority."""
import json
from pathlib import Path
import runpy
import sys
from collections import defaultdict

TOOLS = Path(__file__).resolve().parent
COMPILER = runpy.run_path(str(TOOLS / "atlas-observed-network.py"))
compile_profiles, pin, unique = (COMPILER[k] for k in ("compile_profiles", "pin", "unique"))
solve = runpy.run_path(str(TOOLS / "atlas-network-plan.py"))["plan"]
MAX_INPUT, MAX_FOOTPRINT = 1310720, 32768


def need(ok):
    if not ok:
        raise ValueError("invalid or stale audit input")


def audit(data):
    need(type(data) is dict and data.keys() == {"document","expected_evidence","expected_solution","halo"})
    doc = data["document"]
    radius = data["halo"]
    need(type(doc) is dict and type(doc.get("version")) is int and doc["version"] == 2
         and type(radius) is int and 0 <= radius <= 3)
    compiled = compile_profiles(doc)
    need(type(data["expected_evidence"]) is str and data["expected_evidence"] == compiled["evidence"])
    actual = solve(compiled["graph"])
    # Canonical JSON digest distinguishes integer 1, float 1.0, and true.
    need(type(data["expected_solution"]) is dict and pin(actual) == pin(data["expected_solution"]))
    envelope = dict(version=1,authority="none",evidence=compiled["evidence"],halo=radius)
    if actual["status"] != "round-trip-candidate":
        return dict(**envelope,status="no-round-trip",selection_digest=None,counts=None)

    outbound, inbound = (actual[k]["links"] for k in ("outbound","return"))
    selected = set(outbound) | set(inbound)
    routes = {route["id"]:route for route in doc["routes"] if route["id"] in selected}
    nodes = {tuple(n["at"]): n["id"] for n in doc["nodes"]}
    heights, adjacent = defaultdict(set), defaultdict(set)
    physical = {"outbound":set(),"return":set()}
    traverses = set()
    for label, sequence in (("outbound",outbound),("return",inbound)):
        for id in sequence:
            route = routes[id]
            points = [tuple(step["at"]) for step in route["trace"]]
            traverses.update(points[1:-1])
            for step,p in zip(route["trace"],points):
                heights[p].add(step["y"])
            for p,q in zip(points,points[1:]):
                physical[label].add(tuple(sorted((p,q))))
                adjacent[p].add(q)
                adjacent[q].add(p)
    conflicts = sum(len(y)>1 for y in heights.values())
    junctions = {p for p,targets in adjacent.items() if len(targets)>2}
    # A name alone does not turn a crossing into a junction: every selected
    # incident link must terminate there, not silently pass through the node.
    undeclared = {p for p in junctions if p not in nodes or p in traverses}

    footprint = set()
    for x,z in heights:
        for dx in range(-radius,radius+1):
            for dz in range(-radius,radius+1):
                footprint.add((x+dx,z+dz))
                need(len(footprint)<=MAX_FOOTPRINT)
    observed = {tuple(row["at"]):row for row in doc["observations"]}
    blockers = dict(missing=0,protection=0,hydrology=0,relief=0)
    for p in footprint:
        row=observed.get(p)
        if row is None:
            blockers["missing"]+=1
            continue
        blockers["protection"]+=row["protection"]!="clear"
        blockers["hydrology"]+=row["hydrology"]!="dry"
        blockers["relief"]+=row["relief"] is None
    status = ("blocked" if conflicts or any(blockers.values()) else
              "junction-review" if junctions else "composition-candidate")
    edges=physical["outbound"]|physical["return"]
    counts=dict(selected_links=len(selected),core_columns=len(heights),footprint_columns=len(footprint),
                halo_only=len(footprint)-len(heights),physical_edges=len(edges),
                shared_edges=len(physical["outbound"]&physical["return"]),height_conflicts=conflicts,
                undeclared_junctions=len(undeclared),declared_junctions=len(junctions-undeclared),
                footprint_blockers=blockers)
    selection=pin(dict(scope=doc["scope"],evidence=compiled["evidence"],halo=radius,
                       expected_solution=actual,physical_edges=sorted(edges),
                       projected_heights=sorted((p,sorted(y)) for p,y in heights.items()),
                       footprint=sorted(footprint)))
    return dict(**envelope,status=status,selection_digest=selection,counts=counts)


if __name__=="__main__":
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        print(json.dumps(audit(json.loads(raw.decode("utf-8"), object_pairs_hook=unique)),sort_keys=True))
    except (ValueError,TypeError,RecursionError):
        print("invalid or stale audit input",file=sys.stderr)
        raise SystemExit(2)

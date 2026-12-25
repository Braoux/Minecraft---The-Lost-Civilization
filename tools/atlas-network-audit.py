"""Bounded off-game audit of one exact v2 round trip. Never grants authority."""
import hashlib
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


# Companion source-only bridge, not a second solver or model/ledger. The
# existing audit CLI and its version-1 contract remain unchanged.
CONSTRUCTION_SHA256 = "e6c247a9f7c8fd2d8f1c024d3acced3e716a29a9c2aa1babd6a1008323571ca9"
SURFACE_BLOCKS = frozenset(("minecraft:stone","minecraft:cobblestone",
                            "minecraft:stone_bricks","minecraft:polished_andesite"))


def _construction_revalidate():
    path = TOOLS / "atlas-construction-plan.py"
    need(path.is_file() and path.resolve() == path)
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == CONSTRUCTION_SHA256)
    # Execute exact verified repository source bytes, not a second read or
    # caller input. No CLI, file or world operation is invoked.
    namespace = {"__name__":"tlc_pinned_route_works", "__file__":str(path)}
    exec(compile(raw,str(path),"exec"),namespace)
    return namespace["revalidate"]


def bind_selected_surface_plan(data, *, expected_selection, segment, current,
                               trusted_request, submitted, expected_plan, expected_bill):
    """Private, non-authorizing bridge from one exact audited v2 round trip to
    one independently approved small additive surface proposal. Future host
    must independently attest both scopes, observations, source, permission,
    meaning of projected y as surface block, and exact ledger witness.
    Returns no build state, work ID, receipt, transaction or placement permit.
    """
    audited = audit(data)
    need(audited["status"] == "composition-candidate"
         and type(expected_selection) is str
         and audited["selection_digest"] == expected_selection)
    doc = data["document"]
    # expected_solution is now exactly bound by a recomputed audit. Accept
    # only a segment actually selected in that exact two-way solution.
    solution = data["expected_solution"]
    selected = set(solution["outbound"]["links"]) | set(solution["return"]["links"])
    need(type(segment) is str and segment in selected)
    routes = [r for r in doc["routes"] if r["id"] == segment]
    need(len(routes) == 1)
    route = routes[0]
    # Source scope expresses the same world fingerprint/dimension conventions
    # for the trust-bound current observations. Equality is not provenance.
    scope = doc["scope"]
    need(type(current) is dict and current.get("worldPin") == scope["world"]
         and current.get("dimension") == scope["dimension"])
    plan = _construction_revalidate()(current,trusted_request,submitted)
    need(plan["authority"] == "none" and type(expected_plan) is str
         and plan["fingerprint"] == expected_plan
         and type(expected_bill) is dict and bool(expected_bill)
         and all(type(k) is str and type(v) is int and v > 0 for k,v in expected_bill.items())
         and plan["materials"] == expected_bill)
    # Strictly partial, single-surface additive works only: projected y must
    # be explicitly the surface block level in this trusted author plan.
    # No tunnel, bridge, removal, alternate-height edit or neighboring lane.
    surface = {(step["at"][0],step["y"],step["at"][1]) for step in route["trace"]}
    edits = {tuple(r["at"]): r for r in trusted_request["edits"]}
    need(bool(edits) and set(edits) < surface)
    relief = {tuple(row["at"]):row["relief"] for row in doc["observations"]}
    # Narrow interpretation: one block above the observed ground, with
    # actual independent foundation/clearance witnesses below/above.
    # No already-final cells are counted as material needs or presumed done.
    need(all(relief[(x,z)] == y-1 for x,y,z in edits))
    need(all(r["before"] == "minecraft:air" and r["final"] in SURFACE_BLOCKS
             for r in edits.values()))
    foundations = {tuple(r["at"]) for r in trusted_request["foundations"]}
    clearance = {tuple(r["at"]) for r in trusted_request["clearance"]}
    protected = {tuple(r["at"]) for r in trusted_request["protected"]}
    # Exact support/clearance guards from the existing construction compiler,
    # whose actual observations must match. These are geometry witnesses,
    # NOT physical strength, entity safety, ownership or traversal guarantees.
    need(foundations == {(x,y-1,z) for x,y,z in edits})
    # Compiler revalidation has matched these required states to current.
    # Restrict foundation to the same conservative dry plain masonry states;
    # fluid, waterlogged, vegetation/unknown or arbitrary non-air is refused.
    need(all(row["state"] in SURFACE_BLOCKS for row in trusted_request["foundations"]))
    need(clearance == {(x,y+dy,z) for x,y,z in edits for dy in (1,2)})
    need(protected <= {(x,y+dy,z) for x,y,z in surface for dy in (-1,0,1,2)})
    # No unrelated cells enter the exact construction source digest. The
    # historical compiler already checked uniqueness and presence.
    need({tuple(row["at"]) for row in current["cells"]}
         == set(edits) | foundations | clearance | protected)
    need(len(plan["operations"]) == len(edits)
         and all(op["before"] == "minecraft:air" and op["material"] == op["final"]
                 for op in plan["operations"]))
    # Scope/segment and both immutable pins are private and together identify
    # the exact read-derived binding; not an authority or player data.
    record = dict(version=1,kind="selected-partial-surface-work",authority="none",
                  scope=dict(scope),segment=segment,network_evidence=audited["evidence"],
                  selection_digest=audited["selection_digest"],plan_digest=plan["fingerprint"],
                  materials=plan["materials"],planned_cells=len(edits),
                  placements=len(plan["operations"]))
    return dict(**record,binding_digest=pin(record))


if __name__=="__main__":
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        print(json.dumps(audit(json.loads(raw.decode("utf-8"), object_pairs_hook=unique)),sort_keys=True))
    except (ValueError,TypeError,RecursionError):
        print("invalid or stale audit input",file=sys.stderr)
        raise SystemExit(2)

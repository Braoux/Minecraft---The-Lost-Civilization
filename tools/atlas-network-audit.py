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


# Author-side counterfactual only. No CLI, no mutation or returned route
# selection. Reuse the exact existing v2 compiler/solver/composition audit.
def preview_declared_detour(data, *, expected_selection, withdrawal, expected_withdrawal):
    """Ask whether the *declared* two-way network has a candidate when a
    chosen interior part of a selected link is hypothetically unavailable.
    Not a real road closure, topology assertion or route authorization.
    """
    try:
        # The private caller has independently selected both anchors, owns the
        # exact checkout and data. A digest is not observational authority.
        need(type(expected_selection) is str and len(expected_selection) == 64
             and type(expected_withdrawal) is str and len(expected_withdrawal) == 64)
        need(type(data) is dict and len(json.dumps(data, ensure_ascii=True,
                 separators=(",", ":"), allow_nan=False)) <= MAX_INPUT)
        baseline = audit(data)
        need(baseline["status"] == "composition-candidate"
             and baseline["selection_digest"] == expected_selection)
        doc = data["document"]
        radius = data["halo"]
        # Positive planning halo only. It is not a real vehicle clearance.
        need(1 <= radius <= 3)
        need(type(withdrawal) is dict and withdrawal.keys() == {"segment", "closed"})
        segment = withdrawal["segment"]
        closed = withdrawal["closed"]
        selected = set(data["expected_solution"]["outbound"]["links"]) | set(data["expected_solution"]["return"]["links"])
        need(type(segment) is str and segment in selected)
        route = next(r for r in doc["routes"] if r["id"] == segment)
        need(type(closed) is list and 1 <= len(closed) <= 64)
        # Reuse the compiler's exact position domain; endpoints of the
        # selected link aren't declared closed by this narrow exercise.
        points = [COMPILER["position"](p) for p in closed]
        need(len(set(points)) == len(points))
        interior = {tuple(step["at"]) for step in route["trace"][1:-1]}
        need(set(points) <= interior)
        # Pin the order-insensitive exact private choice, not a physical fact.
        choice = dict(scope=doc["scope"], baseline_evidence=baseline["evidence"],
                      baseline_selection=expected_selection, halo=radius,
                      segment=segment, closed=sorted(points))
        need(pin(choice) == expected_withdrawal)
        unavailable = {(x+dx,z+dz) for x,z in points
                       for dx in range(-radius,radius+1)
                       for dz in range(-radius,radius+1)}
        # Withdraw *all* routes in both directions whose planned trace
        # or halo hits the hypothetical closure. Removing only its named edge
        # could leave an alias or opposite-direction path through the same area.
        routes = [r for r in doc["routes"]
                  if not any(tuple(step["at"]) in unavailable for step in r["trace"])]
        need(len(routes) < len(doc["routes"]) and all(r["id"] != segment for r in routes))
        reduced = {**doc, "routes":routes}
        compiled = compile_profiles(reduced)
        solution = solve(compiled["graph"])
        reviewed = audit(dict(document=reduced,expected_evidence=compiled["evidence"],
                              expected_solution=solution,halo=radius))
        status = ("detour-candidate" if reviewed["status"]=="composition-candidate" else
                  "no-round-trip-in-reduced-graph" if reviewed["status"]=="no-round-trip" else
                  "composition-review-required")
        result = dict(schema="tlc-declared-detour-preview-v1",status=status,
                      closed_columns=len(points),withdrawn_directed_links=len(doc["routes"])-len(routes),
                      execution_authorized=False)
        if status=="detour-candidate":
            # Same profile and v2 directional metric domain, no conversion
            # to time, real cost or promise of usability. No route IDs, pins
            # or geometry; another owner-attested observation must precede
            # any actual rerouting or work proposal.
            for direction in ("outbound", "return"):
                before = data["expected_solution"][direction]["costs"]
                after = solution[direction]["costs"]
                result[direction+"_declared_metric_delta"] = {k:after[k]-before[k] for k in before}
            result["shared_edges"] = reviewed["counts"]["shared_edges"]
        return result
    except Exception:
        raise ValueError("declared detour preview refused") from None


def preview_surface_observation_windows(data, *, expected_selection, request, expected_request):
    """Private author planning, not the compilation of an actual work plan.

    Divide the interior of a selected link into bounded horizontal windows
    where the declared projected surface is one block above known dry relief.
    The existing exact construction bridge still needs independent real
    three-dimensional observations, a selected trusted request and exact
    compiler/ledger binding before it may even summarize a work proposal.
    """
    try:
        need(type(expected_selection) is str and len(expected_selection) == 64
             and type(expected_request) is str and len(expected_request) == 64)
        need(type(data) is dict and len(json.dumps(data, ensure_ascii=True,
                 separators=(",", ":"), allow_nan=False)) <= MAX_INPUT)
        baseline = audit(data)
        need(baseline["status"] == "composition-candidate"
             and baseline["selection_digest"] == expected_selection)
        doc = data["document"]
        need(type(request) is dict and request.keys() == {"segment", "min_cells", "max_cells"})
        segment = request["segment"]
        minimum, maximum = request["min_cells"], request["max_cells"]
        need(type(minimum) is int and type(maximum) is int and 1 <= minimum <= maximum <= 32)
        selected = set(data["expected_solution"]["outbound"]["links"]) | set(data["expected_solution"]["return"]["links"])
        need(type(segment) is str and segment in selected)
        route = next(r for r in doc["routes"] if r["id"] == segment)
        choice = dict(scope=doc["scope"], evidence=baseline["evidence"], selection=expected_selection,
                      halo=data["halo"], segment=segment, min_cells=minimum, max_cells=maximum,
                      policy="horizontal-interior-surface-observation-v1")
        need(pin(choice) == expected_request)
        rows = {tuple(row["at"]): row for row in doc["observations"]}
        # Other selected links may traverse a column in either direction;
        # report that overlap, never duplicate the material budget or imply
        # that a shared column is independently constructible/usable.
        shared = {tuple(step["at"]) for r in doc["routes"] if r["id"] in selected and r["id"] != segment
                  for step in r["trace"]}
        runs, run = [], []
        level = None
        ineligible = 0
        for i, step in enumerate(route["trace"][1:-1], start=1):
            at,y = tuple(step["at"]),step["y"]
            row = rows[at]
            eligible = (row["relief"] is not None and row["relief"] == y-1
                        and row["hydrology"] == "dry" and row["protection"] == "clear"
                        and row["exposure"] is not None)
            if not eligible or (run and y != level):
                if run:
                    runs.append(run)
                    run = []
            if not eligible:
                ineligible += 1
                level = None
                continue
            run.append((i,at in shared))
            level = y
        if run:
            runs.append(run)
        windows, unassigned = [], 0
        for items in runs:
            count = len(items)
            # Fewest windows respecting maximum; distribute evenly if all
            # can reach minimum. Otherwise retain the whole short/awkward run
            # as unassigned, never silently underfill or invent cells.
            parts = (count+maximum-1)//maximum
            if count < parts*minimum:
                unassigned += count
                continue
            width, extra = divmod(count,parts)
            cursor = 0
            for part in range(parts):
                length = width+(1 if part<extra else 0)
                batch = items[cursor:cursor+length]
                need(minimum <= length <= maximum and len(batch)==length
                     and batch[-1][0]-batch[0][0]+1==length)
                windows.append(dict(first_step=batch[0][0],last_step=batch[-1][0],
                                    cells=length,shared_selected_cells=sum(v for _,v in batch)))
                cursor+=length
            need(cursor==count)
        covered = sum(w["cells"] for w in windows)
        need(covered+unassigned+ineligible==len(route["trace"])-2)
        return dict(schema="tlc-surface-observation-windows-v1",
                    status="observation-windows" if windows else "no-window-proposed",
                    proposed_windows=windows, covered_cells=covered,
                    unassigned_eligible_cells=unassigned, ineligible_interior_cells=ineligible,
                    execution_authorized=False)
    except Exception:
        raise ValueError("surface observation windows refused") from None


if __name__=="__main__":
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        print(json.dumps(audit(json.loads(raw.decode("utf-8"), object_pairs_hook=unique)),sort_keys=True))
    except (ValueError,TypeError,RecursionError):
        print("invalid or stale audit input",file=sys.stderr)
        raise SystemExit(2)

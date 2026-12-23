"""Check shortest dry access to observed shoreline on a bounded relative grid."""
from collections import deque
import json
import sys

MAX_SIDE = 128
MAX_CELLS = 16384
MAX_BYTES = 1024 * 1024
MAX_PATH = 512
STEP = 1
STATES = {"dry-clear", "wet", "blocked", "unknown"}


def need(ok, code):
    if not ok:
        raise ValueError(code)


def fields(obj, keys):
    return type(obj) is dict and obj.keys() == keys


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "duplicate-field")
        result[key] = value
    return result


def neighbors(pos):
    x, z = pos
    return ((x - 1, z), (x, z - 1), (x, z + 1), (x + 1, z))


def eligible_step(grid, start, end):
    return end in grid and grid[end][0] == "dry-clear" and abs(grid[start][1] - grid[end][1]) <= STEP


def one_edge(pos, width, depth):
    x, z = pos
    matches = [name for on, name in ((x == 0, "west"), (x == width - 1, "east"),
                                    (z == 0, "north"), (z == depth - 1, "south")) if on]
    need(len(matches) == 1, "start-not-one-edge")
    return matches[0]


def check(request):
    need(fields(request, {"schema", "grid", "min_distance", "paths"})
         and integer(request["schema"], 1, 1), "request")
    rows = request["grid"]
    need(type(rows) is list and 3 <= len(rows) <= MAX_SIDE and type(rows[0]) is list
         and 3 <= len(rows[0]) <= MAX_SIDE and len(rows) * len(rows[0]) <= MAX_CELLS, "grid-size")
    depth, width = len(rows), len(rows[0])
    need(integer(request["min_distance"], 1, width * depth - 1), "minimum")
    grid = {}
    unknown_count = 0
    for z, row in enumerate(rows):
        need(type(row) is list and len(row) == width, "rectangular")
        for x, cell in enumerate(row):
            need(fields(cell, {"state", "height"}) and isinstance(cell["state"], str)
                 and cell["state"] in STATES, "observation")
            unknown = cell["state"] == "unknown"
            unknown_count += unknown
            need(integer(cell["height"], -64, 319) or (unknown and cell["height"] is None), "observation-height")
            grid[x, z] = (cell["state"], cell["height"])
    shore = {point for point, (kind, height) in grid.items()
             if kind == "dry-clear" and any(grid.get(n, ("", None))[0] == "wet"
                and abs(grid[n][1] - height) <= STEP for n in neighbors(point))}
    need(bool(shore), "no-observed-shore")

    distance = {point: 0 for point in shore}
    queue = deque(sorted(shore))
    while queue:
        point = queue.popleft()
        for other in neighbors(point):
            if other not in distance and eligible_step(grid, point, other):
                distance[other] = distance[point] + 1
                queue.append(other)

    paths = request["paths"]
    need(type(paths) is list and len(paths) == 2, "path-count")
    used, edges, targets = set(), set(), set()
    lengths = []
    for path in paths:
        need(type(path) is list and 2 <= len(path) <= min(MAX_PATH, width * depth), "path-size")
        trace, unique = [], set()
        for step in path:
            need(type(step) is list and len(step) == 2 and integer(step[0], 0, width - 1)
                 and integer(step[1], 0, depth - 1), "path-coordinate")
            point = tuple(step)
            need(grid[point][0] == "dry-clear", "path-not-dry-clear")
            need(point not in used and point not in unique, "path-repeat-or-share")
            if trace:
                need(point in neighbors(trace[-1]), "path-not-cardinal-adjacent")
                need(eligible_step(grid, trace[-1], point), "path-slope")
            trace.append(point)
            unique.add(point)
        edge, goal = one_edge(trace[0], width, depth), trace[-1]
        need(edge not in edges and goal in shore and goal not in targets, "edge-or-shore")
        minimum = distance.get(trace[0])
        need(minimum is not None and minimum >= request["min_distance"], "shore-too-near-or-unreachable")
        used |= unique
        edges.add(edge)
        targets.add(goal)
        lengths.append({"observed_graph_minimum": minimum, "actual_path_length": len(trace) - 1})
    return {"schema": 1, "status": "local-observations-only", "checked_routes": 2,
            "shore_candidates": len(shore), "unknown_count": unknown_count, "routes": lengths,
            "global_navigation_verified": False}


def main():
    if len(sys.argv) != 1:
        print("usage: python3 tools/shore-routes/check_shore_routes.py < observations.json", file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        need(len(raw) <= MAX_BYTES, "input-size")
        result = check(json.loads(raw, object_pairs_hook=unique_object))
    except (ValueError, RecursionError):
        print("shore route check refused", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

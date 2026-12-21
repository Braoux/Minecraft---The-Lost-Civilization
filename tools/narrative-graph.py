"""Offline validator for a synthetic, positive, time-ranked graph."""
import json
import re
import sys

MAX_BYTES = 16384
ID = re.compile(r"(fact|site|event)-[a-z][a-z0-9-]{0,30}\Z")
KINDS = {"required", "clue", "optional", "cross_arc"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def shape(value, keys):
    return type(value) is dict and set(value) == keys


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate-field")
        result[key] = value
    return result


def graph(raw):
    require(shape(raw, {"schema", "nodes"}) and type(raw["schema"]) is int and raw["schema"] == 1, "schema")
    nodes = raw["nodes"]
    require(type(nodes) is list and 1 <= len(nodes) <= 64, "node-limit")
    index = {}
    for node in nodes:
        require(shape(node, {"id", "kind", "at", "routes", "dual_route"}), "node-shape")
        name, kind, at, routes, dual = (node[k] for k in ("id", "kind", "at", "routes", "dual_route"))
        require(isinstance(name, str) and ID.fullmatch(name) and name not in index, "node-id")
        require(isinstance(kind, str) and kind in KINDS and type(dual) is bool
                and (not dual or kind == "required"), "node-kind")
        require(type(at) is int and 0 <= at <= 1000, "time")
        require(type(routes) is list and 1 <= len(routes) <= 8, "routes")
        for route in routes:
            require(type(route) is list and len(route) <= 8 and
                    all(isinstance(dep, str) and ID.fullmatch(dep) for dep in route), "route-shape")
            require(len(set(route)) == len(route), "duplicate-dependency")
        require(len(set(tuple(sorted(route)) for route in routes)) == len(routes), "duplicate-route")
        index[name] = node

    edges = {}
    for name, node in index.items():
        edges[name] = {dep for route in node["routes"] for dep in route}
        require(edges[name] <= index.keys(), "dangling-id")
        require(all(index[dep]["at"] <= node["at"] for dep in edges[name]), "future-dependency")
    visited = set()
    while len(visited) < len(index):
        ready = {name for name, dependencies in edges.items() if name not in visited and dependencies <= visited}
        require(ready, "cycle")
        visited |= ready
    return index


def fixed_point(index, excluded):
    reached = frozenset()
    while True:
        # Each iteration tests all routes against the same immutable snapshot.
        additions = frozenset(name for name, node in index.items()
                              if name not in excluded and name not in reached and
                              any(all(dep in reached for dep in route) for route in node["routes"]))
        if not additions:
            return reached
        reached |= additions


def validate(raw):
    index = graph(raw)
    required = {name for name, node in index.items() if node["kind"] == "required"}
    require(required, "required-node")
    extensions = {name for name, node in index.items() if node["kind"] in {"optional", "cross_arc"}}
    clues = sorted(name for name, node in index.items() if node["kind"] == "clue")
    dual = {name for name in required if index[name]["dual_route"]}
    require(required <= fixed_point(index, extensions), "required-unreachable")
    if dual:
        require(len(clues) >= 2, "dual-route-clue-count")
        no_clues = fixed_point(index, extensions | set(clues))
        require(not (dual & no_clues), "dual-route-without-clue")
        for clue in clues:
            require(dual <= fixed_point(index, extensions | {clue}), "single-clue-blocks-dual")
    return {"schema": 1, "status": "synthetic-graph-valid", "nodes": len(index),
            "required": len(required), "single_clue_cases": len(clues) if dual else 0}


def main():
    if len(sys.argv) != 1:
        print("usage: python3 tools/narrative-graph.py < graph.json", file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, "input-limit")
        output = validate(json.loads(raw, object_pairs_hook=unique_object))
    except (ValueError, RecursionError) as error:
        # Parse messages can contain arbitrary input fragments; never echo them.
        reason = "invalid-json" if isinstance(error, (json.JSONDecodeError, UnicodeError, RecursionError)) else str(error)
        print("invalid graph: " + reason, file=sys.stderr)
        return 2
    print(json.dumps(output, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Off-game directional network selection over independently evaluated, fictitious links."""
import heapq
import json
import re
import sys

COSTS = ("length", "earthwork", "structures", "exposure")
MAX_NODES, MAX_EDGES, MAX_COST, MAX_BYTES = 64, 256, 100000, 131072
IDENT = re.compile(r"[a-z][a-z0-9-]{0,31}")
GROUND = ("ground-profile-candidate", "span-review", "cut-tunnel-review",
          "mixed-structure-review", "unknown")


def require(ok):
    if not ok:
        raise ValueError("invalid network input")


def fields(x, names):
    require(type(x) is dict and x.keys() == set(names.split()))


def ident(x):
    return type(x) is str and IDENT.fullmatch(x) is not None


def costs(x, positive_length=False):
    fields(x, " ".join(COSTS))
    require(all(type(x[k]) is int and 0 <= x[k] <= MAX_COST for k in COSTS))
    require(not positive_length or x["length"] > 0)


def plan(doc):
    fields(doc, "version nodes links origin destination profile")
    require(type(doc["version"]) is int and doc["version"] == 1)
    nodes, links, origin, destination, profile = (doc[k] for k in
        ("nodes", "links", "origin", "destination", "profile"))
    require(type(nodes) is list and 2 <= len(nodes) <= MAX_NODES and all(map(ident, nodes)))
    require(len(nodes) == len(set(nodes)) and ident(origin) and ident(destination)
            and origin in nodes and destination in nodes and origin != destination)
    require(type(links) is list and len(links) <= MAX_EDGES)
    fields(profile, "id priority max_link")
    require(ident(profile["id"]))
    priority = profile["priority"]
    require(type(priority) is list and len(priority) == 4 and
            all(type(k) is str and k in COSTS for k in priority) and len(set(priority)) == 4)
    costs(profile["max_link"])
    graph = {n: [] for n in nodes}
    ids = set()
    refused = {}
    for link in links:
        fields(link, "id from to ground protection hydrology profile compatibility costs")
        lid, source, target = link["id"], link["from"], link["to"]
        require(ident(lid) and lid not in ids and ident(source) and ident(target)
                and source in graph and target in graph and source != target)
        ids.add(lid)
        require(link["ground"] in GROUND and link["protection"] in ("clear", "protected", "unknown")
                and link["hydrology"] in ("clear", "reviewed", "unreviewed", "unknown")
                and ident(link["profile"]) and link["compatibility"] in ("compatible", "incompatible", "unknown"))
        costs(link["costs"], positive_length=True)
        if link["protection"] != "clear":
            refused[lid] = "protection"
        elif link["ground"] == "unknown":
            refused[lid] = "geometry-unknown"
        elif link["hydrology"] not in ("clear", "reviewed"):
            refused[lid] = "hydrology"
        elif link["profile"] != profile["id"] or link["compatibility"] != "compatible":
            refused[lid] = "profile"
        elif any(link["costs"][k] > profile["max_link"][k] for k in COSTS):
            refused[lid] = "threshold"
        else:
            graph[source].append((target, lid, tuple(link["costs"][k] for k in priority)))

    def path(source, target):
        zero = (0,) * len(COSTS)
        best = {source: (zero, ())}
        heap = [(zero, (), source)]
        while heap:
            values, signature, at = heapq.heappop(heap)
            if (values, signature) != best[at]:
                continue
            if at == target:
                return {"links": list(signature), "costs": dict(zip(priority, values))}
            for nxt, lid, weight in graph[at]:
                candidate = (tuple(a+b for a,b in zip(values, weight)), signature+(lid,))
                if nxt not in best or candidate < best[nxt]:
                    best[nxt] = candidate
                    heapq.heappush(heap, (*candidate, nxt))
        return None

    there, back = path(origin, destination), path(destination, origin)
    return {"version": 1, "origin": origin, "destination": destination, "profile": profile["id"],
            "priority": priority.copy(), "max_link": dict(profile["max_link"]),
            "status": "round-trip-candidate" if there is not None and back is not None else "no-round-trip",
            "outbound": there, "return": back, "refused": dict(sorted(refused.items()))}


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result)
        result[key] = value
    return result


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES)
        print(json.dumps(plan(json.loads(raw.decode("utf-8"), object_pairs_hook=pairs)), sort_keys=True))
    except (ValueError, RecursionError):
        print("invalid network input", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

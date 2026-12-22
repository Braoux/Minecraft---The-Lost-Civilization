"""Compile a private author catalog to CampaignFacts.Catalog canonical bytes."""
import json
import re
import struct
import sys

MAX_BYTES = 131_072
MAX_NODES = 64
NAME = re.compile(r"[a-z][a-z0-9-]{0,30}\Z")
MAGIC = "TLC-CAMPAIGN-CATALOG-1"


class CatalogError(ValueError):
    """Fixed diagnostic only; author data must not be echoed."""


def need(ok):
    if not ok:
        raise CatalogError("invalid campaign catalog")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result)
        result[key] = value
    return result


def no_constant(_):
    raise CatalogError("invalid campaign catalog")


def shape(value, keys):
    need(type(value) is dict and value.keys() == set(keys))


def number(value, lower, upper):
    need(type(value) is int and lower <= value <= upper)
    return value


def name(value, prefix):
    need(type(value) is str and value.startswith(prefix) and NAME.fullmatch(value[len(prefix):]))
    return value


def sequence(value, lower, upper):
    need(type(value) is list and lower <= len(value) <= upper)
    return value


def names(value, prefix, lower, upper):
    selected = tuple(name(item, prefix) for item in sequence(value, lower, upper))
    need(len(set(selected)) == len(selected))
    return tuple(sorted(selected))


def compile_catalog(raw):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES)
    try:
        doc = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=no_constant)
    except (ValueError, RecursionError):
        raise CatalogError("invalid campaign catalog") from None
    shape(doc, ("schema", "revision", "witness_facts", "effect_keys", "rules"))
    number(doc["schema"], 1, 1)
    revision = number(doc["revision"], 1, 2_147_483_647)
    witnesses = names(doc["witness_facts"], "fact-", 0, MAX_NODES)
    effect_keys = names(doc["effect_keys"], "effect-", 0, MAX_NODES)
    universe = set(witnesses)
    rules = {}
    for item in sequence(doc["rules"], 1, MAX_NODES):
        shape(item, ("event", "effect", "occurrences", "any_of", "grants"))
        event = name(item["event"], "event-")
        effect = name(item["effect"], "effect-")
        need(event not in rules and effect in effect_keys)
        occurrences = number(item["occurrences"], 1, 16)
        routes = [names(route, "fact-", 0, 8) for route in sequence(item["any_of"], 1, 8)]
        need(len(set(routes)) == len(routes))
        routes.sort(key=" ".join)
        grants = names(item["grants"], "fact-", 1, 8)
        need(universe.isdisjoint(grants))
        universe.update(grants)
        rules[event] = (effect, occurrences, routes, grants)
    need(len(universe) + len(rules) <= MAX_NODES)
    dependencies = {}
    for event, (_, _, routes, grants) in rules.items():
        required = {fact for route in routes for fact in route}
        need(required <= universe)
        dependencies[event] = (required, grants)
    # This is runtime catalog well-formedness, not editorial graph coverage/reachability QA.
    # Every declared route must be acyclic even when another route could already succeed.
    seen = set(witnesses)
    unresolved = set(rules)
    while unresolved:
        ready = {event for event in unresolved if dependencies[event][0] <= seen}
        need(ready)
        for event in ready:
            seen.update(dependencies[event][1])
        unresolved.difference_update(ready)

    output = bytearray()

    def integer(value):
        output.extend(struct.pack(">i", value))

    def utf(value):
        # Restricted ASCII has exactly the same bytes in Java's modified-UTF framing.
        token = value.encode("ascii")
        output.extend(struct.pack(">H", len(token)))
        output.extend(token)

    def tokens(values):
        integer(len(values))
        for value in values:
            utf(value)

    utf(MAGIC)
    integer(revision)
    tokens(witnesses)
    tokens(effect_keys)
    integer(len(rules))
    for event, (effect, occurrences, routes, grants) in sorted(rules.items()):
        utf(event)
        utf(effect)
        integer(occurrences)
        integer(len(routes))
        for route in routes:
            tokens(route)
        tokens(grants)
    need(len(output) <= MAX_BYTES)
    return bytes(output)


def main():
    if len(sys.argv) != 1:
        print("usage: python3 tools/compile-campaign-catalog.py < author.json > catalog.bin", file=sys.stderr)
        return 2
    try:
        compiled = compile_catalog(sys.stdin.buffer.read(MAX_BYTES + 1))
    except CatalogError as error:
        print(str(error), file=sys.stderr)
        return 2
    sys.stdout.buffer.write(compiled)
    return 0


if __name__ == "__main__":
    sys.exit(main())

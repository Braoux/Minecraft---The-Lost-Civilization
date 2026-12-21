"""Plan compatibility for synthetic extension manifests; no world I/O."""
import json
import re
import sys

MAX_BYTES = 16384
RELEASE = re.compile(r"release-[a-z][a-z0-9-]{0,20}\Z")
EXTENSION = re.compile(r"ext-[a-z][a-z0-9-]{0,20}\Z")
KEY = re.compile(r"key-[a-z][a-z0-9-]{0,20}\Z")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def shape(obj, fields):
    return type(obj) is dict and obj.keys() == fields


def valid_id(value, pattern):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def version(value):
    return type(value) is int and 1 <= value <= 10000


def compatible_range(bounds, actual):
    return (shape(bounds, {"min", "max"}) and version(bounds["min"]) and version(bounds["max"])
            and bounds["min"] <= actual <= bounds["max"])


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate-field")
        result[key] = value
    return result


def registry(release, save_version):
    require(shape(release, {"id", "core", "save_range", "extensions"})
            and valid_id(release["id"], RELEASE) and version(release["core"]), "release")
    require(compatible_range(release["save_range"], save_version), "save-range")
    items = release["extensions"]
    require(type(items) is list and len(items) <= 16, "extensions")
    modules, owners = {}, {}
    for item in items:
        require(shape(item, {"id", "version", "core_range", "save_range", "keys", "requires"}), "extension")
        name, keys = item["id"], item["keys"]
        require(valid_id(name, EXTENSION) and name not in modules and version(item["version"]), "extension-id-version")
        require(compatible_range(item["core_range"], release["core"]), "extension-core-range")
        require(compatible_range(item["save_range"], save_version), "extension-save-range")
        require(type(keys) is list and len(keys) <= 32, "keys")
        for key in keys:
            require(valid_id(key, KEY) and key not in owners, "registry-key")
            owners[key] = name
        requires = item["requires"]
        require(type(requires) is dict and len(requires) <= 16
                and all(valid_id(dep, EXTENSION) for dep in requires), "dependencies")
        modules[name] = item
    for item in modules.values():
        for dep, bounds in item["requires"].items():
            require(dep in modules, "dependency-missing")
            require(compatible_range(bounds, modules[dep]["version"]), "dependency-range")
    ready = set()
    while len(ready) < len(modules):
        more = {name for name, item in modules.items()
                if name not in ready and item["requires"].keys() <= ready}
        require(more, "dependency-cycle")
        ready |= more
    return modules, owners


def plan(request):
    require(shape(request, {"schema", "save", "from", "to"}) and
            type(request["schema"]) is int and request["schema"] == 1, "schema")
    save = request["save"]
    require(shape(save, {"id", "version"}) and save["id"] == "save-fixture-v1"
            and version(save["version"]), "save-id-version")
    source, target = request["from"], request["to"]
    old, old_keys = registry(source, save["version"])
    new, new_keys = registry(target, save["version"])
    require(target["core"] >= source["core"], "core-downgrade")
    require(old.keys() <= new.keys(), "extension-removed")
    require(all(new[name]["version"] >= item["version"] for name, item in old.items()), "extension-downgrade")
    require(all(new_keys.get(key) == owner for key, owner in old_keys.items()), "registry-key-removed-or-moved")
    return {"schema": 1, "status": "synthetic-plan-only", "save": save["id"],
            "from": source["id"], "to": target["id"],
            "added_extensions": sorted(new.keys() - old.keys()),
            "added_keys": sorted(new_keys.keys() - old_keys.keys()),
            "retained_keys": sorted(old_keys),
            "recovery": "Require verified backup and disposable copy before any separately approved world experiment.",
            "world_modified": False}


def main():
    if len(sys.argv) != 1:
        print("usage: python3 tools/extension-compatibility.py < manifests.json", file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, "input-limit")
        output = plan(json.loads(raw, object_pairs_hook=unique_object))
    except (ValueError, RecursionError) as error:
        reason = "invalid-json" if isinstance(error, (json.JSONDecodeError, UnicodeError, RecursionError)) else str(error)
        print("incompatible synthetic input: " + reason, file=sys.stderr)
        return 2
    print(json.dumps(output, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

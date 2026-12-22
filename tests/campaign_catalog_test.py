"""Synthetic-only source compiler and canonical cross-language golden."""
import copy
import hashlib
import json
from pathlib import Path
import runpy

PIN = "08ef5d83b583338b437f399cae094292e50e186d7931b41cd5c32a7b8296dc82"


def exercise(compile_catalog, fixture_source, golden):
    checks = 0

    def check(value):
        nonlocal checks
        assert value, f"case {checks + 1}"
        checks += 1

    def reject(raw):
        try:
            compile_catalog(raw)
        except ValueError as exc:
            check(str(exc) == "invalid campaign catalog")
        else:
            raise AssertionError(f"accepted malformed case {checks + 1}")

    def document(change):
        changed = copy.deepcopy(source)
        change(changed)
        return json.dumps(changed, ensure_ascii=False).encode("utf-8")

    source = json.loads(fixture_source)
    check(compile_catalog(fixture_source) == golden)
    check(hashlib.sha256(golden).hexdigest() == PIN)
    permuted = copy.deepcopy(source)
    permuted["rules"].reverse()
    permuted["witness_facts"].reverse()
    permuted["effect_keys"].reverse()
    for rule in permuted["rules"]:
        for route in rule["any_of"]:
            route.reverse()
        rule["any_of"].reverse()
    check(compile_catalog(json.dumps(permuted).encode()) == golden)
    reject(b'{"schema":1,"schema":1}')
    duplicate_nested = fixture_source.replace(b'"occurrences": 2', b'"occurrences": 2,"occurrences":2', 1)
    check(duplicate_nested != fixture_source)
    reject(duplicate_nested)
    reject(fixture_source + b'{}')
    reject(b'\xef\xbb\xbf' + fixture_source)
    reject(b'\xff')
    reject(b' ' * 131_073)
    reject(b'[' * 5000 + b'0' + b']' * 5000)
    reject(fixture_source.replace(b'"revision": 7', b'"revision": NaN', 1))
    reject(document(lambda d: d.update(revision=True)))
    reject(document(lambda d: d.update(revision=2_147_483_648)))
    reject(document(lambda d: d.update(schema=2)))
    reject(document(lambda d: d.update(script="never")))
    reject(document(lambda d: d["rules"][0].update(command="never")))
    reject(document(lambda d: d["rules"][0].update(effect="effect-unknown")))
    reject(document(lambda d: d["effect_keys"].append(d["effect_keys"][0])))
    reject(document(lambda d: d["rules"].append(d["rules"][0])))
    reject(document(lambda d: d["rules"][0].update(occurrences=17)))
    reject(document(lambda d: d["rules"][0].update(any_of=[["fact-unknown"]])))
    reject(document(lambda d: d["rules"][0].update(any_of=[["fact-stamped", "fact-stamped"]])))
    reject(document(lambda d: d["rules"][0].update(any_of=[["fact-a", "fact-b"], ["fact-b", "fact-a"]])))
    reject(document(lambda d: d["rules"][0].update(any_of=[["fact-stamped"], []] * 5)))
    reject(document(lambda d: d["rules"][0].update(any_of=[["fact-stamped", "!fact-a"]])))
    reject(document(lambda d: d["rules"][0].update(grants=["fact-a"])))
    reject(document(lambda d: d["witness_facts"].append("fact-é")))
    reject(document(lambda d: d["rules"][1]["any_of"].append(["fact-sorted"])))  # hidden cycle despite alternate
    return checks


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    fixture = root / "tests" / "fixtures" / "campaign-catalog-synthetic"
    compile_catalog = runpy.run_path(str(root / "tools" / "compile-campaign-catalog.py"))["compile_catalog"]
    print("campaign catalog Python PASS", exercise(
        compile_catalog, fixture.with_suffix(".json").read_bytes(),
        bytes.fromhex(fixture.with_suffix(".bin.hex").read_text("ascii"))))

"""Validate a normalized qualification report supplied as JSON on stdin."""
import json
import re
import sys

LEVELS = {
    "offline": {"artifact"},
    "synthetic": {"simulation"},
    "real-server": {"server-log", "world-state"},
    "real-client": {"client-observation"},
    "hardware": {"hardware-measurement"},
}
RESULTS = ("pass", "fail", "not_run", "partial")
TOKEN = re.compile(r"[A-Za-z0-9._:/-]{1,120}\Z")
SHA = re.compile(r"[a-f0-9]{40}\Z")
DIGEST = re.compile(r"sha256:[a-f0-9]{64}\Z")


def token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


def require(condition, label):
    if not condition:
        raise ValueError(label)


def validate(report):
    require(type(report) is dict and set(report) == {
        "schema", "revision", "artifact", "profile", "scenario", "level",
        "result", "limits", "observations"
    }, "report shape")
    require(type(report["schema"]) is int and report["schema"] == 1, "schema")
    require(isinstance(report["revision"], str) and SHA.fullmatch(report["revision"]), "revision")
    require(all(token(report[k]) for k in ("artifact", "profile", "scenario")), "artifact/profile/scenario")
    level, result = report["level"], report["result"]
    require(isinstance(level, str) and level in LEVELS and result in RESULTS, "level/result")
    limits, observations = report["limits"], report["observations"]
    require(isinstance(limits, list) and all(token(x) for x in limits), "limits")
    require(isinstance(observations, list), "observations")
    require((result == "not_run") == (not observations), "observation required only for asserted result")
    require(result == "pass" or limits, "limits required")
    if result != "not_run":
        require(DIGEST.fullmatch(report["artifact"]), "observed artifact requires SHA-256")
    kinds, outcomes, seen = set(), set(), set()
    for obs in observations:
        required = {"id", "kind", "outcome", "source"}
        require(type(obs) is dict and set(obs) in (required, required | {"control"}), "observation shape")
        kind = obs["kind"]
        require(isinstance(kind, str) and kind in LEVELS[level], "observation exceeds source level")
        require(obs["outcome"] in ("pass", "fail"), "observation outcome")
        require(token(obs["id"]) and token(obs["source"]) and obs["id"] not in seen, "observation id/source")
        if kind in ("world-state", "hardware-measurement"):
            require(token(obs.get("control")), "world/hardware observation requires control")
        else:
            require("control" not in obs, "unexpected control")
        seen.add(obs["id"])
        kinds.add(kind)
        outcomes.add(obs["outcome"])
    if result == "pass":
        require(outcomes == {"pass"}, "pass requires only passing observations")
    if result == "fail":
        require("fail" in outcomes, "fail requires a failed observation")
    require(report["scenario"] != "LAB-03" or result != "pass",
            "aggregate LAB-03 requires multiple evidence levels")
    if report["scenario"] == "LAB-03-SERVER" and result == "pass":
        require(level == "real-server" and "world-state" in kinds, "LAB-03 pass requires observed real world state")
        require({"powered-motion", "restart-persistence"} <= seen, "LAB-03 needs motion and persistence observations")
        require(all(o["kind"] == "world-state" for o in observations
                    if o["id"] in {"powered-motion", "restart-persistence"}), "LAB-03 log is not world state")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def main():
    if len(sys.argv) != 1:
        print("usage: python3 tools/qualification-report.py < report.json", file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.buffer.read(64 * 1024 + 1)
        require(len(raw) <= 64 * 1024, "report too large")
        validate(json.loads(raw, object_pairs_hook=unique_object))
    except (ValueError, UnicodeError, RecursionError):
        print("invalid qualification report", file=sys.stderr)
        return 2
    print("valid format; observations and approvals not independently verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())

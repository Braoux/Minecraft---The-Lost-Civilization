"""Read one bounded, inert QA plan request from stdin. Never executes a run."""
import json
import re
import sys
from datetime import datetime, timedelta, timezone

REPO = "Braoux/Minecraft---The-Lost-Civilization"
SUITES = {"core-rig", "core-restart", "core-archive-restore", "gametest-baseline"}
KEYS = {"suite", "repository", "ref", "base_commit", "runtime_digest", "deadline"}


def matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def clean_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def plan(request, now):
    if type(request) is not dict or set(request) != KEYS:
        raise ValueError("scope is missing or contains unsupported fields")
    if request["repository"] != REPO or not isinstance(request["suite"], str) or request["suite"] not in SUITES:
        raise ValueError("repository/suite outside scope")
    if not matches(r"qa/[a-z][a-z0-9]*(?:-[a-z0-9]+)*-[a-f0-9]{32}", request["ref"]) or len(request["ref"]) > 96:
        raise ValueError("isolated run ref with unique nonce required")
    if not matches(r"[a-f0-9]{40}", request["base_commit"]):
        raise ValueError("exact commit required")
    if not matches(r"sha256:[a-f0-9]{64}", request["runtime_digest"]):
        raise ValueError("exact runtime SHA-256 required")
    if not matches(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", request["deadline"]):
        raise ValueError("UTC deadline required")
    deadline = datetime.strptime(request["deadline"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    if not now < deadline or deadline - now > timedelta(hours=24):
        raise ValueError("deadline must be within next 24 hours")
    return {
        "type": "qa-plan/v1", "request": request,
        "constraints": {"runs": 1, "runner": "github-hosted-ubuntu",
                        "forks": False, "pull_request_trigger": False, "self_hosted": False,
                        "permanent_credentials": False, "public_ports": False,
                        "repository_permission": "contents:read"},
        "execution": "not-started", "authorization": "not-verified", "eula": "not-granted",
        "next_check": "Confirm authorized reviewer, EULA scope if applicable, canonical repo, unused ref, base commit, runtime digest and deadline before any separately approved run.",
    }


def main():
    if len(sys.argv) != 1:
        print("usage: python3 tools/qa-run-plan.py < request.json", file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.buffer.read(8193)
        if len(raw) > 8192:
            raise ValueError("request too large")
        request = json.loads(raw, object_pairs_hook=clean_object)
        output = plan(request, datetime.now(timezone.utc))
    except (ValueError, RecursionError, OverflowError):
        print("invalid QA plan request", file=sys.stderr)
        return 2
    print(json.dumps(output, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

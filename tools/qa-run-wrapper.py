"""Render a review-only one-shot push gate from a canonical qa-plan/v1 envelope.

Writes JSON to stdout. Never writes a workflow to the repo, accepts an EULA,
contacts GitHub, starts Docker, or runs the candidate.
"""
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
import re
import sys
import textwrap

SPEC = importlib.util.spec_from_file_location("qa_run_plan", Path(__file__).with_name("qa-run-plan.py"))
PLAN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PLAN)

WORKFLOW_PATH = ".github/workflows/qa-once-generated.yml"
RUNTIME_PATH = "qa-once-runtime.sh"
MAX_ENVELOPE = 16384
CHECKOUT = "08eba0b27e820071cde6df949e0beb9ba4906955"


def runtime_gate(request):
    expected = json.dumps({
        "repo": request["repository"],
        "ref": "refs/heads/" + request["ref"],
        "base": request["base_commit"],
        "deadline": request["deadline"],
    }, sort_keys=True)
    return "EXPECTED = json.loads(" + repr(expected) + ")\n" + '''
def accepted(env, payload, now):
    if (env.get("GITHUB_ACTIONS"), env.get("GITHUB_EVENT_NAME"), env.get("GITHUB_REPOSITORY"),
        env.get("GITHUB_REF"), env.get("GITHUB_ACTOR"), env.get("GITHUB_TRIGGERING_ACTOR"),
        env.get("GITHUB_REPOSITORY_OWNER"), env.get("GITHUB_RUN_ATTEMPT"),
        env.get("RUNNER_ENVIRONMENT"), env.get("RUNNER_OS")) != (
        "true", "push", EXPECTED["repo"], EXPECTED["ref"], "Braoux", "Braoux", "Braoux",
        "1", "github-hosted", "Linux"):
        return False
    cutoff = datetime.strptime(EXPECTED["deadline"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    if not now < cutoff or type(payload) is not dict:
        return False
    if any(payload.get(k) is not False for k in ("created", "deleted", "forced")):
        return False
    repo, sender = payload.get("repository"), payload.get("sender")
    if type(repo) is not dict or type(sender) is not dict:
        return False
    head = env.get("GITHUB_SHA", "")
    return bool(re.fullmatch(r"[a-f0-9]{40}", head)) and head != EXPECTED["base"] and (
        payload.get("ref"), payload.get("before"), payload.get("after"),
        repo.get("full_name"), sender.get("login")
    ) == (EXPECTED["ref"], EXPECTED["base"], head, EXPECTED["repo"], "Braoux")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate event key")
        result[key] = value
    return result


try:
    with Path(os.environ["GITHUB_EVENT_PATH"]).open("rb") as event:
        raw = event.read(1048577)
    if len(raw) > 1048576 or not accepted(os.environ, json.loads(raw, object_pairs_hook=unique), datetime.now(timezone.utc)):
        raise ValueError("event outside scope")
except (KeyError, OSError, ValueError, RecursionError):
    print("Refused hosted QA event before checkout.", file=sys.stderr)
    sys.exit(2)
print("One-shot event gate verified; candidate remains unexecuted.")
'''


def render(envelope, now):
    if type(envelope) is not dict or type(envelope.get("request")) is not dict:
        raise ValueError("canonical plan required")
    request = envelope["request"]
    canonical = PLAN.plan(request, now)
    if json.dumps(envelope, sort_keys=True, allow_nan=False) != json.dumps(canonical, sort_keys=True):
        raise ValueError("only a canonical inert plan can be rendered")
    suite = request["suite"]
    if not re.fullmatch(r"qa/" + re.escape(suite) + r"-[a-f0-9]{32}", request["ref"]):
        raise ValueError("ref must be bound to the exact selected suite")

    py = '''import json, os, re, sys
from datetime import datetime, timezone
from pathlib import Path
''' + runtime_gate(request)
    gate = textwrap.indent(py.rstrip(), "          ")
    guard = f"""expected_base='{request["base_commit"]}'
expected_runtime='{request["runtime_digest"].removeprefix("sha256:")}'
expected_delta="$(printf 'A\\t%s\\n' '{WORKFLOW_PATH}' '{RUNTIME_PATH}')"
[[ "$(git rev-list --parents -n1 HEAD)" == "${{GITHUB_SHA:?}} $expected_base" ]]
[[ "$(git diff --name-status "$expected_base" HEAD)" == "$expected_delta" ]]
[[ -f '{RUNTIME_PATH}' && ! -L '{RUNTIME_PATH}' ]]
[[ "$(date -u +%Y-%m-%dT%H:%M:%SZ)" < '{request["deadline"]}' ]]
read -r digest _ < <(sha256sum -- '{RUNTIME_PATH}')
[[ "$digest" == "$expected_runtime" ]]
echo 'Reviewed runtime bytes verified. No game, installer, or runtime executed.'
"""
    workflow = f"""name: One-shot QA gate only ({suite})
on:
  push:
    branches:
      - {request["ref"]}
permissions:
  contents: read
concurrency:
  group: {request["ref"]}
  cancel-in-progress: false
jobs:
  verify-candidate:
    runs-on: ubuntu-24.04
    timeout-minutes: 3
    steps:
      - name: Validate exact one-shot event before checkout
        shell: bash
        run: |
          python3 - <<'PY'
{gate}
          PY
      - uses: actions/checkout@{CHECKOUT}
        with:
          ref: ${{{{ github.sha }}}}
          persist-credentials: false
          fetch-depth: 2
      - name: Verify the exact candidate without executing it
        shell: bash
        run: |
{textwrap.indent(guard.rstrip(), "          ")}
"""
    return {
        "type": "qa-push-gate/v1",
        "suite": suite,
        "workflow_path": WORKFLOW_PATH,
        "runtime_path": RUNTIME_PATH,
        "workflow": workflow,
        "execution": "not-started",
        "authorization": "not-verified",
        "eula": "not-granted",
        "runtime_invocation_included": False,
    }


def main():
    if len(sys.argv) != 1:
        print("usage: python3 tools/qa-run-wrapper.py < qa-plan.json", file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.buffer.read(MAX_ENVELOPE + 1)
        if len(raw) > MAX_ENVELOPE:
            raise ValueError("envelope too large")
        envelope = json.loads(raw, object_pairs_hook=PLAN.clean_object)
        output = render(envelope, datetime.now(timezone.utc))
    except (ValueError, RecursionError, OverflowError):
        print("invalid or out-of-scope inert QA envelope", file=sys.stderr)
        return 2
    print(json.dumps(output, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

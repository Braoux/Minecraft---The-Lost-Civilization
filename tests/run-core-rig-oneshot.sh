#!/usr/bin/env bash
# Dedicated, audited one-shot continuation after the workflow's event gate.
set -euo pipefail
export LC_ALL=C
expected_base='ac32c33779b4bf2bae173f992a0ae62ebe62a6ac'
expected_ref='refs/heads/qa/core-rig-one-shot-20261221b'
expected_script='2a6c283497c9846c4dc7aaa5c9f67ca659a4eb73ecce815c863cb053e545523d'
trusted='tests/boot-core-headless-manual.sh'
if [[ "${GITHUB_ACTIONS:-}" != true || "${GITHUB_EVENT_NAME:-}" != push ||
      "${GITHUB_REPOSITORY:-}" != 'Braoux/Minecraft---The-Lost-Civilization' || "${GITHUB_REF:-}" != "$expected_ref" ||
      "${GITHUB_ACTOR:-}" != Braoux || "${GITHUB_TRIGGERING_ACTOR:-}" != Braoux ||
      "${GITHUB_REPOSITORY_OWNER:-}" != Braoux || "${GITHUB_RUN_ATTEMPT:-}" != 1 ||
      "${RUNNER_ENVIRONMENT:-}" != github-hosted || "${RUNNER_OS:-}" != Linux ]]; then
  echo 'Refused unexpected QA execution context before Docker.' >&2
  exit 2
fi
root="$(git rev-parse --show-toplevel)"
cd "$root"
read -r actual_script _ < <(sha256sum -- "$trusted")
[[ "$actual_script" == "$expected_script" ]]
[[ "$(git rev-list --parents -n1 HEAD)" == "${GITHUB_SHA:?} $expected_base" ]]
expected_delta="$(printf 'A\t%s\n' '.github/workflows/core-rig-oneshot.yml' 'tests/run-core-rig-oneshot.sh'; printf 'M\t%s\n' 'tests/test_headless_rig_evidence.py' 'tests/verify-headless-rig-evidence.py')"
[[ "$(git diff --name-status "$expected_base" HEAD)" == "$expected_delta" ]]
# This push-gated wrapper does not spoof or modify the manual workflow's consent context.
# Only execute the unchanged runtime body, after checking the exact source SHA-256.
mode=rig root="$root" bash -euo pipefail < <(awk '
  /^root="\$\(cd --/ { found = 1; next }
  found
  END { if (!found) exit 2 }
' "$trusted")

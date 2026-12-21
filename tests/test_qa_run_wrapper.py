import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess
import sys
import unittest

TOOL = Path(__file__).resolve().parents[1] / "tools" / "qa-run-wrapper.py"
spec = importlib.util.spec_from_file_location("qa_wrapper", TOOL)
wrapper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wrapper)


class WrapperTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)
        self.request = {
            "suite": "core-rig",
            "repository": "Braoux/Minecraft---The-Lost-Civilization",
            "ref": "qa/core-rig-" + "7a" * 16,
            "base_commit": "a" * 40,
            "runtime_digest": "sha256:" + "d" * 64,
            "deadline": "2026-12-21T13:00:00Z",
        }

    def envelope(self):
        return wrapper.PLAN.plan(self.request, self.now)

    def test_every_suite_individually_renders_only_its_exact_push_ref(self):
        for suite in sorted(wrapper.PLAN.SUITES):
            with self.subTest(suite=suite):
                self.request.update(suite=suite, ref=f"qa/{suite}-" + "7a" * 16)
                candidate = wrapper.render(self.envelope(), self.now)
                self.assertEqual(candidate, wrapper.render(self.envelope(), self.now))
                self.assertEqual(candidate["suite"], suite)
                self.assertEqual(candidate["eula"], "not-granted")
                self.assertEqual(candidate["authorization"], "not-verified")
                self.assertEqual(candidate["execution"], "not-started")
                self.assertFalse(candidate["runtime_invocation_included"])
                workflow = candidate["workflow"]
                self.assertIn(f"      - {self.request['ref']}\n", workflow)
                self.assertEqual(workflow.count("    branches:"), 1)
                self.assertIn("  contents: read", workflow)
                self.assertIn("persist-credentials: false", workflow)
                self.assertIn("ref: ${{ github.sha }}", workflow)
                for forbidden in ("pull_request:", "schedule:", "workflow_dispatch:", "workflow_call:",
                                  "self-hosted", "docker ", "EULA=TRUE", "bash qa-once-runtime.sh"):
                    self.assertNotIn(forbidden, workflow)
                self.assertIn("sha256sum -- 'qa-once-runtime.sh'", workflow)

    def test_ref_for_other_suite_and_claimed_authority_refused(self):
        valid = self.envelope()
        self.request["ref"] = "qa/core-restart-" + "7a" * 16
        with self.assertRaises(ValueError):
            wrapper.render(self.envelope(), self.now)
        for key in ("authorization", "eula", "execution"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                wrapper.render({**valid, key: "granted"}, self.now)

    def test_transport_comparison_preserves_json_bool_vs_int(self):
        plan = self.envelope()
        for key, impostor in (("runs", True), ("forks", 0), ("public_ports", 0)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                wrapper.render({**plan, "constraints": {**plan["constraints"], key: impostor}}, self.now)

    def test_generated_event_gate_accepts_exact_webhook_and_denies_deviations(self):
        wf = wrapper.render(self.envelope(), self.now)["workflow"]
        code = wf.split("          python3 - <<'PY'\n", 1)[1].split("\n          PY", 1)[0]
        code = "\n".join(line[10:] for line in code.splitlines()).split("\ntry:\n", 1)[0]
        scope = {}
        exec(code, scope)
        env = dict(GITHUB_ACTIONS="true", GITHUB_EVENT_NAME="push",
                   GITHUB_REPOSITORY=self.request["repository"], GITHUB_REPOSITORY_OWNER="Braoux",
                   GITHUB_REF="refs/heads/" + self.request["ref"], GITHUB_ACTOR="Braoux",
                   GITHUB_TRIGGERING_ACTOR="Braoux", GITHUB_RUN_ATTEMPT="1",
                   RUNNER_ENVIRONMENT="github-hosted", RUNNER_OS="Linux", GITHUB_SHA="b" * 40)
        event = dict(ref=env["GITHUB_REF"], before=self.request["base_commit"], after=env["GITHUB_SHA"],
                     created=False, deleted=False, forced=False,
                     repository={"full_name": self.request["repository"]}, sender={"login": "Braoux"})
        accepted = scope["accepted"]
        self.assertTrue(accepted(env, event, self.now))
        for key, value in (("GITHUB_ACTOR", "braoux"), ("GITHUB_TRIGGERING_ACTOR", "other"),
                           ("GITHUB_RUN_ATTEMPT", "2"), ("GITHUB_EVENT_NAME", "pull_request"),
                           ("GITHUB_REPOSITORY", "a/fork"), ("GITHUB_REF", "refs/heads/main"),
                           ("GITHUB_SHA", "latest"), ("RUNNER_ENVIRONMENT", "self-hosted")):
            with self.subTest(env=key):
                self.assertFalse(accepted({**env, key: value}, event, self.now))
        for key, value in (("before", "c" * 40), ("after", "d" * 40), ("forced", True),
                           ("created", True), ("deleted", True), ("forced", 0),
                           ("sender", {"login": "other"}), ("repository", None)):
            with self.subTest(event=key):
                self.assertFalse(accepted(env, {**event, key: value}, self.now))
        self.assertFalse(accepted(env, event, self.now + timedelta(hours=1)))

    def test_cli_returns_inert_json_and_rejects_malformed_input(self):
        current = datetime.now(timezone.utc)
        self.request["deadline"] = (current + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        plan = wrapper.PLAN.plan(self.request, current)
        invoke = lambda text: subprocess.run([sys.executable, "-B", str(TOOL)], input=text,
                                            capture_output=True, encoding="utf-8", timeout=10)
        good = invoke(json.dumps(plan))
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertFalse(json.loads(good.stdout)["runtime_invocation_included"])
        for bad in (json.dumps(self.request), "{" + "x" * 20000, json.dumps({**plan, "eula": "granted"})):
            with self.subTest(bad=bad[:30]):
                result = invoke(bad)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()

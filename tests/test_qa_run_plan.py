"""Offline CLI checks: python3 -B tests/test_qa_run_plan.py."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import unittest

CLI = globals().get("CLI") or [sys.executable, "-B", str(
    Path(__file__).resolve().parents[1] / "tools/qa-run-plan.py"
)]


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.request = {
            "suite": "core-rig", "repository": "Braoux/Minecraft---The-Lost-Civilization",
            "ref": "qa/core-rig-" + "7a" * 16, "base_commit": "a" * 40,
            "runtime_digest": "sha256:" + "b" * 64,
            "deadline": (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

    def invoke(self, payload):
        return subprocess.run(CLI, input=json.dumps(payload), text=True, capture_output=True, timeout=5)

    def test_exact_input_creates_plan_only(self):
        for suite in ("core-rig", "core-restart", "core-archive-restore", "gametest-baseline"):
            request = {**self.request, "suite": suite}
            result = self.invoke(request)
            self.assertEqual(result.returncode, 0)
            output = json.loads(result.stdout)
            self.assertEqual(output["request"], request)
            self.assertEqual(output["execution"], "not-started")
            self.assertEqual(output["authorization"], "not-verified")
            self.assertEqual(output["eula"], "not-granted")
            self.assertIn("unused ref", output["next_check"])
            self.assertEqual(output["constraints"], {
                "runs": 1, "runner": "github-hosted-ubuntu", "forks": False,
                "pull_request_trigger": False, "self_hosted": False,
                "permanent_credentials": False, "public_ports": False,
                "repository_permission": "contents:read",
            })

    def test_absent_or_unauthorized_scope_is_rejected(self):
        for overrides in ({"repository": "fork/project"}, {"ref": "main"}, {"ref": "qa/reusable"},
                          {"suite": "arbitrary"}, {"base_commit": "main"}, {"runtime_digest": "latest"},
                          {"deadline": "2000-01-01T00:00:00Z"}, {"self_hosted": True},
                          {"pull_request_trigger": True}, {"forks": True}, {"public_ports": True},
                          {"permanent_credentials": True}, {"eula": True}):
            self.assertEqual(self.invoke({**self.request, **overrides}).returncode, 2, overrides)
        for incomplete in ({}, []):
            self.assertEqual(self.invoke(incomplete).returncode, 2)


if __name__ == "__main__":
    unittest.main()

"""Offline CLI contract checks: python3 -B tests/test_qualification_report.py."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = globals().get("CLI") or [sys.executable, "-B", str(ROOT / "tools/qualification-report.py")]
SAMPLE = globals().get("SAMPLE") or json.loads(
    (ROOT / "tests/qualification-report.lab03.pending.json").read_text(encoding="utf-8")
)


class ContractTests(unittest.TestCase):
    def assert_status(self, report, expected):
        result = subprocess.run(CLI, input=json.dumps(report), capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, expected, result.stderr)
        if expected == 0:
            self.assertIn("not independently verified", result.stdout)

    def test_pending_sample(self):
        self.assertEqual(SAMPLE["result"], "not_run")
        self.assert_status(SAMPLE, 0)
        self.assert_status({**SAMPLE, "result": "pass"}, 2)

    def test_log_cannot_qualify_world_state(self):
        report = {**SAMPLE, "result": "pass", "artifact": "sha256:" + "a" * 64, "observations": [
            {"id": step, "kind": "server-log", "outcome": "pass", "source": "fixture:log"}
            for step in ("powered-motion", "restart-persistence")
        ]}
        self.assert_status(report, 2)
        for observation in report["observations"]:
            observation.update(kind="world-state", source="fixture:world", control="fixture:control")
        self.assert_status(report, 2)  # A single level cannot establish aggregate LAB-03.
        report["scenario"] = "LAB-03-SERVER"
        self.assert_status(report, 0)  # Shape only; no such run occurred.
        alternative = copy.deepcopy(report)
        del alternative["observations"][0]["control"]
        self.assert_status(alternative, 2)
        self.assert_status({**report, "level": "synthetic"}, 2)

    def test_unrelated_fields_not_accepted(self):
        self.assert_status({**SAMPLE, "approved": True}, 2)
        self.assert_status({**SAMPLE, "revision": "main"}, 2)


if __name__ == "__main__":
    unittest.main()

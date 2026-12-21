"""Offline synthetic compatibility contract tests."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

CLI = globals().get("CLI") or [sys.executable, "-B", str(
    Path(__file__).resolve().parents[1] / "tools/extension-compatibility.py"
)]


def bounds(lower=1, upper=2):
    return {"min": lower, "max": upper}


def ext(name, key, revision=2, requires=None):
    return {"id": name, "version": revision, "core_range": bounds(), "save_range": bounds(),
            "keys": [key], "requires": requires or {}}


def release(name, *extensions):
    return {"id": name, "core": 2, "save_range": bounds(), "extensions": list(extensions)}


A = ext("ext-a", "key-a")
B = ext("ext-b", "key-b", requires={"ext-a": bounds(2, 2)})
REQUEST = {"schema": 1, "save": {"id": "save-fixture-v1", "version": 1},
           "from": release("release-a", A), "to": release("release-b", A, B)}


class CompatibilityTests(unittest.TestCase):
    def invoke(self, request):
        payload = request if isinstance(request, str) else json.dumps(request)
        return subprocess.run(CLI, input=payload, text=True, capture_output=True, timeout=5)

    def test_late_extension_and_empty_baseline(self):
        for req, keys, added in (
            (REQUEST, ["key-a"], ["key-b"]),
            ({**REQUEST, "from": release("release-a"), "to": release("release-b")}, [], []),
        ):
            result = self.invoke(req)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = json.loads(result.stdout)
            self.assertEqual(output["status"], "synthetic-plan-only")
            self.assertEqual(output["retained_keys"], keys)
            self.assertEqual(output["added_keys"], added)
            self.assertFalse(output["world_modified"])

    def test_dependencies_downgrades_and_removals_fail_closed(self):
        for items, reason in [
            ([B], "dependency-missing"),
            ([{**A, "version": 1}, B], "dependency-range"),
            ([{**A, "version": 1}], "extension-downgrade"),
            ([], "extension-removed"),
            ([{**A, "keys": []}], "registry-key-removed-or-moved"),
            ([{**A, "keys": []}, {**B, "keys": ["key-a"]}], "registry-key-removed-or-moved"),
            ([{**A, "core_range": bounds(1, 1)}], "extension-core-range"),
        ]:
            result = self.invoke({**REQUEST, "to": release("release-b", *items)})
            self.assertEqual(result.returncode, 2)
            self.assertIn(reason, result.stderr)

    def test_invalid_or_uncontrolled_inputs_fail_closed(self):
        invalid = copy.deepcopy(REQUEST)
        invalid["to"]["save_range"] = bounds(2, 2)
        for payload in (invalid, {**REQUEST, "path": "uncontrolled"}, " " * 16385,
                        '{"schema":1,"schema":1}', {**REQUEST, "save": {"id": "unknown", "version": 1}}):
            self.assertEqual(self.invoke(payload).returncode, 2)


if __name__ == "__main__":
    unittest.main()

"""Offline CLI checks; fixture labels are intentionally synthetic."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

CLI = globals().get("CLI") or [sys.executable, "-B", str(
    Path(__file__).resolve().parents[1] / "tools/narrative-graph.py"
)]


def node(name, kind, at, routes, dual=False):
    return {"id": name, "kind": kind, "at": at, "routes": routes, "dual_route": dual}


GRAPH = {"schema": 1, "nodes": [
    node("fact-a", "clue", 0, [[]]),
    node("fact-b", "clue", 0, [[]]),
    node("site-a", "required", 1, [["fact-a"], ["fact-b"]], True),
    node("event-a", "required", 2, [["site-a"]]),
    node("site-b", "cross_arc", 2, [["site-a"]]),
    node("event-b", "optional", 3, [["site-b"]]),
]}


class GraphTests(unittest.TestCase):
    def invoke(self, graph):
        payload = graph if isinstance(graph, str) else json.dumps(graph)
        return subprocess.run(CLI, input=payload, text=True, capture_output=True, timeout=5)

    def test_synthetic_dual_route_and_order_independence(self):
        first = self.invoke(GRAPH)
        self.assertEqual(first.returncode, 0)
        self.assertEqual(json.loads(first.stdout), {"schema": 1, "status": "synthetic-graph-valid",
            "nodes": 6, "required": 2, "single_clue_cases": 2})
        self.assertEqual(first.stdout, self.invoke({**GRAPH, "nodes": GRAPH["nodes"][::-1]}).stdout)

    def test_rejects_cycles_temporal_and_dangling(self):
        for i, edits, reason in [
            (0, {"routes": [["fact-missing"]]}, "dangling-id"),
            (0, {"routes": [["site-a"]]}, "future-dependency"),
            (0, {"routes": [["fact-b"]]}, "cycle"),
        ]:
            current = copy.deepcopy(GRAPH)
            current["nodes"][i].update(edits)
            if reason == "cycle":
                current["nodes"][1]["routes"] = [["fact-a"]]
            result = self.invoke(current)
            self.assertEqual(result.returncode, 2)
            self.assertIn(reason, result.stderr)

    def test_rejects_one_clue_cut_and_required_extension(self):
        current = copy.deepcopy(GRAPH)
        current["nodes"][2]["routes"] = [["fact-a"], ["fact-a", "fact-b"]]
        self.assertIn("single-clue-blocks-dual", self.invoke(current).stderr)
        current = copy.deepcopy(GRAPH)
        current["nodes"][3]["routes"] = [["site-b"]]
        self.assertIn("required-unreachable", self.invoke(current).stderr)
        current = copy.deepcopy(GRAPH)
        current["nodes"][2]["routes"] = [[], ["fact-b"]]
        self.assertIn("dual-route-without-clue", self.invoke(current).stderr)

    def test_rejects_executable_conditions_duplicate_fields_and_oversize(self):
        current = copy.deepcopy(GRAPH)
        current["nodes"][0]["condition"] = "uncontrolled"
        self.assertIn("node-shape", self.invoke(current).stderr)
        self.assertIn("duplicate-field", self.invoke('{"schema":1,"schema":1,"nodes":[]}').stderr)
        self.assertIn("input-limit", self.invoke(" " * 16385).stderr)


if __name__ == "__main__":
    unittest.main()

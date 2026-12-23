import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from check_shore_routes import MAX_BYTES, check


def fixture():
    grid = [[dict(state="dry-clear", height=64) for x in range(7)] for z in range(7)]
    grid[3][3]["state"] = "wet"
    return dict(schema=1, grid=grid, min_distance=2, paths=[
        [[0, 3], [1, 3], [2, 3]], [[6, 3], [5, 3], [4, 3]]])


class ShoreTests(unittest.TestCase):
    def assert_rejects(self, mutate, reason):
        request = fixture()
        mutate(request)
        with self.assertRaisesRegex(ValueError, reason):
            check(request)

    def test_two_distinct_shortest_routes(self):
        result = check(fixture())
        self.assertEqual(result["shore_candidates"], 4)
        self.assertEqual(result["routes"], [{"observed_graph_minimum": 2, "actual_path_length": 2}] * 2)
        self.assertFalse(result["global_navigation_verified"])

    def test_minimum_and_detour_are_not_gamed(self):
        self.assert_rejects(lambda r: r.update(min_distance=0), "minimum")
        self.assert_rejects(lambda r: r.update(min_distance=3), "too-near")
        self.assert_rejects(lambda r: r["grid"][3][1].update(state="wet"), "not-dry")
        self.assert_rejects(lambda r: r["grid"][2][0].update(state="wet"), "too-near")
        request = fixture()
        request["paths"][0] = [[0, 3], [0, 2], [1, 2], [2, 2], [2, 3]]
        self.assertEqual(check(request)["routes"][0], {"observed_graph_minimum": 2, "actual_path_length": 4})
        request["grid"][2][0]["state"] = "wet"
        request["paths"][0] = [[0, 3], [0, 4], [1, 4], [2, 4], [2, 3]]
        with self.assertRaisesRegex(ValueError, "too-near"):
            check(request)

    def test_bad_path_geometry_and_overlap(self):
        self.assert_rejects(lambda r: r["grid"][3][1].update(state="blocked"), "not-dry")
        self.assert_rejects(lambda r: r["grid"][3][1].update(height=66), "path-slope")
        self.assert_rejects(lambda r: r["paths"][0].__setitem__(1, [1, 2]), "not-cardinal")
        self.assert_rejects(lambda r: r["paths"][0].insert(2, [0, 3]), "repeat-or-share")
        self.assert_rejects(lambda r: r["paths"].__setitem__(1, copy.deepcopy(r["paths"][0])), "repeat-or-share")
        self.assert_rejects(lambda r: r["paths"][1].__setitem__(slice(None),
            [[0, 4], [1, 4], [2, 4], [3, 4]]), "edge-or-shore")
        self.assert_rejects(lambda r: r["grid"][3][3].update(height=66), "no-observed-shore")

    def test_missing_unknown_and_input_limits(self):
        self.assert_rejects(lambda r: r["grid"][0].pop(), "rectangular")
        request = fixture()
        request["grid"][0][0].update(state="unknown", height=None)
        self.assertEqual(check(request)["unknown_count"], 1)
        self.assert_rejects(lambda r: r["grid"][3][1].update(state="unknown", height=None), "not-dry")
        self.assert_rejects(lambda r: r["grid"].extend(r["grid"] * 20), "grid-size")
        self.assert_rejects(lambda r: r["paths"].__setitem__(0, [[0, 3]] * 513), "path-size")
        large = fixture()
        large["grid"] = [[dict(state="dry-clear", height=64) for x in range(112)] for z in range(112)]
        large["grid"][3][3]["state"] = "wet"
        large["paths"][1] = [[x, 3] for x in range(111, 3, -1)]
        self.assertEqual(check(large)["routes"][1]["actual_path_length"], 107)
        cli = [sys.executable, "-B", str(Path(__file__).with_name("check_shore_routes.py"))]
        for payload, code in ((json.dumps(fixture()), 0), (" " * (MAX_BYTES + 1), 2),
                              ('{"schema":1,"schema":1}', 2)):
            with self.subTest(code=code):
                result = subprocess.run(cli, input=payload, text=True, capture_output=True, timeout=5)
                self.assertEqual(result.returncode, code)
                if code == 0:
                    self.assertEqual(json.loads(result.stdout)["checked_routes"], 2)


if __name__ == "__main__":
    unittest.main()

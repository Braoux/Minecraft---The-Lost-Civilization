import json
from pathlib import Path
import subprocess
import sys
import unittest

COMMAND = [sys.executable, "-B", str(Path(__file__).resolve().parents[1]
                                      / "tools" / "atlas-author-work-effort.py")]


def fixture():
    return dict(schema="tlc-author-work-effort-v1", kind="hypothesis-only",
                comparison="same-purpose-no-work-vs-optional-work", roundtrips=8,
                no_work={"outbound": [14, 18], "return": [14, 18]},
                optional_work={"outbound": [8, 10], "return": [8, 10]},
                one_time={"prepare": [15, 20], "transport": [10, 15],
                          "build": [20, 25]}, upkeep_per_roundtrip=[1, 2])


def execute(doc):
    raw = doc if type(doc) is bytes else json.dumps(doc).encode()
    return subprocess.run(COMMAND, input=raw, capture_output=True, timeout=10)


def budget(doc):
    r = execute(doc)
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    out = json.loads(r.stdout)
    assert not out["execution_authorized"] and not out["measurement"]
    return out["budget"]


class WorkEffort(unittest.TestCase):
    def test_interval_comparison_distinguishes_possible_and_all(self):
        d = fixture()
        b = budget(d)
        self.assertEqual(b["no_work_per_roundtrip"], [28, 36])
        self.assertEqual(b["optional_work_per_roundtrip_with_upkeep"], [17, 22])
        self.assertEqual(b["one_time_effort"], [45, 60])
        self.assertEqual(b["saving_per_roundtrip"], [6, 19])
        self.assertEqual(b["possible_break_even_positive_roundtrips"], 3)
        self.assertEqual(b["guaranteed_break_even_positive_roundtrips"], 10)
        self.assertEqual(b["net_saving_at_horizon"], [-12, 107])
        self.assertEqual(b["classified_at_horizon"], "INDETERMINATE_DECLARED_VALUES")
        d["roundtrips"] = 10
        self.assertEqual(budget(d)["classified_at_horizon"], "NON_NEGATIVE_ALL_DECLARED_VALUES")
        d["roundtrips"] = 11
        self.assertEqual(budget(d)["classified_at_horizon"], "NET_GAIN_ALL_DECLARED_VALUES")

    def test_maintenance_can_remove_benefit_or_only_leave_uncertainty(self):
        d = fixture()
        d["upkeep_per_roundtrip"] = [20, 25]
        b = budget(d)
        self.assertEqual(b["saving_per_roundtrip"], [-17, 0])
        self.assertIsNone(b["possible_break_even_positive_roundtrips"])
        self.assertIsNone(b["guaranteed_break_even_positive_roundtrips"])
        self.assertEqual(b["classified_at_horizon"], "NET_LOSS_ALL_DECLARED_VALUES")
        d["upkeep_per_roundtrip"] = [3, 20]
        b = budget(d)
        self.assertIsNotNone(b["possible_break_even_positive_roundtrips"])
        self.assertIsNone(b["guaranteed_break_even_positive_roundtrips"])

    def test_unknown_never_assumed_zero_and_malformed_still_refused(self):
        d = fixture()
        d["one_time"]["build"] = None
        d["upkeep_per_roundtrip"] = None
        out = json.loads(execute(d).stdout)
        self.assertEqual(out["status"], "HOLD_UNKNOWN_DECLARED_EFFORT")
        self.assertEqual(out["unknown"], ["one_time.build", "upkeep_per_roundtrip"])
        self.assertIsNone(out["budget"])
        d["no_work"]["return"] = [-1, 0]
        self.assertEqual(execute(d).returncode, 2)

    def test_exact_tie_at_positive_horizon_only(self):
        d = fixture()
        d["no_work"] = {"outbound": [8, 8], "return": [9, 9]}
        d["optional_work"] = {"outbound": [8, 8], "return": [9, 9]}
        d["one_time"] = dict.fromkeys(("prepare", "transport", "build"), [0, 0])
        d["upkeep_per_roundtrip"] = [0, 0]
        b = budget(d)
        self.assertEqual(b["classified_at_horizon"], "TIE_ALL_DECLARED_VALUES")
        self.assertEqual(b["possible_break_even_positive_roundtrips"], 1)
        self.assertEqual(b["guaranteed_break_even_positive_roundtrips"], 1)
        d["upkeep_per_roundtrip"] = [1, 1]
        self.assertIsNone(budget(d)["possible_break_even_positive_roundtrips"])

    def test_scope_and_strict_bounds(self):
        for mutate in (
            lambda d: d.update(comparison="different-destination"),
            lambda d: d.update(kind="actual-measurement"),
            lambda d: d.update(roundtrips=True),
            lambda d: d.update(roundtrips=0),
            lambda d: d.update(roundtrips=1001),
            lambda d: d.update(player="someone"),
            lambda d: d["one_time"].update(build=[9, 1]),
            lambda d: d["one_time"].update(build=[1.0, 2]),
            lambda d: d["one_time"].update(build=[0, 1_000_001]),
            lambda d: d["one_time"].update(build=[False, 1]),
            lambda d: d["one_time"].pop("transport"),
            lambda d: d["no_work"].update(extra=[0, 1]),
        ):
            d = fixture()
            mutate(d)
            p = execute(d)
            self.assertEqual(p.returncode, 2)
            self.assertEqual(p.stdout, b"")
        for raw in (b'{"schema":"x","schema":"y"}', b" "*8193, b"NaN", b"\xff"):
            self.assertEqual(execute(raw).returncode, 2)

    def test_upper_bounds_arithmetic_exact_no_expansion(self):
        d = fixture()
        d["roundtrips"] = 1000
        d["no_work"] = dict.fromkeys(("outbound", "return"), [1_000_000]*2)
        d["optional_work"] = dict.fromkeys(("outbound", "return"), [0, 0])
        d["upkeep_per_roundtrip"] = [0, 0]
        d["one_time"] = dict.fromkeys(("prepare", "transport", "build"), [1_000_000]*2)
        b = budget(d)
        self.assertEqual(b["net_saving_at_horizon"], [1_997_000_000]*2)
        self.assertEqual(b["guaranteed_break_even_positive_roundtrips"], 2)


if __name__ == "__main__":
    unittest.main()

import dataclasses
import runpy
import unittest
from pathlib import Path

M = runpy.run_path(str(Path(__file__).with_name("science-observation-bench.py")))
Reading, Result, compare = (M[k] for k in ("Reading", "Result", "compare"))
# Invented predictions only: two channels and reference readings. No canon.
MODELS = {
    "fixture-baseline": ("present", "present"),
    "fixture-x": ("absent", "absent"),
    "fixture-y": ("absent", "present"),
}


def read(post, sample, *, capture=None, trial="test", phase=1,
         calibration="reference", calibrated=True, control="present", shared=True):
    return Reading(capture or "capture-" + post, trial, phase, calibration,
                   calibrated, post, sample, control, shared)


class ComparisonOracleTest(unittest.TestCase):
    def compare(self, a, b, models=MODELS):
        return compare(a, b, models=models)

    def test_baseline_and_two_distinct_predictions(self):
        for a,b,key in (
            ("present","present","fixture-baseline"),
            ("absent","absent","fixture-x"),
            ("absent","present","fixture-y"),
        ):
            with self.subTest(key=key):
                self.assertEqual(self.compare(read("a",a),read("b",b)),
                                 Result("signature-compatible",(key,)))
                self.assertEqual(self.compare(read("b",b),read("a",a)),
                                 Result("signature-compatible",(key,)))

    def test_single_or_withdrawn_cards_do_not_infer(self):
        a,b=read("a","absent"),read("b","present")
        for r,s in ((a,None),(None,b),(None,None),(a,dataclasses.replace(b,shared=False)),
                    (dataclasses.replace(a,shared=False),b)):
            self.assertEqual(self.compare(r,s),Result("insufficient"))

    def test_control_and_unknown(self):
        for a,b in (
            (read("a","absent",control="unknown"),read("b","present")),
            (read("a","absent",control="absent"),read("b","absent",control="absent")),
            (read("a","unknown"),read("b","present")),
            (read("a","present"),read("b","unknown")),
            (read("a","present"),read("b","absent",control="unknown")),
        ):
            self.assertEqual(self.compare(a,b),Result("unqualified"))

    def test_bad_origin_and_cycle(self):
        a=read("a","absent")
        self.assertEqual(self.compare(a,read("a","present",capture="different")),Result("non-independent"))
        self.assertEqual(self.compare(a,read("b","present",capture=a.capture)),Result("non-independent"))
        for b in (read("b","present",phase=2),read("b","present",trial="new-test")):
            self.assertEqual(self.compare(a,b),Result("different-phase"))

    def test_calibration_and_contradiction(self):
        a,b=read("a","absent"),read("b","present")
        for changed in (dataclasses.replace(b,calibration="other"),dataclasses.replace(b,calibrated=False)):
            self.assertEqual(self.compare(a,changed),Result("uncalibrated"))
        self.assertEqual(self.compare(read("a","present"),read("b","absent")),Result("unexplained"))
        # Models deliberately not exhaustive.
        models=MODELS|{"another-signature":("absent","present")}
        self.assertEqual(self.compare(a,b,models),Result("multiple-compatible",("another-signature","fixture-y")))

    def test_replay_does_not_change_cards_or_forge_new_cycle(self):
        a,b=read("a","absent"),read("b","present")
        before=(dataclasses.asdict(a),dataclasses.asdict(b),dict(MODELS))
        reference=self.compare(a,b)
        for _ in range(10):
            self.assertEqual(self.compare(a,b),reference)
        self.assertEqual((dataclasses.asdict(a),dataclasses.asdict(b),dict(MODELS)),before)
        replay=read("b","present",trial="new-test",capture="new-capture")
        self.assertEqual(self.compare(a,replay),Result("different-phase"))
        self.assertEqual(self.compare(a,None),Result("insufficient"))

    def test_strict_input_boundaries(self):
        for change in (
            {"phase":True},{"phase":-1},{"phase":2**63},{"post":"c"},
            {"calibrated":1},{"shared":0},{"sample":"missing"},{"control":"maybe"},
            {"trial":"private/path"},{"capture":"x"*33},
        ):
            with self.subTest(change=change):
                with self.assertRaises(ValueError):
                    dataclasses.replace(read("a","present"),**change)
        for models in ({},{"a":("unknown","present")},{"a":["present","present"]},
                       {"../a":("present","present")},
                       {str(i):("present","present") for i in range(17)}):
            with self.assertRaises(ValueError):
                self.compare(None,None,models)


if __name__=="__main__":
    unittest.main()

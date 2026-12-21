import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("verify_headless_rig_evidence", Path(__file__).with_name("verify-headless-rig-evidence.py"))
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)
verify = verifier.verify

IDENTITY = "b51a36f8-8572-418f-a14d-e8fcf0d7e088"
OTHER = "06319fbd-20c4-45af-847d-a5a2c8968843"


def ok():
    return {
        "loaded": 'tlc_lab03:probe has the following contents: "TLC_CHUNK_LOADED"',
        "before": "No sub-levels found",
        "placed": 'tlc_lab03:probe has the following contents: "TLC_WHEEL_PLACED"',
        "assemble": "Running function tlc_lab03:assembleAssembled a region 7 blocks to a new sub-level",
        "vacated": 'tlc_lab03:probe has the following contents: "TLC_SOURCE_VACATED"',
        "all": f"Found 1 sub-levels:\n§7{IDENTITY}:\n    Position: 1601.00 80.99 1601.00",
        "latest": f"\x1b[0mFound 1 sub-levels:{IDENTITY}:    Position: 1601.00 80.99 1601.00",
    }


class Evidence(unittest.TestCase):
    def test_complete_text_even_if_rcon_joins_lines(self):
        verify(ok().__getitem__, "complete")

    def test_staged_checks_need_only_prior_messages(self):
        evidence = ok()
        for stage, keys in (("baseline", ("loaded", "before")), ("placement", ("loaded", "before", "placed"))):
            with self.subTest(stage=stage):
                verify({k: evidence[k] for k in keys}.__getitem__, stage)

    def test_refuse_missing_conflicting_or_false_proofs(self):
        wrong = {
            "loaded": "Test failed",
            "before": "Found 1 sub-levels:",
            "placed": "Running function tlc_lab03:spawn",
            "vacated": "Test failed",
            "all": f"Found 2 sub-levels:{IDENTITY}:{OTHER}:",
            "latest": f"Found 1 sub-levels:{OTHER}:",
        }
        for key, value in wrong.items():
            with self.subTest(key=key):
                evidence = ok()
                evidence[key] = value
                with self.assertRaises(ValueError):
                    verify(evidence.__getitem__, "complete")

    def test_ack_is_optional_when_independent_probes_agree(self):
        evidence = ok()
        evidence["assemble"] = "Running function tlc_lab03:assemble"
        report = []
        verify(evidence.__getitem__, "complete", report.append)
        self.assertIn("command-ack=not-seen", report[0])
        self.assertIn("same-identity=yes", report[0])

    def test_ack_is_not_binding_but_bad_state_still_fails(self):
        evidence = ok()
        evidence["assemble"] = "Couldn't assemble sub-level, no valid blocks found"
        message = []
        verify(evidence.__getitem__, "complete", message.append)
        self.assertIn("command-ack=failure", message[0])
        evidence["assemble"] = "Running function tlc_lab03:assemble"
        evidence["vacated"] = "Test failed"
        evidence["all"] = "Found 2 sub-levels:"
        report = []
        with self.assertRaisesRegex(ValueError, "Source position"):
            verify(evidence.__getitem__, "complete", report.append)
        self.assertIn("source-vacated=no; global-single=no; latest-single=yes", report[0])
        self.assertNotIn(IDENTITY, report[0])

    def test_pose_is_mandatory_and_bounded(self):
        for pose in ("Position: NaN 81.00 1601.00", "Position: 0.00 81.00 0.00", "",
                     "Position: 1601.00 81.99 1601.00 Position: 1602.00 80.99 1601.00"):
            with self.subTest(pose=pose):
                evidence = ok()
                evidence["latest"] = f"Found 1 sub-levels:{IDENTITY}: {pose}"
                with self.assertRaisesRegex(ValueError, "pose"):
                    verify(evidence.__getitem__, "complete")

    def test_storage_marker_must_have_exact_source(self):
        evidence = ok()
        evidence["vacated"] = 'Unexpected source has the following contents: "TLC_SOURCE_VACATED"'
        with self.assertRaisesRegex(ValueError, "Source position"):
            verify(evidence.__getitem__, "complete")

    def test_latest_cannot_hide_a_duplicate(self):
        evidence = ok()
        evidence["all"] += f"\nFound 1 sub-levels:\n{IDENTITY}:"
        with self.assertRaises(ValueError):
            verify(evidence.__getitem__, "complete")


if __name__ == "__main__":
    unittest.main()

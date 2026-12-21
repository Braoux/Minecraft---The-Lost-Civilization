import unittest

from verify_headless_rig_evidence import verify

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
            "assemble": "Running function tlc_lab03:assemble",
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

    def test_latest_cannot_hide_a_duplicate(self):
        evidence = ok()
        evidence["all"] += f"\nFound 1 sub-levels:\n{IDENTITY}:"
        with self.assertRaises(ValueError):
            verify(evidence.__getitem__, "complete")


if __name__ == "__main__":
    unittest.main()

import unittest

from check import compare


def capture(xyz="0.00 64.00 0.00", rig="fixture-rig", count=1):
    return f"Rig: {rig}\nFound {count} sub-levels:\n    Position: {xyz}\n"


class EvidenceTest(unittest.TestCase):
    def test_horizontal_and_vertical(self):
        result = compare(capture(), capture("0.80 12.00 0.60"))
        self.assertAlmostEqual(result["horizontal_blocks"], 1.0)
        self.assertTrue(result["meets_threshold"])
        self.assertFalse(compare(capture(), capture("0.80 12.00 0.60"), 1.01)["meets_threshold"])

    def test_stationary_and_settling(self):
        for end in ("0.00 64.00 0.00", "0.00 63.00 0.00", "0.30 5.00 0.00"):
            with self.subTest(end=end):
                self.assertFalse(compare(capture(), capture(end))["meets_threshold"])

    def test_invalid_or_ambiguous(self):
        for end in ("", capture(count=2), capture(count=0), capture(rig="other"),
                    capture() + "Position: 2.00 3.00 4.00\n", capture() + capture(),
                    capture("2.00 NaN 4.00")):
            with self.subTest(end=end), self.assertRaises(ValueError):
                compare(capture(), end)

    def test_invalid_threshold(self):
        for threshold in (0, -1, float("nan"), float("inf")):
            with self.subTest(threshold=threshold), self.assertRaises(ValueError):
                compare(capture(), capture(), threshold)


if __name__ == "__main__":
    unittest.main()

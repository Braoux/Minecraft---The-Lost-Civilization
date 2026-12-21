import json
from pathlib import Path
import subprocess
import sys
import unittest

from verify_wheel_transcript import verify

ROOT = Path(__file__).parent
FIXTURE = ROOT / "fixtures" / "wheel-transcript-synthetic.txt"
SAMPLE = FIXTURE.read_text(encoding="utf-8")


class TranscriptTests(unittest.TestCase):
    def test_literal_cli_preserves_signed_records(self):
        # Exercise the actual on-disk executable and fixture, not an eval or generated heredoc.
        result = subprocess.run([sys.executable, "-B", str(ROOT / "verify_wheel_transcript.py"), str(FIXTURE)],
                                text=True, capture_output=True, check=True)
        report = json.loads(result.stdout)
        self.assertEqual(report, verify(SAMPLE))
        self.assertEqual(report["required_tests_passed"], 5)
        self.assertEqual([(x["tick"], x["coal"]) for x in report["wheel_observations"]],
                         [(40, False), (40, True), (41, False), (41, True)])
        self.assertEqual(report["wheel_observations"][1]["generated_rpm"], "-32.000")
        self.assertEqual(report["wheel_observations"][2]["mount_rpm"], "-0.000")

    def test_bad_evidence_is_refused(self):
        changes = (
            ("loopback", SAMPLE.replace("TLC_GAMETEST_NETNS_LOOPBACK_ONLY", "")),
            ("summary", SAMPLE.replace("All 5", "All 4")),
            ("required failure", SAMPLE + "1 required tests failed :(\n"),
            ("loaded IDs", SAMPLE.replace(",offroad,", ",")),
            ("fuel", SAMPLE.replace("coal=false lit=false", "coal=false lit=true")),
            ("missing record", "\n".join(line for line in SAMPLE.splitlines() if "tick=41 coal=false" not in line)),
            ("duplicate record", SAMPLE + SAMPLE.splitlines()[-1] + "\n"),
            ("invalid format", SAMPLE.replace("mount_rpm=32.000", "mount_rpm=NaN")),
            ("trailing injection", SAMPLE.replace("mount_rpm=32.000", "mount_rpm=32.000 extra")),
            ("zero under coal", SAMPLE.replace("mount_rpm=32.000", "mount_rpm=0.000")),
            ("mismatch after rounding", SAMPLE.replace("engine_rpm=-32.000 mount_rpm=32.000",
                                                       "engine_rpm=-31.991 mount_rpm=32.009")),
        )
        for name, value in changes:
            with self.subTest(name=name), self.assertRaises(ValueError):
                verify(value)


if __name__ == "__main__":
    unittest.main()

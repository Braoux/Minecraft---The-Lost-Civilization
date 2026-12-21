import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class PackParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        shell = "powershell" if os.name == "nt" else "pwsh"
        cls.shell = shutil.which(shell)
        if cls.shell is None:
            raise RuntimeError(f"Shell required: {shell}")
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        subprocess.run([sys.executable, str(ROOT / "pack/build.py"), "--out", str(cls.root)], check=True)
        cls.create = cls.root / "tlc-lab-create.mrpack"
        cls.core = cls.root / "tlc-lab-core.mrpack"

    def run_check(self, profile, client, server):
        return subprocess.run(
            [self.shell, "-NoProfile", "-File", str(ROOT / "pack/check-parity.ps1"),
             "-Profile", profile, "-ClientArchive", str(client), "-ServerArchive", str(server)],
            capture_output=True, text=True, timeout=30
        )

    def want(self, code, word, profile, client, server):
        result = self.run_check(profile, client, server)
        message = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, message)
        self.assertIn(word, message)

    def test_create_and_core_with_copy_and_spaces(self):
        for profile, source in [("Create", self.create), ("Core", self.core)]:
            with self.subTest(profile=profile):
                target = self.root / f"{profile} copy.mrpack"
                shutil.copyfile(source, target)
                self.want(0, "OK", profile, source, target)

    def test_different_archives(self):
        self.want(2, "differentes", "Core", self.core, self.create)

    def test_same_wrong_profile_even_when_renamed(self):
        fake = self.root / "lab-pack-core.mrpack"
        shutil.copyfile(self.create, fake)
        self.want(2, "pas le profil Core", "Core", fake, self.create)

    def test_same_tampered_archives_refused(self):
        fake = self.root / "bad.mrpack"
        fake.write_bytes(self.core.read_bytes() + b"x")
        self.want(2, "pas le profil Core", "Core", fake, fake)

    def test_missing_archive_refused(self):
        self.want(2, "REFUS", "Core", self.core, self.root / "not-present.mrpack")


if __name__ == "__main__":
    unittest.main()

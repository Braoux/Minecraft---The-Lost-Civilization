import hashlib
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
import warnings
import zipfile


SCRIPT = Path(__file__).resolve().parents[1] / "server" / "world_backup.py"


class BackupTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name).resolve()
        self.source = self.root / "source"
        self.source.mkdir()
        (self.source / "level.dat").write_bytes(b"synthetic level")
        region = self.source / "region"
        region.mkdir()
        (region / "r.0.0.mca").write_bytes(bytes(range(256)) * 10000)
        self.archive = self.root / "backup.zip"
        self.destination = self.root / "restored"

    def cmd(self, outcome, action, *argv):
        p = subprocess.run([sys.executable, str(SCRIPT), action, *map(str, argv)], capture_output=True)
        self.assertEqual(p.returncode, outcome, p.stdout + p.stderr)
        return p

    def fake_zip(self, entries, *, declare=None, malicious_type=False):
        files = []
        with zipfile.ZipFile(self.archive, "w") as z:
            for name, data in entries:
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = ((stat.S_IFLNK if malicious_type else stat.S_IFREG) | 0o600) << 16
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    z.writestr(info, data)
                files.append(dict(path=name, size=len(data), sha256=hashlib.sha256(data).hexdigest()))
            info = zipfile.ZipInfo("tlc-manifest.json")
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            z.writestr(info, json.dumps({"format": 1, "files": files if declare is None else declare}))

    def test_round_trip_and_reproducibility(self):
        self.cmd(0, "backup", self.source, self.archive)
        second = self.root / "second.zip"
        self.cmd(0, "backup", self.source, second)
        self.assertEqual(self.archive.read_bytes(), second.read_bytes())
        self.cmd(0, "verify", self.archive)
        self.cmd(0, "restore", self.archive, self.destination)
        for f in self.source.rglob("*"):
            if f.is_file():
                self.assertEqual(f.read_bytes(), (self.destination / f.relative_to(self.source)).read_bytes())

    def test_no_overwrites(self):
        self.archive.write_bytes(b"sentinel")
        self.cmd(2, "backup", self.source, self.archive)
        self.assertEqual(self.archive.read_bytes(), b"sentinel")
        self.archive.unlink()
        self.cmd(0, "backup", self.source, self.archive)
        self.destination.mkdir()
        (self.destination / "level.dat").write_bytes(b"old")
        self.cmd(2, "restore", self.archive, self.destination)
        self.assertEqual((self.destination / "level.dat").read_bytes(), b"old")

    def test_backup_cannot_write_into_source(self):
        path = self.source / "inside.zip"
        self.cmd(2, "backup", self.source, path)
        self.assertFalse(path.exists())

    def test_traversal_absolute_windows_and_reserved_paths(self):
        for name in ("../escape", "/escape", "D:/escape", "region/..\\escape", "con.dat", "trailing."):
            with self.subTest(name=name):
                self.fake_zip([(name, b"bad")])
                self.cmd(2, "restore", self.archive, self.destination)
                self.assertFalse(self.destination.exists())

    def test_duplicates_and_casefold_collisions(self):
        for names in (("x", "x"), ("region/A", "Region/B"), ("region", "region/A")):
            with self.subTest(names=names):
                self.fake_zip([(n, b"bad") for n in names])
                self.cmd(2, "verify", self.archive)

    def test_archive_link_refused(self):
        self.fake_zip([("region", b"/home")], malicious_type=True)
        self.cmd(2, "restore", self.archive, self.destination)
        self.assertFalse(self.destination.exists())

    def test_source_and_destination_links_refused(self):
        out = self.root / "reference"
        out.mkdir()
        try:
            self.destination.symlink_to(out, target_is_directory=True)
            link = self.source / "link"
            link.symlink_to(out, target_is_directory=True)
        except OSError:
            self.skipTest("symlink creation unavailable")
        self.cmd(2, "backup", self.source, self.archive)
        link.unlink()
        self.cmd(0, "backup", self.source, self.archive)
        self.cmd(2, "restore", self.archive, self.destination)
        self.assertEqual(list(out.iterdir()), [])

    def test_digest_mismatch_and_unlisted_entry(self):
        self.fake_zip([("one", b"x")], declare=[dict(path="one", size=1, sha256="0" * 64)])
        self.cmd(2, "restore", self.archive, self.destination)
        self.assertFalse(self.destination.exists())
        self.fake_zip([("one", b"x")], declare=[])
        self.cmd(2, "verify", self.archive)

    def test_non_zip_refused(self):
        self.archive.write_bytes(b"not a zip")
        self.cmd(2, "restore", self.archive, self.destination)
        self.assertFalse(self.destination.exists())


if __name__ == "__main__":
    unittest.main()

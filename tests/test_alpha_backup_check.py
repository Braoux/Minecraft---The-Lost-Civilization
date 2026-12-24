import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
import alpha_backup_check as check

A = "alpha-20261224-170000-a1234567.tar"
B = "alpha-20261224-170001-b1234567.tar"


class LatestBackupTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.stamp = 1798128800000000000

    def backup(self, name=A, add=0):
        p = self.root / name
        with tarfile.open(p, "w", format=tarfile.PAX_FORMAT) as t:
            for n, data in [("world/level.dat", b"fixture"), ("world/session.lock", b"lock")]:
                info = tarfile.TarInfo(n)
                info.size = len(data)
                t.addfile(info, io.BytesIO(data))
        side = p.with_suffix(".tar.sha256")
        side.write_text(hashlib.sha256(p.read_bytes()).hexdigest() + "  " + name + "\n", encoding="ascii")
        os.utime(p, ns=(self.stamp + add, self.stamp + add))
        return p, side

    def refused(self, stage):
        with self.assertRaises(check.CheckRefused) as cm:
            check.check_latest(self.root)
        self.assertEqual(cm.exception.stage, stage)

    def test_real_archive_no_write(self):
        p, side = self.backup()
        before = {x.name: x.read_bytes() for x in self.root.iterdir()}
        self.assertEqual(check.check_latest(self.root),
                         {"files": 1, "bytes": 7, "session_lock_omitted": True})
        self.assertEqual(before, {x.name: x.read_bytes() for x in self.root.iterdir()})

    def test_latest_validated_not_old(self):
        self.backup()
        b, side = self.backup(B, 2_000_000_000)
        self.assertEqual(check.inventory(self.root)[3], B)
        # A corrupt latest backup must not fall through to an older valid pair.
        side.write_text("0" * 64 + "  " + B + "\n", encoding="ascii")
        self.refused("verification")

    def test_empty(self):
        self.refused("selection")

    def test_missing_sidecar(self):
        _, side = self.backup()
        side.unlink()
        self.refused("selection")

    def test_orphan_sidecar(self):
        p, _ = self.backup()
        p.unlink()
        self.refused("selection")

    def test_partial_refused(self):
        self.backup()
        (self.root / (B + ".partial")).write_bytes(b"partial")
        self.refused("selection")

    def test_ambiguous_timestamp(self):
        self.backup()
        self.backup(B)
        self.refused("selection")

    def test_conflicting_order(self):
        self.backup(A, 2_000_000_000)
        self.backup(B)
        self.refused("selection")

    def test_foreign_file_ignored(self):
        self.backup()
        (self.root / "unrelated.txt").write_text("never inspected")
        self.assertEqual(check.check_latest(self.root)["files"], 1)

    def test_wrong_alpha_name_refused(self):
        self.backup()
        (self.root / "ALPHA-UNKNOWN.TAR").write_bytes(b"unknown")
        self.refused("selection")

    def test_hardlinked_backup_refused(self):
        p, _ = self.backup()
        os.link(p, self.root / "alias")
        self.refused("selection")

    def test_directory_entry_refused(self):
        self.backup()
        (self.root / B).mkdir()
        self.refused("selection")

    def test_directory_bound(self):
        self.backup()
        with patch.object(check, "MAX_DIRECTORY_ENTRIES", 1):
            self.refused("selection")

    def test_new_backup_during_verification(self):
        self.backup()
        exact = check.verify_or_restore
        def verify(path):
            result = exact(path)
            self.backup(B, 2_000_000_000)
            return result
        with patch.object(check, "verify_or_restore", side_effect=verify):
            self.refused("recheck")

    @unittest.skipUnless(os.name == "nt", "Windows entrypoint qualification")
    def test_windows_batch_entrypoint(self):
        local = self.root / "local app data"
        nested = local / "TLC-Campaign-Alpha" / "backups"
        nested.mkdir(parents=True)
        self.root = nested
        self.backup()
        cmd = Path(check.__file__).with_name("Verifier-sauvegarde.cmd")
        # No Docker executable or personal world involved. The batch wrapper
        # itself runs against a disposable replacement for LOCALAPPDATA.
        env = dict(os.environ, LOCALAPPDATA=str(local))
        result = subprocess.run(["cmd.exe", "/d", "/c", str(cmd)], env=env,
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(b"TLC_BACKUP_CHECK_PASS files=1 bytes=7 archive_integrity=1 lineage=0 restored=0 gameplay=0", result.stdout)
        self.assertNotIn(A.encode(), result.stdout + result.stderr)
        self.assertNotIn(b"local app data", result.stdout + result.stderr)
        (nested / (B + ".partial")).write_bytes(b"partial")
        result = subprocess.run(["cmd.exe", "/d", "/c", str(cmd)], env=env,
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn(b"TLC_BACKUP_CHECK_REFUSED stage=selection", result.stdout)
        self.assertNotIn(B.encode(), result.stdout + result.stderr)

    def test_selected_file_changed_after_verification(self):
        p, side = self.backup()
        exact = check.verify_or_restore
        def verify(path):
            result = exact(path)
            side.write_text("0" * 64 + "  " + A + "\n", encoding="ascii")
            return result
        with patch.object(check, "verify_or_restore", side_effect=verify):
            self.refused("recheck")


if __name__ == "__main__":
    unittest.main()

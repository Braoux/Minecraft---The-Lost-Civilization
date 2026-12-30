"""Offline tests: synthetic zip bytes only; no Docker, launcher subprocess or Minecraft."""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import play


class PrepareTests(unittest.TestCase):
    def setUp(self):
        self.stack = tempfile.TemporaryDirectory()
        self.addCleanup(self.stack.cleanup)
        self.root = Path(self.stack.name)
        self.archive = self.root / "test.zip"
        self.contents = {"alpha-launch.py": b"not executable fixture", "alpha-world.zip": b"fixture map", "tlc-alpha-core.mrpack": b"fixture pack"}
        self.make_archive(self.contents)
        self.pins = patch.multiple(play, FILES=self.spec(self.contents), ARCHIVE_SIZE=len(self.archive.read_bytes()), ARCHIVE_SHA256=self.digest(self.archive.read_bytes()))
        self.pins.start()
        self.addCleanup(self.pins.stop)

    @staticmethod
    def digest(data):
        return hashlib.sha256(data).hexdigest()

    def spec(self, contents):
        return {name: (len(data), self.digest(data)) for name, data in contents.items()}

    def make_archive(self, contents):
        with zipfile.ZipFile(self.archive, "w") as z:
            for name, data in contents.items():
                z.writestr(name, data)

    def test_prepare_and_reuse_without_archive(self):
        target = play.prepare(self.root, self.archive)
        original = {p.name: p.read_bytes() for p in target.iterdir()}
        self.assertEqual(original, self.contents)
        self.archive.unlink()
        self.assertEqual(play.prepare(self.root, self.archive), target)
        self.assertEqual({p.name: p.read_bytes() for p in target.iterdir()}, original)

    def make_bundle(self, data, size):
        folder = self.root / "delivery" / ("alpha-" + play.RELEASE)
        folder.mkdir(parents=True)
        parts = [data[i:i+size] for i in range(0, len(data), size)]
        for i, part in enumerate(parts):
            (folder / f"part-{i:02d}.part").write_bytes(part)
        direct = self.root / "delivery" / "client" / play.RELEASE
        direct.mkdir(parents=True)
        (direct / "tlc-alpha-core.mrpack").write_bytes(self.contents["tlc-alpha-core.mrpack"])
        return folder, len(parts)

    def test_clone_only_prepares_exact_world(self):
        data = self.archive.read_bytes()
        _, count = self.make_bundle(data, 100)
        self.archive.unlink()
        with patch.multiple(play, PART_SIZE=100, PART_COUNT=count):
            target = play.prepare(self.root, self.root / play.ARCHIVE_NAME)
        self.assertEqual((target / "alpha-world.zip").read_bytes(), self.contents["alpha-world.zip"])

    def test_incomplete_or_corrupt_public_bundle_refused(self):
        data = self.archive.read_bytes()
        folder, count = self.make_bundle(data, 100)
        self.archive.unlink()
        first = folder / "part-00.part"
        first.unlink()
        with patch.multiple(play, PART_SIZE=100, PART_COUNT=count), self.assertRaises(play.Refused):
            play.prepare(self.root, self.root / play.ARCHIVE_NAME)
        first.write_bytes(b"!" * 100)
        with patch.multiple(play, PART_SIZE=100, PART_COUNT=count), self.assertRaises(play.Refused):
            play.prepare(self.root, self.root / play.ARCHIVE_NAME)
        self.assertFalse((self.root / ".tlc" / ("alpha-" + play.RELEASE)).exists())

    def test_verify_clone_without_preparing_or_using_external_zip(self):
        data = self.archive.read_bytes()
        folder, count = self.make_bundle(data, 100)
        self.archive.write_bytes(b"ignored local zip")
        original = {p.name: p.read_bytes() for p in folder.iterdir()}
        with patch.multiple(play, PART_SIZE=100, PART_COUNT=count):
            self.assertFalse(play.verify_clone(self.root))
        self.assertFalse((self.root / ".tlc").exists())
        self.assertEqual({p.name: p.read_bytes() for p in folder.iterdir()}, original)
        self.assertEqual(self.archive.read_bytes(), b"ignored local zip")

    def test_verify_clone_prepared_and_refuse_changed_target_without_repair(self):
        data = self.archive.read_bytes()
        _, count = self.make_bundle(data, 100)
        target = play.prepare(self.root, self.archive)
        before = {p.name: p.read_bytes() for p in target.iterdir()}
        with patch.multiple(play, PART_SIZE=100, PART_COUNT=count):
            self.assertTrue(play.verify_clone(self.root))
            self.assertEqual({p.name: p.read_bytes() for p in target.iterdir()}, before)
            (target / "alpha-world.zip").write_bytes(b"keep changed file")
            with self.assertRaises(play.Refused):
                play.verify_clone(self.root)
        self.assertEqual((target / "alpha-world.zip").read_bytes(), b"keep changed file")
        self.assertFalse((self.root / ".tlc" / "prepare.lock").exists())

    def test_verify_clone_refuses_corrupt_bundle_even_with_prepared_reference(self):
        data = self.archive.read_bytes()
        folder, count = self.make_bundle(data, 100)
        target = play.prepare(self.root, self.archive)
        before = {p.name: p.read_bytes() for p in target.iterdir()}
        (folder / "part-00.part").write_bytes(b"!" * 100)
        with patch.multiple(play, PART_SIZE=100, PART_COUNT=count), self.assertRaises(play.Refused):
            play.verify_clone(self.root)
        self.assertEqual({p.name: p.read_bytes() for p in target.iterdir()}, before)

    def test_verify_clone_refuses_missing_or_corrupt_direct_pack_without_writes(self):
        data = self.archive.read_bytes()
        _, count = self.make_bundle(data, 100)
        pack = self.root / "delivery" / "client" / play.RELEASE / "tlc-alpha-core.mrpack"
        newest = self.contents[pack.name]
        with patch.multiple(play, PART_SIZE=100, PART_COUNT=count):
            self.assertFalse(play.verify_clone(self.root))
            pack.unlink()
            with self.assertRaisesRegex(play.Refused, "Pack client direct"):
                play.verify_clone(self.root)
            self.assertFalse(pack.exists())
            pack.write_bytes(bytes([newest[0] ^ 1]) + newest[1:])
            with self.assertRaisesRegex(play.Refused, "Empreinte invalide"):
                play.verify_clone(self.root)
            self.assertEqual(pack.read_bytes(), bytes([newest[0] ^ 1]) + newest[1:])
            self.assertFalse((self.root / ".tlc").exists())

    def test_verify_clone_refuses_symbolic_direct_pack_even_if_identical(self):
        data = self.archive.read_bytes()
        _, count = self.make_bundle(data, 100)
        pack = self.root / "delivery" / "client" / play.RELEASE / "tlc-alpha-core.mrpack"
        other = self.root / "exact-pack"
        other.write_bytes(pack.read_bytes())
        pack.unlink()
        try:
            pack.symlink_to(other)
        except OSError:
            self.skipTest("file symlink creation unavailable")
        with patch.multiple(play, PART_SIZE=100, PART_COUNT=count):
            with self.assertRaisesRegex(play.Refused, "Pack client direct"):
                play.verify_clone(self.root)
        self.assertTrue(pack.is_symlink())
        self.assertEqual(other.read_bytes(), self.contents[pack.name])
        self.assertFalse((self.root / ".tlc").exists())

    def test_verify_clone_refuses_existing_lock_without_removing_it(self):
        lock = self.root / ".tlc" / "prepare.lock"
        lock.mkdir(parents=True)
        with patch.object(play, "bundled_archive", side_effect=AssertionError("no read during observed lock")):
            with self.assertRaises(play.Refused):
                play.verify_clone(self.root)
        self.assertTrue(lock.is_dir())

    def test_verify_entry_point_never_delegates_or_prepares(self):
        data = self.archive.read_bytes()
        _, count = self.make_bundle(data, 100)
        with patch.multiple(play, ROOT=self.root, PART_SIZE=100, PART_COUNT=count), \
                patch.object(play, "prepare", side_effect=AssertionError("no prepare")), \
                patch.object(play.subprocess, "call", side_effect=AssertionError("no subprocess")), \
                patch.object(play, "ensure_eula", side_effect=AssertionError("no EULA access")):
            self.assertEqual(play.main(["verify"]), 0)
            self.assertEqual(play.main(["verify", "--archive", str(self.archive)]), 2)
        self.assertFalse((self.root / ".tlc").exists())

    def test_client_export_exact_only_and_idempotent(self):
        data = self.archive.read_bytes()
        folder, count = self.make_bundle(data, 100)
        self.archive.write_bytes(b"ignored local zip")
        with tempfile.TemporaryDirectory() as external:
            dest = Path(external)
            with patch.multiple(play, ROOT=self.root, PART_SIZE=100, PART_COUNT=count), \
                    patch.object(play, "prepare", side_effect=AssertionError("no prepare")), \
                    patch.object(play.subprocess, "call", side_effect=AssertionError("no subprocess")), \
                    patch.object(play, "ensure_eula", side_effect=AssertionError("no EULA access")):
                args = ["export-client", "--output-dir", str(dest)]
                self.assertEqual(play.main(args), 0)
                pack = dest / "tlc-alpha-core.mrpack"
                self.assertEqual(pack.read_bytes(), self.contents[pack.name])
                self.assertEqual(list(dest.iterdir()), [pack])
                timestamp = pack.stat().st_mtime_ns
                self.assertEqual(play.main(args), 0)
                self.assertEqual(pack.stat().st_mtime_ns, timestamp)
                pack.write_bytes(b"retain different bytes")
                self.assertEqual(play.main(args), 2)
                self.assertEqual(pack.read_bytes(), b"retain different bytes")
            self.assertFalse((self.root / ".tlc").exists())

    def test_client_export_refuses_reference_or_destination_errors(self):
        data = self.archive.read_bytes()
        folder, count = self.make_bundle(data, 100)
        with tempfile.TemporaryDirectory() as external, patch.multiple(
                play, ROOT=self.root, PART_SIZE=100, PART_COUNT=count):
            dest = Path(external)
            self.assertEqual(play.main(["export-client"]), 2)
            self.assertEqual(play.main(["export-client", "--output-dir", str(self.root)]), 2)
            inner = self.root / "subdirectory"
            inner.mkdir()
            self.assertEqual(play.main(["export-client", "--output-dir", str(inner)]), 2)
            self.assertEqual(list(inner.iterdir()), [])
            self.assertEqual(play.main(["prepare", "--output-dir", str(dest)]), 2)
            self.assertEqual(play.main(["export-client", "--output-dir", str(dest / "absent")]), 2)
            self.assertEqual(play.main(["export-client", "--output-dir", str(dest),
                                       "--archive", str(self.archive)]), 2)
            (folder / "part-00.part").write_bytes(b"!" * 100)
            self.assertEqual(play.main(["export-client", "--output-dir", str(dest)]), 2)
            self.assertEqual(list(dest.iterdir()), [])
            self.assertFalse((self.root / ".tlc").exists())

    def test_client_export_rejects_symbolic_destination(self):
        data = self.archive.read_bytes()
        _, count = self.make_bundle(data, 100)
        with tempfile.TemporaryDirectory() as external:
            actual = Path(external) / "actual"
            actual.mkdir()
            alias = Path(external) / "alias"
            try:
                alias.symlink_to(actual, target_is_directory=True)
            except OSError:
                self.skipTest("directory symlink creation unavailable")
            with patch.multiple(play, ROOT=self.root, PART_SIZE=100, PART_COUNT=count):
                self.assertEqual(play.main(["export-client", "--output-dir", str(alias)]), 2)
            self.assertEqual(list(actual.iterdir()), [])
            self.assertFalse((self.root / ".tlc").exists())

    def test_existing_only_does_not_install_and_ignores_changed_source(self):
        with patch.object(Path, "mkdir", side_effect=AssertionError("no mkdir")), \
                patch.object(play, "read_exact", side_effect=AssertionError("no source read")), \
                patch.object(play, "bundled_archive", side_effect=AssertionError("no bundle read")):
            with self.assertRaisesRegex(play.Refused, "Préparer séparément"):
                play.prepare(self.root, self.archive, existing_only=True)
        self.assertFalse((self.root / ".tlc").exists())
        target = play.prepare(self.root, self.archive)
        self.archive.write_bytes(b"corrupt source")
        self.assertEqual(play.prepare(self.root, self.archive, existing_only=True), target)

    def test_existing_only_missing_target_preserves_state_without_lock(self):
        state = self.root / ".tlc"
        state.mkdir()
        sentinel = state / "keep.txt"
        sentinel.write_bytes(b"existing state retained")
        with patch.object(Path, "mkdir", side_effect=AssertionError("no lock creation")), \
                patch.object(play, "read_exact", side_effect=AssertionError("no source read")), \
                patch.object(play, "bundled_archive", side_effect=AssertionError("no bundle read")):
            with self.assertRaisesRegex(play.Refused, "Préparer séparément"):
                play.prepare(self.root, self.archive, existing_only=True)
        self.assertEqual(list(state.iterdir()), [sentinel])
        self.assertEqual(sentinel.read_bytes(), b"existing state retained")

    def test_existing_only_unprepared_observed_lock_preserved(self):
        lock = self.root / ".tlc" / "prepare.lock"
        lock.mkdir(parents=True)
        sentinel = lock / "keep.txt"
        sentinel.write_bytes(b"do not remove")
        with patch.object(Path, "mkdir", side_effect=AssertionError("no lock creation")), \
                patch.object(play, "read_exact", side_effect=AssertionError("no source read")):
            with self.assertRaisesRegex(play.Refused, "verrou résiduel"):
                play.prepare(self.root, self.archive, existing_only=True)
        self.assertTrue(lock.is_dir())
        self.assertEqual(list(lock.iterdir()), [sentinel])
        self.assertEqual(sentinel.read_bytes(), b"do not remove")

    @unittest.skipUnless(os.name == "nt", "Windows host entrypoint (mocked delegate)")
    def test_existing_only_windows_cli_no_prepare_or_delegate(self):
        with patch.object(play, "ROOT", self.root), \
                patch.object(Path, "mkdir", side_effect=AssertionError("no mkdir")), \
                patch.object(play, "read_exact", side_effect=AssertionError("no source read")), \
                patch.object(play, "bundled_archive", side_effect=AssertionError("no bundle read")), \
                patch.object(play.subprocess, "call", side_effect=AssertionError("no delegate")), \
                patch.object(play, "ensure_eula", side_effect=AssertionError("no EULA")):
            for action in ("stop", "status", "backup"):
                with self.subTest(action=action):
                    self.assertEqual(play.main([action]), 2)
                    self.assertFalse((self.root / ".tlc").exists())

    def test_missing_archive_refused_without_install(self):
        self.archive.unlink()
        with self.assertRaises(play.Refused):
            play.prepare(self.root, self.archive)
        self.assertFalse((self.root / ".tlc" / ("alpha-" + play.RELEASE)).exists())

    def test_corrupt_archive_refused(self):
        raw = self.archive.read_bytes()
        self.archive.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
        with self.assertRaises(play.Refused):
            play.prepare(self.root, self.archive)

    def test_wrong_members_refused_even_when_outer_pin_valid(self):
        self.make_archive({**self.contents, "../escape": b"bad"})
        data = self.archive.read_bytes()
        with patch.multiple(play, ARCHIVE_SIZE=len(data), ARCHIVE_SHA256=self.digest(data)):
            with self.assertRaises(play.Refused):
                play.prepare(self.root, self.archive)
        self.assertFalse((self.root / "escape").exists())

    def test_changed_install_never_overwritten(self):
        target = play.prepare(self.root, self.archive)
        map_file = target / "alpha-world.zip"
        map_file.write_bytes(b"my existing modified file")
        with self.assertRaises(play.Refused):
            play.prepare(self.root, self.archive)
        self.assertEqual(map_file.read_bytes(), b"my existing modified file")

    def test_extra_file_never_removed(self):
        target = play.prepare(self.root, self.archive)
        extra = target / "my-file"
        extra.write_bytes(b"retain")
        with self.assertRaises(play.Refused):
            play.prepare(self.root, self.archive)
        self.assertEqual(extra.read_bytes(), b"retain")

    def test_concurrent_lock_refused(self):
        (self.root / ".tlc" / "prepare.lock").mkdir(parents=True)
        with self.assertRaises(play.Refused):
            play.prepare(self.root, self.archive)
        self.assertTrue((self.root / ".tlc" / "prepare.lock").is_dir())

    def test_eula_declined_never_writes_marker(self):
        with patch("builtins.input", return_value="NON"), self.assertRaises(play.Refused):
            play.ensure_eula(self.root)
        self.assertFalse((self.root / "eula-accepted.txt").exists())

    def test_eula_accepted_and_reused(self):
        with patch("builtins.input", return_value="OUI"):
            play.ensure_eula(self.root)
        with patch("builtins.input", side_effect=AssertionError("no second prompt")):
            play.ensure_eula(self.root)
        self.assertEqual((self.root / "eula-accepted.txt").read_bytes(), play.EULA_MARKER)


if __name__ == "__main__":
    unittest.main()

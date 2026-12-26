"""Offline tests: synthetic zip bytes only; no Docker, launcher subprocess or Minecraft."""
import hashlib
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

    def test_existing_only_does_not_install_and_ignores_changed_source(self):
        with self.assertRaises(play.Refused):
            play.prepare(self.root, self.archive, existing_only=True)
        target = play.prepare(self.root, self.archive)
        self.archive.write_bytes(b"corrupt source")
        self.assertEqual(play.prepare(self.root, self.archive, existing_only=True), target)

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

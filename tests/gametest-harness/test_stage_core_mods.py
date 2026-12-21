import hashlib
from pathlib import Path
import tempfile
import unittest

from stage_core_mods import stage


class StageTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.source = root / "input"
        self.source.mkdir()
        self.game = root / "run"
        files = []
        for i in range(3):
            name = f"synthetic-{i}.jar"
            data = f"not a real JAR; fixture {i}".encode()
            (self.source / name).write_bytes(data)
            files.append({"path": f"mods/{name}", "fileSize": len(data),
                          "env": {"client": "required", "server": "required"},
                          "hashes": {key: hashlib.new(key, data).hexdigest() for key in ("sha1", "sha512")}})
        self.lock = {"formatVersion": 1, "game": "minecraft",
                     "dependencies": {"minecraft": "1.21.1", "neoforge": "21.1.268"}, "files": files}

    def test_only_exact_locked_bytes_are_copied(self):
        (self.source / "ignore.jar").write_bytes(b"not locked")
        names = stage(self.lock, self.source, self.game)
        self.assertEqual(len(names), 3)
        self.assertEqual({p.name for p in (self.game / "mods").iterdir()}, set(names))
        for name in names:
            self.assertEqual((self.game / "mods" / name).read_bytes(), (self.source / name).read_bytes())
        self.assertFalse((self.game / "eula.txt").exists())

    def test_missing_keeps_destination_absent(self):
        (self.source / "synthetic-2.jar").unlink()
        with self.assertRaises(FileNotFoundError):
            stage(self.lock, self.source, self.game)
        self.assertFalse(self.game.exists())

    def test_wrong_bytes_of_same_size_keep_destination_absent(self):
        entry = self.source / "synthetic-2.jar"
        entry.write_bytes(b"x" * entry.stat().st_size)
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            stage(self.lock, self.source, self.game)
        self.assertFalse(self.game.exists())

    def test_existing_game_dir_is_never_used(self):
        self.game.mkdir()
        marker = self.game / "world"
        marker.mkdir()
        with self.assertRaisesRegex(ValueError, "must be absent"):
            stage(self.lock, self.source, self.game)
        self.assertEqual(list(self.game.iterdir()), [marker])

    def test_symlink_refused(self):
        entry = self.source / "synthetic-2.jar"
        target = self.source / "target.jar"
        entry.rename(target)
        entry.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "ordinary file"):
            stage(self.lock, self.source, self.game)
        self.assertFalse(self.game.exists())


if __name__ == "__main__":
    unittest.main()

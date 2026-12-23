from pathlib import Path
from tempfile import TemporaryDirectory
import gzip
import sys
import struct
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"server"))
import compare_level_identity as comparator

from compare_level_identity import compare, decode


def name(s):
    raw = s.encode()
    return struct.pack(">H", len(raw)) + raw


def nbt(kind, key, payload):
    return bytes([kind]) + name(key) + payload


def integer(key, value, kind=3):
    return nbt(kind, key, struct.pack({1: ">b", 3: ">i", 4: ">q"}[kind], value))


def compound(key, *items):
    return nbt(10, key, b"".join(items) + b"\0")


def fixture(seed=42, gen=3, width=3, version=3955, spawn=2, mutable=0, duplicate=False):
    dimensions = compound("dimensions", compound("minecraft:overworld",
                          compound("generator", integer("type", gen, width))))
    world = compound("WorldGenSettings", integer("seed", seed, 4), dimensions)
    data = compound("Data", integer("DataVersion", version), world,
                    integer("SpawnX", spawn), integer("SpawnY", 64),
                    integer("SpawnZ", 5), nbt(5, "SpawnAngle", struct.pack(">f", 0)),
                    integer("Time", mutable, 4), compound("Player", integer("test", mutable)),
                    *([integer("DataVersion", 123)] if duplicate else []))
    return gzip.compress(compound("", data))


class Comparator(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        base = Path(directory.name).resolve()
        for side in ("a", "b"):
            (base / side).mkdir()
        self.a, self.b = (base / side / "level.dat" for side in ("a", "b"))
        self.a.write_bytes(fixture())

    def against(self, **changes):
        self.b.write_bytes(fixture(**changes))
        return compare(self.a, self.b)

    def test_exact_and_ignored(self):
        self.assertEqual(self.against()["status"], "MATCH")
        self.assertEqual(self.against(mutable=88)["status"], "MATCH")

    def test_generation_changes(self):
        for changes, observation in ((dict(seed=43), "seed"), (dict(gen=4), "dimensions"),
                                     (dict(width=1), "dimensions"), (dict(version=4000), "data_version")):
            with self.subTest(changes=changes):
                result = self.against(**changes)
                self.assertEqual(result["status"], "HOLD")
                self.assertFalse(result["generation_consistent"])
                self.assertFalse(result["observations_equal"][observation])

    def test_spawn_is_separate_hold(self):
        result = self.against(spawn=3)
        self.assertEqual(result["status"], "HOLD")
        self.assertTrue(result["generation_consistent"])
        self.assertFalse(result["observations_equal"]["spawn"])

    def test_malformed(self):
        raw = fixture()
        for bad in (raw[:-4], raw+raw, raw+b"x", fixture(duplicate=True),
                    gzip.compress(gzip.decompress(raw)+b"x"), gzip.compress(b"\0"*4194305)):
            with self.assertRaises((ValueError,)):
                decode(bad)

    def test_symlink_refused(self):
        try:
            self.b.symlink_to(self.a)
        except OSError as error:
            self.skipTest(f"symlink unavailable: {error.errno}")
        with self.assertRaises(ValueError):
            compare(self.a, self.b)


    def test_same_object_and_replacement_refused(self):
        with self.assertRaises(ValueError):
            compare(self.a, self.a)
        self.b.write_bytes(fixture())
        real = comparator.snapshot
        calls = 0

        def replaced(path):
            nonlocal calls
            calls += 1
            if calls == 3:
                former = path.with_name("replaced.dat")
                path.rename(former)
                path.write_bytes(former.read_bytes())
            return real(path)

        with patch.object(comparator, "snapshot", replaced):
            with self.assertRaises(ValueError):
                compare(self.a, self.b)

    def test_wrong_seed_tag_width_refused(self):
        raw = gzip.decompress(fixture())
        seed = integer("seed", 42, 4)
        self.assertIn(seed, raw)
        with self.assertRaises(ValueError):
            decode(gzip.compress(raw.replace(seed, integer("seed", 42, 3))))

    def test_windows_uses_exact_receipt_path_and_native_file_id(self):
        data = fixture()
        native = (11, bytes([42])*16, len(data), 1, 0, 0, 0, 0)
        metadata = (1, 2, len(data), 0, 0, 0, 1, native)
        with patch.object(comparator, "_load_receipt") as load:
            load.return_value.small_read.return_value = data, metadata
            file_id, stamps, raw = comparator._snapshot_windows(self.a)
            load.return_value.small_read.assert_called_once_with(self.a, comparator.CAP)
            self.assertEqual((file_id, stamps, raw), (native[:2], metadata, data))
            load.return_value.small_read.side_effect = OSError("native observation unavailable")
            with self.assertRaises(OSError):
                comparator._snapshot_windows(self.a)



if __name__ == "__main__":
    unittest.main()

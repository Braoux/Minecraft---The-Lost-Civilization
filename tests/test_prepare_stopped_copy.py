"""Synthetic disk fixtures; uses the actual independent comparator."""
import gzip
import struct
import hashlib
import io
from pathlib import Path
import tempfile
import tarfile
import unittest
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"server"))

import alpha_backup_receipt as receipt
from prepare_stopped_copy import prepare
from compare_stopped_tree import compare_tree
from unittest.mock import patch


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


valid_baseline = fixture


class PreparationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name).resolve()
        self.archive = home / "alpha-20260101-000000-01234567.tar"
        self.copy = home / "restored"
        self.out = home / "base.json"
        with tarfile.open(self.archive, "x:", format=tarfile.USTAR_FORMAT) as tar:
            for name, content in (("world/level.dat", fixture()), ("world/playerdata/demo.dat", b"opaque"),
                                  ("world/session.lock", b"omitted from copy")):
                entry = tarfile.TarInfo(name)
                entry.size = len(content)
                tar.addfile(entry, io.BytesIO(content))
        sha = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        receipt.sidecar_for(self.archive).write_text(f"{sha}  {self.archive.name}\n", encoding="ascii")
        before = receipt.ClosedObservation('a'*64, 'fake-volume', '2026-01-01T00:00:00Z',
            '2026-01-01T00:01:00Z', '0.0.1', 'fixture-lineage', 'b'*64, 'c'*64,
            'd'*64, 'e'*64, True, 0)
        raw = receipt.canonical(receipt.receipt_for_evidence(before, self.archive.name, self.archive.stat().st_size, sha))
        self.backup = receipt.receipt_for(self.archive)
        self.backup.write_bytes(raw)
        baseline_dir = home / "independent-baseline"
        baseline_dir.mkdir()
        self.baseline = baseline_dir / "level.dat"
        self.baseline.write_bytes(valid_baseline(mutable=19))
        self.args = {"baseline_level": self.baseline, "expected_baseline_sha256": receipt.digest(self.baseline.read_bytes()),
                     "expected_backup_receipt_sha256": receipt.digest(raw),
                     "expected_lineage": "fixture-lineage", "expected_release": "0.0.1",
                     "expected_manifest_sha256": "b"*64, "expected_pack_sha256": "c"*64}

    def call(self, compare=None, **kw):
        if compare is None:
            return prepare(self.archive, self.backup, self.copy, self.out, **(self.args | kw))
        with patch("prepare_stopped_copy.compare_tree", compare):
            return self.call(**kw)

    def test_exact_restore_and_exclusive_receipt(self):
        result = self.call()
        self.assertFalse(result["placement_authorized"])
        self.assertEqual(result["status"], "stopped-copy-prepared")
        self.assertIn(b'"copy_scope":"stopped-restored-disposable-copy"', self.out.read_bytes())
        self.assertFalse((self.copy / "session.lock").exists())
        with self.assertRaises(ValueError):
            self.call()

    def test_binding_and_existing_destination_refused(self):
        for key in ("expected_backup_receipt_sha256", "expected_manifest_sha256", "expected_pack_sha256",
                    "expected_lineage", "expected_release"):
            with self.assertRaises(ValueError):
                self.call(**{key: "f"*64})
            self.assertFalse(self.copy.exists())
        self.copy.mkdir()
        with self.assertRaises(ValueError):
            self.call()
        self.assertFalse(self.out.exists())

    def test_independent_release_baseline_wrong_pin_and_worldgen_or_spawn_drift(self):
        with self.assertRaises(ValueError):
            self.call(expected_baseline_sha256="f"*64)
        self.assertFalse(self.copy.exists())
        for data in (fixture(seed=102), fixture(spawn=5)):
            self.baseline.write_bytes(data)
            with self.assertRaises(ValueError):
                self.call(expected_baseline_sha256=receipt.digest(data))
            self.assertFalse(self.out.exists())
            # Each failure deliberately leaves a candidate to quarantine; test owns this one.
            import shutil
            shutil.rmtree(self.copy)

    def test_changed_restored_tree_or_source_refused(self):
        def changed_copy(**kw):
            (kw["world"] / "playerdata" / "demo.dat").write_bytes(b"fixture tampered")
            return compare_tree(**kw)
        with self.assertRaises(ValueError):
            self.call(changed_copy)
        self.assertFalse(self.out.exists())

    def test_extra_file_before_comparison_refused(self):
        def extra(**kw):
            (kw["world"] / "extra.dat").write_bytes(b"synthetic extra")
            return compare_tree(**kw)
        with self.assertRaises(ValueError):
            self.call(extra)
        self.assertFalse(self.out.exists())

    def test_changed_source_and_lock_refused(self):
        def changed_source(**kw):
            result = compare_tree(**kw)
            with self.archive.open("r+b") as output:
                output.seek(512)
                output.write(b"X")
            return result
        with self.assertRaises(ValueError):
            self.call(changed_source)
        self.assertFalse(self.out.exists())

    def test_malformed_level_even_when_identical_bytes_is_refused(self):
        def malformed_level():
            return b"not compressed nbt"
        with patch(__name__ + ".fixture", malformed_level):
            self.setUp()
        with self.assertRaises(ValueError):
            self.call()
        self.assertFalse(self.out.exists())

    def test_change_after_first_comparison_refused(self):
        calls = 0
        def drift_after_first(**kw):
            nonlocal calls
            calls += 1
            result = compare_tree(**kw)
            if calls == 1:
                (kw["world"] / "playerdata" / "demo.dat").write_bytes(b"fixture tampered after compare")
            return result
        with self.assertRaises(ValueError):
            self.call(drift_after_first)
        self.assertEqual(calls, 2)
        self.assertFalse(self.out.exists())

    def test_lock_after_comparison_refused(self):
        def locked(**kw):
            result = compare_tree(**kw)
            (kw["world"] / "session.lock").touch()
            return result
        with self.assertRaises(ValueError):
            self.call(locked)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()

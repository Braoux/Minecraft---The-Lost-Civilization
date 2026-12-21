"""Offline regression checks for the restart and real archive restore predicates."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TESTS = Path(__file__).resolve().parent
RESTART = TESTS / "verify-core-rig-restart.py"
ARCHIVE = TESTS / "verify-world-zip-bytes.py"
WORLD_BACKUP = TESTS.parent / "server" / "world_backup.py"
UUID = "b51a36f8-8572-418f-a14d-e8fcf0d7e088"
OTHER_UUID = "06319fbd-20c4-45af-847d-a5a2c8968843"


def marker(label):
    return f'Storage tlc_lab03:probe has the following contents: "{label}"'


def pose(identity=UUID, x="1601.00", count=1):
    return f"Found {count} sub-levels:{identity}: Position: {x} 80.99 1601.00"


class OfflineEvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def cli(self, result, tool, *args):
        process = subprocess.run([sys.executable, "-B", str(tool), *map(str, args)],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 encoding="utf-8", timeout=15)
        self.assertEqual(process.returncode, result, process.stdout + process.stderr)
        self.assertNotIn(UUID, process.stdout + process.stderr)
        self.assertNotIn(OTHER_UUID, process.stdout + process.stderr)
        return process.stdout + process.stderr

    def evidence(self):
        before = {
            "loaded": marker("TLC_CHUNK_LOADED"),
            "before": "No sub-levels found",
            "placed": marker("TLC_WHEEL_PLACED"),
            "assemble": "",
            "vacated": marker("TLC_SOURCE_VACATED"),
            "all": pose(),
            "latest": pose(),
        }
        after = {key: before[key] for key in ("loaded", "vacated", "all", "latest")}
        for label, records in (("before", before), ("after", after)):
            folder = self.root / label
            folder.mkdir()
            for name, value in records.items():
                (folder / name).write_text(value, encoding="utf-8")
        return self.root / "before", self.root / "after", after

    def test_exact_identity_and_two_bounded_poses(self):
        before, after, _ = self.evidence()
        result = self.cli(0, RESTART, before, after)
        self.assertIn("same identity and two bounded poses", result)

    def test_reject_different_uuid_even_if_both_new_views_match(self):
        before, after, _ = self.evidence()
        for key in ("all", "latest"):
            (after / key).write_text(pose(OTHER_UUID), encoding="utf-8")
        self.assertIn("did not match baseline", self.cli(2, RESTART, before, after))

    def test_reject_missing_duplicate_or_out_of_pad_state(self):
        before, after, expected = self.evidence()
        mutations = (
            ("loaded", "Test failed", "persisted chunk marker"),
            ("vacated", "Test failed", "source wheel location"),
            ("all", pose(count=2), "exactly one"),
            ("latest", pose(x="1500.00"), "bounds"),
            ("all", "No sub-levels found", "exactly one"),
        )
        for field, altered, error in mutations:
            with self.subTest(field=field, error=error):
                path = after / field
                path.write_text(altered, encoding="utf-8")
                self.assertIn(error, self.cli(2, RESTART, before, after))
                path.write_text(expected[field], encoding="utf-8")

    def world(self):
        world = self.root / "world"
        world.mkdir()
        entries = {
            "level.dat": b"level",
            "region/r.0.0.mca": b"region",
            "data/command_storage_tlc_lab03.dat": b"marker",
            "sable/region/test.slvls": bytes(range(256)),
        }
        for name, content in entries.items():
            f = world / name
            f.parent.mkdir(exist_ok=True, parents=True)
            f.write_bytes(content)
        return world, entries

    def test_synthetic_zip_restore_matches_all_bytes_and_keeps_source(self):
        world, entries = self.world()
        snapshot = self.root / "before.json"
        archive = self.root / "backup.zip"
        restored = self.root / "restored"
        self.cli(0, ARCHIVE, "snapshot", world, snapshot)
        self.cli(0, WORLD_BACKUP, "backup", world, archive)
        self.cli(0, WORLD_BACKUP, "verify", archive)
        self.cli(0, WORLD_BACKUP, "restore", archive, restored)
        self.assertEqual(set(json.loads(snapshot.read_text(encoding="utf-8"))), set(entries))
        self.assertIn("exact hashes match for 4 files", self.cli(0, ARCHIVE, "compare", restored, snapshot))
        self.cli(0, ARCHIVE, "compare", world, snapshot)
        (restored / "sable/region/test.slvls").write_bytes(b"changed")
        self.assertIn("byte inventory mismatch", self.cli(2, ARCHIVE, "compare", restored, snapshot))
        self.cli(0, ARCHIVE, "compare", world, snapshot)

    def test_inventory_refuses_missing_sable_payload(self):
        world, _ = self.world()
        (world / "sable/region/test.slvls").unlink()
        snapshot = self.root / "before.json"
        self.assertIn("missing required sample: Sable physical storage", self.cli(2, ARCHIVE, "snapshot", world, snapshot))
        self.assertFalse(snapshot.exists())

    def test_inventory_refuses_links_in_world(self):
        world, _ = self.world()
        target = self.root / "external"
        target.write_bytes(b"external")
        (world / "link").symlink_to(target)
        snapshot = self.root / "before.json"
        self.assertIn("non-ordinary world entry", self.cli(2, ARCHIVE, "snapshot", world, snapshot))
        self.assertFalse(snapshot.exists())


if __name__ == "__main__":
    unittest.main()

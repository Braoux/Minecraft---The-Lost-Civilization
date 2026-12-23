"""Synthetic fixture only; exercises actual pinned helpers on a disposable directory."""
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
import unittest
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"server"))
import zipfile
from unittest.mock import patch

from add_candidate_pack import CandidateUncertain, close_copy, load_package, tree_commitment


class CandidatePackTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name).resolve()
        self.world = home / "world"
        self.world.mkdir()
        (self.world / "level.dat").write_bytes(b"fixture-level-not-decoded-by-inventory")
        (self.world / "playerdata").mkdir()
        (self.world / "playerdata" / "fixture.dat").write_bytes(b"opaque fixture bytes")
        self.base_path = home / "base.json"
        self.capsule_path = home / "capsule.json"
        self.plan_path = home / "plan.json"
        self.zip_path = home / "candidate.zip"
        *_, self.checker, self.gen = load_package()
        self.plan = {"schema": 1, "namespace": "tlc_fixture", "anchor": [0, 64, 0],
                     "footprint": {"min": [1, 64, 1], "max": [1, 64, 1]},
                     "guards": [{"pos": [1, 64, 1], "state": "minecraft:air"}],
                     "writes": [{"pos": [1, 64, 1], "state": "minecraft:stone"}]}
        self.write_zip()
        self.pin()

    def write_zip(self, extras=False):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as out:
            for name, body in self.gen.generate(self.plan).items():
                out.writestr(name, body)
            if extras:
                out.writestr("extra", b"no")
        self.zip_path.write_bytes(buffer.getvalue())

    def pin(self):
        sha = lambda data: sha256(data).hexdigest()
        guard = self.checker.guard
        backup, restore = guard.support()
        original = self.checker.inventory(self.world, backup, restore)[0]
        self.base = dict(schema=1, source_lineage="fixture", source_release="fixture-r1",
                         base_pack_sha256="b"*64, world_tree_sha256=tree_commitment(original, guard),
                         copy_scope="stopped-restored-disposable-copy")
        payload = sha(self.zip_path.read_bytes())
        self.capsule = {key: self.base[key] for key in ("schema", "source_lineage", "source_release", "base_pack_sha256")}
        self.capsule.update(lot_id="fixture", lot_version="v1", selection={"chunks": [[0, 0]], "halo": 0},
                            author_payload_sha256=payload)
        for path, obj in ((self.plan_path, self.plan), (self.base_path, self.base), (self.capsule_path, self.capsule)):
            path.write_text(json.dumps(obj), encoding="utf-8")
        self.pins = {"expected_base_sha256": sha(self.base_path.read_bytes()),
                     "expected_capsule_sha256": sha(self.capsule_path.read_bytes()),
                     "expected_plan_sha256": sha(self.plan_path.read_bytes()),
                     "expected_payload_sha256": payload, "expected_base_pack_sha256": "b"*64}

    def call(self, **kw):
        return close_copy(self.world, self.capsule_path, self.base_path, self.plan_path, self.zip_path,
                          **(self.pins | kw))

    def test_exact_additions_and_no_repeat(self):
        result = self.call()
        self.assertTrue(result["directory_created"])
        self.assertEqual(result["status"], "candidate-added-unarmed")
        self.assertFalse(result["placement_authorized"])
        self.assertEqual((self.world / "datapacks" / "tlc_fixture.zip").read_bytes(), self.zip_path.read_bytes())
        self.assertEqual((self.world / "playerdata" / "fixture.dat").read_bytes(), b"opaque fixture bytes")
        with self.assertRaises(ValueError):
            self.call()

    def test_existing_directory_and_no_alias(self):
        (self.world / "datapacks").mkdir()
        self.pin()
        self.assertFalse(self.call()["directory_created"])

    def test_first_update_rejects_all_existing_packs(self):
        packdir = self.world / "datapacks"
        packdir.mkdir()
        foreign = packdir / "foreign.zip"
        foreign.write_bytes(b"synthetic foreign archive, not opened")
        self.pin()
        with self.assertRaises(ValueError):
            self.call()
        self.assertEqual(list(packdir.iterdir()), [foreign])
        foreign.unlink()
        unpacked = packdir / "tlc_fixture"
        unpacked.mkdir()
        self.pin()
        with self.assertRaises(ValueError):
            self.call()
        self.assertEqual(list(packdir.iterdir()), [unpacked])

    def test_namespace_storage_same_or_case_alias_refused(self):
        data = self.world / "data"
        data.mkdir()
        for name in ("command_storage_tlc_fixture.dat", "COMMAND_STORAGE_TLC_FIXTURE.DAT",
                     "command_storage_tlc_fixture.dat_old"):
            storage = data / name
            storage.write_bytes(b"synthetic old state including possible armed state")
            self.pin()
            with self.assertRaises(ValueError):
                self.call()
            self.assertFalse((self.world / "datapacks").exists())
            storage.unlink()

    def test_wrong_pins_foreign_zip_and_tree_drift(self):
        with self.assertRaises(ValueError):
            self.call(expected_plan_sha256="a"*64)
        self.write_zip(extras=True)
        self.pin()
        with self.assertRaises(ValueError):
            self.call()
        self.write_zip()
        self.pin()
        (self.world / "playerdata" / "fixture.dat").write_bytes(b"fixture drift")
        with self.assertRaises(ValueError):
            self.call()
        self.assertFalse((self.world / "datapacks").exists())

    def test_occupied_under_exact_base_still_refused(self):
        region = self.world / "entities"
        region.mkdir()
        data = bytearray(3*4096)
        data[:4] = (0x201).to_bytes(4, "big")
        data[4096:4100] = (1).to_bytes(4, "big")
        (region / "r.0.0.mca").write_bytes(data)
        self.pin()
        with self.assertRaises(ValueError):
            self.call()
        self.assertFalse((self.world / "datapacks").exists())

    def test_post_link_mutation_requires_quarantine(self):
        package = load_package()
        checker = package[-2]
        inventory = checker.inventory
        def drift(world, *args):
            if (world / "datapacks" / "tlc_fixture.zip").exists():
                (world / "playerdata" / "fixture.dat").write_bytes(b"changed")
            return inventory(world, *args)
        with patch("add_candidate_pack.load_package", return_value=package), patch.object(checker, "inventory", drift):
            with self.assertRaises(CandidateUncertain):
                self.call()
        self.assertTrue((self.world / "datapacks" / "tlc_fixture.zip").exists())

    def test_case_alias_collision_and_session_lock(self):
        folder = self.world / "Datapacks"
        folder.mkdir()
        self.pin()
        with self.assertRaises(ValueError):
            self.call()
        folder.rmdir()
        self.pin()
        (self.world / "session.lock").touch()
        with self.assertRaises(ValueError):
            self.call()


if __name__ == "__main__":
    unittest.main()

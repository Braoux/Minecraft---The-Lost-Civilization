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
import os
import struct
import zlib
from unittest.mock import patch

from add_candidate_pack import load_package, tree_commitment
from add_candidate_pack_multi import close_copy, CandidateUncertain, pinned


def st(v):
    b=v.encode();return struct.pack('>H',len(b))+b
def comp(rows):
    return b''.join(bytes([t])+st(k)+v for k,t,v in rows)+b'\0'
def nb(rows):
    c=zlib.compressobj(wbits=31);return c.compress(b'\x0a\0\0'+comp(rows))+c.flush()
def strings(xs):
    return b'\x08'+struct.pack('>i',len(xs))+b''.join(map(st,xs))
DV=struct.pack(">i",3955)
def level(e,d):
    return nb([('Data',10,comp([('DataVersion',3,DV),('DataPacks',10,comp([('Enabled',9,strings(e)),('Disabled',9,strings(d))]))]))])
def ctrl(phase,pin,extras=(),kind=3,version=DV):
    return nb([('DataVersion',3,version),('data',10,comp([('contents',10,comp([('state',10,comp([('controller',10,comp(
        [('schema',kind,struct.pack('>i',2) if kind==3 else b'\2'),('plan',8,st(pin)),('phase',8,st(phase)),*extras]))]))]))]))])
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
        self.catalogue_path = home / "prior-catalogue.json"
        old = {**self.plan, "schema": 2, "namespace": "tlc_old"}
        old_plan = home / "old.json"
        old_zip = home / "old.zip"
        old_plan.write_text(json.dumps(old), encoding="utf-8")
        with zipfile.ZipFile(old_zip, "w", zipfile.ZIP_DEFLATED) as out:
            for name, body in self.gen.generate(old).items():
                out.writestr(name, body)
        self.old_bytes = old_zip.read_bytes()
        (self.world / "datapacks").mkdir()
        (self.world / "datapacks" / "old.zip").write_bytes(self.old_bytes)
        (self.world / "data").mkdir()
        self.controller = self.world / "data" / "command_storage_tlc_old.dat"
        self.old_pin = pinned("validate_prior_packs").identity(old)
        self.controller_before = ctrl("installed", self.old_pin, [("geometry", 1, b"\1"), ("postflight", 1, b"\1")])
        self.controller.write_bytes(self.controller_before)
        self.level_before = level(["vanilla", "file/old.zip"], [])
        (self.world / "level.dat").write_bytes(self.level_before)
        self.catalogue = {"schema": 1, "new_namespace": "tlc_fixture", "builtin_enabled": ["vanilla"],
                          "builtin_disabled": [], "prior": [{
                              "name": "old.zip", "namespace": "tlc_old", "plan_path": str(old_plan),
                              "zip_path": str(old_zip), "plan_sha256": sha256(old_plan.read_bytes()).hexdigest(),
                              "zip_sha256": sha256(self.old_bytes).hexdigest(),
                          }]}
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
        self.catalogue_path.write_text(json.dumps(self.catalogue), encoding="utf-8")
        self.pins = {"expected_catalogue_sha256": sha(self.catalogue_path.read_bytes()), "expected_base_sha256": sha(self.base_path.read_bytes()),
                     "expected_capsule_sha256": sha(self.capsule_path.read_bytes()),
                     "expected_plan_sha256": sha(self.plan_path.read_bytes()),
                     "expected_payload_sha256": payload, "expected_base_pack_sha256": "b"*64}

    def call(self, **kw):
        return close_copy(self.world, self.capsule_path, self.base_path, self.plan_path, self.zip_path,
                          self.catalogue_path, **(self.pins | kw))

    def test_exact_prior_preserved(self):
        result = self.call()
        self.assertEqual(result, {"status": "candidate-added-unarmed", "files_added": 1,
                                 "prior_packs": 1, "placement_authorized": False})
        self.assertEqual((self.world / "datapacks" / "old.zip").read_bytes(), self.old_bytes)
        self.assertEqual(self.controller.read_bytes(), self.controller_before)
        self.assertEqual((self.world / "level.dat").read_bytes(), self.level_before)
        self.assertEqual((self.world / "datapacks" / "tlc_fixture.zip").read_bytes(), self.zip_path.read_bytes())
        with self.assertRaises((ValueError, OSError)):
            self.call()

    def test_extra_or_nonterminal_or_unknown_storage_even_with_exact_base(self):
        unknown = self.world / "datapacks" / "unknown.zip"
        unknown.touch()
        self.pin()
        with self.assertRaises(ValueError):
            self.call()
        unknown.unlink()
        self.controller.write_bytes(ctrl("armed", self.old_pin))
        self.pin()
        with self.assertRaises(ValueError):
            self.call()
        self.controller.write_bytes(self.controller_before)
        (self.world / "data" / "command_storage_tlc_fixture.dat").write_bytes(b"fixture previous storage")
        self.pin()
        with self.assertRaises(ValueError):
            self.call()
        self.assertFalse((self.world / "datapacks" / "tlc_fixture.zip").exists())

    def test_wrong_namespace_and_pin(self):
        with self.assertRaises(ValueError):
            self.call(expected_catalogue_sha256="a"*64)
        self.catalogue["new_namespace"] = "tlc_different"
        self.pin()
        with self.assertRaises(ValueError):
            self.call()

    def test_after_link_controller_drift_quarantines(self):
        real = os.link
        def drift(src, dst):
            real(src, dst)
            self.controller.write_bytes(ctrl("armed", self.old_pin))
        with patch("add_candidate_pack_multi.os.link", drift):
            with self.assertRaises(CandidateUncertain):
                self.call()
        self.assertTrue((self.world / "datapacks" / "tlc_fixture.zip").exists())


if __name__ == "__main__":
    unittest.main()

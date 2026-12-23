import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"server"))
from check_capsule_preflight import preflight, SCOPE


class CapsuleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name).resolve()
        self.world = home / "world"
        self.world.mkdir()
        (self.world / "level.dat").write_bytes(b"fixture")
        self.base_path = home / "base.json"
        self.capsule_path = home / "capsule.json"
        self.payload = home / "payload"
        self.payload.write_bytes(b"opaque fixture bytes")
        self.payload_pin = hashlib.sha256(self.payload.read_bytes()).hexdigest()
        self.base = dict(schema=1, source_lineage="fixture-a", source_release="fixture-r1",
                         base_pack_sha256="b" * 64, world_tree_sha256="c" * 64, copy_scope=SCOPE)
        self.capsule = {key: self.base[key] for key in ("schema", "source_lineage", "source_release", "base_pack_sha256")}
        self.capsule.update(lot_id="lot-a", lot_version="v1", selection={"chunks": [[0, 0]], "halo": 0},
                            author_payload_sha256=self.payload_pin)
        self.write()

    def write(self):
        self.base_path.write_text(json.dumps(self.base), encoding="utf-8")
        self.capsule_path.write_text(json.dumps(self.capsule), encoding="utf-8")
        self.capsule_pin = hashlib.sha256(self.capsule_path.read_bytes()).hexdigest()
        self.base_pin = hashlib.sha256(self.base_path.read_bytes()).hexdigest()

    def call(self, **kw):
        return preflight(self.world, self.capsule_path, self.base_path, self.payload,
                         **({"expected_capsule_sha256": self.capsule_pin, "expected_base_sha256": self.base_pin,
                             "expected_payload_sha256": self.payload_pin} | kw))

    def test_pinned_empty_copy_produces_aggregate_only(self):
        result = self.call()
        self.assertEqual(self.call(), result)
        self.assertEqual(result["status"], "preflight-only")
        self.assertEqual((result["selected_chunks"], result["layers"]), (1, 3))
        self.assertEqual(set(result), {"schema", "status", "selected_chunks", "layers",
                         "bound_receipt_sha256", "placement_authorized", "full_world_identity_verified"})
        self.assertFalse(result["placement_authorized"])
        self.assertFalse(result["full_world_identity_verified"])

    def test_wrong_pins_pack_lineage_release_and_scope(self):
        for field in ("source_lineage", "source_release", "base_pack_sha256"):
            previous = self.capsule[field]
            self.capsule[field] = "d" * 64
            self.write()
            with self.assertRaises(ValueError):
                self.call()
            self.capsule[field] = previous
        self.base["copy_scope"] = "live"
        self.write()
        with self.assertRaisesRegex(ValueError, "base-scope"):
            self.call()
        with self.assertRaisesRegex(ValueError, "pin-mismatch"):
            self.call(expected_base_sha256="f" * 64)

    def test_payload_tamper_and_midflight_mutation(self):
        with self.assertRaisesRegex(ValueError, "input-changed"):
            self.call(_between=lambda: self.payload.write_bytes(b"changed"))
        with self.assertRaisesRegex(ValueError, "pin-mismatch"):
            self.call()

    def test_capsule_pin_and_prior_selected_absence_on_rerun(self):
        pin = self.call()["bound_receipt_sha256"]
        self.assertEqual(self.call(expected_preflight_sha256=pin)["bound_receipt_sha256"], pin)
        with self.assertRaisesRegex(ValueError, "pin-mismatch"):
            self.call(expected_capsule_sha256="e" * 64)
        # Selected slot remains empty, but the touched region's bytes changed.
        directory = self.world / "region"
        directory.mkdir()
        (directory / "r.0.0.mca").write_bytes(bytes(2 * 4096))
        self.assertNotEqual(self.call()["bound_receipt_sha256"], pin)
        with self.assertRaisesRegex(ValueError, "stale-preflight"):
            self.call(expected_preflight_sha256=pin)

    def test_world_and_private_paths_and_duplicates_rejected_before_any_read(self):
        for folder in (self.world, self.world / "playerdata", self.world.parent / "StAtS"):
            if not folder.exists():
                folder.mkdir()
            path = folder / "fixture.dat"
            path.write_bytes(b"synthetic should not be read")
            with patch("check_capsule_preflight.sealed_read") as read:
                with self.assertRaises(ValueError):
                    preflight(self.world, self.capsule_path, self.base_path, path,
                              expected_capsule_sha256=self.capsule_pin, expected_base_sha256=self.base_pin,
                              expected_payload_sha256=self.payload_pin)
                read.assert_not_called()
        alias = self.capsule_path.parent / "elsewhere" / ".." / self.capsule_path.name
        with patch("check_capsule_preflight.sealed_read") as read:
            with self.assertRaisesRegex(ValueError, "distinct"):
                preflight(self.world, self.capsule_path, self.base_path, alias,
                          expected_capsule_sha256=self.capsule_pin, expected_base_sha256=self.base_pin,
                          expected_payload_sha256=self.payload_pin)
            read.assert_not_called()
        (self.world / "session.lock").touch()
        with patch("check_capsule_preflight.sealed_read") as read:
            with self.assertRaisesRegex(ValueError, "lock"):
                self.call()
            read.assert_not_called()

    def test_region_occupancy_and_lock(self):
        directory = self.world / "poi"
        directory.mkdir()
        path = directory / "r.0.0.mca"
        sample = bytearray(3 * 4096)
        sample[0:4] = (0x201).to_bytes(4, "big")
        sample[4096:4100] = (1).to_bytes(4, "big")
        path.write_bytes(sample)
        with self.assertRaisesRegex(ValueError, "selection-occupied"):
            self.call()
        path.unlink()
        (self.world / "session.lock").touch()
        with self.assertRaisesRegex(ValueError, "lock"):
            self.call()


if __name__ == "__main__":
    unittest.main()

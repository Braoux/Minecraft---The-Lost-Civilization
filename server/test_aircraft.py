"""Offline regression tests, no Docker, Internet or Minecraft."""
import copy
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
import zipfile

from prepare_aircraft import NAME, compose, load_inputs, pack_bytes, prepare, roster


class AircraftCandidateTests(unittest.TestCase):
    def test_exact_additive_pack(self):
        core, civil, lock = load_inputs()
        before = copy.deepcopy(core)
        data = pack_bytes(core, civil, lock)
        self.assertEqual(data, pack_bytes(core, civil, lock))
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertEqual(z.namelist(), ["modrinth.index.json"])
            index = json.loads(z.read("modrinth.index.json"))
        self.assertEqual(index["files"], before["files"] + civil["files"])
        self.assertEqual(index["dependencies"], before["dependencies"])
        self.assertEqual(core, before)
        self.assertTrue(all(f["env"] == {"client": "required", "server": "required"} for f in index["files"]))

    def test_changed_aircraft_refused(self):
        core, civil, lock = load_inputs()
        civil["files"][0]["hashes"]["sha1"] = "0" * 40
        with self.assertRaises(ValueError):
            pack_bytes(core, civil, lock)

    def test_changed_lab_lock_refused(self):
        core, civil, lock = load_inputs()
        next(iter(lock["runtime"]["core_artifacts"].values()))["bytes"] += 1
        with self.assertRaises(ValueError):
            pack_bytes(core, civil, lock)

    def test_no_production_mount(self):
        cfg = compose("Braucks,Sara", "test")
        svc = cfg["services"]["minecraft"]
        self.assertEqual(cfg["name"], "tlc-aircraft-copy-r1")
        self.assertEqual(svc["ports"], ["127.0.0.1:25580:25565"])
        self.assertEqual([x["source"] for x in svc["volumes"]], ["./data", "./" + NAME])
        self.assertEqual(svc["environment"]["ONLINE_MODE"], "TRUE")
        self.assertEqual(svc["environment"]["ENABLE_WHITELIST"], "TRUE")
        self.assertEqual(svc["environment"]["ALLOW_FLIGHT"], "TRUE")
        self.assertEqual(svc["environment"]["EULA"], "${EULA:-FALSE}")
        for value in ("", "one,ONE", "x", "abc,def,ghi,jkl,mno", "abc;def"):
            with self.assertRaises(ValueError):
                roster(value)

    def fixture(self, root):
        src = root / "alpha-fixture.tar"
        with tarfile.open(src, "w", format=tarfile.USTAR_FORMAT) as tar:
            for name, body in {"world/level.dat": b"synthetic-level", "world/playerdata/x.dat": b"opaque-test",
                               "world/session.lock": b"lock"}.items():
                info = tarfile.TarInfo(name)
                info.size = len(body)
                tar.addfile(info, io.BytesIO(body))
        raw = src.read_bytes()
        src.with_suffix(".tar.sha256").write_text(hashlib.sha256(raw).hexdigest() + "  " + src.name + "\n")
        return src, raw

    def test_restore_and_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src, raw = self.fixture(root)
            target = root / "copy"
            receipt = prepare(src, target, "Braucks")
            self.assertEqual(src.read_bytes(), raw)
            self.assertEqual((target / "data/world/playerdata/x.dat").read_bytes(), b"opaque-test")
            self.assertFalse((target / "data/world/session.lock").exists())
            self.assertEqual(receipt["world_files"], 2)
            self.assertFalse(receipt["runtime_verified"])
            self.assertTrue((target / "compose.json").is_file())
            self.assertEqual(hashlib.sha256((target / NAME).read_bytes()).hexdigest(), receipt["pack_sha256"])
            with self.assertRaises(ValueError):
                prepare(src, target, "Braucks")
            self.assertEqual((target / "data/world/level.dat").read_bytes(), b"synthetic-level")

    def test_corrupt_backup_does_not_create_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src, raw = self.fixture(root)
            src.write_bytes(b"X" + raw[1:])
            with self.assertRaises(ValueError):
                prepare(src, root / "copy", "Braucks")
            self.assertFalse((root / "copy").exists())


if __name__ == "__main__":
    unittest.main()

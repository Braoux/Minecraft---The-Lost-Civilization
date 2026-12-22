"""Offline Lab Space checks: python -B pack/test_space.py."""
import copy
import io
import json
from pathlib import Path
import unittest
import zipfile

from build import build
from build_space import pack

HERE = Path(__file__).parent

class SpacePackTest(unittest.TestCase):
    def setUp(self):
        self.base = json.loads((HERE / "core.index.json").read_text(encoding="utf-8"))
        self.add = json.loads((HERE / "space.index.json").read_text(encoding="utf-8"))

    def test_isolated_and_deterministic(self):
        core = build(self.base, "core")
        create = build(self.base, "create")
        original = copy.deepcopy(self.base)
        output = pack(self.base, self.add)
        self.assertEqual(pack(self.base, self.add), output)
        self.assertEqual(self.base, original)
        self.assertEqual(build(self.base, "core"), core)
        self.assertEqual(build(self.base, "create"), create)
        with zipfile.ZipFile(io.BytesIO(output)) as archive:
            self.assertEqual(archive.namelist(), ["modrinth.index.json"])
            index = json.loads(archive.read("modrinth.index.json"))
        files = index["files"]
        self.assertEqual(index["dependencies"], original["dependencies"])
        self.assertEqual(files, original["files"] + self.add)
        self.assertEqual([x for x in files if x["env"]["client"] == "required"], original["files"] + self.add[:1])
        self.assertTrue(all(x["env"]["server"] == "required" for x in files))

    def test_refusals(self):
        for kind in ("side", "url", "hash", "count", "valid_hash", "size"):
            with self.subTest(kind=kind):
                add = copy.deepcopy(self.add)
                if kind == "side":
                    add[1]["env"]["client"] = "required"
                elif kind == "url":
                    add[0]["downloads"][0] += "x"
                elif kind == "hash":
                    add[0]["hashes"]["sha1"] = "bad"
                elif kind == "valid_hash":
                    add[0]["hashes"]["sha1"] = "0"*40
                elif kind == "size":
                    add[0]["fileSize"] += 1
                else:
                    add.pop()
                with self.assertRaises(ValueError):
                    pack(self.base, add)

    def test_core_drift(self):
        for kind in ("hash","format-bool","extra-root"):
            with self.subTest(kind=kind):
                base=copy.deepcopy(self.base)
                if kind=="hash":base["files"][0]["hashes"]["sha512"]="0"*128
                elif kind=="format-bool":base["formatVersion"]=True
                else:base["unapproved"]="value"
                with self.assertRaises(ValueError):
                    pack(base,self.add)

if __name__ == "__main__":
    unittest.main()

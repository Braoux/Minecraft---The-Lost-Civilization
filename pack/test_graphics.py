import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from build_graphics import (
    FLUIDE, IMMERSION, HORIZON, PROFILES, load_inputs, index_for, packs,
    verify_artifacts, options_for,
)


class GraphicsPackTests(unittest.TestCase):
    def setUp(self):
        self.base, self.lock = load_inputs()

    def test_exact_profiles_and_parity(self):
        for profile, keys in PROFILES.items():
            index = index_for(self.base, self.lock, profile)
            self.assertEqual(index["dependencies"], self.base["dependencies"])
            self.assertEqual(index["files"], self.base["files"] + [self.lock[k]["file"] for k in keys])
            self.assertEqual([x for x in index["files"] if x["env"]["server"] == "required"], self.base["files"])
            self.assertTrue(all(x["env"] == {"client": "required", "server": "unsupported"} for x in index["files"][3:]))
        self.assertEqual(tuple(map(len, (FLUIDE, IMMERSION, HORIZON))), (1, 5, 7))

    def test_reproducibility_and_no_mutation(self):
        before = copy.deepcopy((self.base, self.lock))
        self.assertEqual(packs(self.base, self.lock), packs(self.base, self.lock))
        self.assertEqual((self.base, self.lock), before)

    def test_archive_has_no_binaries_world_or_server_overrides(self):
        for profile, data in packs(self.base, self.lock).items():
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                self.assertEqual(archive.namelist(), ["modrinth.index.json", "client-overrides/options.txt"])
                self.assertEqual(json.loads(archive.read("modrinth.index.json")), index_for(self.base, self.lock, profile))
                options = archive.read("client-overrides/options.txt").decode()
                self.assertIn("maxFps:60", options)
                self.assertEqual("FreshAnimations" in options, profile != "fluide")

    def test_no_shader_old_sodium_or_other_engine(self):
        for profile in PROFILES:
            paths = [f["path"].lower() for f in index_for(self.base, self.lock, profile)["files"]]
            self.assertFalse(any(token in p for token in ("iris", "optifine", "embeddium", "sodium-neoforge-0.6", "distanthorizons") for p in paths))

    def test_reject_server_side_addition(self):
        self.lock["particular"]["file"]["env"]["server"] = "required"
        with self.assertRaises(ValueError):
            packs(self.base, self.lock)

    def test_reject_unknown_version_or_filename(self):
        for key in ("version_id",):
            wrong = copy.deepcopy(self.lock)
            wrong["sodium"][key] = "Pb3OXVqC"
            with self.assertRaises(ValueError):
                packs(self.base, wrong)
        self.lock["sodium"]["file"]["path"] = "mods/other.jar"
        with self.assertRaises(ValueError):
            packs(self.base, self.lock)

    def test_reject_url_path_and_traversal(self):
        for url in ("http://cdn.modrinth.com/a", "https://evil.example/a", "https://cdn.modrinth.com/a?redirect=x"):
            wrong = copy.deepcopy(self.lock)
            wrong["sodium"]["file"]["downloads"] = [url]
            with self.assertRaises(ValueError):
                packs(self.base, wrong)
        self.lock["fresh-animations"]["file"]["path"] = "../world.zip"
        with self.assertRaises(ValueError):
            packs(self.base, self.lock)

    def test_missing_dependency(self):
        with patch.dict(PROFILES, {"broken": ("sodium", "emf")}):
            with self.assertRaisesRegex(ValueError, "missing dependency"):
                index_for(self.base, self.lock, "broken")

    def test_unknown_profile_and_invalid_hash(self):
        with self.assertRaises(ValueError):
            index_for(self.base, self.lock, "cinematic")
        self.lock["etf"]["file"]["hashes"]["sha512"] = "0" * 127
        with self.assertRaises(ValueError):
            packs(self.base, self.lock)

    def test_artifact_missing_and_bad_size(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            with self.assertRaisesRegex(ValueError, "missing artifact"):
                verify_artifacts(self.base, self.lock, folder)
            (folder / self.base["files"][0]["path"].split("/")[-1]).write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError, "size mismatch"):
                verify_artifacts(self.base, self.lock, folder)

    def test_default_pack_selection(self):
        self.assertNotIn("resourcePacks", options_for("fluide"))
        for profile in ("immersion", "horizon"):
            line = next(x for x in options_for(profile).splitlines() if x.startswith("resourcePacks:"))
            self.assertEqual(json.loads(line.partition(":")[2]), ["vanilla", "file/FreshAnimations_v1.11.3_1.20+.zip"])


if __name__ == "__main__":
    unittest.main()

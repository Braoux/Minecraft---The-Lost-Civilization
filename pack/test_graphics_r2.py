import copy
import io
import json
import tomllib
import unittest
from unittest.mock import patch
import zipfile

import build_graphics_r2 as r2


class GraphicsR2(unittest.TestCase):
    def setUp(self):
        self.base, self.first, self.second = r2.load()

    def index(self, p):
        return r2.index_for(self.base, self.first, self.second, p)

    def test_exact_profiles_and_parity(self):
        self.assertEqual(list(r2.PROFILES), ["fluide", "immersion", "qualite", "panorama"])
        self.assertEqual([len(self.index(p)["files"]) for p in r2.PROFILES], [5, 11, 13, 14])
        for p, (first, additions) in r2.PROFILES.items():
            files = self.index(p)["files"]
            self.assertEqual(files, r2.r1.index_for(self.base, self.first, first)["files"] +
                             [self.second[k]["file"] for k in additions])
            self.assertEqual([f for f in files if f["env"]["server"] == "required"], self.base["files"])
            self.assertTrue(all(f["env"] == r2.SIDE for f in files[3:]))

    def test_r1_never_mutated(self):
        before = copy.deepcopy((self.base, self.first, self.second))
        self.assertEqual(r2.archives(*before), r2.archives(self.base, self.first, self.second))
        self.assertEqual((self.base, self.first, self.second), before)

    def test_lab_is_separate_and_exact(self):
        index = self.index(r2.LAB)
        paths = [f["path"] for f in index["files"]]
        self.assertEqual(len(paths), 16)
        self.assertEqual([f for f in index["files"] if f["env"]["server"] == "required"], r2.union_server())
        self.assertTrue(any("create_submarine-3.4.8" in x for x in paths))
        self.assertTrue(any("adastra-1.21.1-1.16.26" in x for x in paths))
        self.assertTrue(any("sodium-neoforge-0.8.12" in x for x in paths))
        self.assertFalse(any("particlerain" in x or "DistantHorizons" in x or "better-clouds" in x for x in paths))
        self.assertNotIn(r2.LAB, r2.archives(self.base, self.first, self.second))
        self.assertIn(r2.LAB, r2.archives(self.base, self.first, self.second, include_lab=True))

    def test_client_only_archives(self):
        for p, data in r2.archives(self.base, self.first, self.second, include_lab=True).items():
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                self.assertEqual(json.loads(z.read("modrinth.index.json")), self.index(p))
                self.assertTrue(all(n == "modrinth.index.json" or n.startswith("client-overrides/") for n in z.namelist()))
                self.assertTrue(all(not n.endswith((".jar", ".zip")) for n in z.namelist()))

    def test_dynamic_lighting_modes(self):
        for profile, mode in (("immersion", "fast"), ("qualite", "fancy"), ("panorama", "fancy"), (r2.LAB, "fast")):
            d = tomllib.loads(r2.client_overrides(profile)["client-overrides/config/lambdynlights.toml"])
            self.assertEqual(d["mode"], mode)
            self.assertTrue(d["light_sources"]["self"])
            self.assertTrue(d["light_sources"]["water_sensitive_check"])
        self.assertNotIn("client-overrides/config/lambdynlights.toml", r2.client_overrides("fluide"))

    def test_lod_no_generation_or_updater(self):
        for p in [*r2.PROFILES, r2.LAB]:
            cfg = r2.client_overrides(p)
            self.assertEqual("client-overrides/config/DistantHorizons.toml" in cfg, p == "panorama")
        d = tomllib.loads(r2.DH_CONFIG)
        self.assertEqual(d["common"]["worldGenerator"]["generatorPlan"], "DISABLED")
        self.assertEqual(d["common"]["worldGenerator"]["chunkGeneratorMode"], "PRE_EXISTING_ONLY")
        self.assertEqual(d["client"]["threadPresetSetting"], "LOW_IMPACT")
        self.assertEqual(d["client"]["advanced"]["graphics"]["quality"]["lodChunkRenderDistanceRadius"], 64)
        self.assertFalse(d["client"]["advanced"]["autoUpdater"]["enableAutoUpdater"])
        self.assertFalse(d["client"]["advanced"]["autoUpdater"]["enableSilentUpdates"])
        with patch.object(r2, "DH_CONFIG", r2.DH_CONFIG.replace('generatorPlan = "DISABLED"', 'generatorPlan = "SURFACE_ONLY"')):
            with self.assertRaises(ValueError):
                r2.pack_bytes(self.index("panorama"), "panorama")

    def test_forbidden_shader_legacy_sodium_ssrd_and_api(self):
        for p in [*r2.PROFILES, r2.LAB]:
            paths = [f["path"].lower() for f in self.index(p)["files"]]
            self.assertFalse(any(t in x for x in paths for t in ("iris", "embeddium", "optifine", "sodium-neoforge-0.6", "ssrd", "sodium-options", "fabric-api")))

    def test_wrong_version_and_side_fail(self):
        wrong = copy.deepcopy(self.second)
        wrong["lod"]["version_id"] = "tEprc6zx"
        with self.assertRaises(ValueError):
            r2.validate_lock(wrong)
        wrong = copy.deepcopy(self.second)
        wrong["weather"]["file"]["env"]["server"] = "required"
        with self.assertRaises(ValueError):
            r2.validate_lock(wrong)

    def test_wrong_hash_and_url_fail(self):
        wrong = copy.deepcopy(self.second)
        wrong["lod"]["file"]["hashes"]["sha1"] = "bad"
        with self.assertRaises(ValueError):
            r2.validate_lock(wrong)
        wrong = copy.deepcopy(self.second)
        wrong["lod"]["file"]["downloads"] = ["https://unknown.example/DistantHorizons.jar"]
        with self.assertRaises(ValueError):
            r2.validate_lock(wrong)

    def test_r1_untouched_profiles_and_no_labs_mixed(self):
        self.assertEqual(len(r2.r1.packs(self.base, self.first)), 3)
        self.assertEqual(len(r2.archives(self.base, self.first, self.second)), 4)
        with self.assertRaises(ValueError):
            self.index("ssrd-live")


if __name__ == "__main__":
    unittest.main()

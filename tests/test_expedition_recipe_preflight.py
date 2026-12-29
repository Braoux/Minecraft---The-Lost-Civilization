import hashlib
import importlib.util
import io
import json
from pathlib import Path
import stat
import struct
import unittest
from unittest.mock import patch
import warnings
import zipfile

SOURCE = Path(__file__).resolve().parents[1] / "tools" / "expedition-recipe-preflight.py"
spec = importlib.util.spec_from_file_location("recipe_preflight", SOURCE)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

R = "data/fiction/recipe/example.json"
S = "data/fiction/structure/example.nbt"
X = "data/fiction/recipe/another.json"
RAW = b'{"type":"fiction:example"}'
META = m.META
SHA = lambda x: hashlib.sha256(x).hexdigest()


def pack(entries, *, meta=META, compression=zipfile.ZIP_STORED):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", compression=compression) as z:
        z.writestr("pack.mcmeta", meta)
        for key, raw in entries:
            z.writestr(key, raw)
    return b.getvalue()


def pin(blob):
    return blob, SHA(blob)


class PreflightTests(unittest.TestCase):
    def setUp(self):
        # A fictitious single recipe exercises comparison without private archives.
        # The production exact five-resource pin table is unchanged outside this test.
        self.p = patch.object(m, "RECIPES", {R: (len(RAW), SHA(RAW))})
        self.p.start()
        self.addCleanup(self.p.stop)
        self.candidate = pack([(R, RAW)])

    def inspect(self, *refs):
        return m.inspect(*pin(self.candidate), tuple(pin(x) for x in refs))

    def test_disjoint_not_permission(self):
        o = self.inspect(pack([(S, b"example")]))
        self.assertEqual(o["state"], "NO_MATCH_IN_SUPPLIED_ARCHIVES")
        self.assertFalse(o["install_authorized"])
        self.assertEqual(o["external_coverage"], "UNKNOWN")

    def test_identical_do_not_stack(self):
        o = self.inspect(pack([(R, RAW)], compression=zipfile.ZIP_DEFLATED))
        self.assertEqual(o["state"], "IDENTICAL_OVERLAP_DO_NOT_STACK")
        self.assertEqual(o["identical_occurrences"], 1)

    def test_conflict(self):
        o = self.inspect(pack([(R, b"other")]))
        self.assertEqual(o["state"], "DIFFERING_CANDIDATE_RESOURCE_HOLD")
        self.assertEqual(o["different_occurrences"], 1)

    def test_duplicate_baseline_unrelated(self):
        a = pack([(S, b"same")])
        b = pack([(S, b"same"), (X, b"other")])
        o = self.inspect(a, b)
        self.assertEqual(o["state"], "BASELINE_DUPLICATE_RESOURCE_HOLD")
        self.assertEqual(o["baseline_duplicate_paths"], 1)
        self.assertEqual(o["baseline_divergent_paths"], 0)

    def test_divergent_baseline_unrelated(self):
        o = self.inspect(pack([(S, b"a")]), pack([(S, b"b")]))
        self.assertEqual(o["baseline_divergent_paths"], 1)

    def test_same_candidate_reference(self):
        o = self.inspect(self.candidate)
        self.assertEqual(o["state"], "IDENTICAL_OVERLAP_DO_NOT_STACK")

    def test_duplicate_reference_rejected(self):
        a = pack([(S, b"a")])
        with self.assertRaises(m.Refusal):
            self.inspect(a, a)

    def test_no_references_rejected(self):
        with self.assertRaises(m.Refusal):
            self.inspect()

    def test_pins(self):
        with self.assertRaises(m.Refusal):
            m.inspect(self.candidate, "0" * 64, (pin(pack([(S,b"x")])),))
        with self.assertRaises(m.Refusal):
            m.inspect(*pin(self.candidate), ((pack([(S,b"x")]), "0"*64),))

    def test_candidate_exact_metadata_and_bytes(self):
        for blob in [pack([(R,b"other")]),pack([(R,RAW),(X,b"x")]),
                     pack([(R,RAW)],meta=b'{"pack":{"description":"other","pack_format":48}}')]:
            with self.subTest():
                with self.assertRaises(m.Refusal):
                    m.inspect(*pin(blob), (pin(pack([(S,b"x")])),))

    def test_reject_aliases_and_unsupported_types(self):
        for name in ["data/fiction/recipe/../example.json",
                     "data/Fiction/recipe/example.json", "data/fiction/recipe/a//b.json",
                     "data/fiction/functions/a.mcfunction", "data/fiction/tags/recipe/a.json",
                     "/data/fiction/recipe/example.json", "world/level.dat"]:
            with self.subTest(name=name):
                with self.assertRaises(m.Refusal):
                    self.inspect(pack([(name,b"x")]))

    def test_duplicate_members(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            blob = pack([(R,RAW),(R,b"x")])
        with self.assertRaises(m.Refusal):
            self.inspect(blob)

    def test_reject_overlay_filter_and_duplicate_json_keys(self):
        for meta in [b'{"pack":{"description":"x","pack_format":48},"filter":{}}',
                     b'{"pack":{"description":"x","pack_format":48},"overlays":{}}',
                     b'{"pack":{"description":"x","pack_format":48,"pack_format":48}}',
                     b'{"pack":{"description":"x","pack_format":true}}']:
            with self.subTest():
                with self.assertRaises(m.Refusal):
                    self.inspect(pack([(S,b"x")],meta=meta))

    def test_reject_symlink(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            z.writestr("pack.mcmeta",META)
            zi=zipfile.ZipInfo(S)
            zi.create_system=3
            zi.external_attr=(stat.S_IFLNK|0o777)<<16
            z.writestr(zi,b"other")
        with self.assertRaises(m.Refusal):
            self.inspect(b.getvalue())

    def test_reject_extra_trailer_and_bad_local_crc(self):
        a=pack([(S,b"x")])
        changed=bytearray(a)
        struct.pack_into("<I",changed,14,0)
        for blob in (b"prefix"+a,a+b"x",bytes(changed)):
            with self.subTest():
                with self.assertRaises(m.Refusal):
                    self.inspect(blob)

    def test_reject_central_disk_start(self):
        blob = bytearray(pack([(S,b"x")]))
        central = struct.unpack_from("<I",blob,len(blob)-22+16)[0]
        struct.pack_into("<H",blob,central+34,1)
        with self.assertRaises(m.Refusal):
            self.inspect(bytes(blob))

    def test_reject_final_central_name_overrun(self):
        blob = bytearray(pack([(S,b"x")]))
        end = len(blob)-22
        central = struct.unpack_from("<I",blob,end+16)[0]
        n, extra, comment = struct.unpack_from("<3H",blob,central+28)
        last = central+46+n+extra+comment
        size = struct.unpack_from("<H",blob,last+28)[0]
        self.assertEqual(last+46+size,end)
        struct.pack_into("<H",blob,last+28,size+1)
        with self.assertRaises(m.Refusal):
            self.inspect(bytes(blob))

    def test_reject_local_central_version_disagreement(self):
        blob = bytearray(pack([(S,b"x")]))
        version = struct.unpack_from("<H",blob,4)[0]
        struct.pack_into("<H",blob,4,10 if version == 20 else 20)
        with self.assertRaises(m.Refusal):
            self.inspect(bytes(blob))

    def test_reject_description_control_or_surrogate(self):
        for description in ("line\\nnext", "\\ud800"):
            meta = ('{"pack":{"description":"' + description + '","pack_format":48}}').encode("ascii")
            with self.subTest():
                with self.assertRaises(m.Refusal):
                    self.inspect(pack([(S,b"x")],meta=meta))

    def test_expanded_bound(self):
        a=pack([(S,b"x"*m.MAX_EXPANDED)],compression=zipfile.ZIP_DEFLATED)
        with self.assertRaises(m.Refusal):
            self.inspect(a)

class ProductionPinsTest(unittest.TestCase):
    def test_exact_public_selection(self):
        manifest = SOURCE.parents[1] / "docs" / "design" / "expedition-materials-selection-v1.json"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        group = [c for c in data["candidate_sets"] if c["candidate"] == "recipes"]
        self.assertEqual(len(group),1)
        self.assertEqual(group[0]["resource_count"],5)
        self.assertEqual(m.RECIPES,{r["resource_path"]:(r["bytes"],r["sha256"])
                                    for r in group[0]["resource_paths"]})

if __name__ == "__main__":
    unittest.main()

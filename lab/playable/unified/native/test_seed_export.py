"""Offline-only exporter guards; synthetic byte fixtures, not a game test."""
import gzip
import json
from pathlib import Path
import shutil
import struct
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import seed_export as e

NBT=gzip.compress(b"\x0a\x00\x00\x00",mtime=0)
def page(sector,slots):
    raw=bytearray(4096+sector*len(slots))
    for j,i in enumerate(slots):
        start=4096//sector+j
        struct.pack_into(">I",raw,4*i,(start<<8)|1)
        struct.pack_into(">I",raw,start*sector,len(NBT)+1)
        raw[start*sector+5:start*sector+5+len(NBT)]=NBT
    return bytes(raw)
def marker(i):return f"00000000-0000-0000-0000-{i:012x}\n".encode()
POSE=b"0x1.0p0\n-0x0.0p0\n0x1.0p-2\n"
MARK={".attempt":b"ONE CLOSED INSTALL\n",".cart":marker(1),".stocks":b"".join(marker(i) for i in (2,3,4)),
    ".camp-stock":marker(5)+marker(6),".train-stock":marker(7)+POSE,".crew-train-stock":marker(8)+POSE,
    ".ground-stock":marker(9)+b"0\n",".naval-stock":marker(10)+b"1\n"+POSE}
class TestSeedExport(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.base=Path(self.temp.name).resolve()
        self.source=self.base/"seed";self.world=self.source/e.WORLD;self.world.mkdir(parents=True)
        self.put("level.dat",NBT);self.put("session.lock",bytes.fromhex("e29883"))
        self.put("data/sable_sub_level_occupancy.dat",NBT)
        self.put("sublevels/r.0.0.slvlr",page(128,[0,1]))
        self.put("sublevels/r.0.0.0.slvls",page(4096,[0,1]))
        self.put("entities/r.0.0.mca",b"");self.put("region/r.-10.20.mca",bytes(8192))
        for dim in e.DIMS:(self.world/"dimensions"/"ad_astra"/dim).mkdir(parents=True)
        for dim in ("DIM1","DIM-1"):(self.world/dim/"sublevels").mkdir(parents=True)
        for n,b in e.pack_build().items():self.put(e.PACK+n,b)
        (self.world/"playerdata").mkdir()
        for n,b in MARK.items():(self.source/n).write_bytes(b)
        self.cold=self.base/"cold";shutil.copytree(self.source,self.cold)
    def tearDown(self):self.temp.cleanup()
    def put(self,n,b):
        p=self.world/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    def index(self):return {p.relative_to(self.world).as_posix():e.sha(p.read_bytes()) for p in self.world.rglob("*") if p.is_file()}
    def export(self,name="out",original=None,expected=None):
        return e.export(source=self.source,cold=self.cold,original=self.index() if original is None else original,
            expected_markers=MARK if expected is None else expected,destination=self.base/name,
            source_commit="a"*40,source_run="123")
    def test_exact_determinism(self):
        before=self.index()
        a=self.export("out");b=self.export("out2")
        self.assertEqual(a,b);self.assertEqual(self.index(),before)
        self.assertEqual((self.base/"out"/"seed.tar.gz").read_bytes(),(self.base/"out2"/"seed.tar.gz").read_bytes())
        with tarfile.open(self.base/"out"/"seed.tar.gz","r:gz") as tar:
            self.assertNotIn("world/session.lock",tar.getnames())
            self.assertNotIn("world/playerdata",tar.getnames())
            for n,m in MARK.items():self.assertEqual(tar.extractfile("markers/"+n).read(),m)
            self.assertFalse(json.load(tar.extractfile("manifest.json"))["player_release"])
    def test_unknown_path(self):
        for n in ("data/unknown.dat","playerdata/person.dat","stats/user.dat","advancements/example.json",
                  "serverconfig/create_submarine-server.toml","region/x.mcc","logs/latest.log","datapacks/other/pack.mcmeta",
                  "DIM1/sublevels/r.0.0.slvlr","dimensions/ad_astra/nope/data/chunks.dat"):
            with self.subTest(n=n):
                self.put(n,b"x")
                with self.assertRaises(e.Refused):self.export()
                (self.world/n).unlink()
                p=(self.world/n).parent
                while p!=self.world and not list(p.iterdir()):
                    p.rmdir();p=p.parent
    def test_missing_dimension(self):
        (self.world/"dimensions/ad_astra/mars").rmdir()
        with self.assertRaisesRegex(e.Refused,"dimensions_missing"):self.export()
    def test_exact_pack(self):
        self.put(e.PACK+"pack.mcmeta",b"altered")
        with self.assertRaisesRegex(e.Refused,"pack_content"):self.export()
    def test_changed_original(self):
        idx=self.index();self.put("level.dat",b"altered")
        with self.assertRaisesRegex(e.Refused,"world_inventory"):self.export(original=idx)
    def test_marker_tamper(self):
        (self.cold/".cart").write_bytes(marker(2))
        with self.assertRaisesRegex(e.Refused,"marker_bytes"):self.export()
    def test_marker_duplicate(self):
        bad=dict(MARK);bad[".naval-stock"]=marker(9)+b"1\n"+POSE
        for p in (self.source,self.cold):(p/".naval-stock").write_bytes(bad[".naval-stock"])
        with self.assertRaisesRegex(e.Refused,"marker_identity"):self.export(expected=bad)
    def test_sable_stale(self):
        p=self.world/"sublevels/r.0.0.slvlr";raw=bytearray(p.read_bytes());raw[-1]=1;p.write_bytes(raw)
        with self.assertRaisesRegex(e.Refused,"sable_stale_hold"):self.export()
    def test_sable_corrupt(self):
        p=self.world/"sublevels/r.0.0.slvlr";raw=bytearray(p.read_bytes());raw[0:4]=bytes([0,0,1,1]);p.write_bytes(raw)
        with self.assertRaisesRegex(e.Refused,"world_native_format"):self.export()
    def test_sable_missing_rig(self):
        self.put("sublevels/r.0.0.slvlr",page(128,[0]))
        with self.assertRaisesRegex(e.Refused,"sable_occupied"):self.export()
    def test_foreign_dimension_sable(self):
        self.put("DIM1/sublevels/r.0.0.slvlr",page(128,[0]))
        with self.assertRaisesRegex(e.Refused,"unknown_file"):self.export()
    def test_symlink(self):
        (self.world/"data"/"chunks.dat").symlink_to(self.world/"level.dat")
        with self.assertRaises(e.Refused):self.export()
    def test_hardlink(self):
        (self.world/"data"/"chunks.dat").hardlink_to(self.world/"level.dat")
        with self.assertRaises(e.Refused):self.export()
    def test_traversal_error(self):
        def error(*args,**kwargs):
            kwargs["onerror"](PermissionError("synthetic inaccessible directory"))
            yield
        with patch.object(e.os,"walk",side_effect=error):
            with self.assertRaisesRegex(e.Refused,"world_traversal"):self.export()
        self.assertFalse((self.base/"out").exists())
    def test_directory_symlink(self):
        (self.world/"DIM1"/"poi").symlink_to(self.world/"DIM-1"/"sublevels",target_is_directory=True)
        with self.assertRaisesRegex(e.Refused,"directory_link"):self.export()
    def test_preexisting_target(self):
        (self.base/"out").mkdir()
        with self.assertRaisesRegex(e.Refused,"output_exists"):self.export()
    def test_partial_cleanup(self):
        with patch.object(e,"scan",side_effect=[({},set()),e.Refused("changed")]):
            # mock must supply valid scan data to enter archive stage; source marker
            # processing is still genuine but no game evidence is asserted.
            with self.assertRaises(e.Refused):self.export()
        self.assertFalse((self.base/"out").exists())
if __name__=="__main__":unittest.main()

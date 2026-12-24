"""Offline-only exporter guards; synthetic byte fixtures, not a game test."""
import gzip
import json
import re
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
def command_nbt(fields):
    def name(t,n):
        b=n.encode("ascii");return bytes([t])+struct.pack(">H",len(b))+b
    body=name(10,"")+name(10,"data")+name(10,"contents")+name(10,"state")
    for n,(tag,val) in fields.items():
        body+=name(tag,n)+struct.pack(">b" if tag==1 else ">i",val)
    body+=b"\0\0\0"+name(3,"DataVersion")+struct.pack(">i",3955)+b"\0"
    return gzip.compress(body,mtime=0)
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
        for n,state in e.COMMAND_NBT.items():self.put(n,command_nbt(state))
        self.put("sublevels/r.1.0.slvlr",page(128,[0]))
        self.put("sublevels/r.1.0.0.slvls",page(4096,[0]))
        self.put("sublevels/r.1.-3.slvlr",page(128,[0]))
        self.put("sublevels/r.1.-3.0.slvls",page(4096,[0]))
        for n in ('r.1.0.r','r.1.0.0.s','r.1.-3.r','r.1.-3.0.s'):(self.world/'sublevels'/n).mkdir()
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
    def test_exact_command_storage(self):
        self.export()
        with tarfile.open(self.base/"out"/"seed.tar.gz","r:gz") as tar:
            for n,state in e.COMMAND_NBT.items():
                self.assertEqual(tar.extractfile("world/"+n).read(),command_nbt(state))
    def test_command_storage_reject_capability(self):
        n="data/command_storage_tlc_unified.dat"
        fields=dict(e.COMMAND_NBT[n]);fields["authorized"]=(1,1)
        self.put(n,command_nbt(fields))
        with self.assertRaisesRegex(e.Refused,"command_state_content"):self.export()
    def test_command_storage_reject_type_change(self):
        n="data/command_storage_tlc_playlab.dat"
        fields=dict(e.COMMAND_NBT[n]);fields["version"]=(1,1)
        self.put(n,command_nbt(fields))
        with self.assertRaisesRegex(e.Refused,"command_state_content"):self.export()
    def test_command_storage_reject_missing(self):
        (self.world/"data/command_storage_tlc_rail_lab.dat").unlink()
        with self.assertRaisesRegex(e.Refused,"command_state_missing"):self.export()
    def test_command_storage_unknown_diagnostic(self):
        n="data/command_storage_unknown_fixture.dat"
        self.put(n,NBT)
        with self.assertRaisesRegex(e.Refused,"unknown_data") as ctx:self.export()
        self.assertEqual(ctx.exception.category,"overworld_data")
        self.assertEqual(ctx.exception.path_sha256,e.sha(n.encode("ascii")))
        self.assertNotIn(n,str(ctx.exception))
    def test_command_storage_foreign_dimension(self):
        n="DIM1/data/command_storage_tlc_unified.dat"
        self.put(n,command_nbt(e.COMMAND_NBT["data/command_storage_tlc_unified.dat"]))
        with self.assertRaisesRegex(e.Refused,"unknown_data") as ctx:self.export()
        self.assertEqual(ctx.exception.category,"vanilla_dimension_data")
        self.assertEqual(ctx.exception.path_sha256,e.sha(n.encode("ascii")))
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
        p=self.world/"sublevels/r.1.0.slvlr";raw=bytearray(p.read_bytes());raw[-1]=1;p.write_bytes(raw)
        with self.assertRaisesRegex(e.Refused,"sable_stale_hold"):self.export()
    def test_clean_donor_unnecessary(self):
        self.assertIsNone(e.prepare_canonical(self.source,self.index(),self.base/"donor",MARK))
        self.assertFalse((self.base/"donor").exists())
    def test_canonical_stale_live_and_original(self):
        p=self.world/"sublevels/r.1.0.slvlr";raw=bytearray(p.read_bytes());raw[-1]=1;p.write_bytes(raw)
        q=self.world/"sublevels/r.1.0.0.slvls";other=bytearray(q.read_bytes());other[-1]=1;q.write_bytes(other)
        original=self.index();donor=self.base/"donor"
        wanted,receipt=e.prepare_canonical(self.source,original,donor,MARK)
        self.assertEqual(self.index(),original)
        self.assertEqual(len(receipt["pages"]),2)
        self.assertEqual(e.verify_canonical(self.source,original,donor,wanted,MARK),receipt)
        self.assertEqual((donor/e.WORLD/p.relative_to(self.world)).read_bytes(),bytes(raw[:-1])+b"\0")
        # This is only an offline proof of the export path, not native cold.
        mock_cold=self.base/"canonical-cold";shutil.copytree(donor,mock_cold)
        proof=e.export(source=donor,cold=mock_cold,original=wanted,expected_markers=MARK,
                       destination=self.base/"out",source_commit="a"*40,source_run="123",
                       canonical_context=(self.source,original,receipt))
        self.assertTrue(proof["canonical_cold"]);self.assertEqual(proof["normalization_pages"],2)
        self.assertEqual(self.index(),original)
        with tarfile.open(self.base/"out"/"seed.tar.gz","r:gz") as tar:
            self.assertEqual(tar.extractfile("world/sublevels/r.1.0.slvlr").read()[-1],0)
            self.assertEqual(json.load(tar.extractfile("manifest.json"))["canonical_receipt"],receipt)
    def test_canonical_donor_tamper(self):
        p=self.world/"sublevels/r.1.0.slvlr";raw=bytearray(p.read_bytes());raw[-1]=1;p.write_bytes(raw)
        original=self.index();donor=self.base/"donor"
        wanted,_=e.prepare_canonical(self.source,original,donor,MARK)
        p=donor/e.WORLD/"sublevels/r.1.0.slvlr";p.write_bytes(bytes(raw))
        with self.assertRaises(e.Refused):e.verify_canonical(self.source,original,donor,wanted,MARK)
    def test_canonical_refuse_unrelated_path(self):
        self.put("serverconfig/unknown.toml",b"key=42")
        with self.assertRaisesRegex(e.Refused,"unknown_file"):
            e.prepare_canonical(self.source,self.index(),self.base/"donor",MARK)
    def test_sable_corrupt(self):
        p=self.world/"sublevels/r.1.0.slvlr";raw=bytearray(p.read_bytes());raw[0:4]=bytes([0,0,1,1]);p.write_bytes(raw)
        with self.assertRaisesRegex(e.Refused,"world_native_format"):self.export()
    def test_sable_missing_rig(self):
        self.put("sublevels/r.1.0.slvlr",bytes(4096))
        with self.assertRaisesRegex(e.Refused,"sable_occupied"):self.export()
    def test_exact_finite_region_projection(self):
        source=(e.ROOT/'lab/playable/unified/native/UnifiedCoreHost.java').read_text()
        rectangles=[tuple(map(int,m)) for m in re.findall(r'addChunks\((-?\d+),(-?\d+),(-?\d+),(-?\d+)\);',source)]
        self.assertEqual(len(rectangles),11)
        self.assertIn('TICKET_RADIUS=2;',source)
        for halo in range(9):
            projected={(x>>5,z>>5) for a,b,c,d in rectangles
                for x in range((a>>4)-halo,(b>>4)+halo+1)
                for z in range((c>>4)-halo,(d>>4)+halo+1)}
            self.assertEqual(projected,e.SABLE_REGIONS)
        self.assertEqual(len(e.SABLE_REGIONS),22)
    def test_projected_empty_region_metadata(self):
        self.put('sublevels/r.8.0.slvlr',bytes(4096))
        (self.world/'sublevels/r.8.0.r').mkdir()
        self.export()
        with tarfile.open(self.base/'out'/'seed.tar.gz','r:gz') as tar:
            self.assertIn('world/sublevels/r.8.0.slvlr',tar.getnames())
            self.assertNotIn('world/sublevels/r.8.0.r',tar.getnames())
    def test_unknown_region_pair_directory_diagnostic(self):
        n='sublevels/r.8.2.r';(self.world/n).mkdir()
        with self.assertRaisesRegex(e.Refused,'unknown_directory') as ctx:self.export()
        self.assertEqual(ctx.exception.category,'overworld_sable_directory')
        self.assertEqual(ctx.exception.path_sha256,e.sha(n.encode('ascii')))
        self.assertNotIn(n,str(ctx.exception))
    def test_unknown_region_pair_file(self):
        self.put('sublevels/r.8.2.slvlr',bytes(4096))
        with self.assertRaisesRegex(e.Refused,'unknown_file'):self.export()
    def test_nonfixture_occupied_region(self):
        self.put('sublevels/r.1.0.slvlr',bytes(4096));self.put('sublevels/r.1.0.0.slvls',bytes(4096))
        self.put('sublevels/r.8.0.slvlr',page(128,[0]));self.put('sublevels/r.8.0.0.slvls',page(4096,[0]))
        with self.assertRaisesRegex(e.Refused,'sable_active_region'):self.export()
    def test_external_directory_reject_children(self):
        self.put('sublevels/r.1.0.r/0',b'no')
        with self.assertRaisesRegex(e.Refused,'unknown_file'):self.export()
    def test_foreign_dimension_directory_diagnostic(self):
        n='DIM1/sublevels/r.1.0.r';(self.world/n).mkdir()
        with self.assertRaisesRegex(e.Refused,'unknown_directory') as ctx:self.export()
        self.assertEqual(ctx.exception.category,'vanilla_dimension_sable_directory')
        self.assertEqual(ctx.exception.path_sha256,e.sha(n.encode('ascii')))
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

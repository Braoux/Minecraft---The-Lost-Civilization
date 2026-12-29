"""Synthetic source-only photo-selection and album pack contracts."""
import base64
import importlib.util
import io
import json
from pathlib import Path
import struct
import unittest
import zipfile
import zlib

path=Path(__file__).resolve().parents[1]/"tools/build-private-photo-album.py"
spec=importlib.util.spec_from_file_location("album",path)
album=importlib.util.module_from_spec(spec);spec.loader.exec_module(album)

def chunk(kind,body):
    return struct.pack(">I",len(body))+kind+body+struct.pack(">I",zlib.crc32(kind+body)&0xffffffff)

def png(color):
    data=b"".join(b"\0"+bytes(color)*128 for _ in range(128))
    return album.PNG+chunk(b"IHDR",struct.pack(">IIBBBBB",128,128,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(data))+chunk(b"IEND",b"")

def part(n,raw):
    return {"slot":"photo_"+format(n,"016x"),"approved_source_sha256":album.sha(raw),"source_base64":base64.b64encode(raw).decode("ascii")}

def input_bytes(parts):
    return album.canonical({"schema":1,"photos":parts})

class AlbumTest(unittest.TestCase):
    def setUp(self):
        self.one,self.two=png((0,100,200)),png((200,100,0))
        self.a,self.b=part(1,self.one),part(2,self.two)

    def test_selected_exact_order(self):
        raw=input_bytes([self.b,self.a])
        selected=album.selection(raw,album.sha(raw))
        self.assertEqual([x[0] for x in selected],[self.a["slot"],self.b["slot"]])
        self.assertEqual(selected[0][2],self.one)
        with self.assertRaises(ValueError):album.selection(raw,"0"*64)

    def test_invalid_selection(self):
        bads=[[],[self.a,self.a],[self.a,part(2,self.one)],
              [dict(self.a,slot="../photo_0000000000000001")],
              [dict(self.a,approved_source_sha256="0"*64)],
              [dict(self.a,source_base64=self.a["source_base64"]+"\n")],
              [dict(self.a,unreviewed="x")],
              [self.a]*9]
        for parts in bads:
            with self.subTest(parts=len(parts)), self.assertRaises((ValueError,TypeError)):
                raw=input_bytes(parts);album.selection(raw,album.sha(raw))
        duplicate=b'{"schema":1,"schema":1,"photos":[]}'
        with self.assertRaises(ValueError):album.selection(duplicate,album.sha(duplicate))

    def test_texture_strictness(self):
        album.validate_texture(self.one)
        for raw in [self.one+b"x",self.one[:-1],self.one[:33]+chunk(b"tEXt",b"private")+self.one[33:],
                    album.PNG+chunk(b"IHDR",struct.pack(">IIBBBBB",128,128,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"x"))+chunk(b"IEND",b"")]:
            with self.assertRaises((ValueError,zlib.error)):album.validate_texture(raw)

    def test_actual_pack_assembly(self):
        chosen=[(self.a["slot"],album.sha(self.one),len(self.one),self.one),(self.b["slot"],album.sha(self.two),len(self.two),self.two)]
        outputs,manifest=album.assemble(chosen,"a"*64)
        self.assertEqual((outputs,manifest),album.assemble(list(reversed(chosen)),"a"*64))
        meta=json.loads(manifest)
        self.assertTrue(meta["not_installable"])
        self.assertEqual(meta["status"],"HOLD_AUTHOR_ONLY")
        self.assertEqual(len(meta["photos"]),2)
        for row in meta["files"]:self.assertEqual(row["sha256"],album.sha(outputs[row["name"]]))
        with zipfile.ZipFile(io.BytesIO(outputs["tlc-photo-album-author-data.zip"])) as d, zipfile.ZipFile(io.BytesIO(outputs["tlc-photo-album-author-resources.zip"])) as r:
            self.assertEqual(len(d.namelist()),3)
            self.assertEqual(len(r.namelist()),3)
            self.assertEqual(json.loads(d.read("pack.mcmeta"))["pack"]["pack_format"],48)
            self.assertEqual(json.loads(r.read("pack.mcmeta"))["pack"]["pack_format"],34)
            for slot,_,_,texture in chosen:
                identity=album.NAMESPACE+":"+slot
                self.assertEqual(json.loads(d.read("data/"+album.NAMESPACE+"/painting_variant/"+slot+".json")),{"width":1,"height":1,"asset_id":identity})
                self.assertEqual(r.read("assets/"+album.NAMESPACE+"/textures/painting/"+slot+".png"),texture)
            self.assertIsNone(d.testzip());self.assertIsNone(r.testzip())

    def test_exact_converter_if_available(self):
        try: import PIL
        except ImportError:self.skipTest("Pillow unavailable; pure selection/assembly still tested")
        if PIL.__version__!="13.0.0":self.skipTest("exact pinned converter dependency unavailable")
        raw=input_bytes([self.a,self.b]);out,manifest=album.compile_album(raw,album.sha(raw))
        self.assertEqual(len(out),2);self.assertEqual(len(json.loads(manifest)["photos"]),2)
        self.assertEqual((out,manifest),album.compile_album(raw,album.sha(raw)))

if __name__=="__main__":
    unittest.main()

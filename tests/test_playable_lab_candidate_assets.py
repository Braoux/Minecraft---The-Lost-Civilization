#!/usr/bin/env python3
"""Check prepared lab candidate assets offline; never launch Minecraft."""
import gzip, hashlib, importlib.util, io, json, re, struct, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CAND=ROOT/"lab/playable/candidates"

def parse_compound(raw):
    f=io.BytesIO(raw)
    def read(n):
        b=f.read(n)
        if len(b)!=n: raise ValueError("truncated")
        return b
    def text():
        return read(struct.unpack(">H",read(2))[0]).decode()
    def value(t):
        if t==3:return struct.unpack(">i",read(4))[0]
        if t==8:return text()
        if t==9:
            k=read(1)[0]; n=struct.unpack(">i",read(4))[0]
            if not 0<=n<=10000:raise ValueError("bound")
            return [value(k) for _ in range(n)]
        if t==10:
            d={}
            while (k:=read(1)[0])!=0:
                name=text()
                if name in d: raise ValueError("duplicate")
                d[name]=value(k)
            return d
        raise ValueError("type")
    if read(1)!=b"\x0a" or text()!="":raise ValueError("root")
    ret=value(10)
    if f.read():raise ValueError("trailing")
    return ret

class Candidates(unittest.TestCase):
    def test_ground_fixture_exact(self):
        p=CAND/"ground289"
        raw=(p/"ground289_diagnostic_pad.nbt").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "f8cb41f205a07a04b13804cb89e7ff703c00f24c42beba97c0fe492d7e01ad78")
        d=parse_compound(gzip.decompress(raw))
        self.assertEqual(d["DataVersion"],3955)
        self.assertEqual(d["size"],[47,4,21])
        self.assertEqual(d["entities"],[])
        self.assertEqual(d["palette"],[{"Name":"minecraft:stone"},{"Name":"minecraft:air"}])
        cells={tuple(b["pos"]):b["state"] for b in d["blocks"]}
        self.assertEqual(len(d["blocks"]),len(cells))
        self.assertEqual(cells,{(x,y,z):int(y!=0 or 21<=x<26)
                               for x in range(47) for y in range(4) for z in range(21)})
        self.assertEqual(sum(v==0 for v in cells.values()),882)
    def test_ground_regeneration(self):
        p=CAND/"ground289"
        spec=importlib.util.spec_from_file_location("ground",p/"generate_ground289_fixture.py")
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        self.assertEqual(m.fixture(),m.fixture())
        # gzip header metadata can differ across Python versions.
        self.assertEqual(gzip.decompress(m.fixture()),gzip.decompress((p/"ground289_diagnostic_pad.nbt").read_bytes()))
    def test_chassis_unique(self):
        c=json.loads((CAND/"ground289/ground-289-v0.1.json").read_text())
        self.assertEqual(c["status"],"experimental-not-playable")
        for key,n in (("baseline",7),("candidate",24)):
            blocks=c[key]["blocks"]
            self.assertEqual(len(blocks),n)
            self.assertEqual(len({tuple(b["pos"]) for b in blocks}),n)
    def test_rail_exact_air_guards(self):
        p=CAND/"rail290/datapack"
        path=p/"data/tlc_rail_lab/function/install.mcfunction"
        s=path.read_text().splitlines()
        pat=re.compile(r"execute unless block (\d+) (\d+) (-?\d+) minecraft:air run return 0")
        found=[tuple(map(int,m.groups())) for l in s if (m:=pat.fullmatch(l))]
        self.assertEqual(len(found),525)
        self.assertEqual(set(found),{(x,y,z) for x in range(200,225) for y in range(70,73) for z in range(-3,4)})
        first_mutation=next(i for i,l in enumerate(s) if l.startswith("data modify storage"))
        self.assertTrue(all(i<first_mutation for i,l in enumerate(s) if pat.fullmatch(l)))
        self.assertEqual({str(f.relative_to(p)) for f in p.rglob("*") if f.is_file()},
                         {"pack.mcmeta","data/tlc_rail_lab/function/install.mcfunction"})
        self.assertEqual(sum(l.startswith("summon minecraft:minecart ") for l in s),1)
        self.assertFalse(any(l.startswith(("kill ","tp ","schedule ")) for l in s))
        self.assertFalse(any("installed:1b" in l for l in s))
    def test_naval_exact_recipe(self):
        p=CAND/"naval294"; raw=(p/"naval-basin-v0.1-fixture-rle.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"fd59077972baf33f92255672dd3344219712a158f7d8afe26d3a7842ee92433f")
        spec=importlib.util.spec_from_file_location("naval",p/"compile_naval294.py")
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        stats,_,_=m.exercise(json.loads((ROOT/"pack/core.index.json").read_text()),json.loads((ROOT/"pack/optional.index.json").read_text()))
        self.assertEqual(stats["recipe_sha256"],"2140d9b34da38656309fe1852ab00fa48d68f838ad1f12bc018ca76ae1661b16")
        self.assertEqual([stats[k] for k in ("cases","guard_cells","solid_cells","water_cells","boat_cells","assembly_guard_cells","profile_files")],[33,18060,2319,6003,58,80,4])
    def test_candidate_pins_and_status(self):
        catalogue=json.loads((ROOT/"lab/playable/stations.json").read_text())
        for s in catalogue["stations"]:
            if s["id"] in {"ground-single","rail","boat"}:
                f=s["fixture"]
                if f is not None and "/candidates/" in f["path"]:
                    self.assertEqual(s["status"],"experimental")
                    self.assertEqual(hashlib.sha256((ROOT/f["path"]).read_bytes()).hexdigest(),f["sha256"])
                    self.assertIsNone(s["smoke"])
                    self.assertIsNone(s["station_human"])

if __name__=="__main__":unittest.main()

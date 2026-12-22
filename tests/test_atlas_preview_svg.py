from pathlib import Path
import copy
import os
import runpy
import stat
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import json

TOOLS=Path(__file__).resolve().parents[1]/"tools"
EXE=[sys.executable,"-B",str(TOOLS/"atlas-preview-svg.py")]
COMP=runpy.run_path(str(TOOLS/"atlas-observed-network.py"))
seal=COMP["layer_pins"]
preview=runpy.run_path(str(TOOLS/"atlas-preview-svg.py"))["preview"]


def fixture(version=2):
    world=dict(world="a"*64,dimension="fixture:private_dimension")
    x,z=912345,-234567
    def point(dx,dz):return [x+dx,z+dz]
    rows=[dict(at=point(dx,dz),relief=0,hydrology="dry",protection="clear",exposure=0)
          for dx,dz in ((0,0),(1,0),(2,0),(0,1),(0,2),(1,2),(2,2),(2,1))]
    rows[3].update(relief=None,exposure=None)
    rows[5].update(hydrology="wet",protection="protected",exposure=128)
    a,b=dict(at=point(0,0),y=0),dict(at=point(2,0),y=0)
    out=[a,dict(at=point(1,0),y=0),b]
    cross=[dict(at=point(dx,dz),y=0) for dx,dz in ((0,0),(0,1),(0,2),(1,2),(2,2),(2,1),(2,0))]
    doc=dict(version=version,scope=world,observations=rows,
        layers=None,nodes=[dict(id="hidden-origin",**a),dict(id="hidden-destination",**b)],
        origin="hidden-origin",destination="hidden-destination",
        profile=dict(id="hidden-profile",priority=["length","earthwork","structures","exposure"],
            max_link=dict(length=50,earthwork=50,structures=50,exposure=50),
            max_up=3,max_down=3,max_cut=3,max_fill=3),
        routes=[dict(id=id,**{"from":f,"to":t},trace=p) for id,f,t,p in (
            ("hidden-candidate","hidden-origin","hidden-destination",out),
            ("hidden-refused","hidden-destination","hidden-origin",cross[::-1]))])
    refresh(doc);return doc


def refresh(doc):
    doc["layers"]=seal(doc["scope"],{tuple(r["at"]):r for r in doc["observations"]})


class Views(unittest.TestCase):
    def test_explicit_redaction_stable_and_layers(self):
        for v in (1,2):
            d=fixture(v);result=preview(d)
            for k in ("observations","nodes","routes"):d[k].reverse()
            self.assertEqual(preview(d),result)
            for private in (b"hidden-",b"912345",b"-234567",b"fixture:private_dimension",b"aaaaaaa",b"href",b"script"):
                self.assertNotIn(private,result)
            tree=ET.fromstring(result)
            ns={"s":"http://www.w3.org/2000/svg"}
            paths=tree.findall("s:polyline",ns)
            self.assertEqual([x.get("stroke") for x in paths],["#14734d","#b52232"])
            self.assertEqual(paths[1].get("stroke-dasharray"),"3 3")
            fills={x.get("fill") for x in tree.findall("s:rect",ns)}
            self.assertTrue({"#d7dce2","#66516d","#339abf","#b44c64","#c46845"}<=fills)
            # One map hole leaves exactly one empty cell background in each panel.
            self.assertEqual(len([x for x in tree.findall("s:rect",ns) if x.get("width")=="6"]),48)

    def test_shared_axis_statuses_are_separate(self):
        d=fixture();d["nodes"][1]["y"]=2
        d["routes"][0]["trace"][-1]["y"]=2
        d["routes"][0]["trace"][1]["y"]=1
        d["routes"][1]["trace"]=list(reversed(copy.deepcopy(d["routes"][0]["trace"])))
        d["profile"]["max_down"]=0
        tree=ET.fromstring(preview(d));ns={"s":"http://www.w3.org/2000/svg"}
        paths=tree.findall("s:polyline",ns)
        self.assertEqual([x.get("stroke") for x in paths],["#14734d","#b52232"])
        self.assertNotEqual(paths[0].get("points"),paths[1].get("points"))

    def test_validation_and_sparse(self):
        for mutate,resign in (
            (lambda d:d["observations"][0].update(relief=1),False),
            (lambda d:d["routes"][0]["trace"][1].update(at=d["nodes"][0]["at"]),False),
            (lambda d:d["observations"].append(dict(d["observations"][0],at=[912345+128,-234567])),True),
            (lambda d:d["observations"].append(dict(d["observations"][0],at=[912345+100,-234567+100])),True)):
            d=fixture();mutate(d)
            if resign:refresh(d)
            with self.assertRaises(ValueError):preview(d)

    def test_cli_private_exclusive_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"local.svg"
            def run(d,path):
                return subprocess.run(EXE+["--output",str(path)],input=json.dumps(d).encode(),
                                      capture_output=True,timeout=10)
            broken=fixture();broken["layers"]["relief"]="b"*64
            self.assertEqual(run(broken,out).returncode,2);self.assertFalse(out.exists())
            valid=fixture();p=run(valid,out)
            self.assertEqual((p.returncode,p.stdout),(0,b""));original=out.read_bytes()
            self.assertEqual(original,preview(valid))
            self.assertEqual(stat.S_IMODE(os.stat(out).st_mode),0o600)
            p=run(valid,out)
            self.assertEqual(p.returncode,2);self.assertEqual(out.read_bytes(),original)
            self.assertNotIn(str(out).encode(),p.stderr)
            dangling=out.with_name("dangling.svg");target=out.with_name("never.svg")
            dangling.symlink_to(target)
            self.assertEqual(run(valid,dangling).returncode,2);self.assertFalse(target.exists())


if __name__=="__main__":
    unittest.main()

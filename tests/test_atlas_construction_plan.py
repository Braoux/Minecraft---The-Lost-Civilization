import copy
import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

TOOL=Path(__file__).resolve().parents[1] / "tools" / "atlas-construction-plan.py"
api = runpy.run_path(str(TOOL))
compile_plan, revalidate = api["compile_plan"], api["revalidate"]


def fixture():
    scope = dict(worldPin="a"*64, dimension="minecraft:overworld")
    seen = dict(version=1, **scope, cells=[dict(at=[i,0,0],state="minecraft:"+s) for i,s in enumerate(
        ("dirt","stone","sand","dirt","air","grass_block","oak_log"))])
    req = dict(version=1, **scope, palette={"minecraft:stone":"minecraft:stone", "minecraft:oak_log":"fixture:approved_item"}, edits=[
        dict(at=[0,0,0],before="minecraft:dirt",final="minecraft:stone"),
        dict(at=[1,0,0],before="minecraft:dirt",final="minecraft:stone"),
        dict(at=[2,0,0],before="minecraft:sand",final="minecraft:air"),
        dict(at=[6,0,0],before="minecraft:oak_log",final="minecraft:oak_log[axis=x]")],
        foundations=[dict(at=[3,0,0],state="minecraft:dirt")],
        clearance=[dict(at=[4,0,0],state="minecraft:air")], protected=[dict(at=[5,0,0])])
    return seen, req


class Construction(unittest.TestCase):
    def test_quote_and_permutation(self):
        seen, req = fixture()
        p = compile_plan(seen, req)
        self.assertEqual(p["materials"], {"minecraft:stone":1,"fixture:approved_item":1})
        self.assertEqual(len(p["operations"]),3)
        self.assertIn(dict(at=[1,0,0], state="minecraft:stone", kind="already-final"),p["guards"])
        self.assertIsNone(p["operations"][1]["material"])
        seen["cells"].reverse();req["edits"].reverse()
        self.assertEqual(p,revalidate(seen,req,p))

    def test_replay_and_tamper(self):
        seen, req = fixture()
        p = compile_plan(seen, req)
        altered = copy.deepcopy(p);altered["materials"]["minecraft:stone"]=True
        with self.assertRaises(ValueError):revalidate(seen,req,altered)
        for op in p["operations"]:
            seen["cells"][op["at"][0]]["state"]=op["final"]
        with self.assertRaises(ValueError):revalidate(seen,req,p)
        fresh=compile_plan(seen,req)
        self.assertEqual((fresh["operations"],fresh["materials"]),([] ,{}))
        self.assertEqual(len(fresh["guards"]),6)

    def test_scope_and_palette(self):
        seen, req=fixture();p=compile_plan(seen,req)
        seen["worldPin"]=req["worldPin"]="b"*64
        other=compile_plan(seen,req)
        self.assertNotEqual(p["source"],other["source"]);self.assertNotEqual(p["request"],other["request"])
        with self.assertRaises(ValueError):revalidate(seen,req,p)
        seen,req=fixture();seen["cells"][0]["state"]="minecraft:stone"
        del req["palette"]["minecraft:stone"]
        with self.assertRaises(ValueError):compile_plan(seen,req)

    def test_refusals(self):
        for alter in (
            lambda s,r:s["cells"].pop(),
            lambda s,r:s["cells"][0].update(state="minecraft:air"),
            lambda s,r:s["cells"][0].update(state=None),
            lambda s,r:s["cells"][3].update(state="minecraft:stone"),
            lambda s,r:s["cells"][4].update(state="minecraft:dirt"),
            lambda s,r:r["protected"].append(dict(at=[0,0,0])),
            lambda s,r:r["clearance"].append(dict(at=[3,0,0],state="minecraft:air")),
            lambda s,r:r["edits"].append(r["edits"][0]),
            lambda s,r:r["edits"][0].update(at=[False,0,0]),
            lambda s,r:r["edits"][0].update(cost=0),
            lambda s,r:r["edits"][0].update(final="minecraft:oak_log[x=1,axis=x]"),
            lambda s,r:s["cells"].extend(s["cells"]*100),
            lambda s,r:r.update(dimension="minecraft:the_nether"),
            lambda s,r:s.update(worldPin="A"*64),
            lambda s,r:r["palette"].update({"minecraft:air":"minecraft:stone"})):
            s,r=fixture();alter(s,r)
            with self.assertRaises(ValueError):compile_plan(s,r)

    def test_protected_observation_and_cli(self):
        seen,req=fixture()
        p=compile_plan(seen,req)
        seen["cells"][5]["state"]="minecraft:stone"
        with self.assertRaises(ValueError):revalidate(seen,req,p)
        def run(raw):return subprocess.run([sys.executable,"-B",str(TOOL)],input=raw,capture_output=True,check=False)
        good=run(json.dumps({"observed":seen,"request":req}).encode())
        self.assertEqual(good.returncode,0)
        self.assertEqual(json.loads(good.stdout),compile_plan(seen,req))
        for raw in [b'{"observed":{},"observed":{}}',b' '*262145,b'\xff',b'{}']:
            bad=run(raw);self.assertEqual(bad.returncode,2);self.assertEqual(bad.stdout,b'')

if __name__ == "__main__":
    unittest.main()

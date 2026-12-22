from pathlib import Path
import copy
import runpy
import unittest

TOOLS=Path(__file__).resolve().parents[1]/"tools"
compiler=runpy.run_path(str(TOOLS/"atlas-observed-network.py"))
compile_profiles=compiler["compile_profiles"]
layer_pins=compiler["layer_pins"]
solve=runpy.run_path(str(TOOLS/"atlas-network-plan.py"))["plan"]


def step(x,z,y):return dict(at=[x,z],y=y)


def fixture():
    scope=dict(world="a"*64,dimension="minecraft:overworld")
    observations=[dict(at=[x,z],relief=0,hydrology="wet" if (x,z)==(1,1) else "dry",protection="clear",exposure=1)
                  for x in range(3) for z in range(-1,2)]
    a,b=step(0,0,0),step(2,0,2)
    direct=[a,step(1,0,0),b]
    wet=[a,step(0,1,0),step(1,1,1),step(2,1,2),b]
    dry=[a,step(0,-1,0),step(1,-1,1),step(2,-1,2),b]
    d=dict(version=1,scope=scope,observations=observations,nodes=[dict(id="a",**a),dict(id="b",**b)],
        routes=[dict(id=i,**{"from":f,"to":t},trace=p) for i,f,t,p in
                [("short","a","b",direct),("short-back","b","a",direct[::-1]),
                 ("dry-back","b","a",dry[::-1]),("water","a","b",wet)]],
        origin="a",destination="b",profile=dict(id="p",priority=["length","earthwork","structures","exposure"],
            max_link=dict(length=99,earthwork=99,structures=99,exposure=99),max_up=2,max_down=1,max_cut=3,max_fill=3))
    seal(d);return d


def seal(d):
    d["layers"]=layer_pins(d["scope"],{tuple(r["at"]):r for r in d["observations"]})


class CompilerTest(unittest.TestCase):
    def test_exact_solver_and_direction(self):
        d=fixture(); result=compile_profiles(d); out=solve(result["graph"])
        self.assertEqual(out["status"],"round-trip-candidate")
        self.assertEqual(out["outbound"]["links"],["short"])
        self.assertEqual(out["return"]["links"],["dry-back"])
        self.assertEqual(out["refused"],{"short-back":"profile","water":"hydrology"})
        diag={v["id"]:v for v in result["diagnostics"]}
        self.assertEqual((diag["short"]["fill"],diag["short"]["climb"],diag["short-back"]["max_down"]),(2,2,2))
        self.assertEqual(diag["water"]["wet_runs"],1)
        for k in ("observations","nodes","routes"):d[k].reverse()
        self.assertEqual(result,compile_profiles(d))

    def test_unknown_protection_threshold(self):
        d=fixture()
        d["observations"][1]["protection"]="protected";seal(d)
        out=solve(compile_profiles(d)["graph"]); self.assertEqual(out["refused"]["short"],"protection")
        d=fixture();d["observations"][1]["exposure"]=None;seal(d)
        out=solve(compile_profiles(d)["graph"]); self.assertEqual(out["refused"]["short"],"geometry-unknown")
        d=fixture();d["profile"]["max_link"]["exposure"]=2
        out=solve(compile_profiles(d)["graph"]); self.assertEqual(out["refused"]["short"],"threshold")

    def test_column_threshold_and_unknown_water(self):
        d=fixture();d["profile"]["max_fill"]=1
        result=compile_profiles(d);out=solve(result["graph"]);diag={x["id"]:x for x in result["diagnostics"]}
        self.assertEqual(out["status"],"no-round-trip")
        self.assertIn("column-height-threshold",diag["short"]["reasons"])
        self.assertEqual(diag["short"]["peak_fill"],2)
        d=fixture();d["observations"][1]["hydrology"]="unknown";seal(d)
        result=compile_profiles(d);diag={x["id"]:x for x in result["diagnostics"]}
        self.assertFalse(diag["short"]["metrics_complete"])
        self.assertEqual(solve(result["graph"])["refused"]["short"],"hydrology")

    def test_scope_and_trace_binding(self):
        d=fixture();base=compile_profiles(d)
        # A valid revised plan is a new evidence pin even if the scope/layers did not change.
        d["routes"][0]["trace"][1]["y"]=1
        updated=compile_profiles(d)
        self.assertNotEqual(base["evidence"],updated["evidence"])
        self.assertEqual(solve(updated["graph"])["outbound"]["links"],["short"])
        d=fixture();d["scope"]["dimension"]="minecraft:the_nether"
        with self.assertRaises(ValueError):compile_profiles(d)
        seal(d)
        self.assertNotEqual(compile_profiles(d)["evidence"],base["evidence"])

    def test_invalid_inputs(self):
        for alter,recompute in (
            (lambda d:d["observations"][0].update(relief=1),False),
            (lambda d:d["scope"].update(world="b"*64),False),
            (lambda d:d["observations"].pop(4),True),
            (lambda d:d["observations"].append(copy.deepcopy(d["observations"][0])),True),
            (lambda d:d["routes"][0]["trace"][1].update(at=[1,1]),False),
            (lambda d:d["routes"][0]["trace"].insert(2,d["routes"][0]["trace"][0]),False),
            (lambda d:d["routes"][0]["trace"][-1].update(y=1),False),
            (lambda d:d["profile"].update(max_up=True),False),
            (lambda d:d["profile"].update(max_fill=-1),False),
            (lambda d:d["routes"].append(copy.deepcopy(d["routes"][0])),False),
            (lambda d:d["nodes"][1].update(at=d["nodes"][0]["at"]),False),
            (lambda d:d["observations"][0].update(exposure=256),True)):
            with self.subTest(alter=alter):
                d=fixture();alter(d)
                if recompute:seal(d)
                with self.assertRaises(ValueError):compile_profiles(d)


if __name__=="__main__":
    unittest.main()

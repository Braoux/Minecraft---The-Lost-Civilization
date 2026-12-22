from pathlib import Path
import copy
import hashlib
import json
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

    def test_v1_pinned_entire_result(self):
        result=compile_profiles(fixture())
        self.assertEqual(result["evidence"],"8cdd2047594644149e04561f181c84b1b229c36a9744d8516491c3f77b312f95")
        data=json.dumps(result,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "ee5518d5a8d8bd5223d605037ba6bf474a944b0b39182e79733b8855ebeba576")

    def test_v2_split_direction_and_all_point_guards(self):
        d=fixture();d["version"]=2;d["profile"].update(max_down=2,max_cut=5,max_fill=5)
        direct=d["routes"][0]["trace"]
        d["routes"]=d["routes"][:2]
        indexed={tuple(row["at"]):row for row in d["observations"]}
        indexed[(0,0)].update(relief=1,exposure=3)
        indexed[(1,0)].update(relief=3,exposure=11)
        indexed[(2,0)].update(relief=1,exposure=5)
        seal(d); whole=compile_profiles(d)
        split=copy.deepcopy(d);split["nodes"].append(dict(id="junction",**direct[1]))
        split["routes"]=[dict(id=i,**{"from":a,"to":b},trace=t) for i,a,b,t in (
            ("out-a","a","junction",direct[:2]),("out-b","junction","b",direct[1:]),
            ("back-a","b","junction",direct[1:][::-1]),("back-b","junction","a",direct[:2][::-1]))]
        pieces=compile_profiles(split)
        self.assertEqual((whole["version"],whole["cost_model"],whole["graph"]["version"]),(2,"directed-arrival",1))
        self.assertNotEqual(whole["evidence"],pieces["evidence"])
        ow,sp=solve(whole["graph"]),solve(pieces["graph"])
        for side in ("outbound","return"):
            self.assertEqual(ow[side]["costs"],sp[side]["costs"])
        self.assertEqual(ow["outbound"]["costs"],dict(length=2,earthwork=4,structures=0,exposure=16))
        self.assertEqual(ow["return"]["costs"],dict(length=2,earthwork=4,structures=0,exposure=14))
        rev=next(x for x in whole["diagnostics"] if x["id"]=="short-back")
        self.assertEqual((rev["fill"],rev["charged_fill"],rev["peak_fill"]),(1,0,1))
        split["profile"]["max_cut"]=2
        # Junction still checked even as the omitted departure of the second segment.
        out={x["id"]:x for x in compile_profiles(split)["diagnostics"]}
        self.assertIn("column-height-threshold",out["out-b"]["reasons"])

        # A wet junction counts only where first entered through a known dry -> wet step.
        (next(x for x in d["observations"] if x["at"]==[1,0]))["hydrology"]="wet"
        split["observations"]=copy.deepcopy(d["observations"]);split["profile"]["max_cut"]=5
        for item,expected_links in ((d,2),(split,4)):
            seal(item);out=compile_profiles(item)
            self.assertEqual(sum(v["costs"]["structures"] for v in out["graph"]["links"]),2)
            result=solve(out["graph"])
            self.assertEqual(result["status"],"no-round-trip")
            self.assertEqual(list(result["refused"].values()),["hydrology"]*expected_links)
        # Unknown -> wet is not an observed entry into water.
        next(x for x in d["observations"] if x["at"]==[0,0])["hydrology"]="unknown"
        seal(d);out=compile_profiles(d)
        self.assertEqual(next(x for x in out["graph"]["links"] if x["id"]=="short")["costs"]["structures"],0)
        self.assertEqual(solve(out["graph"])["refused"]["short"],"hydrology")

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

from pathlib import Path
import copy
import runpy
import unittest

TOOLS=Path(__file__).resolve().parents[1]/"tools"
compiler=runpy.run_path(str(TOOLS/"atlas-observed-network.py"))
compile_profiles=compiler["compile_profiles"]
layer_pins=compiler["layer_pins"]
solve=runpy.run_path(str(TOOLS/"atlas-network-plan.py"))["plan"]
audit=runpy.run_path(str(TOOLS/"atlas-network-audit.py"))["audit"]


def fixture(cross=False, conflict=False):
    a,b=(0,0),(2,0)
    scope=dict(world="a"*64,dimension="minecraft:overworld")
    observations=[dict(at=[x,z],relief=0,hydrology="dry",protection="clear",exposure=1)
                  for x in range(-1,4) for z in range(-2,3)]
    def step(p,y=0):return dict(at=list(p),y=y)
    def route(id,source,target,pts):
        return dict(id=id,**{"from":source,"to":target},trace=pts)
    out=[step(a),step((1,0)),step(b)]
    back=out[::-1] if not cross else [step(q,int(conflict and q==(1,0))) for q in
        [b,(2,1),(1,1),(1,0),(1,-1),(0,-1),a]]
    return dict(version=2,scope=scope,observations=observations,
        layers=None,nodes=[dict(id="a",**step(a)),dict(id="b",**step(b))],
        routes=[route("out","a","b",out),route("back","b","a",back)],origin="a",destination="b",
        profile=dict(id="p",priority=["length","earthwork","structures","exposure"],
            max_link=dict(length=50,earthwork=50,structures=50,exposure=50),
            max_up=3,max_down=3,max_cut=3,max_fill=3))


def envelope(d,r=1):
    d["layers"]=layer_pins(d["scope"],{tuple(v["at"]):v for v in d["observations"]})
    c=compile_profiles(d)
    return dict(document=d, halo=r, expected_evidence=c["evidence"], expected_solution=solve(c["graph"]))


class NetworkAuditTest(unittest.TestCase):
    def test_deduplicated_axis(self):
        d=fixture();request=envelope(d)
        result=audit(request); counts=result["counts"]
        self.assertEqual((result["status"],result["authority"]),("composition-candidate","none"))
        self.assertEqual((counts["physical_edges"],counts["shared_edges"],counts["core_columns"],
                          counts["footprint_columns"],counts["halo_only"]),(2,2,3,15,12))
        reordered=copy.deepcopy(d)
        for k in ("observations","routes","nodes"):reordered[k].reverse()
        self.assertEqual(result,audit(envelope(reordered)))
        self.assertNotEqual(result["selection_digest"],audit(envelope(d,0))["selection_digest"])

    def test_undeclared_junction_and_conflict(self):
        crossing=audit(envelope(fixture(cross=True)))
        self.assertEqual(crossing["status"],"junction-review")
        self.assertEqual(crossing["counts"]["undeclared_junctions"],1)
        d=fixture(cross=True)
        d["nodes"].append(dict(id="junction",at=[1,0],y=0))
        self.assertEqual(audit(envelope(d))["counts"]["undeclared_junctions"],1)
        # Explicitly terminate all four incident segments at the named junction.
        out,back=d["routes"]
        d["routes"]=[dict(id=i,**{"from":a,"to":b},trace=trace) for i,a,b,trace in (
            ("out-a","a","junction",out["trace"][:2]),("out-b","junction","b",out["trace"][1:]),
            ("back-a","b","junction",back["trace"][:4]),("back-b","junction","a",back["trace"][3:]))]
        declared=audit(envelope(d))
        self.assertEqual(declared["status"],"junction-review")
        self.assertEqual(declared["counts"]["declared_junctions"],1)
        mismatch=audit(envelope(fixture(cross=True,conflict=True)))
        self.assertEqual(mismatch["status"],"blocked")
        self.assertEqual(mismatch["counts"]["height_conflicts"],1)

    def test_lateral_blockers(self):
        for kind,update in (("missing",None),("hydrology",dict(hydrology="wet")),
                            ("hydrology",dict(hydrology="unknown")),("protection",dict(protection="protected")),
                            ("protection",dict(protection="unknown")),("relief",dict(relief=None))):
            d=fixture();row=next(v for v in d["observations"] if v["at"]==[1,1])
            if update is None:d["observations"].remove(row)
            else:row.update(update)
            request=envelope(d)
            self.assertEqual(request["expected_solution"]["status"],"round-trip-candidate")
            result=audit(request)
            self.assertEqual(result["status"],"blocked")
            self.assertEqual(result["counts"]["footprint_blockers"][kind],1)

    def test_parallel_halo_and_defensive_cap(self):
        d=fixture()
        d["routes"][1]["trace"]=[dict(at=list(p),y=0) for p in
            [(2,0),(2,1),(1,1),(0,1),(0,0)]]
        request=envelope(d)
        result=audit(request)
        counts=result["counts"]
        self.assertEqual((counts["physical_edges"],counts["shared_edges"],counts["core_columns"],
                          counts["footprint_columns"]),(6,0,6,20))
        self.assertEqual(result["status"],"composition-candidate")
        # Reduced defensive bound exercises rejection before any truncation. With the
        # actual connected ≤4096-column union and radius≤3, cardinal growth is ≤7 per point.
        g=audit.__globals__;old=g["MAX_FOOTPRINT"]
        try:
            g["MAX_FOOTPRINT"]=19
            with self.assertRaises(ValueError):audit(request)
        finally:g["MAX_FOOTPRINT"]=old

    def test_stale_tampered_and_no_return(self):
        d=fixture();correct=envelope(d)
        for alter in (lambda x:x.update(expected_evidence="b"*64),
            lambda x:x["expected_solution"]["outbound"]["costs"].update(length=2.0),
            lambda x:x["expected_solution"]["return"].update(links=["out"]),
            lambda x:x["document"]["observations"][0].update(relief=1),
            lambda x:x.update(halo=True),lambda x:x.update(halo=4),
            lambda x:x["document"].update(version=1)):
            changed=copy.deepcopy(correct);alter(changed)
            with self.assertRaises(ValueError):audit(changed)
        d["routes"].pop()
        result=audit(envelope(d))
        self.assertEqual((result["status"],result["selection_digest"],result["counts"]),("no-round-trip",None,None))


if __name__=="__main__":
    unittest.main()

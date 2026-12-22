import copy
import json
from pathlib import Path
import random
import runpy
import subprocess
import sys
import unittest

TOOL=Path(__file__).resolve().parents[1] / "tools" / "atlas-network-plan.py"
plan = runpy.run_path(str(TOOL))["plan"]


def cost(length, earth=0, structures=0, exposure=0):
    return dict(length=length, earthwork=earth, structures=structures, exposure=exposure)


def link(id, source, target, values, **changes):
    return dict(dict(id=id, **{"from": source, "to": target}, ground="ground-profile-candidate",
                     protection="clear", hydrology="clear", profile="p", compatibility="compatible", costs=values), **changes)


def fixture():
    return dict(version=1, nodes=["a","b","c"], origin="a", destination="c",
                profile=dict(id="p", priority=["earthwork","length","structures","exposure"], max_link=cost(40,40,40,40)),
                links=[link("direct","a","c",cost(2,8)), link("along","a","b",cost(4,1)),
                       link("onward","b","c",cost(3,1)), link("home","c","a",cost(9,3))])


class Network(unittest.TestCase):
    def test_round_trip(self):
        result=plan(fixture())
        self.assertEqual(result["status"],"round-trip-candidate")
        self.assertEqual(result["outbound"],dict(links=["along","onward"],costs=cost(7,2)))
        self.assertEqual(result["return"]["links"],["home"])

    def test_refusals(self):
        for changes, reason in [(dict(protection="protected"),"protection"),(dict(protection="unknown"),"protection"),
                                (dict(ground="unknown"),"geometry-unknown"),(dict(hydrology="unreviewed"),"hydrology"),
                                (dict(hydrology="unknown"),"hydrology"),(dict(compatibility="incompatible"),"profile"),
                                (dict(compatibility="unknown"),"profile"),(dict(profile="other"),"profile"),
                                (dict(costs=cost(41)),"threshold")]:
            with self.subTest(changes=changes):
                d=fixture();d["links"][-1].update(changes);out=plan(d)
                self.assertEqual((out["status"],out["return"],out["refused"]["home"]),("no-round-trip",None,reason))
        d=fixture();d["links"][-1].update(hydrology="reviewed",costs=cost(40))
        self.assertEqual(plan(d)["return"]["links"],["home"])

    def test_ties_and_order(self):
        d=fixture()
        d["links"] += [link("aa","a","b",cost(4,1)),link("zz","b","c",cost(3,1))]
        first=plan(d)
        self.assertEqual(first["outbound"]["links"],["aa","onward"])
        d["nodes"].reverse();d["links"].reverse();self.assertEqual(first,plan(d))

    def test_invalid_values_and_bounds(self):
        for bad in (True, -1, 100001, 1.5, None):
            d=fixture();d["links"][0]["costs"]["length"]=bad
            with self.assertRaises(ValueError):plan(d)
        d=fixture();d["links"][0]["costs"]["length"]=0
        with self.assertRaises(ValueError):plan(d)
        for alter in (lambda d:d["links"].append(copy.deepcopy(d["links"][0])),
                      lambda d:d["nodes"].extend("n"+str(i) for i in range(63)),
                      lambda d:d["links"].extend(d["links"]*64),
                      lambda d:d["profile"].update(priority=["length"]*4)):
            d=fixture();alter(d)
            with self.assertRaises(ValueError):plan(d)

    def test_alternative_explicit_priority_and_cycle(self):
        d=fixture()
        d["links"]+= [link("cycle","b","a",cost(1))]
        self.assertEqual(plan(d)["outbound"]["links"],["along","onward"])
        d["profile"]["priority"]=["length","earthwork","structures","exposure"]
        self.assertEqual(plan(d)["outbound"],dict(links=["direct"],costs=cost(2,8)))

    def test_small_graphs_against_exhaustive_oracle(self):
        rng=random.Random(133)
        keys=["earthwork","length","structures","exposure"]
        nodes=["a","b","c","d","e"]
        for trial in range(25):
            rng.shuffle(keys)
            links=[]
            for source in nodes:
                for target in nodes:
                    if source!=target and rng.randrange(3)!=0:
                        links.append(link(source+"-"+target,source,target,
                            cost(rng.randrange(1,6),rng.randrange(4),rng.randrange(3),rng.randrange(2))))
            doc=dict(version=1,nodes=nodes,origin="a",destination="e",links=links,
                     profile=dict(id="p",priority=keys[:],max_link=cost(40,40,40,40)))
            def oracle(src,dst):
                paths=[]
                def visit(at,seen,ids,totals):
                    if at==dst:
                        paths.append((totals,ids));return
                    for e in links:
                        if e["from"]==at and e["to"] not in seen:
                            visit(e["to"],seen|{e["to"]},ids+(e["id"],),
                                  tuple(a+e["costs"][k] for a,k in zip(totals,keys)))
                visit(src,{src},(),(0,0,0,0))
                if not paths:return None
                totals,ids=min(paths);return dict(links=list(ids),costs=dict(zip(keys,totals)))
            got=plan(doc)
            self.assertEqual(got["outbound"],oracle("a","e"),trial)
            self.assertEqual(got["return"],oracle("e","a"),trial)

    def test_real_cli_and_bounded_documents(self):
        def run(raw):return subprocess.run([sys.executable,"-B",str(TOOL)],input=raw,capture_output=True,check=False)
        good=run(json.dumps(fixture()).encode())
        self.assertEqual(good.returncode,0)
        self.assertEqual(json.loads(good.stdout),plan(fixture()))
        for raw in [b'{"version":1,"version":1}',b' '*131073,b'\xff',b'{}']:
            bad=run(raw);self.assertEqual(bad.returncode,2);self.assertEqual(bad.stdout,b'')

if __name__ == "__main__":
    unittest.main()

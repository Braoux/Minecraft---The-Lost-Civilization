import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

COMMAND=[sys.executable,"-B",str(Path(__file__).resolve().parents[1]/"tools"/"atlas-drainage-review.py")]


def row(id,x,z,h,kind="flow",receiver=None,face=None,basin=None):
    return dict(id=id,at=[x,z],height=h,kind=kind,receiver=receiver,face=face,basin=basin)


def fixture():
    return dict(version=1,context=dict(world_pin="a"*64,relief_pin="b"*64,dimension="fixture:demo",revision=1),
        grid=dict(width=3,height=2),sea_level=0,tiles=[
            row("a",0,0,1,receiver="o"),
            row("o",1,0,0,"ocean",face="north"),
            row("b",2,0,1,receiver="o"),
            row("c",0,1,1,receiver="l"),
            row("l",1,1,0,"closed-lake",basin="fixture-lake"),
            row("s",2,1,1,"closed-sink",basin="fixture-sink"),
        ])


def cli(d):
    raw=d if isinstance(d,bytes) else json.dumps(d).encode()
    return subprocess.run(COMMAND,input=raw,capture_output=True,timeout=10)


class Drainage(unittest.TestCase):
    def checked(self,d):
        p=cli(d);self.assertEqual(p.returncode,0,p.stderr);return p.stdout,json.loads(p.stdout)

    def rejected(self,d):
        p=cli(d);self.assertEqual((p.returncode,p.stdout),(2,b""));self.assertNotIn(b"fixture",p.stderr)

    def test_ocean_closed_basins_and_canonical_order(self):
        d=fixture();raw,x=self.checked(d)
        self.assertEqual((x["status"],x["tiles"],x["held_tiles"],x["authority"]),("diagram-consistent",6,0,"none"))
        self.assertEqual(x["groups"]["ocean"],dict(terminals=1,contributing_tiles=3,largest=3))
        self.assertEqual(x["groups"]["closed-lake"]["contributing_tiles"],2)
        self.assertEqual(x["groups"]["closed-sink"]["contributing_tiles"],1)
        self.assertNotIn(b"fixture-lake",raw);self.assertNotIn(b"fixture:demo",raw)
        d["tiles"].reverse();self.assertEqual(self.checked(d)[0],raw)
        d["context"]["revision"]+=1;self.assertNotEqual(self.checked(d)[1]["evidence"],x["evidence"])

    def test_unknown_and_extension_are_held_not_ocean(self):
        for kind in ("unknown-exit","extension-exit"):
            d=fixture();d["tiles"][1].update(kind=kind,face="north")
            _,x=self.checked(d)
            self.assertEqual((x["status"],x["held_tiles"]),("held-open-drainage",3))
            self.assertEqual(x["groups"]["ocean"]["contributing_tiles"],0)
            self.assertEqual(x["groups"][kind]["contributing_tiles"],3)
            d["tiles"][1]["face"]="east";self.rejected(d)

    def test_cycles_and_incorrect_edges(self):
        d=fixture();d["tiles"][1].update(kind="flow",receiver="a",height=1,face=None)
        self.rejected(d) # two adjacent equal elevations, but a directed plateau cycle
        for update in (dict(receiver="a"),dict(receiver="s"),dict(receiver="missing"),
                       dict(receiver=None),dict(height=-1)):
            d=fixture();d["tiles"][0].update(update);self.rejected(d)
        d=fixture();d["tiles"][1].update(kind="flow",receiver="l",height=0,face=None)
        self.assertEqual(self.checked(d)[1]["groups"]["closed-lake"]["contributing_tiles"],5)

    def test_interior_and_inconsistent_terminals(self):
        d=fixture();d["grid"]["height"]=3
        d["tiles"] += [row("aa",0,2,1,receiver="c"),row("ab",1,2,1,receiver="l"),row("ac",2,2,1,receiver="s")]
        d["tiles"][4].update(kind="extension-exit",face="south",basin=None)
        self.rejected(d) # true interior, not an open map edge
        for idx,update in ((1,dict(height=1)),(1,dict(basin="fake")),(4,dict(basin=None)),
                           (4,dict(receiver="c")),(5,dict(basin="fixture-lake"))):
            d=fixture();d["tiles"][idx].update(update);self.rejected(d)

    def test_full_max_plateau_resolves_without_recursion(self):
        d=fixture();d['grid']={'width':32,'height':32};d['tiles']=[]
        path=[(x,z) for z in range(32) for x in (range(32) if z%2==0 else range(31,-1,-1))]
        for n,(x,z) in enumerate(path):
            terminal=n==len(path)-1
            d['tiles'].append(row('t'+str(n),x,z,0,'extension-exit' if terminal else 'flow',receiver=None if terminal else 't'+str(n+1),face='south' if terminal else None))
        _,x=self.checked(d);self.assertEqual((x['tiles'],x['held_tiles']),(1024,1024))
        self.assertEqual(x['groups']['extension-exit']['largest'],1024)
        d['tiles'][-1].update(kind='flow',receiver='t1022',face=None);self.rejected(d)

    def test_strict_schema_bounds(self):
        for idx,update in ((0,dict(height=True)),(0,dict(at=[True,0])),(0,dict(at=[1,0])),
                           (0,dict(canonical=True)),(0,dict(kind="storm"))):
            d=fixture();d["tiles"][idx].update(update);self.rejected(d)
        d=fixture();d["tiles"].pop();self.rejected(d)
        self.rejected(b'{"version":1,"version":1}')
        self.rejected(b" "*262145)


if __name__=="__main__":
    unittest.main()

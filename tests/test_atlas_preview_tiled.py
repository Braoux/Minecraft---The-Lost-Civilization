from pathlib import Path
import runpy
import unittest
import xml.etree.ElementTree as ET

TOOLS=Path(__file__).resolve().parents[1]/"tools"
compiler=runpy.run_path(str(TOOLS/"atlas-observed-network.py"))
renderer=runpy.run_path(str(TOOLS/"atlas-preview-svg.py"))
seal=compiler["layer_pins"]
tiled,preview=(renderer[k] for k in ("tiled_preview","preview"))
NS={"s":"http://www.w3.org/2000/svg"}


def fixture(n=130):
    x,z=782136,-973512
    scope=dict(world="b"*64,dimension="fixture:private_layer")
    path=[dict(at=[x+i,z],y=0 if i<64 else 2) for i in range(n)]
    rows=[dict(at=step["at"].copy(),relief=(i//30)*4,hydrology="dry",
               protection="clear",exposure=i%256) for i,step in enumerate(path)]
    doc=dict(version=2,scope=scope,observations=rows,layers={},
        nodes=[dict(id="hidden-a",**path[0]),dict(id="hidden-b",**path[-1])],
        origin="hidden-a",destination="hidden-b",
        profile=dict(id="hidden-profile",priority=["length","earthwork","structures","exposure"],
            max_link=dict(length=300,earthwork=10000,structures=0,exposure=20000),
            max_up=2,max_down=1,max_cut=50,max_fill=50),
        routes=[dict(id=id,**{"from":a,"to":b},trace=t) for id,a,b,t in (
            ("hidden-candidate","hidden-a","hidden-b",path),("hidden-refused","hidden-b","hidden-a",path[::-1]))])
    refresh(doc);return doc


def refresh(doc):
    doc["layers"]=seal(doc["scope"],{tuple(row["at"]):row for row in doc["observations"]})


class Tiles(unittest.TestCase):
    def test_split_both_classes_and_crossings_exact(self):
        doc=fixture()
        with self.assertRaises(ValueError):preview(doc)
        result=tiled(doc);tree=ET.fromstring(result)
        for secret in (b"hidden-",b"782136",b"-973512",b"fixture:private_layer",b"href",b"script"):
            self.assertNotIn(secret,result)
        lines=tree.findall("s:line",NS)
        for color in ("#14734d","#b52232"):
            group=[l for l in lines if l.get("stroke")==color]
            halves=[l for l in group if l.get("data-edge")=="border"]
            whole=[l for l in group if l.get("data-edge")=="whole"]
            self.assertEqual((len(halves),len(whole)),(4,127))
            self.assertEqual(sorted(int(l.get("x2"))-int(l.get("x1")) for l in halves),[-3,-3,3,3])
            self.assertTrue(all(l.get("y1")==l.get("y2") for l in halves))
            positions={(l.get("x2"),l.get("y2")) for l in halves}
            self.assertEqual(positions,{(d.get("cx"),d.get("cy")) for d in tree.findall("s:circle",NS) if d.get("fill")==color})
        tiles=[x.text for x in tree.findall("s:text",NS) if (x.text or "").startswith("Tuile locale")]
        self.assertEqual(tiles,["Tuile locale 1 / 1","Tuile locale 2 / 1","Tuile locale 3 / 1"])
        for k in ("observations","nodes","routes"):doc[k].reverse()
        self.assertEqual(result,tiled(doc))

    def test_vertical_crossing_and_shared_normalization(self):
        doc=fixture()
        view=ET.fromstring(tiled(doc))
        cells={(int(r.get("x")),int(r.get("y"))):r.get("fill") for r in view.findall("s:rect",NS)
               if r.get("width")=="6"}
        self.assertEqual(cells[(12+63*6,42)],cells[(12,866+42)])
        for row in doc["observations"]:row["at"]=row["at"][::-1]
        for node in doc["nodes"]:node["at"]=node["at"][::-1]
        for route in doc["routes"]:
            route["trace"]=[dict(at=point["at"][::-1],y=point["y"]) for point in route["trace"]]
        refresh(doc);view=ET.fromstring(tiled(doc))
        halves=[l for l in view.findall("s:line",NS) if l.get("data-edge")=="border"]
        self.assertEqual(len(halves),8)
        self.assertTrue(all(l.get("x1")==l.get("x2") and abs(int(l.get("y1"))-int(l.get("y2")))==3 for l in halves))

    def test_sparse_cap_no_interpolation_and_stale(self):
        doc=fixture(2);row=dict(doc["observations"][0],at=[782136+128,-973512])
        doc["observations"].append(row);refresh(doc)
        view=ET.fromstring(tiled(doc))
        self.assertEqual(len(view.findall("s:line",NS)),1) # Same dry one-edge path both directions coalesced.
        self.assertEqual(len(view.findall("s:circle",NS)),0)
        row["at"]=[782136+64*32,-973512];refresh(doc)
        with self.assertRaises(ValueError):tiled(doc)
        doc=fixture();doc["observations"][0]["relief"]=1
        with self.assertRaises(ValueError):tiled(doc)


if __name__=="__main__":
    unittest.main()

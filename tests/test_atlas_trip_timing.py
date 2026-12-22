import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

COMMAND=[sys.executable,"-B",str(Path(__file__).resolve().parents[1]/"tools"/"atlas-trip-timing.py")]


def context_pin(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()


def fixture():
    x=dict(world_pin="a"*64,route_pin="b"*64,protocol="door-to-door-v1",medium="foot",variant="dry-control",party_size=2)
    return dict(version=1,context=x,runs=[])


def row(d,name,tier,phases):
    return dict(id=name,context_pin=context_pin(d["context"]),tier=tier,
                intervals=dict(zip(("outbound","stop","return"),phases)))


def execute(value):
    raw=value if isinstance(value,bytes) else json.dumps(value).encode()
    return subprocess.run(COMMAND,input=raw,capture_output=True,timeout=10)


class Timing(unittest.TestCase):
    def test_strictly_separate_tiers_and_totals(self):
        d=fixture()
        d["runs"]=[
            row(d,"fixture-a","synthetic-fixture",[[0,1000],[1000,1300],[1300,2800]]),
            row(d,"fixture-b","synthetic-fixture",[[0,2000],[2000,2400],[2400,3500]]),
            row(d,"partial","synthetic-fixture",[[0,123],None,[600,1300]]),
            row(d,"gap","synthetic-fixture",[[0,23],[30,40],[50,70]]),
            row(d,"proxy","geometry-only",[None,None,None]),
            row(d,"native","native-no-player",[[0,10],[10,30],[30,80]]),
        ]
        p=execute(d);self.assertEqual(p.returncode,0,p.stderr)
        out=json.loads(p.stdout);self.assertEqual(out["authority"],"none")
        synthetic=out["tiers"]["synthetic-fixture"]
        self.assertEqual(synthetic["whole_trip_ms"],dict(n=2,min_ms=2800,median_ms_x2=6300,max_ms=3500))
        self.assertEqual(synthetic["return_minus_outbound_ms"],dict(n=2,min_ms=-900,median_ms_x2=-400,max_ms=500))
        self.assertEqual(synthetic["missing"]["stop"],1);self.assertEqual(synthetic["not_contiguous"],1)
        self.assertEqual(synthetic["phase_ms"]["return"]["n"],4)
        self.assertEqual(out["tiers"]["native-no-player"]["whole_trip_ms"]["max_ms"],80)
        for tier in ("human-observed","geometry-only"):
            self.assertIsNone(out["tiers"][tier]["whole_trip_ms"]["median_ms_x2"])
        self.assertEqual(out["tiers"]["geometry-only"]["missing"]["outbound"],1)
        d["runs"].reverse();self.assertEqual(execute(d).stdout,p.stdout)

    def test_declared_human_tier_remains_separate(self):
        d=fixture();d["runs"]=[row(d,"declared-human","human-observed",[[0,100],[100,200],[200,400]]),row(d,"native","native-no-player",[[0,10],[10,20],[20,30]])]
        p=execute(d);self.assertEqual(p.returncode,0,p.stderr)
        out=json.loads(p.stdout)["tiers"]
        self.assertEqual(out["human-observed"]["whole_trip_ms"]["max_ms"],400)
        self.assertEqual(out["native-no-player"]["whole_trip_ms"]["max_ms"],30)
        self.assertEqual(out["synthetic-fixture"]["whole_trip_ms"]["n"],0)

    def test_incomplete_never_sums_across_runs(self):
        d=fixture();d["runs"]=[
            row(d,"r-a","synthetic-fixture",[[0,10],None,None]),
            row(d,"r-b","synthetic-fixture",[None,[10,20],[20,30]])]
        p=execute(d);self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)["tiers"]["synthetic-fixture"]["whole_trip_ms"]["n"],0)

    def test_bound_and_comparability_refusals(self):
        for mutate in (
            lambda d:d["context"].update(protocol="other"),
            lambda d:d["context"].update(route_pin="f"*64),
            lambda d:d["context"].update(world_pin="f"*64),
            lambda d:d["context"].update(variant="another-route"),
            lambda d:d["context"].update(medium="boat"),
            lambda d:d["context"].update(party_size=3),
            lambda d:d["runs"][0].update(tier="geometry-only"),
            lambda d:d["runs"][0]["intervals"].update(stop=[1,3]),
            lambda d:d["runs"][0]["intervals"].update(stop=[True,3]),
            lambda d:d["runs"][0]["intervals"].update(stop=[2,2]),
            lambda d:d["runs"][0]["intervals"].update(stop=[2,14_400_001]),
            lambda d:d["runs"][0]["intervals"].pop("stop"),
            lambda d:d["runs"].append(d["runs"][0]),
            lambda d:d["runs"].extend(row(d,f"row-{i}","geometry-only",[None,None,None]) for i in range(64))):
            d=fixture();d["runs"]=[row(d,"sample","synthetic-fixture",[[0,2],[2,4],[4,6]])]
            mutate(d);self.assertEqual(execute(d).returncode,2)
        for raw in (b'{"version":1,"version":1}',b" "*65537):
            self.assertEqual(execute(raw).returncode,2)


if __name__=="__main__":
    unittest.main()

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

COMMAND=[sys.executable,"-B",str(Path(__file__).resolve().parents[1]/"tools"/"atlas-seam-review.py")]
LAYERS=("relief","hydrology","resources","structures")


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()


def seal(side):
    m=side["manifest"]
    context={k:m[k] for k in ("world","dimension","production","window","revision","archive","archive_bytes")}
    rows=sorted(side["observations"],key=lambda x:x["at"])
    m["layers"]={k:digest(dict(context=context,layer=k,samples=[[r["at"],r[k]] for r in rows])) for k in LAYERS}


def fixture():
    def side(x,edge,a,delta):
        out=dict(manifest=dict(world="a"*64,dimension="fixture:synthetic",production="b"*64,window=[x,0,1,1],
            revision=3,archive=a*64,archive_bytes=800,layers={}),
            observations=[dict(at=[edge,z],relief=5+delta,hydrology="dry",
                               resources="present" if z==2 else "absent",structures="absent") for z in range(16)])
        seal(out);return out
    old=side(0,15,"c",0);new=side(1,16,"d",1);base=copy.deepcopy(old["manifest"])
    return dict(version=1,base=base,expected_base_pin=digest(base),retained=old,addition=new,
                thresholds=dict(max_step=1,max_chunks=2,max_archive_bytes=1600))


def cli(x):
    raw=x if isinstance(x,bytes) else json.dumps(x).encode()
    return subprocess.run(COMMAND,input=raw,capture_output=True,timeout=10)


class Seam(unittest.TestCase):
    def checked(self,d):
        p=cli(d);self.assertEqual(p.returncode,0,p.stderr);return json.loads(p.stdout)

    def test_exact_complete_and_order(self):
        d=fixture();x=self.checked(d)
        self.assertEqual((x["status"],x["paired_columns"],x["authority"]),("ready-for-targeted-review",16,"none"))
        self.assertTrue(x["retained_manifest_equal"])
        self.assertFalse(x["archive_bytes_verified"]);self.assertFalse(x["native_parity_proven"])
        self.assertEqual(x["hydrology"],dict(dry_dry=16,wet=0,unknown=0))
        self.assertEqual(x["relief"]["largest_known_step"],1)
        self.assertEqual(x["declared_witnesses"]["resources"]["retained_present"],1)
        self.assertEqual(x["budget"]["time"],"unmeasured")
        for key in ("addition","retained"):d[key]["observations"].reverse()
        self.assertEqual(x,self.checked(d))

    def test_held_cases_remain_distinct(self):
        d=fixture();a=d["addition"];r=a["observations"]
        r[0]["hydrology"]="wet";r[1]["hydrology"]="unknown";r[2]["relief"]=None;r[3]["relief"]=9
        r[2]["structures"]="unknown";r[4]["resources"]="unknown";seal(a)
        d["thresholds"].update(max_archive_bytes=1599)
        x=self.checked(d);self.assertEqual(x["status"],"held-for-review")
        self.assertEqual(x["hydrology"],dict(dry_dry=14,wet=1,unknown=1))
        self.assertEqual((x["relief"]["unknown_pairs"],x["relief"]["over_limit_pairs"]),(1,1))
        self.assertEqual(x["declared_witnesses"]["structures"]["unknown_pairs"],1)
        self.assertTrue(x["budget"]["over_limit"])
        d=fixture();d["retained"]["observations"][0]["relief"]=6;seal(d["retained"])
        self.assertFalse(self.checked(d)["retained_manifest_equal"])
        self.assertEqual(self.checked(d)["status"],"held-for-review")
        d=fixture();d["retained"]["manifest"]["revision"]+=1;seal(d["retained"])
        self.assertFalse(self.checked(d)["retained_manifest_equal"])

    def test_reverse_and_vertical_complete_edges(self):
        d=fixture()
        for k in ('retained','addition'):
            s=d[k];m=s['manifest'];x,z,w,h=m['window'];m['window']=[z,x,h,w]
            for row in s['observations']:row['at']=row['at'][::-1]
            seal(s)
        d['base']=copy.deepcopy(d['retained']['manifest']);d['expected_base_pin']=digest(d['base'])
        self.assertEqual(self.checked(d)['paired_columns'],16)
        d['retained'],d['addition']=d['addition'],d['retained']
        d['base']=copy.deepcopy(d['retained']['manifest']);d['expected_base_pin']=digest(d['base'])
        self.assertEqual(self.checked(d)['status'],'ready-for-targeted-review')
        d['thresholds']['max_chunks']=1
        self.assertTrue(self.checked(d)['budget']['over_limit'])
        d=fixture();d['addition']['manifest']['archive_bytes']=799
        self.assertEqual(cli(d).returncode,2)

    def test_maximum_negative_z_seam_and_priority(self):
        d=fixture()
        for k,r,edge in (('retained',[-8,-2,8,1],-17),('addition',[-8,-1,8,1],-16)):
            side=d[k];side['manifest']['window']=r
            side['observations']=[dict(at=[x,edge],relief=5,hydrology='dry',resources='absent',structures='absent') for x in range(-128,0)]
            seal(side)
        d['base']=copy.deepcopy(d['retained']['manifest']);d['expected_base_pin']=digest(d['base']);d['thresholds']['max_chunks']=16
        self.assertEqual(self.checked(d)['paired_columns'],128)
        self.assertEqual(self.checked(d)['status'],'ready-for-targeted-review')
        d['retained']['observations'][0]['hydrology']='unknown';d['addition']['observations'][0]['hydrology']='wet'
        seal(d['retained']);seal(d['addition']);d['base']=copy.deepcopy(d['retained']['manifest']);d['expected_base_pin']=digest(d['base'])
        self.assertEqual(self.checked(d)['hydrology'],dict(dry_dry=127,wet=0,unknown=1))

    def test_strict_scope_coverage_and_pins(self):
        for alter in (
            lambda d:d["addition"]["manifest"].update(window=[0,0,1,1]),
            lambda d:d["addition"]["manifest"].update(window=[1,1,1,1]),
            lambda d:d["addition"]["manifest"].update(window=[1,0,1,2]),
            lambda d:d["addition"]["manifest"].update(window=[0,0,2,1]),
            lambda d:d["addition"]["observations"][0].update(hydrology=["dry"]),
            lambda d:d["addition"]["observations"][0].update(resources={"present":1}),
            lambda d:d["addition"]["observations"].pop(),
            lambda d:d["addition"]["observations"][0].update(at=[16,1]),
            lambda d:d["addition"]["observations"][0].update(at=[17,0]),
            lambda d:d["retained"]["observations"][0].update(relief=8),
            lambda d:d["addition"]["manifest"].update(dimension="fixture:other"),
            lambda d:d["retained"]["manifest"].update(production="e"*64),
            lambda d:d["retained"]["manifest"].update(revision=4),
            lambda d:d.update(expected_base_pin="f"*64),
            lambda d:d["thresholds"].update(max_chunks=True)):
            d=fixture();alter(d);p=cli(d)
            self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
            self.assertNotIn(b"fixture:",p.stderr)
        self.assertEqual(cli(b'{"version":1,"version":1}').returncode,2)
        self.assertEqual(cli(b" "*131073).returncode,2)


if __name__=="__main__":
    unittest.main()

import copy
import json
import os
import stat
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL=Path(__file__).resolve().parents[1]/"tools/campaign-content-pack.py"
compile_pack=runpy.run_path(str(TOOL))["compile_pack"]


def fixture():
    # Arbitrary fixtures deliberately unrelated to any campaign or location.
    def a(id,type,text,requires):
        return dict(id=id,type=type,interface="Fixture interface",text=text,
                    condition="No activation; author criterion only.",requires=requires)
    return dict(schema=1,locale="fr-FR",status="candidate-private",scope="Fictional bench",
        requirements=[dict(id="req-a",description="Test requirement remains unverified",state="unverified")],
        assets=[a("sign-a","minecraft:wall_sign",["Échantillon","A","B","Retour"],["req-a"]),
                a("book-a","minecraft:written_book",["Page 1.\nLigne 2."],["sign-a"]),
                a("prop-a","environmental_prop",["Author-only description."],["req-a"]),
                a("ui-a","text_ui_private",["Explicitly read on request."],["book-a"])],
        limits=["No quest, location or installed content."])


class ContentPackTest(unittest.TestCase):
    def test_exact_plain_components_and_author_only(self):
        raw=fixture();bundle,report=compile_pack(raw)
        self.assertEqual(report,dict(status="candidate-content-validated",assets=4,
            unresolved_requirements=1,signs=1,books=1,author_props=1,private_ui=1,installed=False))
        indexed={a["id"]:a for a in bundle["assets"]}
        self.assertEqual(indexed["sign-a"]["plain_components"][0],{"text":"Échantillon"})
        self.assertEqual(indexed["book-a"]["plain_components"],[{"text":"Page 1.\nLigne 2."}])
        self.assertNotIn("plain_components",indexed["prop-a"])
        self.assertEqual(indexed["prop-a"]["author_description"],"Author-only description.")
        self.assertEqual(bundle,compile_pack(copy.deepcopy(raw))[0])
        self.assertEqual(bundle["requirements"][0]["state"],"unverified")

    def test_references_and_cycles(self):
        for mutate in (
            lambda d:d["assets"][0].update(requires=["missing"]),
            lambda d:d["assets"][0].update(requires=["book-a"]),
            lambda d:d["assets"][0].update(requires=["sign-a"]),
            lambda d:d["assets"][0].update(requires=["req-a","req-a"]),
            lambda d:d["requirements"][0].update(id="sign-a"),
            lambda d:d["assets"].append(copy.deepcopy(d["assets"][0])),
            lambda d:d["requirements"][0].update(state="validated"),
        ):
            d=fixture();mutate(d)
            with self.assertRaises(ValueError):compile_pack(d)

    def test_shapes_bounds_and_controls(self):
        for mutate in (
            lambda d:d.update(schema=True),
            lambda d:d.update(status="adopted"),
            lambda d:d["assets"][0].update(type="command"),
            lambda d:d["assets"][0].update(text=["x"*19,"ok","ok","ok"]),
            lambda d:d["assets"][0].update(text=["line\nnext","ok","ok","ok"]),
            lambda d:d["assets"][1].update(text=["x"*241]),
            lambda d:d["assets"][3].update(text=["x"*97]),
            lambda d:d["assets"][2].update(text=["x"*321]),
            lambda d:d["assets"][0].update(text=["x\u0000","ok","ok","ok"]),
            lambda d:d["assets"][0].update(text=["x\u2028next","ok","ok","ok"]),
            lambda d:d["assets"][0].update(coordinates=[0,0,0]),
        ):
            d=fixture();mutate(d)
            with self.assertRaises(ValueError):compile_pack(d)

    def test_cli_summary_and_refusal_no_content_leak(self):
        def run(raw,*args):
            return subprocess.run([sys.executable,str(TOOL),*args],input=raw,
                text=True,capture_output=True,check=False,
                **({"umask":0o022} if os.name=="posix" else {}))
        d=fixture();d["scope"]="PRIVATE_SENTINEL"
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"candidate.json"
            ok=run(json.dumps(d,ensure_ascii=False),"--output",str(out))
            self.assertEqual(ok.returncode,0)
            self.assertNotIn("PRIVATE_SENTINEL",ok.stdout+ok.stderr)
            self.assertEqual(json.loads(out.read_text())["scope"],"PRIVATE_SENTINEL")
            if os.name=="posix":self.assertEqual(stat.S_IMODE(out.stat().st_mode),0o600)
            before=out.read_bytes()
            again=run(json.dumps(d),"--output",str(out))
            self.assertEqual(again.returncode,2);self.assertEqual(out.read_bytes(),before)
            bad=fixture();bad["scope"]="PRIVATE_SENTINEL";bad["assets"][0]["id"]="SECRET/invalid"
            fail=run(json.dumps(bad))
            self.assertEqual(fail.returncode,2)
            self.assertNotIn("SECRET",fail.stdout+fail.stderr);self.assertNotIn("PRIVATE_SENTINEL",fail.stdout+fail.stderr)
            oversize=run('PRIVATE_SENTINEL'+('x'*131072))
            self.assertEqual(oversize.returncode,2);self.assertNotIn("PRIVATE_SENTINEL",oversize.stderr)
            invalid_arg=run(json.dumps(d),"--PRIVATE_SENTINEL")
            self.assertEqual(invalid_arg.returncode,2);self.assertNotIn("PRIVATE_SENTINEL",invalid_arg.stderr)
            dup=run('{"scope":"PRIVATE_SENTINEL","scope":"other"}')
            self.assertEqual(dup.returncode,2);self.assertNotIn("PRIVATE_SENTINEL",dup.stderr)


if __name__=="__main__":
    unittest.main()

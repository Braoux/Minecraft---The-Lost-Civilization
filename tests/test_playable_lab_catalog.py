#!/usr/bin/env python3
"""Synthetic schema/qualification guard regression checks, not station smoke."""
import copy, importlib.util, json, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("station", ROOT/"tools/validate-playable-lab.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class Stations(unittest.TestCase):
    def setUp(self): self.c=m.strict_load(ROOT/"lab/playable/stations.json")
    def invalid(self): self.assertRaises((m.Invalid, TypeError),m.validate,self.c)
    def first(self): return self.c["stations"][0]
    def ready(self):
        s=self.first()
        s.update(status="ready-for-test",blocked_by=[],fixture={"path":"lab/playable/fixture.json","sha256":"c"*64},
                 release={"version":"test-only","commit":"a"*40,"artifact":"lab/playable/pack.json","sha256":"d"*64},
                 reset={"scope":"station-only","action":"Pad de test", "evidence":m.REPO+"actions/runs/12","station_id":s["id"],"profile":s["profile"],"fixture_sha256":"c"*64,"release_sha256":"d"*64},
                 smoke={"run":m.REPO+"actions/runs/12","commit":"a"*40,"result":"success","checks":["placement","interaction","reset","return"],"station_id":s["id"],"profile":s["profile"],"fixture_path":"lab/playable/fixture.json","fixture_sha256":"c"*64,"release_path":"lab/playable/pack.json","release_sha256":"d"*64})
        s["protocol"]["status"]="approved"
        return s
    def human(self,s,players=1,version="test-only"):
        s["status"]="human-validated"
        s["station_human"]={"source":m.REPO+"issues/284","result":"pass","version":version,"players":players,"station_id":s["id"],"profile":s["profile"],"commit":"a"*40,"fixture_sha256":"c"*64,"release_sha256":"d"*64}
    def test_exact_catalog(self):
        counts=m.validate(self.c);self.assertEqual(sum(counts.values()),len(self.c["stations"]))
    def test_duplicate(self): self.c["stations"][1]["id"]=self.first()["id"];self.invalid()
    def test_unknown_profile(self): self.first()["profile"]="unknown";self.invalid()
    def test_coverage(self): self.c["stations"]=[self.first()];self.invalid()
    def test_premature_ready(self): self.first()["status"]="ready-for-test";self.invalid()
    def test_ready_synthetic(self): self.ready();self.assertGreaterEqual(m.validate(self.c)["ready-for-test"],1)
    def test_ready_missing_reset(self): self.ready()["reset"]=None;self.invalid()
    def test_ready_missing_blocker(self): self.ready()["blocked_by"]=[284];self.invalid()
    def test_ready_other_commit(self): self.ready()["smoke"]["commit"]="b"*40;self.invalid()
    def test_ready_missing_return(self): self.ready()["smoke"]["checks"].remove("return");self.invalid()
    def test_ready_profile_not_qualified(self): self.ready()["profile"]="space";self.invalid()
    def test_ready_other_reset(self): self.ready()["reset"]["scope"]="all-worlds";self.invalid()
    def test_ready_reset_other_run(self): self.ready()["reset"]["evidence"]=m.REPO+"actions/runs/13";self.invalid()
    def test_ready_path_escape(self): self.ready()["fixture"]["path"]="../private/map";self.invalid()
    def test_human_must_match(self):
        s=self.ready();s["status"]="human-validated";self.invalid()
        self.human(s,version="old");self.invalid()
        s["station_human"]["version"]="test-only";self.assertGreaterEqual(m.validate(self.c)["human-validated"],1)
    def test_human_not_ready(self): self.first()["station_human"]={"source":m.REPO+"issues/284","result":"pass","version":"test","players":1};self.invalid()
    def test_collective_four(self):
        s=self.ready();s["id"]="test-crew";s["reset"]["station_id"]=s["smoke"]["station_id"]=s["id"];self.human(s,players=3);self.invalid()
        s["station_human"]["players"]=4;self.assertGreaterEqual(m.validate(self.c)["human-validated"],1)
    def test_smoke_reused_for_another_station(self):
        a=self.ready(); b=self.c["stations"][1]; identity=b["id"]; category=b["category"]
        b.update(copy.deepcopy(a)); b["id"]=identity; b["category"]=category; self.invalid()
    def test_wrong_smoke_station(self): self.ready()["smoke"]["station_id"]="other-station";self.invalid()
    def test_wrong_smoke_profile(self): self.ready()["smoke"]["profile"]="space";self.invalid()
    def test_same_commit_wrong_fixture(self): self.ready()["fixture"]["sha256"]="e"*64;self.invalid()
    def test_same_commit_wrong_release(self): self.ready()["release"]["sha256"]="e"*64;self.invalid()
    def test_same_commit_wrong_path(self): self.ready()["smoke"]["fixture_path"]="lab/playable/other.json";self.invalid()
    def test_reset_wrong_station(self): self.ready()["reset"]["station_id"]="other-station";self.invalid()
    def test_human_reused_version_wrong_sha(self):
        s=self.ready();self.human(s);s["station_human"]["release_sha256"]="e"*64;self.invalid()
    def test_human_reused_version_wrong_commit(self):
        s=self.ready();self.human(s);s["station_human"]["commit"]="b"*40;self.invalid()
    def test_nonrepo_evidence(self): self.first()["mechanic_evidence"][0]["source"]="https://elsewhere.invalid/x";self.invalid()
    def test_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"duplicate.json";p.write_text('{"schema":1,"schema":1}');self.assertRaises(m.Invalid,m.strict_load,p)

if __name__=="__main__": unittest.main()

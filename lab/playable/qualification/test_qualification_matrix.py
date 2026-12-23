"""Offline integrity test only. Does not launch or connect to anything."""
import json,re,unittest
from pathlib import Path
M=Path(__file__).with_name("qualification-matrix.json")
class TestQualificationMatrix(unittest.TestCase):
 def setUp(self):self.m=json.loads(M.read_text(encoding="utf-8"))
 def test_scope_and_ports(self):
  self.assertEqual(self.m["schema"],1)
  self.assertEqual(self.m["host"],"127.0.0.1")
  self.assertEqual(self.m["station_status"],"experimental")
  rows=self.m["stations"];self.assertEqual(len(rows),8)
  self.assertEqual({x["port"] for x in rows},{25576,25577,25578,25579,25580,25581,25583,25584})
  self.assertEqual(len({x["id"] for x in rows}),8)
  for s in rows:
   self.assertEqual(s["scope"],"local-prequalification")
   self.assertEqual(s["human_result"],"not-run")
   self.assertRegex(s["package"]["sha256"],r"^[a-f0-9]{64}$")
   self.assertGreater(s["package"]["bytes"],0)
   for k in ("native_run","smoke_run"):self.assertRegex(s[k],r"^\d+$")
   for k in ("action","negative","missing","reset"):self.assertTrue(s[k].strip())
   for k in ("start","stop","client_pack"):
    self.assertFalse(s[k].startswith(("/","\\")));self.assertNotIn("..",s[k])
 def test_required_issues_positive_or_explicit_gap(self):
  required={4,32,284,318,289,290,294,415,120,351,356,282}
  stations={i for s in self.m["stations"] for i in s["issues"]}
  gaps={i for g in self.m["gaps"] for i in g["issues"]}
  self.assertEqual(stations|gaps,required)
  self.assertFalse({351,356}&stations)
  self.assertTrue({351,356}<=gaps)
  lan=next(g for g in self.m["gaps"] if g["id"]=="lan")
  self.assertEqual(lan["state"],"locked-source-only")
  self.assertIn("Aucun port ouvert",lan["candidate"])
 def test_convincing_no_false_promotion(self):
  for g in self.m["gaps"]:
   self.assertIn(g["state"],{"blocked-no-qualified-multiPC","missing-station","locked-source-only","partial-local-diagnostic"})
  crew=next(s for s in self.m["stations"] if s["id"]=="crew")
  self.assertIn("solo ne valide pas 4",crew["missing"])
if __name__=="__main__":unittest.main()

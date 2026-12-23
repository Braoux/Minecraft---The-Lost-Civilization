import sys,hashlib,zipfile,io
import unittest
from unittest.mock import patch
# Pass source as argv[1] for read-only independent test; no files needed.
source=sys.argv.pop(1)
g={"__name__":"fixture"};exec(compile(source,"fixture.py","exec"),g)
class Station(unittest.TestCase):
 def test_determinism(self):
  raw=g["archive"](g["generate"]());self.assertEqual(raw,g["archive"](g["generate"]()))
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   self.assertEqual(len(z.namelist()),5);self.assertIsNone(z.testzip())
   self.assertEqual(z.read("data/minecraft/tags/function/tick.json"),b'{"values":["tlc_fourpost_lab:reset_feedback"]}\n')
 def test_role_geometry(self):
  states=g["STATES"];self.assertEqual(len(set(g["SEATS"])),4)
  for p in g["SEATS"]:self.assertEqual(states[p],"create:white_seat")
  for p in set(g["A"]+g["B"]):self.assertNotIn(p,states)
  for r in (g["A"],g["B"]):
   for a,b in zip(r,r[1:]):self.assertEqual(sum(abs(i-j) for i,j in zip(a,b)),1)
  self.assertNotIn(g["GAP"],states);self.assertNotIn(g["SCREEN"],states)
 def test_footprint(self):
  pre=g["preflight"]();self.assertEqual(len(pre),982)
  data=g["generate"]();install=data["data/"+g["NS"]+"/function/install.mcfunction"].decode().splitlines()
  reset=data["data/"+g["NS"]+"/function/check_reset.mcfunction"].decode().splitlines()
  self.assertEqual(install[1:983],pre);self.assertIn('"pending"',install[983])
  self.assertEqual(len([s for s in install if s.startswith("setblock ")]),len(g["STATES"])+195)
  self.assertTrue(all(s.endswith(" keep") for s in install if s.startswith("setblock ")))
  self.assertEqual(len([s for s in install if s.startswith("item replace ")]),3)
  self.assertTrue(all(s.startswith("execute ") or s=="return 1" for s in reset))
 def test_no_unknown_commands_or_writes(self):
  for k,v in g["generate"]().items():
   if k.endswith(".mcfunction"):
    for row in v.decode().splitlines():
     self.assertNotRegex(row,r"\b(?:forceload|teleport|tp|kill|clear|give|summon|fill|op)\b")
  self.assertEqual(set(g["SLOTS"]),{g["RES"],g["SAMPLE"],g["KEEP"]})
if __name__=="__main__":unittest.main()

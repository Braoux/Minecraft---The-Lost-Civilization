"""Pure candidate checks, no game."""
import unittest,copy
from submarine415 import fixture,validate
class Fixture(unittest.TestCase):
 def setUp(self):self.rows=fixture();self.p={tuple(v["at"]):v for v in self.rows}
 def test_counts(self):self.assertEqual(validate(self.rows)["blocks"],203)
 def test_aisle(self):self.assertTrue(all((0,y,z) not in self.p for y in (1,2,3) for z in range(-2,3)))
 def test_no_merge(self):self.assertEqual([q for q,v in self.p.items() if v["state"].startswith("create_submarine:submarine_propeller")],[(-2,2,4),(2,2,4)])
 def test_clutches_stopped(self):
  self.assertTrue(all(self.p[x,2,1]["state"].endswith("powered=true]") and self.p[x,3,1]["state"].endswith("powered=true]") for x in (-2,2)))
 def test_pump_clutches_stopped(self):
  self.assertTrue(all(self.p[x,1,0]["state"]=="create:clutch[axis=z,powered=true]" and self.p[x,2,0]["state"].endswith("powered=true]") for x in (-1,1)))
 def test_pump_motor_not_directly_coupled(self):
  self.assertTrue(all(self.p[x,1,1]["state"]=="create:creative_motor[facing=north]" and self.p[x,1,-1]["state"]=="create:cogwheel[axis=z]" for x in (-1,1)))
 def mutate(self,at,state):
  rows=copy.deepcopy(self.rows)
  next(v for v in rows if v["at"]==list(at))["state"]=state
  with self.assertRaises(AssertionError):validate(rows)
 def test_unpowered_pump_clutch(self):self.mutate((-1,1,0),"create:clutch[axis=z,powered=false]")
 def test_unpowered_pump_lever(self):self.mutate((1,2,0),"minecraft:lever[face=floor,facing=north,powered=false]")
 def test_direct_shaft_bypass(self):self.mutate((1,1,0),"create:shaft[axis=z]")
 def test_missing_pump_clutch(self):
  with self.assertRaises(AssertionError):validate([v for v in self.rows if v["at"]!=[-1,1,0]])
 def test_extra_bypass_refused(self):
  with self.assertRaises(AssertionError):validate(self.rows+[{"at":[0,1,-1],"state":"create:cogwheel[axis=z]","role":"bypass"}])
 def test_missing_boundary(self):
  with self.assertRaises(AssertionError):validate([v for v in self.rows if v["at"]!=[-3,0,-3]])
if __name__=="__main__":unittest.main()

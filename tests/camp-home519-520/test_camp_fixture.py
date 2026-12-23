"""Pure geometry/stock/guard model tests. Never call Minecraft."""
import unittest
from copy import deepcopy
from camp_fixture import build,canonical,validate,guard,Refused,AIR,WALL,GRASS
class Tests(unittest.TestCase):
 def setUp(self):
  self.p=build();self.before={tuple(x):v for x,v in self.p["preflight"]};self.native=dict(self.p["native_preconditions"])
 def bad(self,change):
  p=deepcopy(self.p);change(p)
  with self.assertRaises((Refused,KeyError)):validate(p)
 def test_deterministic(self):self.assertEqual(canonical(self.p),canonical(build()))
 def test_guard_match_not_authority(self):self.assertEqual(guard(self.p,self.before,self.native),"MODEL_PRECONDITION_MATCH_ONLY")
 def test_counts(self):self.assertEqual((len(self.p["writes"]),len(self.p["preflight"]),len(self.p["routes"])),(307,3136,5))
 def test_obstruction(self):
  where=tuple(self.p["writes"][0][0]);self.before[where]=WALL
  with self.assertRaises(Refused):guard(self.p,self.before,self.native)
 def test_wrong_ground(self):
  where=next(k for k in self.before if k[1]==-1);self.before[where]=AIR
  with self.assertRaises(Refused):guard(self.p,self.before,self.native)
 def test_missing_observation(self):
  self.before.pop(next(iter(self.before)))
  with self.assertRaises(Refused):guard(self.p,self.before,self.native)
 def test_actor(self):
  self.native["players"]=1
  with self.assertRaises(Refused):guard(self.p,self.before,self.native)
 def test_bool_actor_count(self):
  self.native["players"]=False
  with self.assertRaises(Refused):guard(self.p,self.before,self.native)
 def test_wrong_world(self):
  self.native["isolated_fresh_synthetic"]=False
  with self.assertRaises(Refused):guard(self.p,self.before,self.native)
 def test_duplicate_write(self):self.bad(lambda p:p["writes"].append(p["writes"][0]))
 def test_nonallowlisted_write(self):self.bad(lambda p:p["writes"][0].__setitem__(1,"minecraft:command_block"))
 def test_broken_path(self):self.bad(lambda p:p["routes"][0].insert(0,[100,0,100]))
 def test_fake_tame(self):self.bad(lambda p:p["native_animals"][0].update(tamed=True))
 def test_fake_owner(self):self.bad(lambda p:p["native_animals"][0].update(owner="fake"))
 def test_wrong_species(self):self.bad(lambda p:p["native_animals"][0].update(type="minecraft:zombie"))
 def test_missing_pen_wall(self):self.bad(lambda p:p.update(writes=[x for x in p["writes"] if x[0]!=[15,1,1]]))
 def test_inventory_duplicate(self):self.bad(lambda p:p["inventories"][0]["slots"].append(p["inventories"][0]["slots"][0]))
 def test_recipe_change_refused(self):
  p=deepcopy(self.p);p["inventories"][0]["slots"][0][2]=9
  with self.assertRaises(Refused):guard(p,self.before,self.native)
 def test_furnace_empty(self):
  self.assertEqual(next(x for x in self.p["inventories"] if x["type"]=="minecraft:furnace")["slots"],[])
 def test_bed_pair(self):self.bad(lambda p:p.update(writes=[x for x in p["writes"] if x[0]!=[6,1,3]]))
if __name__=="__main__":unittest.main()

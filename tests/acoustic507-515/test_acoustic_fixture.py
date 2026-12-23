import unittest
from copy import deepcopy
from acoustic_fixture import build,canonical,validate,guard,Refused,AIR,STONE
class Fixture(unittest.TestCase):
 def setUp(self):
  self.p=build();self.before={tuple(k):v for k,v in self.p["preflight"]};self.native=dict(self.p["native_preconditions"])
 def bad(self,change):
  p=deepcopy(self.p);change(p)
  with self.assertRaises(Refused):validate(p)
 def test_repeat(self):self.assertEqual(canonical(self.p),canonical(build()))
 def test_counts(self):self.assertEqual((len(self.p["writes"]),len(self.p["preflight"]),len(self.p["routes"])),(129,1518,3))
 def test_exact_guard(self):self.assertEqual(guard(self.p,self.before,self.native),"MODEL_PRECONDITION_MATCH_ONLY")
 def test_collision(self):
  self.before[tuple(self.p["writes"][0][0])]=STONE
  with self.assertRaises(Refused):guard(self.p,self.before,self.native)
 def test_owner_refused(self):
  self.native["players"]=1
  with self.assertRaises(Refused):guard(self.p,self.before,self.native)
 def test_boolean_actor_refused(self):
  self.native["players"]=False
  with self.assertRaises(Refused):guard(self.p,self.before,self.native)
 def test_roof(self):self.bad(lambda p:p.update(writes=[x for x in p["writes"] if x[0]!=[-7,3,0]]))
 def test_door(self):self.bad(lambda p:p.update(writes=[x for x in p["writes"] if x[0]!=[-2,1,0]]))
 def test_unknown_block(self):self.bad(lambda p:p["writes"][0].__setitem__(1,"minecraft:command_block"))
 def test_music_stock(self):self.bad(lambda p:p["inventory"]["slots"][0].__setitem__(2,2))
 def test_route(self):self.bad(lambda p:p["routes"][0].append([100,0,100]))
 def test_altered_model_refused(self):
  p=deepcopy(self.p);p["limits"]=[]
  with self.assertRaises(Refused):guard(p,self.before,self.native)
if __name__=="__main__":unittest.main()

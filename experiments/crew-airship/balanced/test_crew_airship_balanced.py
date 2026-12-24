import json,sys,tempfile,unittest
from pathlib import Path
from crew_airship_balanced import build,BASE_SHA,estimate
B=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]) if len(sys.argv)>1 and not sys.argv[1].startswith('-') else B.parent/'crew-airship-fixture.json'
if len(sys.argv)>1 and not sys.argv[1].startswith('-'):del sys.argv[1]
class Balanced(unittest.TestCase):
 def test_exact_repeat(self):
  p=build(BASE);self.assertEqual(p,build(BASE));self.assertEqual(json.loads(json.dumps(p)),json.loads((B/'crew-airship-balanced-fixture.json').read_text()));self.assertFalse(p['activation'])
 def test_deck_and_gas(self):
  p=build(BASE);self.assertEqual(p['blocks'],687);self.assertEqual(p['clear_deck_cells'],51);self.assertEqual(p['closed_envelope_cells'],455);self.assertEqual(len(p['stations']),4);self.assertEqual(p['operator_cells'],[(-6,3,1),(6,3,1)])
 def test_exact_balance(self):
  p=build(BASE);self.assertGreater(p['previous_offset_estimate'],3.9);self.assertLess(p['propulsion_balance']['transverse_offset_estimate'],.11);self.assertEqual(p['propulsion_balance']['mass_estimate'],229)
 def test_controls(self):
  p={(c['x'],c['y'],c['z']):c['state'] for c in build(BASE)['cells']}
  for x in (-7,7):
   self.assertEqual(p[x,5,-1],'aeronautics:wooden_propeller[facing=north,reversed=true]');self.assertEqual(p[x,5,0],'create:clutch[axis=z,powered=true]');self.assertEqual(p[x,5,1],'create:creative_motor[facing=north]');self.assertEqual(p[x,4,0],'minecraft:lever[face=ceiling,facing=north,powered=true]')
  self.assertNotIn((-4,1,-1),p);self.assertNotIn((4,1,-1),p)
 def test_mutated_base_refused(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'base';p.write_bytes(BASE.read_bytes()+b' ');self.assertRaises(AssertionError, build,p)
if __name__=='__main__':unittest.main()

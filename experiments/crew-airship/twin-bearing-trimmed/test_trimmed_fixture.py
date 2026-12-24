import json,unittest,hashlib
from pathlib import Path
from trimmed_fixture import build,TRIM,BASE_SHA
B=Path(__file__).parent
BASE=B.parent/'twin-bearing/crew-airship-twin-bearing-fixture.json'
if not BASE.is_file():BASE=B.parent/'tlc-crew-airship-twin-bearing-v1/crew-airship-twin-bearing-fixture.json'
class Test(unittest.TestCase):
 def test_exact_delta(self):
  old=json.loads(BASE.read_bytes());new=build(BASE);a={(r['x'],r['y'],r['z']):r['state'] for r in old['cells']};b={(r['x'],r['y'],r['z']):r['state'] for r in new['cells']};self.assertEqual({p:v for p,v in b.items() if p not in a},{p:'minecraft:stone' for p in TRIM});self.assertTrue(all(b[p]==v for p,v in a.items()));self.assertEqual((new['blocks'],new['fixed_parent_cells_after_native_rotor_assembly']),(740,714))
 def test_invariants(self):
  old=json.loads(BASE.read_bytes());new=build(BASE);self.assertEqual((new['closed_envelope_cells'],new['clear_deck_cells']),(455,51));self.assertEqual(new['stations'],old['stations']);self.assertEqual(new['rotor_cells'],old['rotor_cells']);self.assertEqual(new['minimum_swept_clearance'],old['minimum_swept_clearance']);self.assertLess(new['predicted_trim_arm'],.05);self.assertEqual(new['native_arm_gate'],.05)
 def test_checked_fixture(self):self.assertEqual(json.loads((B/'crew-airship-twin-bearing-trimmed-fixture.json').read_bytes()),build(BASE))
if __name__=='__main__':unittest.main()

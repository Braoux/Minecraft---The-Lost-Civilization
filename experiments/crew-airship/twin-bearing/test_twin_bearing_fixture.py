import json,sys,tempfile,unittest
from pathlib import Path
from twin_bearing_fixture import build
B=Path(__file__).resolve().parent
BASE=Path(sys.argv[1]) if len(sys.argv)>1 and not sys.argv[1].startswith('-') else B.parent/'balanced'/'crew-airship-balanced-fixture.json'
if len(sys.argv)>1 and not sys.argv[1].startswith('-'):del sys.argv[1]
class Bearing(unittest.TestCase):
 def test_exact_repeat(self):
  p=build(BASE);self.assertEqual(p,build(BASE));self.assertEqual(json.loads(json.dumps(p)),json.loads((B/'crew-airship-twin-bearing-fixture.json').read_text()));self.assertFalse(p['activation'])
 def test_parent_and_rotors(self):
  p=build(BASE);self.assertEqual(p['blocks'],737);self.assertEqual(p['fixed_parent_cells_after_native_rotor_assembly'],711);self.assertEqual(p['native_sail_power_each_expected'],12);self.assertEqual(p['rotor_cells_each'],13);self.assertGreater(p['minimum_swept_clearance'],.95);self.assertEqual(p['counts']['create:white_sail'],24)
 def test_habitable_features_and_balance(self):
  p=build(BASE);self.assertEqual(p['clear_deck_cells'],51);self.assertEqual(p['closed_envelope_cells'],455);self.assertEqual(len(p['stations']),4);self.assertEqual(p['operator_cells'],[(-8,3,1),(8,3,1)]);self.assertLess(p['balance_before_rotor_assembly']['arm_estimate'],.25);self.assertLess(p['balance_after_rotor_assembly']['arm_estimate'],.25)
 def test_native_formula_not_runtime(self):
  p=build(BASE);self.assertEqual(p['candidate_stock_rpm_each'],128);self.assertAlmostEqual(p['estimated_raw_thrust_each'],1064.172016,places=5);self.assertAlmostEqual(p['estimated_airflow_each'],22.17025,places=5);self.assertIn('no-runtime',p['status'])
 def test_mutated_base_refused(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'base';p.write_bytes(BASE.read_bytes()+b' ');self.assertRaises(AssertionError, build,p)
if __name__=='__main__':unittest.main()

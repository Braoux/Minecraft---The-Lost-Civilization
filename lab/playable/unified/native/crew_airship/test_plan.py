import hashlib,json,tempfile,unittest,shutil
from pathlib import Path
import plan
class Relocation(unittest.TestCase):
 def test_exact(self):
  raw=plan.output();self.assertEqual(raw,(plan.HERE/'plan.json').read_bytes());self.assertEqual(raw,plan.output());self.assertEqual(hashlib.sha256(raw).hexdigest(),'80b31a84efc0f2f916353a80de0c97b0ecd9f3cdb4bfe995af6d910675fead4d')
 def test_scope(self):
  p=plan.build();self.assertFalse(p['activation']);self.assertEqual(p['station'],'civilair');self.assertEqual((p['ledger_before'],p['ledger_after']),(3,4));self.assertEqual(len(p['chunks']),6);self.assertEqual(len(p['hull']),698);self.assertEqual(len(p['quay']),11)
  for key in ('entry','return'):self.assertTrue(plan.inside(p[key],p['seed_min'],p['seed_max']))
  self.assertNotEqual(p['entry'],p['return']);self.assertFalse(plan.overlap(p['arena_min'],p['arena_max'],(4046,69,-22),(4145,90,33)))
 def test_geometry(self):
  p=plan.build();cells={(x['x'],x['y'],x['z']):x['state'] for x in p['hull']};quay={(x['x'],x['y'],x['z']):x['state'] for x in p['quay']};self.assertFalse(cells.keys()&quay.keys());self.assertIn((0,1,6),cells);self.assertNotIn((0,1,7),cells);self.assertNotIn((0,1,7),quay);self.assertIn((0,1,8),quay)
  for side in (-1,1):self.assertIn('receiver=false',cells[(side,1,-7)]);self.assertIn('receiver=true',cells[(side*7,3,-1)]);self.assertEqual(cells[(side*7,4,0)],'minecraft:redstone_torch[lit=true]')
 def test_pin_refusal(self):
  files=('experiments/crew-airship/balanced/crew-airship-balanced-fixture.json','lab/playable/unified/plan.json','tests/airship-pilot407-native/src/fr/tlc/crewair/CrewAirshipDockNative.java')
  with tempfile.TemporaryDirectory() as d:
   root=Path(d).resolve()
   for name in files:
    p=root/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(plan.ROOT/name,p)
   self.assertEqual(plan.output(root),plan.output())
   for name in files:
    p=root/name;original=p.read_bytes();p.write_bytes(original+b'\n')
    with self.assertRaises(ValueError):plan.output(root)
    p.write_bytes(original)
   p=root/files[0];p.unlink();p.symlink_to(plan.ROOT/files[0])
   with self.assertRaises(ValueError):plan.output(root)
 def test_inactive_adapter(self):
  s=(plan.HERE/'CrewAirshipStockStation.java').read_text();self.assertIn('ACTIVATION=false;',s);self.assertIn('must(ACTIVATION&&',s);self.assertIn('slot=ledger.register(body)',s);self.assertIn('ledger.bind(id,slot)',s);self.assertNotIn('@Mod(',s);self.assertNotIn('addRegionTicket',s);self.assertNotIn('setChunkForced',s);self.assertNotIn('teleport',s)
if __name__=='__main__':unittest.main()

import json, unittest, hashlib
from pathlib import Path
from crew_airship import fixture, report, STATIONS

class Geometry(unittest.TestCase):
    def test_exact_repeat(self):
        data=report(fixture());self.assertEqual(data,report(fixture()));self.assertFalse(data['activation'])
        self.assertEqual(json.loads(json.dumps(data)),json.loads(Path(__file__).with_name('crew-airship-fixture.json').read_text()))
    def test_station_aisle(self):
        p=report(fixture());self.assertEqual(p['clear_deck_cells'],51);self.assertEqual(len(STATIONS),4)
        self.assertGreaterEqual(p['closed_envelope_cells'],400)
    def test_gap_refused(self):
        p=fixture();p.pop((0,11,0));self.assertRaises(AssertionError,report,p)
    def test_orphan_refused(self):
        p=fixture();p[(40,40,40)]='minecraft:stone';self.assertRaises(AssertionError,report,p)
    def test_control_points(self):
        p=fixture()
        for z in (-3,3):
            self.assertEqual(p[0,4,z],'minecraft:lever[face=ceiling,facing=north,powered=false]')
            self.assertIn('adjustable_burner',p[0,5,z]);self.assertNotIn((0,3,z),p)
        for x in (-4,4):
            self.assertIn('powered=true',p[x,1,0]);self.assertIn('powered=true',p[x,2,0])

if __name__=='__main__':unittest.main()

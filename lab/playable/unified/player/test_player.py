import gzip, json, struct, tempfile, unittest
from pathlib import Path
import lab

class Player(unittest.TestCase):
    def test_routes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);lab.datapack(p)
            base=p/'data/tlc_lab/function'
            assert len(lab.LANDINGS)==10 and len(lab.STATIONS)==19
            for i,s in lab.STATIONS.items():
                target=base/f'go/{i}.mcfunction'
                self.assertEqual(target.exists(),s['id'] in lab.LANDINGS)
                if target.exists():
                    x,y,z=lab.LANDINGS[s['id']]
                    self.assertTrue(all(lo<=v<=hi for lo,v,hi in zip(s['min'],(x,y,z),s['max'])))
                    self.assertIn(f'#{s["id"]} tlc_visits',target.read_text())
                self.assertEqual((base/f'result/{i}_1.mcfunction').exists(),target.exists())
            self.assertTrue((base/'go/100.mcfunction').exists())
            for line in (base/'menu.mcfunction').read_text().splitlines():json.loads(line.split(' ',2)[2])
            self.assertEqual(json.loads((p/'pack.mcmeta').read_text())['pack']['pack_format'],48)
    def test_nbt_and_report(self):
        def string(s):
            b=s.encode();return struct.pack('>H',len(b))+b
        def name(t,n):return bytes([t])+string(n)
        row=name(8,'Name')+string('#ground')+name(8,'Objective')+string('tlc_visits')+name(3,'Score')+struct.pack('>i',2)+b'\0'
        payload=name(10,'')+name(10,'data')+name(9,'PlayerScores')+b'\x0a'+struct.pack('>i',1)+row+b'\0\0'
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/lab.WORLD/'data'/'scoreboard.dat';p.parent.mkdir(parents=True)
            p.write_bytes(gzip.compress(payload))
            self.assertEqual(lab.scoreboard(p),{('#ground','tlc_visits'):2})
            report=root/'r.json';lab.report(root,'2026-12-24T11:00:00+00:00',0,True,report)
            rows=json.loads(report.read_text())['stations']
            self.assertEqual(len(rows),19)
            self.assertEqual(rows[2]['observations']['visits'],2)
            self.assertIsNone(rows[3]['observations'])
    def test_no_pack_for_missing(self):
        self.assertNotIn('sub415',lab.LANDINGS)
        self.assertNotIn('audio',lab.LANDINGS)

if __name__=='__main__':unittest.main()

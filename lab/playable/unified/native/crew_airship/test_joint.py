"""Synthetic parser/receipt/source-pin checks; not native Minecraft evidence."""
import tempfile,unittest
from pathlib import Path
import parse_joint as q
import run_joint_local as r

def trace(mode):
 return b'\n'.join([b'TLC_UNIFIED_CORE_NAMESPACE_LOOPBACK_ONLY',q.UNION_MARK.encode(),*[b'TLC_UNIFIED_CORE_CREW_AIRSHIP_PHASE prior_ticks=450 build_ticks=199 park_ticks=45' if x==q.CREW_PHASE else x.encode() if x!=q.TRAVEL else b'TLC_UNIFIED_CORE_RAIL_TRAVEL signed=18.52100 stable=21 create_active=1' for x in q.MARKS[mode]]])
class Parser(unittest.TestCase):
 def test_valid(self):
  for mode in ('seed','cold'):self.assertIsNotNone(q.parse(trace(mode),0,mode,'union'))
 def test_strict_trace(self):
  for mode in ('seed','cold'):
   raw=trace(mode);lines=raw.splitlines()
   for line in lines:self.assertIsNone(q.parse(raw.replace(line,b'',1),0,mode,'union'));self.assertIsNone(q.parse(raw+b'\n'+line,0,mode,'union'))
   for i in range(len(lines)-1):
    if i==0:continue # namespace marker is from runner and independently counted.
    copy=lines.copy();copy[i],copy[i+1]=copy[i+1],copy[i];self.assertIsNone(q.parse(b'\n'.join(copy),0,mode,'union'))
   for a,b in [(b'chunks=216',b'chunks=210'),(b'points=29',b'points=27'),(b'sable_overlap=4',b'sable_overlap=3'),(b'bodies=4',b'bodies=3'),(b'players=0',b'players=1'),(b'stock_fixtures=12',b'stock_fixtures=11')]:self.assertIsNone(q.parse(raw.replace(a,b),0,mode,'union'))
   self.assertIsNone(q.parse(raw.replace(b'TLC_UNIFIED_CORE_SCOPE',b'fake TLC_UNIFIED_CORE_SCOPE'),0,mode,'union'))
   self.assertIsNone(q.parse(raw+b'\nTLC_UNIFIED_CORE_REFUSED stage=crew_airship_seed phase=6',0,mode,'union'));self.assertIsNone(q.parse(raw,1,mode,'union'));
   if mode=='seed':self.assertIsNone(q.parse(raw.replace(b'prior_ticks=450',b'prior_ticks=501'),0,mode,'union'));
   self.assertIsNone(q.parse(raw,0,mode,'core'))
 def test_exact_pins(self):
  vals,roster=r.historical_roster();self.assertEqual(len(roster),38);self.assertEqual(len(vals['STOCK_PINS']),12)
  for n,b,a in [('UnifiedCoreHost.java',r.HOST,r.HOST_ACTIVE),('CrewAirshipStockStation.java',r.ADAPTER,r.ADAPTER_ACTIVE)]:
   p=r.HERE/n;self.assertIn(b'ACTIVATION=false',p.read_bytes());self.assertIn(b'ACTIVATION=true',r.activate(p,b,a));self.assertIn(b'ACTIVATION=false',p.read_bytes())
 def test_receipts(self):
  def uuid(n):return f'{n:08x}-1111-2222-3333-444444444444'.encode()
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);pose=b'0x1.0p0\n'*3
   data={'.attempt':b'ONE CLOSED INSTALL\n','.cart':uuid(1)+b'\n','.stocks':b'\n'.join(uuid(i) for i in (2,3,4))+b'\n','.camp-stock':uuid(5)+b'\n'+uuid(6)+b'\n','.train-stock':uuid(7)+b'\n'+pose,'.crew-train-stock':uuid(8)+b'\n'+pose,'.ground-stock':uuid(9)+b'\n0\n','.naval-stock':uuid(10)+b'\n1\n'+pose,'.sub415-stock':uuid(11)+b'\n2\n','.crew-airship-stock':uuid(12)+b' 3 91\n'}
   for n,v in data.items():(root/n).write_bytes(v)
   self.assertEqual(r.receipts(root),data)
   for bad in (uuid(12)+b' 2 91\n',uuid(11)+b' 3 91\n',uuid(12)+b' 03 91\n',uuid(12)+b' 3 90\n'):
    (root/'.crew-airship-stock').write_bytes(bad)
    with self.assertRaises(ValueError):r.receipts(root)
if __name__=='__main__':unittest.main()

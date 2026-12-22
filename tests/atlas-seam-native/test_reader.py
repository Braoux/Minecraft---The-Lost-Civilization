import importlib.util
import pathlib
import struct
import tempfile
import unittest
import zlib
from nbt_reader import loads
p=pathlib.Path(__file__).with_name('compare_native_seam.py');spec=importlib.util.spec_from_file_location('seam',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def string(s):return struct.pack('>H',len(s))+s

def named_id(k):return b'\x08'+string(b'Status')+string(k)

def compound(*values):return b'\x0a\x00\x00'+b''.join(values)+b'\x00'

class Reader(unittest.TestCase):
 def test_valid_and_refused_status(self):
  for status in m.STATUSES:
   for s in (status,'minecraft:'+status):self.assertEqual(m.status_name(s),status)
  for bad in ('mod:full','minecraft:unknown','minecraft:minecraft:full','minecraft:',None,True,[]):
   with self.assertRaises(ValueError):m.status_name(bad)
  self.assertEqual(loads(compound(named_id(b'minecraft:full'))),{'Status':'minecraft:full'})
 def test_strict_nbt(self):
  for bad in (compound(named_id(b'full'),named_id(b'empty')),compound(named_id(b'\xff')),compound(named_id(b'full'))+b'\x00',b'\x0a\x00',compound(b'\x07'+string(b'a')+struct.pack('>i',-1))):
   with self.assertRaises((ValueError,UnicodeError)):loads(bad)
 def test_frontier_pin_refuses_change(self):
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td)/"frontier.csv";p.write_text("column,floor,surface,surface_water,biome\n"+"".join(f"{i},64,64,false,minecraft:plains\n" for i in range(16)))
   a,pin=m.boundary(p);self.assertEqual(len(a),16)
   self.assertEqual(m.boundary(p,pin)[0],a)
   p.write_text(p.read_text().replace("0,64,64,false","0,64,65,true"))
   with self.assertRaises(ValueError):m.boundary(p,pin)
 def test_inflate_and_signed_palette(self):
  raw=compound(named_id(b'full'));self.assertEqual(m.inflate(zlib.compress(raw),2),raw)
  with self.assertRaises(ValueError):m.inflate(zlib.compress(raw)+b'junk',2)
  data=[-1];palette=[str(x) for x in range(16)]
  self.assertEqual(m.unpack({'palette':palette,'data':data},16,4),['15']*16)
  with self.assertRaises(ValueError):m.unpack({'palette':['a','b'],'data':[-1]},16,4)
if __name__=='__main__':unittest.main()

#!/usr/bin/env python3
"""Stock train synthetic identity and console protocol tests. No game or writes."""
import gzip,struct,unittest
import train_stock_identity as i
import train_stock_smoke as s
def st(x):b=x.encode();return struct.pack(">H",len(b))+b
def tag(k,t,v):return bytes([t])+st(k)+v
def integer(n):return struct.pack(">i",n)
def long(n):return struct.pack(">q",n)
def compound(*values):return b"".join(values)+b"\x00"
def strings(*xs):return bytes([8])+integer(len(xs))+b"".join(st(x) for x in xs)
def rawroot(*values):return gzip.compress(b"\x0a\x00\x00"+compound(*values),mtime=0)
class Tests(unittest.TestCase):
 def test_bounded_nbt(self):
  raw=rawroot(tag("a",3,integer(2)),tag("b",8,st("abc")))
  self.assertEqual(i.nbt(raw),{"a":(3,2),"b":(8,"abc")})
  for v in (raw+b"tail",rawroot(tag("x",3,integer(1)),tag("x",3,integer(2))),gzip.compress(b"\x0a\x00\x00\x01")):
   with self.assertRaises(i.Refused):i.nbt(v)
 def test_level_exact(self):
  def data(*packs):
   return rawroot(tag("Data",10,compound(tag("DataPacks",10,compound(tag("Enabled",9,strings(*packs)))),
     tag("GameRules",10,compound(tag("doMobSpawning",8,st("false")))),tag("SpawnX",3,integer(0)),tag("SpawnY",3,integer(-60)),tag("SpawnZ",3,integer(7)),
     tag("WorldGenSettings",10,compound(tag("seed",4,long(2902026)))))))
  self.assertTrue(i.inspect_level(data("create:dynamic_data","vanilla","mod_data")))
  with self.assertRaises(i.Refused):i.inspect_level(data("create:dynamic_data","vanilla","qa"))
 def test_ticket_set(self):
  pairs=[f"[{x}, {z}]" for x in range(-2,6) for z in (-1,0)]
  base="16 force loaded chunks were found in Overworld at: "
  self.assertTrue(s.ticket_set(base+", ".join(pairs)));self.assertTrue(s.ticket_set(base+", ".join(reversed(pairs))))
  for p in (pairs[:-1],pairs[:-1]+[pairs[0]],pairs[:-1]+["[9, 0]"]):self.assertFalse(s.ticket_set(base+", ".join(p)))
 def test_log(self):
  line="[12:34:56] [Server thread/INFO] [minecraft/MinecraftServer]: Test passed, count: 1"
  self.assertEqual(s.exact_reply(line),"Test passed, count: 1")
  self.assertIsNone(s.exact_reply("arbitrary Test passed, count: 1"))
  with self.assertRaises(s.common.Refused):s.parse_lines(b"Actor joined the game\n")
  with self.assertRaises(s.common.Refused):s.parse_lines(b"x"*(s.LOG+1))
if __name__=="__main__":unittest.main()

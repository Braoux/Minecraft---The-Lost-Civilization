import unittest,struct,uuid
import stock_world_gate as g
class GateTests(unittest.TestCase):
 def test_known_paths(self):
  self.assertEqual(g.family("dimensions/ad_astra/moon/data/adastra_planet_data.dat",False),"nbt")
  self.assertEqual(g.family("entities/r.0.0.mca",False),"entities")
  self.assertEqual(g.family("DIM1/data/raids_end.dat",False),"nbt")
 def test_denied(self):
  for p in ("playerdata/user.dat","dimensions/unknown/moon/data/chunks.dat","dimensions/ad_astra/secret/data/chunks.dat","serverconfig/unknown.toml","region/r.1.0.mca","mods/host.jar","data/unknown.dat"):
   with self.assertRaises(g.Refusal):g.family(p,False)
 def test_record_empty(self):
  self.assertEqual(g.mca(bytes(8192),"entities"),[])
  with self.assertRaises(g.Refusal):g.mca(bytes(4096),"region")
 def test_mca_overlap(self):
  b=bytearray(12288);struct.pack_into(">I",b,0,513);struct.pack_into(">I",b,4,513)
  with self.assertRaises(g.Refusal):g.mca(b,"region")
 def test_nbt_exact(self):
  self.assertEqual(g.nbt(bytes.fromhex("0a000000")),{})
  with self.assertRaises(g.Refusal):g.nbt(bytes.fromhex("0a00000000"))
 def entity(self,u):
  return {"id":(8,"ad_astra:tier_1_rocket"),"UUID":(11,list(struct.unpack(">4i",u.bytes))),"Pos":(9,(6,[(6,.5),(6,65.125),(6,.5)])),"Motion":(9,(6,[(6,0.),(6,0.),(6,0.)])),"Launching":(1,0),"HasLaunched":(1,0),"neoforge:attachments":(10,{"ad_astra:fluids":(9,(10,[(10,{"id":(8,"ad_astra:fuel"),"amount":(4,3000)})]))})}
 def records(self,e,dim=""):return [(dim,{"Entities":(9,(10,[(10,e)]))})]
 def test_identity(self):
  u=uuid.uuid4();e=self.entity(u)
  self.assertRegex(g.witness(self.records(e),u),r"^[a-f0-9]{64}$")
  for bad in (dict(e,Launching=(1,1)),dict(e,id=(8,"minecraft:pig")),dict(e,Pos=(9,(6,[(6,100.),(6,65.),(6,0.)]))),dict(e,Passengers=(9,(10,[(10,{})])))):
   with self.assertRaises(g.Refusal):g.witness(self.records(bad),u)
  with self.assertRaises(g.Refusal):g.witness(self.records(e,"DIM1"),u)
 def test_wrong_tags(self):
  u=uuid.uuid4();e=self.entity(u)
  for bad in (dict(e,UUID=(9,(3,[(3,x) for x in e["UUID"][1]]))),dict(e,Launching=(6,0.0)),dict(e,HasLaunched=(3,0)),dict(e,Pos=(9,(5,[(5,.5),(5,65.125),(5,.5)])))):
   with self.assertRaises(g.Refusal):g.witness(self.records(bad),u)
 def test_false_fuel_substring_or_amount(self):
  u=uuid.uuid4();e=self.entity(u)
  for slot in ({"id":(8,"bad:ad_astra:fuel"),"amount":(4,3000)},{"id":(8,"ad_astra:fuel"),"amount":(3,3000)},{"id":(8,"ad_astra:fuel"),"amount":(4,0)},{"note":(8,"ad_astra:fuel"),"amount":(4,3000)},{"id":(8,"ad_astra:fuel"),"amount":(4,3000),"components":(10,{"fake":(8,"ad_astra:fuel")})}):
   bad=dict(e,**{"neoforge:attachments":(10,{"ad_astra:fluids":(9,(10,[(10,slot)]))})})
   with self.assertRaises(g.Refusal):g.witness(self.records(bad),u)
 def test_typed_nbt(self):
  # Native UUID Int_Array and byte launch boolean; parser preserves types.
  d=g.nbt(bytes.fromhex("0a00000b00047575696400000004000000010000000200000003000000040100046c61756e0000"))
  self.assertEqual(d["uuid"],(11,[1,2,3,4]));self.assertEqual(d["laun"],(1,0))
if __name__=="__main__":unittest.main()

import json,tempfile,pathlib,zipfile,unittest,hashlib
import build
from unittest.mock import patch
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.tmp.name);self.jar=self.p/'synthetic-resources.zip';self.out=self.p/'pair.zip'
  # Not authentic Mojang data. The fixture only exercises scoped rewrites and deterministic packaging.
  fake={
   'density_function/overworld/depth':{'a':'minecraft:overworld/offset'},
   'density_function/overworld/sloped_cheese':{'type':'minecraft:add','argument1':['minecraft:overworld/depth','minecraft:overworld/factor','minecraft:overworld/jaggedness'],'argument2':'minecraft:overworld/base_3d_noise'},
   'noise_settings/overworld':{'noise_router':{'continents':'minecraft:overworld/continents','depth':'minecraft:overworld/depth','final_density':'minecraft:overworld/sloped_cheese','initial_density_without_jaggedness':'minecraft:overworld/factor','other':'preserved'},'sea_level':63,'unrelated':'preserved'},
   'world_preset/normal':{'dimensions':{'minecraft:overworld':{'generator':{'settings':'minecraft:overworld','biome_source':'same'}}}}
  }
  with zipfile.ZipFile(self.jar,'w')as z:
   for k,v in fake.items():z.writestr('data/minecraft/worldgen/'+k+'.json',json.dumps(v))
  self.pin=hashlib.sha256(self.jar.read_bytes()).hexdigest()
 def tearDown(self):self.tmp.cleanup()
 def test_pair(self):
  m=build.build(self.jar,self.pin,self.out)
  with zipfile.ZipFile(self.out)as z:
   c=json.loads(z.read('data/tlc_atlas/worldgen/noise_settings/public_corridor_control.json'));a=json.loads(z.read('data/tlc_atlas/worldgen/noise_settings/public_corridor_candidate.json'))
   self.assertEqual(build.rewrite(a,{build.NS+'sloped_cheese_candidate':build.NS+'sloped_cheese'}),c)
   self.assertEqual(c['unrelated'],'preserved');self.assertEqual(a['noise_router']['other'],'preserved')
   self.assertEqual(len(z.namelist()),m['entryCount'])
 def test_wrong_pin(self):self.assertRaises(ValueError,build.build,self.jar,'0'*64,self.out)
 def test_overwrite(self):
  build.build(self.jar,self.pin,self.out);self.assertRaises(ValueError,build.build,self.jar,self.pin,self.out)
 def test_exact_pinned_bytes_used(self):
  original=zipfile.ZipFile
  def swapped(value,*args,**kwargs):
   if hasattr(value,"getvalue"):self.jar.write_bytes(b"changed after hash")
   return original(value,*args,**kwargs)
  with patch.object(build.zipfile,"ZipFile",side_effect=swapped):m=build.build(self.jar,self.pin,self.out)
  self.assertEqual(m['sourceSHA256'],self.pin)
 def test_symlink_refused(self):
  link=self.p/'link.zip';link.symlink_to(self.jar)
  self.assertRaises(ValueError,build.build,link,self.pin,self.out)
 def test_determinism(self):
  a=build.build(self.jar,self.pin,self.out);b=build.build(self.jar,self.pin,self.p/'another.zip');self.assertEqual(a['packSHA256'],b['packSHA256'])
if __name__=='__main__':unittest.main()

import ast,base64,hashlib,importlib.util,io,json,re,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];B=ROOT/"lab/playable/adastra-stock"
spec=importlib.util.spec_from_file_location("adastra_launcher",B/"adastra-launch.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Tests(unittest.TestCase):
 def test_hardblocks(self):
  self.assertFalse(m.SOURCE_READY);self.assertFalse(m.DOCKER_PATH_QUALIFIED);self.assertEqual(m.QUALIFICATION_SHA256,"UNSEALED")
  for player in (True,False):
   with self.assertRaises(m.Refused):m.source_guard(player)
 def test_profile(self):
  a=m.inputs();self.assertEqual(len(a["world"]),40);self.assertEqual(len(a["runtime"]["libraries_sha256"]),102)
  self.assertEqual(len(m.CORE),4);self.assertEqual(m.PORT,25582)
  raw=base64.b64decode((B/"tlc-ad-astra-stock.mrpack.base64").read_bytes().strip(),validate=True)
  self.assertEqual(hashlib.sha256(raw).hexdigest(),m.CORE_PACK)
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   self.assertEqual(z.namelist(),["modrinth.index.json"]);self.assertIsNone(z.testzip());p=json.loads(z.read("modrinth.index.json"))
  self.assertEqual(p["dependencies"],{"minecraft":"1.21.1","neoforge":"21.1.268"})
  self.assertEqual({x["path"][5:]for x in p["files"]},set(m.CORE));self.assertTrue(all(x["env"]=={"client":"required","server":"required"}for x in p["files"]))
 def test_no_qa_launch(self):
  for mode in ("player","smoke"):
   args=m.java_args("a"*32,mode)
   self.assertEqual(args,["-Xms1G","-Xmx3G","@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt","nogui"])
  self.assertEqual(m.props("smoke")["server-port"],"0");self.assertEqual(m.props("smoke")["server-ip"],"127.0.0.1")
  self.assertTrue(m.root_path("a"*32).endswith("a"*32))
 def test_source_controls(self):
  s=(B/"adastra-launch.py").read_text()
  self.assertNotRegex(s,r'HOST_JAR_SHA256|tlc-adastra-stock-seed.jar|Dtlc.playerlab')
  self.assertIn("run([\"docker\",\"rm\",oldid]) # deliberately NO -v",s)
  self.assertIn("stock_readback(m)",s)
  self.assertIn('test "$count" = 4',s)
 def test_parser(self):
  g=m.gate();self.assertEqual(g.family("entities/r.0.0.mca",False),"entities")
  with self.assertRaises(g.Refusal):g.family("mods/qa.jar",False)
if __name__=="__main__":unittest.main()

"""Pure candidate checks: never launch Docker or Minecraft."""
import json,unittest,hashlib
from pathlib import Path
import importlib.util
spec=importlib.util.spec_from_file_location('ground',Path(__file__).with_name('ground-launch.py'))
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
class Tests(unittest.TestCase):
 def test_inert(self):
  self.assertFalse(g.SOURCE_READY);self.assertFalse(g.DOCKER_PATH_QUALIFIED)
  with self.assertRaises(g.Refused):g.source_guard(True)
  with self.assertRaises(g.Refused):g.source_guard(False)
 def test_path(self):
  for p in ("../level.dat","/etc/passwd","data/.","data/NUL.txt","x\\y","data/playerdata/../level.dat"):
   with self.assertRaises(g.Refused):g.safe_member(p)
 def test_mode(self):
  a,b=g.props("smoke"),g.props("player")
  self.assertEqual((a["server-ip"],a["server-port"],a["max-players"]),("127.0.0.1","0","1"))
  self.assertEqual((b["server-ip"],b["server-port"],b["max-players"]),("0.0.0.0","25565","4"))
  self.assertEqual(g.PORT,25579)
  for p in (a,b):self.assertEqual((p["online-mode"],p["white-list"],p["enforce-whitelist"],p["enable-rcon"]),("true","true","true","false"))
 def test_fresh_generations(self):
  a,b="a"*32,"b"*32
  self.assertNotEqual(g.volume_name(a),g.volume_name(b))
  with self.assertRaises(g.Refused):g.volume_name("../old")
 def test_profile_names(self):
  self.assertEqual(g.names("one,two"),["one","two"])
  for p in ("one,ONE","x","a,b,c,d,e"):
   with self.assertRaises(g.Refused):g.names(p)
 def test_bindings(self):
  g.bindings({"HostConfig":{"NetworkMode":"bridge","PortBindings":{"25565/tcp":[{"HostIp":"127.0.0.1","HostPort":"25579"}]}}},True)
  with self.assertRaises(g.Refused):g.bindings({"HostConfig":{"NetworkMode":"bridge","PortBindings":{"25565/tcp":[{"HostIp":"0.0.0.0","HostPort":"25579"}]}}},True)
 def test_index(self):
  p=Path(__file__).with_name("GROUND-INPUTS.json")
  if not p.exists():self.skipTest("index absent")
  m=json.loads(p.read_bytes());self.assertEqual(len(g.validate_index(m["world"])),30)
  self.assertRaises(g.Refused,g.validate_index,{"level.dat":{"bytes":1,"sha256":"0"*64}})
if __name__=="__main__":unittest.main()

#!/usr/bin/env python3
"""Naval player launcher source/offline gates only. Never Docker or Minecraft."""
import base64,hashlib,importlib.util,io,json,re,subprocess,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
B=ROOT/"lab/playable/naval294"
spec=importlib.util.spec_from_file_location("naval_launch_source",B/"naval294-launch.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Test(unittest.TestCase):
 def test_hardblock(self):
  self.assertFalse(m.SOURCE_READY);self.assertFalse(m.DOCKER_PATH_QUALIFIED);self.assertEqual(m.QUALIFICATION_SHA256,"UNSEALED")
  for player in (True,False):
   with self.assertRaises(m.Refused):m.source_guard(player)
 def test_profile(self):
  idx=(B/"NAVAL294-INPUTS.json").read_bytes();self.assertEqual(hashlib.sha256(idx).hexdigest(),m.INPUTS_SHA256)
  j=json.loads(idx);self.assertEqual(len(j["world"]),30);self.assertEqual(sum(r["bytes"] for r in j["world"].values()),3753375)
  self.assertEqual(len(j["runtime"]["libraries_sha256"]),102);self.assertEqual(set(j["runtime"]["core_artifacts"]),set(m.CORE))
  m.validate_index(j["world"]);m.library_checks(j["runtime"])
  pack=base64.b64decode((B/"tlc-naval294.mrpack.base64").read_bytes().strip(),validate=True)
  self.assertEqual(hashlib.sha256(pack).hexdigest(),m.CORE_PACK)
  with zipfile.ZipFile(io.BytesIO(pack)) as z:
   self.assertEqual(z.namelist(),["modrinth.index.json"]);self.assertIsNone(z.testzip())
   p=json.loads(z.read("modrinth.index.json"));self.assertEqual(p["dependencies"],{"minecraft":"1.21.1","neoforge":"21.1.268"})
   self.assertEqual(len(p["files"]),5)
   server={x["path"].split("/")[-1] for x in p["files"] if x["env"]["server"]=="required"}
   self.assertEqual(server,set(m.CORE))
   sodium=[x for x in p["files"] if x["env"]["server"]=="unsupported"]
   self.assertEqual(len(sodium),1);self.assertEqual(sodium[0]["env"],{"client":"required","server":"unsupported"})
   self.assertIn("sodium-neoforge-0.6.13+mc1.21.1.jar",sodium[0]["path"])
 def test_modes(self):
  m.SEED_NONCE="a"*32;generation="b"*32
  self.assertTrue(m.root_path(generation).endswith("a"*32));self.assertTrue(m.volume_name(generation).endswith("b"*32))
  for mode,ip,port,jmode in (("smoke","127.0.0.1","0","COLD"),("player","0.0.0.0","25565","PLAYER")):
   p=m.props(mode);self.assertEqual(p["server-ip"],ip);self.assertEqual(p["server-port"],port)
   self.assertEqual(p["online-mode"],"true");self.assertEqual(p["enforce-whitelist"],"true")
   self.assertIn("-Dtlc.playerlab.naval294.mode="+jmode,m.java_args(generation,mode))
  self.assertEqual(m.PORT,25578)
 def test_checked_shell(self):
  s=(B/"naval294-launch.py").read_text()
  self.assertNotRegex(s,r'test -z "\$\((?:find|ls)')
  self.assertIn('existing=$(ls -A /data)',s);self.assertIn('unexpected=$(find mods',s);self.assertIn('unexpected=$(find libraries',s)
  for line in ('existing=$(ls -A /data)\ntest -z "$existing"','unexpected=$(find mods -mindepth 1 -maxdepth 1 ! -type f -print -quit)\ntest -z "$unexpected"','unexpected=$(find libraries ! -type d ! -type f -print -quit)\ntest -z "$unexpected"','count=$(find mods -mindepth 1 -maxdepth 1 -type f -printf ".\\n" | wc -l)\ntest "$count" = 0'):
   p=subprocess.run(["/bin/bash","-c","set -euo pipefail\nls(){ return 1; }\nfind(){ return 1; }\n"+line+"\necho unsafe"],capture_output=True,timeout=5)
   self.assertNotEqual(p.returncode,0);self.assertNotIn(b"unsafe",p.stdout)
 def test_reset_preserves_old(self):
  s=(B/"naval294-launch.py").read_text()
  self.assertIn('run(["docker","rm",oldid]) # deliberately NO -v; old volume retained',s)
  self.assertIn("need(volume(old)",s);self.assertIn("m[\"nonce\"]=secrets.token_hex(16)",s)
if __name__=="__main__":unittest.main()

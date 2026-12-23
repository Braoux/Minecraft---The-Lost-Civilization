"""Pure candidate checks: never launch Docker or Minecraft."""
import json,unittest,hashlib,os
from unittest.mock import patch,Mock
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
 def test_boot_fields_fixed(self):
  raw="[Server thread/INFO] [STDOUT/]: [fr.tlc:135]: TLC_GROUND_PLAYER_HOST refused stage=scope_or_seed_receipt\n/private/uuid 123 456 NoClassDefFoundError"
  row=g.boot_fields({"Running":False,"ExitCode":0,"Pid":0},raw,"native_marker")
  self.assertIn("host_refusal=scope_or_seed_receipt",row);self.assertIn("categories=linkage",row)
  self.assertNotIn("/private",row);self.assertNotIn("123",row)
 def test_boot_ambiguous_and_unknown(self):
  raw="TLC_GROUND_PLAYER_HOST refused stage=idle\nTLC_GROUND_PLAYER_HOST refused stage=other"
  self.assertIn("host_refusal=ambiguous",g.boot_fields(None,raw,"logs"))
  self.assertEqual(g.boot_fields(None,None,"inspect"),"step=inspect state=unknown exit=unknown pid=unknown log=unavailable")
 def test_dispose_exact_stopped_smoke(self):
  n='a'*32;cid='b'*64
  x={'Config':{'Labels':{'com.tlc.mode':'smoke'}},'State':{'Running':False,'Pid':0,'Restarting':False,'Dead':False}}
  with patch.dict(os.environ,{'TLC_GROUND_SMOKE_ARMED':'yes','RUNNER_ENVIRONMENT':'github-hosted'}),patch.object(g,'DOCKER_ENDPOINT','unix:///var/run/docker.sock'),patch.object(g,'SMOKE_NONCE',n),patch.object(g,'SMOKE_CID',cid),patch.object(g,'volume',side_effect=[True,True,False]),patch.object(g,'inspect_owned',return_value=x),patch.object(g,'attached'),patch.object(g,'run') as command,patch('builtins.print') as output:
   g.smoke_dispose_failed()
   self.assertEqual([x.args[0] for x in command.call_args_list],[['docker','rm',cid],['docker','volume','rm',g.volume_name(n)]])
   output.assert_called_once_with('TLC_GROUND_SMOKE_DISPOSAL result=pass',flush=True)
 def test_dispose_live_or_foreign_refuses(self):
  n='a'*32;cid='b'*64
  for x in ({'Config':{'Labels':{'com.tlc.mode':'player'}},'State':{'Running':False,'Pid':0}}, {'Config':{'Labels':{'com.tlc.mode':'smoke'}},'State':{'Running':True,'Pid':123}}):
   with patch.dict(os.environ,{'TLC_GROUND_SMOKE_ARMED':'yes','RUNNER_ENVIRONMENT':'github-hosted'}),patch.object(g,'DOCKER_ENDPOINT','unix:///var/run/docker.sock'),patch.object(g,'SMOKE_NONCE',n),patch.object(g,'SMOKE_CID',cid),patch.object(g,'volume',return_value=True),patch.object(g,'inspect_owned',return_value=x),patch.object(g,'attached'),patch.object(g,'clean_stop',side_effect=g.Refused('still running')),patch.object(g,'run') as command,patch('builtins.print') as output:
    g.smoke_dispose_failed()
    self.assertFalse(any(c.args[0][1] in ('rm','volume') for c in command.call_args_list))
    output.assert_called_once_with('TLC_GROUND_SMOKE_DISPOSAL result=refused',flush=True)
 def test_idle_witness_exact(self):
  r="TLC_GROUND_PLAYER_IDLE_DIAG step=linear reason=vertical_speed attempts=241 streak=0 max_streak=19 horizontal_speed_mm_s=0 vertical_speed_mm_s=151 angular_millirad_s=-1 horizontal_mm=999999 vertical_mm=0 angle_millirad=10 window_horizontal_mm=20 window_vertical_mm=0 window_angle_millirad=10";summary="host_refusal=idle ready=0"
  self.assertEqual(g.idle_witness("[Server thread/INFO] [STDOUT/]: [fr.tlc:53]: "+r,summary),r)
  for raw in (r+"\n"+r,r.replace("attempts=241","attempts=242"),r.replace("vertical_speed_mm_s=151","vertical_speed_mm_s=-2"),r.replace("step=linear","step=/private"),r.replace("horizontal_mm=999999","horizontal_mm=1000000"),r.replace("window_vertical_mm=0","window_vertical_mm=1000000")):
   self.assertIsNone(g.idle_witness(raw,summary))
  self.assertIsNone(g.idle_witness(r,"host_refusal=initialize ready=0"))
if __name__=="__main__":unittest.main()

"""Pure smoke staging/qualification tests. Never download or start a game."""
import hashlib,json,unittest
from pathlib import Path
import ground_docker_smoke as s
def sha(x):return hashlib.sha256(x).hexdigest()
class Tests(unittest.TestCase):
 def test_source_stage(self):
  raw=s.LAUNCHER.read_bytes();self.assertEqual(sha(raw),s.LAUNCHER_SHA)
  staged=s.stage_launcher(raw,"a"*64)
  expected=raw.replace(b"SOURCE_READY=False",b"SOURCE_READY=True").replace(b"HOST_SOURCE='UNSEALED'",b"HOST_SOURCE='"+s.ACTIVATED_SHA.encode()+b"'").replace(b"HOST_JAR_SHA256='UNSEALED'",b"HOST_JAR_SHA256='"+b"a"*64+b"'")
  self.assertEqual(staged,expected)
  self.assertIn(b"DOCKER_PATH_QUALIFIED=False",staged);self.assertIn(b"QUALIFICATION_SHA256='UNSEALED'",staged)
 def test_source_drift(self):
  with self.assertRaises(ValueError):s.stage_launcher(s.LAUNCHER.read_bytes()+b"\n","a"*64)
  with self.assertRaises(ValueError):s.stage_launcher(s.LAUNCHER.read_bytes(),"bad")
 def test_host_receipt(self):
  j=b'synthetic fixture bytes';r={"source_sha256":s.SOURCE_SHA,"activated_source_sha256":s.ACTIVATED_SHA,"host_jar_sha256":sha(j),"minecraft":"1.21.1","neoforge":"21.1.268","classes":6}
  self.assertEqual(s.host_receipt(json.dumps(r).encode(),j),sha(j))
  for k,v in (("classes",7),("activated_source_sha256","0"*64),("host_jar_sha256","0"*64)):
   with self.assertRaises(ValueError):s.host_receipt(json.dumps(dict(r,**{k:v})).encode(),j)
 def test_cold_receipt_pin(self):
  with self.assertRaises(ValueError):s.validate_cold_receipt(b'{}')
 def test_index_pin(self):
  raw=s.INDEX.read_bytes();self.assertEqual(sha(raw),s.INDEX_SHA)
  doc=json.loads(raw);self.assertEqual(len(doc["world"]),30);self.assertEqual(len(doc["runtime"]["libraries_sha256"]),102)
 def test_boot_diagnostic_grammar(self):
  self.assertTrue(s.BOOT_DIAG.fullmatch("TLC_GROUND_BOOT_DIAG step=native_marker state=exited exit=zero pid=zero log=bounded host_refusal=idle ready=0 done=1 stop=1 save=1 join=0 categories=none"))
  self.assertTrue(s.BOOT_DIAG.fullmatch("TLC_GROUND_BOOT_DIAG step=inspect state=unknown exit=unknown pid=unknown log=unavailable"))
  self.assertFalse(s.BOOT_DIAG.fullmatch("TLC_GROUND_BOOT_DIAG step=inspect state=unknown exit=unknown pid=unknown log=unavailable /secret"))
  self.assertFalse(s.DISPOSAL.fullmatch("TLC_GROUND_SMOKE_DISPOSAL result=pass /secret"))
 def test_idle_diagnostic_grammar(self):
  r="TLC_GROUND_PLAYER_IDLE_DIAG step=linear reason=vertical_speed attempts=241 streak=0 max_streak=19 horizontal_speed_mm_s=0 vertical_speed_mm_s=151 angular_millirad_s=-1 horizontal_mm=999999 vertical_mm=0 angle_millirad=10 window_horizontal_mm=20 window_vertical_mm=0 window_angle_millirad=10"
  self.assertTrue(s.IDLE_DIAG.fullmatch(r))
  self.assertFalse(s.IDLE_DIAG.fullmatch(r+" /private"))
  self.assertFalse(s.IDLE_DIAG.fullmatch(r.replace("attempts=241","attempts=999")))
  self.assertFalse(s.IDLE_DIAG.fullmatch(r.replace("reason=vertical_speed","reason=unknown_private")))
if __name__=="__main__":unittest.main()

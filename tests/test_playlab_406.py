"""#406 mocked Docker + real local file tests, no Docker/game."""
import importlib.util,os,sys,tempfile,unittest,hashlib
from pathlib import Path
from unittest.mock import patch,Mock
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"lab/playable/lab.py"
spec=importlib.util.spec_from_file_location("tlc_lab_406",P)
L=importlib.util.module_from_spec(spec);spec.loader.exec_module(L)
class DockerTests(unittest.TestCase):
 def reply(self,code,stdout=""):return type("Reply",(),{"returncode":code,"stdout":stdout})()
 def test_docker_missing(self):
  with patch.dict(os.environ,{},clear=True),patch.object(L,"cmd",side_effect=FileNotFoundError):
   with self.assertRaisesRegex(L.Refused,"Docker Desktop"):L.local_docker()
   self.assertEqual(L.STAGE,"docker_context")
 def test_docker_context_refused(self):
  with patch.dict(os.environ,{},clear=True),patch.object(L,"cmd",return_value=self.reply(1)):
   with self.assertRaises(L.Refused):L.local_docker()
   self.assertEqual(L.STAGE,"docker_context")
 def test_docker_version_unavailable(self):
  with patch.dict(os.environ,{},clear=True),patch.object(L,"cmd",side_effect=[self.reply(0,'"npipe:////./pipe/dockerDesktopLinuxEngine"'),self.reply(1)]):
   with self.assertRaisesRegex(L.Refused,"ne répond pas"):L.local_docker()
   self.assertEqual(L.STAGE,"docker_version")
 def test_old_version(self):
  with patch.dict(os.environ,{},clear=True),patch.object(L,"cmd",side_effect=[self.reply(0,'"npipe:////./pipe/dockerDesktopLinuxEngine"'),self.reply(0,"27.5.1")]):
   with self.assertRaisesRegex(L.Refused,"28.0.0"):L.local_docker()
 def test_remote_denied(self):
  with patch.dict(os.environ,{},clear=True),patch.object(L,"cmd",return_value=self.reply(0,'"tcp://remote:2375"')):
   with self.assertRaises(L.Refused):L.local_docker()
 def test_ambient_remote_denied(self):
  with patch.dict(os.environ,{"DOCKER_HOST":"tcp://remote:2375"},clear=True),patch.object(L,"cmd") as run:
   with self.assertRaises(L.Refused):L.local_docker()
   run.assert_not_called();self.assertEqual(L.STAGE,"docker_environment")
 def test_local_pass(self):
  with patch.dict(os.environ,{},clear=True),patch.object(L,"cmd",side_effect=[self.reply(0,'"npipe:////./pipe/dockerDesktopLinuxEngine"'),self.reply(0,"28.0.0")]):
   L.local_docker()
class LocalFiles(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix="tlc406 espace é ");self.p=Path(self.temp.name).resolve();self.env=self.p/".env"
  self.patch=patch.object(L,"ENVFILE",self.env);self.patch.start()
 def tearDown(self):self.patch.stop();self.temp.cleanup()
 def test_first_and_repeat(self):
  first=L.configure("PlayerOne,PlayerTwo");raw=self.env.read_bytes()
  self.assertEqual(first["PLAYLAB_WHITELIST"],"PlayerOne,PlayerTwo")
  self.assertEqual(L.configure(None),first);self.assertEqual(self.env.read_bytes(),raw)
  if os.name!="nt":self.assertEqual(self.env.stat().st_mode&0o077,0)
 def test_legacy_config_crlf(self):
  self.env.write_bytes(b"PLAYLAB_WHITELIST=PlayerOne\r\nPLAYLAB_RCON_PASSWORD="+b"a"*48+b"\r\n")
  if os.name!="nt":self.env.chmod(0o600)
  self.assertEqual(L.configure(None)["PLAYLAB_WHITELIST"],"PlayerOne")
 def test_duplicate_refused_without_overwrite(self):
  raw=b"PLAYLAB_WHITELIST=PlayerOne\nPLAYLAB_WHITELIST=PlayerTwo\nPLAYLAB_RCON_PASSWORD="+b"a"*48+b"\n"
  self.env.write_bytes(raw)
  if os.name!="nt":self.env.chmod(0o600)
  with self.assertRaises(L.Refused):L.configure(None)
  self.assertEqual(L.STAGE,"local_config_validate");self.assertEqual(self.env.read_bytes(),raw)
 def test_malformed_refused(self):
  self.env.write_bytes(b"bad")
  if os.name!="nt":self.env.chmod(0o600)
  with self.assertRaises(L.Refused):L.configure(None)
  self.assertEqual(self.env.read_bytes(),b"bad")
 def test_wrong_roster_refused(self):
  L.configure("PlayerOne");raw=self.env.read_bytes()
  with self.assertRaises(L.Refused):L.configure("PlayerTwo")
  self.assertEqual(self.env.read_bytes(),raw)
 def test_public_exact(self):
  p=self.p/"public.bin";p.write_bytes(b"fixture")
  L.readonly_public_input(p,hashlib.sha256(b"fixture").hexdigest())
  with self.assertRaises(L.Refused):L.readonly_public_input(p,"a"*64)
 @unittest.skipUnless(os.name=="nt","requires real Win32 handles")
 def test_native_distinct_same_bytes_and_readonly_share(self):
  a=self.p/"a";b=self.p/"b";a.write_bytes(b"same");b.write_bytes(b"same")
  op,snap=L.win_api()
  with op(a) as f,op(b) as g:
   self.assertNotEqual(snap(f)[:2],snap(g)[:2])
   # Another writer must be denied while native read handle is held.
   with self.assertRaises(PermissionError):a.write_bytes(b"bad")
   self.assertEqual(f.read(),b"same")
  self.assertEqual(L.windows_read(a,32),b"same")
 @unittest.skipUnless(os.name=="nt","requires real Win32 handles")
 def test_native_repeated_open_same_object(self):
  p=self.p/"file";p.write_bytes(b"x")
  op,snap=L.win_api()
  with op(p) as a,op(p) as b:self.assertEqual(snap(a),snap(b))
 def test_link_refused(self):
  p=self.p/"ordinary";p.write_bytes(b"x")
  try:self.env.symlink_to(p)
  except OSError:self.skipTest("symlink unavailable")
  with self.assertRaises((L.Refused,OSError)):L.configure(None)
if __name__=="__main__":unittest.main()

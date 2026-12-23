#!/usr/bin/env python3
"""Offline synthetic policy tests only; no Docker, account, network or game."""
import importlib.util,io,json,tarfile,unittest,sys
from pathlib import Path
P=Path(__file__).resolve().with_name("crew120-launch.py")
spec=importlib.util.spec_from_file_location("train_launcher",P);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Test(unittest.TestCase):
 def test_unsealed(self):
  self.assertFalse(m.DOCKER_PATH_QUALIFIED);self.assertEqual(m.QUALIFICATION_SHA256,"UNSEALED")
  with self.assertRaises(m.Refused):m.source_guard(True)
 def test_rails(self):
  self.assertEqual(len(m.CORE),3);self.assertEqual(m.PORT,25584);self.assertEqual(m.EXPECTED_WORLD_COUNT,32);self.assertEqual(m.EXPECTED_ARCHIVE_BYTES,286777)
  for mode in ("smoke","player"):
   p=m.props(mode);self.assertEqual(p["white-list"],"true");self.assertEqual(p["enforce-whitelist"],"true");self.assertEqual(p["online-mode"],"true");self.assertEqual(p["enable-rcon"],"false");self.assertEqual(p["gamemode"],"adventure")
   self.assertEqual(json.loads(p["generator-settings"])["layers"][1]["height"],2)
   self.assertEqual(p["server-port"],"0" if mode=="smoke" else "25565")
   self.assertNotIn("tlc.playerlab"," ".join(m.java_args("0"*32,mode)))
 def test_bind(self):
  for player in (True,False):
   h={"HostConfig":{"NetworkMode":"bridge" if player else "none","PortBindings":{"25565/tcp":[{"HostIp":"127.0.0.1","HostPort":"25584"}]} if player else {}}}
   m.bindings(h,player)
   h["HostConfig"]["PortBindings"]={"25565/tcp":[{"HostIp":"0.0.0.0","HostPort":"25584"}]}
   with self.assertRaises(m.Refused):m.bindings(h,player)
 def test_member(self):
  for name in ("../escape","a/../x","/data","a//b","a\\b","con.txt","a."):
   with self.assertRaises(m.Refused):m.safe_member(name)
 def test_archive_invalid(self):
  with self.assertRaises(m.Refused):m.seed_members(b"bad",{})
 def test_proof(self):
  for x in ("a"*31,"x"*32,"a"*33):
   with self.assertRaises(m.Refused):m.volume_name(x)
if __name__=="__main__":unittest.main()

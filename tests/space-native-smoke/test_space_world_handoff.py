#!/usr/bin/env python3
"""Offline synthetic parser and world-audit tests; no game, chmod or mounts."""
import contextlib,hashlib,io,stat,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
SOURCE=Path(__file__).with_name("run.py")
raw=SOURCE.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="b2968bd20e078080e4db77feb301ae7bc74650a63132315affb92365244e2996"
E={"__name__":"space_handoff_test","__file__":str(SOURCE)};exec(compile(raw,str(SOURCE),"exec"),E)
MARK="TLC_264_WORLD_HANDOFF_PASS entries=10 bytes=1000 restricted_before=3"
def fixture():
 return [*E["JAIL_MARKS"],*E["PROOF_STEPS"],
         "TLC_264 PASS started=1 mods=5 static_dimensions=3 loaded_dimensions=6 players=0",
         "TLC_264_RAPIER_POSTCHECK_PASS",MARK]
def parse(lines,rc=0):
 output=io.StringIO()
 with contextlib.redirect_stdout(output):
  try:return E["validate_dedicated"](("\n".join(lines)+"\n").encode(),rc,False,["a","b","c"])
  except RuntimeError:return None

class FakePath:
 def __init__(self,name,st,children=()):self.name=name;self.st=st;self.children=children
 def lstat(self):return self.st
 def resolve(self):return self
 def rglob(self,_):return self.children
 def relative_to(self,_):return SimpleNamespace(as_posix=lambda:self.name)
 def __lt__(self,other):return self.name<other.name

def metadata(mode,uid=61064,gid=61064,nlink=1,size=10):
 return SimpleNamespace(st_mode=mode,st_uid=uid,st_gid=gid,st_nlink=nlink,st_size=size)

class HandoffTests(unittest.TestCase):
 def test_positive(self):self.assertEqual(parse(fixture()),(10,1000,3))
 def test_missing(self):self.assertIsNone(parse(fixture()[:-1]))
 def test_refused(self):self.assertIsNone(parse(fixture()+["TLC_264_WORLD_HANDOFF_REFUSED reason=OWNER"]))
 def test_duplicate(self):self.assertIsNone(parse(fixture()+[MARK]))
 def test_entry_bound(self):self.assertIsNone(parse(fixture()[:-1]+[MARK.replace("entries=10","entries=4097")]))
 def test_byte_bound(self):self.assertIsNone(parse(fixture()[:-1]+[MARK.replace("bytes=1000","bytes=268435457")]))
 def test_restricted_bound(self):self.assertIsNone(parse(fixture()[:-1]+[MARK.replace("restricted_before=3","restricted_before=12")]))
 def test_order(self):
  f=fixture();f[-2],f[-1]=f[-1],f[-2];self.assertIsNone(parse(f))
 def test_login(self):self.assertIsNone(parse(fixture()+["someone joined the game"]))
 def test_exit(self):self.assertIsNone(parse(fixture(),2))
 def world(self,entry,root_mode=stat.S_IFDIR|0o755):
  root=FakePath("world",metadata(root_mode),[entry])
  with patch.dict(E,{"sha":lambda _:"a"*64}):return E["world_index_checked"](root)
 def test_world_positive(self):
  result,entries,total=self.world(FakePath("level.dat",metadata(stat.S_IFREG|0o644)))
  self.assertEqual((entries,total),(1,10));self.assertIn("level.dat",result)
 def refused(self,entry,reason):
  with self.assertRaises(E["WorldAuditRefused"]) as ex:self.world(entry)
  self.assertEqual(ex.exception.reason,reason)
 def test_world_unreadable_temp(self):self.refused(FakePath("level.dat",metadata(stat.S_IFREG|0o600)),"world_mode")
 def test_world_other_owner(self):self.refused(FakePath("level.dat",metadata(stat.S_IFREG|0o644,uid=1000)),"world_owner")
 def test_world_symlink(self):self.refused(FakePath("level.dat",metadata(stat.S_IFLNK|0o777)),"world_entry_type")
 def test_world_hardlink(self):self.refused(FakePath("level.dat",metadata(stat.S_IFREG|0o644,nlink=2)),"world_hardlink")
 def test_world_file_bound(self):self.refused(FakePath("level.dat",metadata(stat.S_IFREG|0o644,size=(64<<20)+1)),"world_size_bound")
 def test_world_read_error(self):
  root=FakePath("world",metadata(stat.S_IFDIR|0o755),[FakePath("level.dat",metadata(stat.S_IFREG|0o644))])
  def denied(_):raise PermissionError("do not expose this path")
  with patch.dict(E,{"sha":denied}),self.assertRaises(E["WorldAuditRefused"]) as ex:E["world_index_checked"](root)
  self.assertEqual(ex.exception.reason,"world_read_access")
if __name__=="__main__":unittest.main()

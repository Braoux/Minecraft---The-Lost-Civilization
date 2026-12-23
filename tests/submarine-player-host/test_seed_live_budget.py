"""Pure mocked live metadata race and abort diagnostics; no server or filesystem mutation."""
import contextlib,io,stat,types,unittest
from pathlib import Path
from unittest.mock import patch
import seed_only as s
def st(mode,ino=1,size=0,links=1):
 return types.SimpleNamespace(st_mode=mode,st_dev=1,st_ino=ino,st_size=size,st_nlink=links)
D=st(stat.S_IFDIR,ino=11);F=st(stat.S_IFREG,ino=12,size=10)
class Entry:
 def __init__(self,name,value):self.name=name;self.value=value
 def stat(self,follow_symlinks=False):
  assert follow_symlinks is False
  if isinstance(self.value,Exception):raise self.value
  return self.value
class Tests(unittest.TestCase):
 def scan(self,entries,children=None,child_stat=None,root_after=D,**kw):
  children=children or {};child_stat=child_stat or {}
  def open_(name,flags,dir_fd=None):
   assert flags&s.os.O_NOFOLLOW and flags&s.os.O_DIRECTORY
   if dir_fd is None:return 10
   v=children[name]
   if isinstance(v,Exception):raise v
   return v
  @contextlib.contextmanager
  def scan_(fd):yield iter(entries if fd==10 else [])
  def fstat(fd):return D if fd==10 else child_stat[fd]
  with patch.object(s.os,"fstat",side_effect=fstat),patch.object(s.os,"lstat",return_value=root_after),patch.object(s.os,"close"):
   return s.live_world_budget(Path("/synthetic-world"),scandir=scan_,opener=open_,**kw)
 def refused(self,reason,entries,**kw):
  with self.assertRaises(s.Refusal) as e:self.scan(entries,**kw)
  self.assertEqual(e.exception.reason,reason)
 def test_file(self):self.assertEqual(self.scan([Entry("r",F)]),(10,1))
 def test_vanished_file(self):self.assertEqual(self.scan([Entry("level.dat_new",FileNotFoundError()),Entry("r",F)]),(10,2))
 def test_vanished_dir(self):
  self.assertEqual(self.scan([Entry("tmp",st(stat.S_IFDIR,ino=14))],children={"tmp":FileNotFoundError()}),(0,1))
 def test_symlink(self):self.refused("world_link",[Entry("link",st(stat.S_IFLNK))])
 def test_hardlink(self):self.refused("world_link",[Entry("link",st(stat.S_IFREG,links=2))])
 def test_size(self):self.refused("world_file_size",[Entry("huge",F)],max_file=9)
 def test_tree_size(self):self.refused("world_size",[Entry("a",F),Entry("b",F)],max_total=15)
 def test_count(self):self.refused("world_entries",[Entry("a",F),Entry("b",F)],max_entries=1)
 def test_replaced_dir(self):
  self.refused("world_race",[Entry("dir",st(stat.S_IFDIR,ino=14))],children={"dir":20},child_stat={20:st(stat.S_IFDIR,ino=15)})
 def test_permission_not_ignored(self):
  self.refused("world_io",[Entry("r",PermissionError())])
 def test_root_replaced(self):self.refused("world_race",[],root_after=st(stat.S_IFDIR,ino=99))
 def test_abort_even_valid_markers(self):
  raw=("\n".join([*s.MARKS,"Stopping server","All dimensions are saved"])+"\n").encode()
  out=io.StringIO()
  with contextlib.redirect_stdout(out),self.assertRaises(s.Refusal) as e:s.native_diagnostic(raw,0,"group_remaining")
  self.assertEqual(e.exception.reason,"native_abort")
  self.assertIn("parser=PASS",out.getvalue());self.assertNotIn(s.MARKS[-1],out.getvalue())
 def test_nonzero_parser_refusal(self):
  with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(s.Refusal) as e:s.native_diagnostic(b"",1,None)
  self.assertEqual(e.exception.reason,"parser_refused")
if __name__=="__main__":unittest.main()

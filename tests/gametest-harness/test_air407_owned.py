#!/usr/bin/env python3
"""Owned group control tests using mock processes only; no Minecraft or child execution."""
import io,unittest,subprocess
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch,MagicMock
import run_air407_owned as m
class Tests(unittest.TestCase):
 def test_absent(self):
  with patch.object(m.os,"killpg",side_effect=ProcessLookupError):self.assertFalse(m.group_exists(123))
 def test_denied_is_not_absent(self):
  with patch.object(m.os,"killpg",side_effect=PermissionError):self.assertTrue(m.group_exists(123))
 def test_present(self):
  with patch.object(m.os,"killpg"):self.assertTrue(m.group_exists(123))
 def test_command_exact(self):
  a=m.command(Path("/fresh"),Path("/java"))
  self.assertIn("--net",a);self.assertIn("--pid",a);self.assertIn("--kill-child",a);self.assertIn("6m",a)
  self.assertIn("awk -F': ' '{print $2}'",m.NS)
  self.assertIn("runAir407NearOrigin",m.NS);self.assertNotIn("runGameTestServer",m.NS)
 def test_stop_owned_group(self):
  p=MagicMock(pid=321)
  with patch.object(m,"group_exists",side_effect=[True,False,False,False]),patch.object(m.os,"killpg") as kill:
   m.stop_group(p);kill.assert_called_once_with(321,m.signal.SIGTERM)
 def test_success_only_after_absence(self):
  p=MagicMock(pid=123,returncode=0);p.poll.return_value=0
  with patch.object(Path,"open",return_value=io.BytesIO()),patch.object(Path,"stat",return_value=SimpleNamespace(st_size=0)),patch.object(m.subprocess,"Popen",return_value=p),patch.object(m,"group_exists",return_value=False),patch.object(m.subprocess,"run",return_value=MagicMock(returncode=0)) as run,patch("sys.stdout",new=io.StringIO()):
   self.assertEqual(m.execute(Path("/fake"),Path("/java")),0);run.assert_called_once()
 def test_remaining_group_refuses_even_if_stopped(self):
  p=MagicMock(pid=123,returncode=0);p.poll.return_value=0
  with patch.object(Path,"open",return_value=io.BytesIO()),patch.object(Path,"stat",return_value=SimpleNamespace(st_size=0)),patch.object(m.subprocess,"Popen",return_value=p),patch.object(m,"group_exists",return_value=True),patch.object(m,"stop_group") as stop,patch.object(m.subprocess,"run") as parse:
   with self.assertRaises(m.Refused):m.execute(Path("/fake"),Path("/java"))
   stop.assert_called_once_with(p);parse.assert_not_called()
 def test_scope_unarmed(self):
  with patch.dict(m.os.environ,{},clear=True):
   with self.assertRaises(m.Refused):m.scope(Path("/fake"))
if __name__=="__main__":unittest.main()

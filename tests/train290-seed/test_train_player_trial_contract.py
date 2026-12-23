#!/usr/bin/env python3
"""Pure launcher policy tests (no Docker, no network)."""
import unittest
import train_player_trial_contract as t
class Tests(unittest.TestCase):
 def test_closed(self):
  p=t.properties("a"*32,"closed")
  self.assertEqual((p["network"],p["publish"],p["whitelist"],p["ops"]),("none",None,b"[]\n",b"[]\n"))
  self.assertEqual(p["properties"]["server-port"],"0")
 def test_auth(self):
  profiles=[{"name":"ExampleUser","id":"12345678123442348234123456789abc"}]
  p=t.properties("b"*32,"player",profiles)
  self.assertEqual(p["publish"],"127.0.0.1:25580:25565")
  self.assertEqual(p["properties"]["online-mode"],"true")
  self.assertEqual(p["properties"]["gamemode"],"adventure")
  self.assertIn(b"12345678-1234-4234-8234-123456789abc",p["whitelist"])
  for bad in ([],[{"name":"ExampleUser","id":"0"*32}],[{"name":"ExampleUser","id":"not-uuid"}],profiles+profiles):
   with self.assertRaises(t.Refused):t.confirmed_whitelist(bad)
 def test_preserve(self):
  p=t.stopped_reset_plan("a"*32,"b"*32)
  self.assertNotEqual(p["preserve"],p["create"]);self.assertFalse(p["delete_volume"]);self.assertFalse(p["overwrite"])
  with self.assertRaises(t.Refused):t.stopped_reset_plan("a"*32,"a"*32)
 def test_release_hardblock(self):
  self.assertFalse(t.DOCKER_PATH_QUALIFIED);self.assertFalse(t.PLAYER_RELEASE)
  with self.assertRaises(t.Refused):t.player_start_manifest({})
if __name__=="__main__":unittest.main()

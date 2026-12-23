#!/usr/bin/env python3
"""Air407 exact marker protocol: offline synthetic tests only."""
import unittest
from parse_air407_result import result,MAX_LOG,MARKS,ISOLATION
def native(mark):return "[Server thread/INFO] [STDOUT/]: [fr.tlc.lab.Aircraft407ReferenceTests:123]: "+mark
def good():return [ISOLATION,*map(native,MARKS),"[Server thread/INFO] [minecraft/MinecraftServer]: Stopping server","[Server thread/INFO] [minecraft/MinecraftServer]: ThreadedAnvilChunkStorage: All dimensions are saved"]
def run(lines,rc=0):return result(("\n".join(lines)+"\n").encode(),rc)
class Tests(unittest.TestCase):
 def test_good(self):self.assertEqual(run(good()),(True,"PASS",10))
 def test_raw(self):self.assertTrue(run([ISOLATION,*MARKS,"Stopping server","All dimensions are saved"])[0])
 def test_missing(self):self.assertFalse(run(good()[:3]+good()[4:])[0])
 def test_duplicate(self):self.assertFalse(run(good()[:3]+[good()[2]]+good()[3:])[0])
 def test_reorder(self):
  a=good();a[2],a[3]=a[3],a[2];self.assertFalse(run(a)[0])
 def test_unknown(self):self.assertFalse(run(good()[:3]+["TLC_AIR407_FAKE"]+good()[3:])[0])
 def test_failure_verdict(self):
  a=good();a[9]=native("TLC_AIR407_NATIVE_VERDICT passed=0 failed=1");self.assertFalse(run(a)[0])
 def test_nonzero(self):self.assertFalse(run(good(),1)[0])
 def test_malformed(self):self.assertFalse(run(good()+["exception TLC_AIR407_TAKEOFF"])[0])
 def test_player(self):self.assertFalse(run(good()+["Test joined the game"])[0])
 def test_stop_missing(self):self.assertEqual(run(good()[:-2]+good()[-1:])[1],"STOP_MISSING")
 def test_save_missing(self):self.assertEqual(run(good()[:-1])[1],"SAVE_MISSING")
 def test_wrong_order_stop(self):self.assertFalse(run(good()[-2:]+good()[:-2])[0])
 def test_bad_encoding(self):self.assertEqual(result(b"\xff",0)[1],"LOG_ENCODING")
 def test_bound(self):self.assertEqual(result(b"x"*(MAX_LOG+1),0)[1],"LOG_LIMIT")
if __name__=="__main__":unittest.main()

#!/usr/bin/env python3
"""Air407 exact marker protocol: offline synthetic tests only."""
import unittest
from parse_air407_result import result,diagnostic,MAX_LOG,MARKS,ISOLATION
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
ROW="TLC_AIR407_FAILURE tick=60 gate=PROP_DRIVE lever=6 clutch=12 motor=16.0000,16.0000,16.0000,16.0000 prop=0.0000,0.0000,0.0000,0.0000 thrust=0.0000,0.0000,0.0000,0.0000 dy=0.0000 dxz=0.0000 up=1.0000 min_y=0.0000 max_y=4.0000"
def failed(row=ROW):
 return ("\n".join([ISOLATION,*map(native,MARKS[:3]),native(row),native("TLC_AIR407_NATIVE_VERDICT passed=0 failed=1")])+"\n").encode()
class DiagnosticTests(unittest.TestCase):
 def test_exact_failure(self):
  raw=failed();self.assertEqual(diagnostic(raw),ROW);self.assertEqual(result(raw,0),(False,"STAGE_SEQUENCE",4))
 def test_unknown_gate(self):self.assertIsNone(diagnostic(failed(ROW.replace("PROP_DRIVE","UNKNOWN"))))
 def test_odd_tick(self):self.assertIsNone(diagnostic(failed(ROW.replace("tick=60","tick=61"))))
 def test_unbounded(self):self.assertIsNone(diagnostic(failed(ROW.replace("16.0000","100001.0000",1))))
 def test_injected(self):self.assertIsNone(diagnostic(failed(ROW+" TOKEN")))
 def test_missing_prefix(self):self.assertIsNone(diagnostic(failed().replace((native(MARKS[1])+"\n").encode(),b"")))
 def test_duplicate(self):self.assertIsNone(diagnostic(failed()+native(ROW).encode()))
 def test_fail_without_terminal(self):self.assertEqual(diagnostic(failed().split(native("TLC_AIR407_NATIVE_VERDICT passed=0 failed=1").encode())[0]),ROW)
 def test_na(self):self.assertIsNotNone(diagnostic(failed(ROW.replace("16.0000","NA"))))
if __name__=="__main__":unittest.main()

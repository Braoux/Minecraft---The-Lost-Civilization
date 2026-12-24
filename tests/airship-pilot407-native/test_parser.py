"""Synthetic parser checks: neither a physics simulation nor a gameplay test."""
import unittest
import run_local as pilot

GOOD=b'\n'.join((pilot.FIXED[0],pilot.FIXED[1],pilot.FIXED[2],
 b'TLC_AIRPILOT_STRAIGHT_PASS forward=24.0000 mean=3.0000 alignment=0.9900 speed_requirement_open=6.0',
 pilot.FIXED[3],b'TLC_AIRPILOT_TURN_PASS drive=left yaw=-12.0000 active=1 inactive=1',
 b'TLC_AIRPILOT_STOP_PASS stage=left yaw=-15.0000 signals_zero=2 clutch_stop=2',
 b'TLC_AIRPILOT_TURN_PASS drive=right yaw=12.0000 active=1 inactive=1',
 b'TLC_AIRPILOT_STOP_PASS stage=right yaw=15.0000 signals_zero=2 clutch_stop=2',
 b'TLC_AIRPILOT_RESULT native_panel=1 left_yaw=-15.0000 right_yaw=15.0000 stop_between=1 actors=0 pilot=0 speed_requirement_open=6.0',
 pilot.FIXED[4],pilot.FIXED[5]))
class Parser(unittest.TestCase):
 def test_valid(self): self.assertEqual(len(pilot.parse(GOOD)),6)
 def reject(self,raw):
  with self.assertRaises((ValueError,TypeError)):pilot.parse(raw)
 def test_absence(self):
  for line in GOOD.splitlines():self.reject(GOOD.replace(line,b'',1))
 def test_duplicate(self):
  for line in GOOD.splitlines():self.reject(GOOD+b'\n'+line)
 def test_bad_evidence(self):
  for a,b in [(b'forward=24.0000',b'forward=15.9999'),(b'mean=3.0000',b'mean=4.0001'),(b'alignment=0.9900',b'alignment=0.8999'),(b'drive=left yaw=-12.0000',b'drive=left yaw=12.0000'),(b'drive=right yaw=12.0000',b'drive=right yaw=45.0001'),(b'stage=left yaw=-15.0000',b'stage=left yaw=-7.0000'),(b'stage=right yaw=15.0000',b'stage=right yaw=61.0000'),(b'left_yaw=-15.0000',b'left_yaw=-14.0000'),(b'pilot=0',b'pilot=1'),(b'actors=0',b'actors=1'),(b'stop_between=1',b'stop_between=0')]:self.reject(GOOD.replace(a,b))
 def test_order(self):
  lines=GOOD.splitlines()
  for i in range(len(lines)-1):
   copy=lines.copy();copy[i],copy[i+1]=copy[i+1],copy[i];self.reject(b'\n'.join(copy))
if __name__=='__main__':unittest.main()

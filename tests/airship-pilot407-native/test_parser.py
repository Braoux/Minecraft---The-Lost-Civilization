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

PRECISION_GOOD=b'\n'.join((pilot.FIXED[0],pilot.FIXED[1],pilot.FIXED[2],
 b'TLC_AIRPILOT_PULSE_PASS drive=left ticks=12 yaw=-0.5000 active=1 inactive=1',
 b'TLC_AIRPILOT_STOP_PASS stage=left yaw=-7.0000 signals_zero=2 clutch_stop=2',
 b'TLC_AIRPILOT_PULSE_PASS drive=right ticks=12 yaw=0.5000 active=1 inactive=1',
 b'TLC_AIRPILOT_STOP_PASS stage=right yaw=7.0000 signals_zero=2 clutch_stop=2',
 b'TLC_AIRPILOT_PRECISION_RESULT pulse_ticks=12 left_yaw=-7.0000 right_yaw=7.0000 stop_between=1 actors=0 pilot=0',pilot.FIXED[4],pilot.FIXED[5]))
class PrecisionParser(unittest.TestCase):
 def reject(self,raw):
  with self.assertRaises((ValueError,TypeError)):pilot.parse_precision(raw)
 def test_valid(self):self.assertEqual(len(pilot.parse_precision(PRECISION_GOOD)),10)
 def test_modes_distinct(self):
  self.reject(GOOD)
  with self.assertRaises(ValueError):pilot.parse(PRECISION_GOOD)
  self.reject(PRECISION_GOOD+b'\n'+pilot.FIXED[3]);self.reject(PRECISION_GOOD+b'\n'+GOOD.splitlines()[3])
 def test_missing_duplicate_order(self):
  lines=PRECISION_GOOD.splitlines()
  for line in lines:
   self.reject(PRECISION_GOOD.replace(line,b'',1));self.reject(PRECISION_GOOD+b'\n'+line)
  for i in range(len(lines)-1):
   copy=lines.copy();copy[i],copy[i+1]=copy[i+1],copy[i];self.reject(b'\n'.join(copy))
 def test_contradictory_and_malformed_families(self):
  for line in (b'TLC_AIRPILOT_RESULT native_panel=1 junk',b'TLC_AIRPILOT_PULSE_PASS drive=left ticks=99 yaw=-1.0000 active=1 inactive=1',b'TLC_AIRPILOT_STOP_PASS stage=right garbage',b'TLC_CREWAIR_REFUSED stage=anything phase=9'):self.reject(PRECISION_GOOD+b'\n'+line)
  self.reject(PRECISION_GOOD.replace(b'inactive=1',b'inactive=1 trailing',1))
  with self.assertRaises(ValueError):pilot.parse(GOOD+b'\n'+b'TLC_AIRPILOT_PRECISION_RESULT pulse_ticks=12 junk')
 def test_bounds_and_identity(self):
  for a,b in [(b'ticks=12',b'ticks=13'),(b'yaw=-0.5000',b'yaw=0.5000'),(b'yaw=0.5000',b'yaw=3.0001'),(b'stage=left yaw=-7.0000',b'stage=left yaw=-2.9999'),(b'stage=right yaw=7.0000',b'stage=right yaw=12.0001'),(b'left_yaw=-7.0000',b'left_yaw=-6.0000'),(b'pilot=0',b'pilot=1'),(b'actors=0',b'actors=1'),(b'stop_between=1',b'stop_between=0')]: self.reject(PRECISION_GOOD.replace(a,b))


BOARD_GOOD=b'\n'.join((b'TLC_AIRBOARD_GEOMETRY_PASS phase=source hull=698 static=11 signs=2 controls=4 workstations=4 gap=1 actors=0 player=0',pilot.FIXED[0],b'TLC_AIRBOARD_ALIGNMENT max_corner_error=0.001000',
 b'TLC_AIRBOARD_GEOMETRY_PASS phase=mapped hull=698 static=11 signs=2 controls=4 workstations=4 gap=1 actors=0 player=0',pilot.FIXED[1],pilot.FIXED[2],
 b'TLC_AIRBOARD_DEPARTURE_PASS rise=4.0000 clearance_samples=500 static=11 actors=0 player=0',pilot.FIXED[4],pilot.FIXED[5]))
class BoardingParser(unittest.TestCase):
 def reject(self,raw):
  with self.assertRaises((ValueError,TypeError)):pilot.parse_boarding(raw)
 def test_valid(self):self.assertEqual(len(pilot.parse_boarding(BOARD_GOOD)),9)
 def test_cross_mode(self):
  self.reject(GOOD);self.reject(PRECISION_GOOD)
  for other in (pilot.parse,pilot.parse_precision):
   with self.assertRaises(ValueError):other(BOARD_GOOD)
  self.reject(BOARD_GOOD+b'\n'+pilot.FIXED[3]);self.reject(BOARD_GOOD+b'\n'+PRECISION_GOOD.splitlines()[3]);self.reject(BOARD_GOOD+b'\nTLC_CREWAIR_REFUSED stage=anything phase=5');self.reject(BOARD_GOOD+b'\nTLC_AIRBOARD_CLEARANCE_REFUSED sample=20 overlap=0.001000 body_y=1.0000 quay_y=1.0000')
 def test_missing_duplicate_order(self):
  lines=BOARD_GOOD.splitlines()
  for line in lines:self.reject(BOARD_GOOD.replace(line,b'',1));self.reject(BOARD_GOOD+b'\n'+line)
  for i in range(len(lines)-1):
   copy=lines.copy();copy[i],copy[i+1]=copy[i+1],copy[i];self.reject(b'\n'.join(copy))
 def test_bounds_and_identity(self):
  for a,b in [(b'max_corner_error=0.001000',b'max_corner_error=0.005001'),(b'hull=698',b'hull=697'),(b'static=11',b'static=10'),(b'signs=2',b'signs=1'),(b'controls=4',b'controls=3'),(b'workstations=4',b'workstations=3'),(b'gap=1',b'gap=0'),(b'rise=4.0000',b'rise=2.9999'),(b'rise=4.0000',b'rise=10.0001'),(b'clearance_samples=500',b'clearance_samples=99'),(b'clearance_samples=500',b'clearance_samples=2401'),(b'player=0',b'player=1'),(b'actors=0',b'actors=1'),(b'phase=mapped',b'phase=source')]:self.reject(BOARD_GOOD.replace(a,b))
  self.reject(BOARD_GOOD+b'\nTLC_AIRBOARD_GEOMETRY_PASS malformed')
  self.reject(BOARD_GOOD.replace(b'player=0',b'player=0 trailing',1))


READY_SEED=b'\n'.join((BOARD_GOOD.splitlines()[0],pilot.FIXED[0],BOARD_GOOD.splitlines()[2],BOARD_GOOD.splitlines()[3],pilot.FIXED[1],b'TLC_AIRREADY_PASS mode=seed body=1 cells=698 quay=11 motors=256 knob=91 heat_off=2 drives_off=2 roof_off=1 rotors_inactive=2 rules_retained=1 stable=40 actors=0 player=0',pilot.FIXED[4],pilot.FIXED[5]))
READY_COLD=b'\n'.join((pilot.READY_BOUND,BOARD_GOOD.splitlines()[2],BOARD_GOOD.splitlines()[3].replace(b'phase=mapped',b'phase=cold'),b'TLC_AIRREADY_PASS mode=cold body=1 cells=698 quay=11 motors=256 knob=91 heat_off=2 drives_off=2 roof_off=1 rotors_inactive=2 rules_retained=1 stable=40 actors=0 player=0',pilot.FIXED[4],b'TLC_CREWAIR_PASS mode=cold'))
class ReadyParser(unittest.TestCase):
 def reject(self,raw,mode):
  with self.assertRaises((ValueError,TypeError)):pilot.parse_ready(raw,mode)
 def test_valid(self):self.assertEqual(len(pilot.parse_ready(READY_SEED,'seed')),8);self.assertEqual(len(pilot.parse_ready(READY_COLD,'cold')),6)
 def test_cross_mode(self):
  self.reject(READY_SEED,'cold');self.reject(READY_COLD,'seed');self.reject(BOARD_GOOD,'seed');self.reject(GOOD,'seed');self.reject(PRECISION_GOOD,'cold')
  for other in (pilot.parse,pilot.parse_precision,pilot.parse_boarding):
   with self.assertRaises(ValueError):other(READY_SEED)
 def test_missing_duplicate_order(self):
  for raw,mode in ((READY_SEED,'seed'),(READY_COLD,'cold')):
   lines=raw.splitlines()
   for line in lines:self.reject(raw.replace(line,b'',1),mode);self.reject(raw+b'\n'+line,mode)
   for i in range(len(lines)-1):
    copy=lines.copy();copy[i],copy[i+1]=copy[i+1],copy[i];self.reject(b'\n'.join(copy),mode)
 def test_bounds_and_contradiction(self):
  for a,b in [(b'knob=91',b'knob=090'),(b'knob=91',b'knob=0'),(b'knob=91',b'knob=501'),(b'heat_off=2',b'heat_off=1'),(b'drives_off=2',b'drives_off=1'),(b'roof_off=1',b'roof_off=0'),(b'rotors_inactive=2',b'rotors_inactive=1'),(b'rules_retained=1',b'rules_retained=0'),(b'stable=40',b'stable=39'),(b'actors=0',b'actors=1'),(b'player=0',b'player=1'),(b'no_reseed=1',b'no_reseed=0'),(b'same_uuid=1',b'same_uuid=0'),(b'max_corner_error=0.001000',b'max_corner_error=0.005001')]:self.reject(READY_COLD.replace(a,b),'cold')
  for line in (b'TLC_CREWAIR_REFUSED stage=ready_rest phase=4',b'TLC_AIRBOARD_CLEARANCE_REFUSED sample=20 overlap=0.001000 body_y=1.0000 quay_y=1.0000',pilot.FIXED[0],b'TLC_AIRREADY_PASS mode=cold garbage'):self.reject(READY_COLD+b'\n'+line,'cold')
 def test_receipt_consistency(self):
  mark=b'11111111-2222-3333-4444-555555555555 0 91\n';self.assertEqual(pilot.receipt_knob(mark,pilot.parse_ready(READY_SEED,'seed'),'seed'),91)
  self.assertEqual(pilot.receipt_knob(mark,pilot.parse_ready(READY_COLD,'cold'),'cold'),91)
  for wrong in (mark.replace(b'91',b'90'),mark.replace(b' 0 ',b' 00 '),mark.replace(b'91',b'091')):
   with self.assertRaises(ValueError):pilot.receipt_knob(wrong,pilot.parse_ready(READY_COLD,'cold'),'cold')
 def test_inventory(self):
  import tempfile
  from pathlib import Path
  with tempfile.TemporaryDirectory() as d:
   world=Path(d).resolve();(world/'level.dat').write_bytes(b'fake');(world/'session.lock').write_bytes(b'ignored');(world/'data').mkdir();(world/'data'/'session.lock').write_bytes(b'not ignored')
   a=pilot.inventory(world);self.assertNotIn('session.lock',a);self.assertIn('data/session.lock',a);(world/'session.lock').write_bytes(b'changed');self.assertEqual(a,pilot.inventory(world));(world/'data'/'session.lock').write_bytes(b'changed');self.assertNotEqual(a,pilot.inventory(world))
   (world/'bad').symlink_to(world/'level.dat')
   with self.assertRaises(ValueError):pilot.inventory(world)

if __name__=='__main__':unittest.main()

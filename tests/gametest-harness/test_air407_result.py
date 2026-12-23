#!/usr/bin/env python3
"""Air407 exact marker protocol: offline synthetic tests only."""
import unittest
from parse_air407_result import result,diagnostic,actual_pulses,MAX_LOG,MARKS,ISOLATION
def pulse(mark):
 if mark in ("TLC_AIR407_BALANCE_IDLE","TLC_AIR407_BALANCE_ACTIVE"):return mark+" mass=30.0000 dx=0.0100 dz=0.0100 offset=0.0141 direction_up=1.0000 world_offset=0.0141 world_side=0.0000"
 if mark=="TLC_AIR407_LEVITITE_BALANCE":return mark+" cells=4 com_y=1.5000 centroid_y=2.5000 above_com=1.0000 offset=0.0100"
 if mark=="TLC_AIR407_PREFORWARD_DWELL":return mark+" samples=3 com_y=1.0000 horizontal_arm_y=0.5000"
 if mark=="TLC_AIR407_FORWARD_PROGRESS":return mark+" tick=110 along=0.1000"
 if mark=="TLC_AIR407_FORWARD":return mark+" tick=130 along=0.6000"
 if mark=="TLC_AIR407_COAST_RPM_FIRST":return "TLC_AIR407_COAST_RPM tick=134 left=-16.0000 right=0.0000"
 if mark=="TLC_AIR407_COAST_RPM_REVERSE":return "TLC_AIR407_COAST_RPM tick=178 left=0.0000 right=-16.0000"
 if mark=="TLC_AIR407_COAST_SETTLED_FIRST":return "TLC_AIR407_COAST_SETTLED tick=172 rpm=0.0000 raw=-0.0240 scaled=0.0360"
 if mark=="TLC_AIR407_COAST_SETTLED_REVERSE":return "TLC_AIR407_COAST_SETTLED tick=216 rpm=0.0000 raw=-0.0240 scaled=0.0360"
 if mark=="TLC_AIR407_COAST_ALL_RPM":return mark+" tick=222 rpm=0.0000,0.0000,0.0000,0.0000"
 if mark=="TLC_AIR407_LIFT_PULSES":return mark+" count=4"
 if mark in ("TLC_AIR407_FORCE_UP","TLC_AIR407_FORCE_NORTH"):
  return mark+" rpm=32.0000,32.0000 raw=-32.0000,-32.0000 scaled=16.0000,16.0000 airflow=0.5000,0.5000 pressure=1.0000,1.0000"
 return mark
def native(mark):return "[Server thread/INFO] [STDOUT/]: [fr.tlc.lab.Aircraft407ReferenceTests:123]: "+pulse(mark)
def good():return [ISOLATION,*map(native,MARKS),"[Server thread/INFO] [minecraft/MinecraftServer]: Stopping server","[Server thread/INFO] [minecraft/MinecraftServer]: ThreadedAnvilChunkStorage: All dimensions are saved"]
def run(lines,rc=0):return result(("\n".join(lines)+"\n").encode(),rc)
class Tests(unittest.TestCase):
 def test_good(self):self.assertEqual(run(good()),(True,"PASS",len(MARKS)+1))
 def test_raw(self):self.assertTrue(run([ISOLATION,*map(pulse,MARKS),"Stopping server","All dimensions are saved"])[0])
 def test_missing(self):self.assertFalse(run(good()[:3]+good()[4:])[0])
 def test_duplicate(self):self.assertFalse(run(good()[:3]+[good()[2]]+good()[3:])[0])
 def test_reorder(self):
  a=good();a[2],a[3]=a[3],a[2];self.assertFalse(run(a)[0])
 def test_unknown(self):self.assertFalse(run(good()[:3]+["TLC_AIR407_FAKE"]+good()[3:])[0])
 def test_failure_verdict(self):
  a=good();a[len(MARKS)]=native("TLC_AIR407_NATIVE_VERDICT passed=0 failed=1");self.assertFalse(run(a)[0])
 def test_nonzero(self):self.assertFalse(run(good(),1)[0])
 def test_malformed(self):self.assertFalse(run(good()+["exception TLC_AIR407_TAKEOFF"])[0])
 def test_player(self):self.assertFalse(run(good()+["Test joined the game"])[0])
 def test_stop_missing(self):self.assertEqual(run(good()[:-2]+good()[-1:])[1],"STOP_MISSING")
 def test_save_missing(self):self.assertEqual(run(good()[:-1])[1],"SAVE_MISSING")
 def test_wrong_order_stop(self):self.assertFalse(run(good()[-2:]+good()[:-2])[0])
 def test_bad_encoding(self):self.assertEqual(result(b"\xff",0)[1],"LOG_ENCODING")
 def test_bound(self):self.assertEqual(result(b"x"*(MAX_LOG+1),0)[1],"LOG_LIMIT")
ROW="TLC_AIR407_FAILURE tick=60 gate=PROP_DRIVE lever=6 clutch=12 motor=16.0000,16.0000,16.0000,16.0000 prop=0.0000,0.0000,0.0000,0.0000 thrust=0.0000,0.0000,0.0000,0.0000 scaled=0.0000,0.0000,0.0000,0.0000 airflow=1.0000,1.0000,1.0000,1.0000 pressure=1.0000,1.0000,1.0000,1.0000 dy=0.0000 dxz=0.0000 up=1.0000 min_y=0.0000 max_y=4.0000 mass=30.0000 com_dx=0.0100 com_dz=0.0100 com_offset=0.0141 com_y=1.0000 pitch_y=0.1000 angular_x=0.0500 angular_y=0.0000 angular_z=0.0000 horizontal_moment_x=0.0000 world_lift_up=1.0000 world_lift_side=0.0000 world_line_offset=0.0141 phase_forward=NA"
def failed(row=ROW):
 return ("\n".join([ISOLATION,*map(native,MARKS[:4]),native(row),native("TLC_AIR407_NATIVE_VERDICT passed=0 failed=1")])+"\n").encode()
class DiagnosticTests(unittest.TestCase):
 def test_exact_failure(self):
  raw=failed();self.assertEqual(diagnostic(raw),ROW);self.assertEqual(result(raw,0),(False,"STAGE_SEQUENCE",5))
 def test_unknown_gate(self):self.assertIsNone(diagnostic(failed(ROW.replace("PROP_DRIVE","UNKNOWN"))))
 def test_odd_tick(self):self.assertIsNone(diagnostic(failed(ROW.replace("tick=60","tick=61"))))
 def test_unbounded(self):self.assertIsNone(diagnostic(failed(ROW.replace("16.0000","100001.0000",1))))
 def test_injected(self):self.assertIsNone(diagnostic(failed(ROW+" TOKEN")))
 def test_missing_prefix(self):self.assertIsNone(diagnostic(failed().replace((native(MARKS[1])+"\n").encode(),b"")))
 def test_duplicate(self):self.assertIsNone(diagnostic(failed()+native(ROW).encode()))
 def test_fail_without_terminal(self):self.assertEqual(diagnostic(failed().split(native("TLC_AIR407_NATIVE_VERDICT passed=0 failed=1").encode())[0]),ROW)
 def test_na(self):self.assertIsNotNone(diagnostic(failed(ROW.replace("16.0000","NA"))))
class Lift32Tests(unittest.TestCase):
 def test_expected_pulse_count(self):self.assertEqual(actual_pulses(("\n".join(good())+"\n").encode()),4)
 def test_pulse_oversized(self):self.assertFalse(run([x.replace("count=4","count=79") for x in good()])[0])
 def test_pulse_missing(self):self.assertFalse(run([x for x in good() if "LIFT_PULSES" not in x])[0])
 def test_pulse_fake(self):self.assertFalse(run([x.replace("count=4","count=04") for x in good()])[0])
 def test_setting_missing(self):self.assertFalse(run([x for x in good() if "LIFT_SETTING_32" not in x])[0])
 def test_setup_witness(self):
  raw=("\n".join([ISOLATION,native(MARKS[0]),native("TLC_AIR407_SETUP_REFUSED gate=MOTOR_SETTING"),native("TLC_AIR407_NATIVE_VERDICT passed=0 failed=1")])+"\n").encode()
  self.assertFalse(result(raw,0)[0]);self.assertEqual(diagnostic(raw),"TLC_AIR407_SETUP_REFUSED gate=MOTOR_SETTING")
class OrderedStopTests(unittest.TestCase):
 def test_save_before_stop_only(self):
  a=good();a[-1],a[-2]=a[-2],a[-1];self.assertEqual(run(a)[1],"SAVE_MISSING")
 def test_earlier_save_allowed(self):
  a=good();a.insert(-2,"Earlier All dimensions are saved");self.assertTrue(run(a)[0])
 def test_duplicate_after_stop(self):self.assertEqual(run(good()+[good()[-1]])[1],"SAVE_MISSING")
 def test_duplicate_stop(self):self.assertEqual(run(good()[:-1]+[good()[-2],good()[-1]])[1],"STOP_MISSING")
class PolarityTests(unittest.TestCase):
 def test_raw_positive_refused(self):self.assertFalse(run([x.replace("raw=-32.0000","raw=32.0000") for x in good()])[0])
 def test_scaled_negative_refused(self):self.assertFalse(run([x.replace("scaled=16.0000","scaled=-16.0000") for x in good()])[0])
 def test_zero_pressure_refused(self):self.assertFalse(run([x.replace("pressure=1.0000","pressure=0.0000") for x in good()])[0])
 def test_flow_over_one_refused(self):self.assertFalse(run([x.replace("airflow=0.5000","airflow=1.5000") for x in good()])[0])
 def test_missing_force_refused(self):self.assertFalse(run([x for x in good() if "FORCE_UP" not in x])[0])
class DwellTests(unittest.TestCase):
 def test_missing_dwell(self):self.assertFalse(run([x for x in good() if "PREFORWARD_DWELL" not in x])[0])
 def test_short_dwell(self):self.assertFalse(run([x.replace("samples=3","samples=2") for x in good()])[0])
 def test_bad_arm(self):self.assertFalse(run([x.replace("horizontal_arm_y=0.5000","horizontal_arm_y=0.8000") for x in good()])[0])
class ForwardProgressTests(unittest.TestCase):
 def test_wrong_progress_tick(self):self.assertFalse(run([x.replace("tick=110 along","tick=112 along") for x in good()])[0])
 def test_wrong_forward_tick(self):self.assertFalse(run([x.replace("tick=130 along","tick=128 along") for x in good()])[0])
 def test_forward_threshold(self):self.assertFalse(run([x.replace("along=0.6000","along=0.4900") for x in good()])[0])
 def test_bare_forward(self):self.assertFalse(run([x.replace(" tick=130 along=0.6000","") for x in good()])[0])

 def test_missing_signed_progress(self):self.assertFalse(run([x for x in good() if "FORWARD_PROGRESS" not in x])[0])
 def test_negative_signed_progress(self):self.assertFalse(run([x.replace("along=0.1000","along=-0.1000") for x in good()])[0])
 def test_noise_progress(self):self.assertFalse(run([x.replace("along=0.1000","along=0.0100") for x in good()])[0])
class CoastTests(unittest.TestCase):
 def test_missing_early_zero(self):self.assertFalse(run([x for x in good() if "tick=134 left=" not in x])[0])
 def test_wrong_early_tick(self):self.assertFalse(run([x.replace("tick=134 left","tick=132 left") for x in good()])[0])
 def test_early_zero_wrong(self):self.assertFalse(run([x.replace("left=-16.0000 right=0.0000","left=-16.0000 right=-16.0000") for x in good()])[0])
 def test_near_zero_not_exact(self):self.assertFalse(run([x.replace("left=-16.0000 right=0.0000","left=-16.0000 right=0.0100") for x in good()])[0])
 def test_reverse_stop_wrong(self):self.assertFalse(run([x.replace("left=0.0000 right=-16.0000","left=-16.0000 right=-16.0000") for x in good()])[0])
 def test_residual_not_relaxed(self):self.assertFalse(run([x.replace("scaled=0.0360","scaled=0.1831") for x in good()])[0])
 def test_raw_not_relaxed(self):self.assertFalse(run([x.replace("raw=-0.0240","raw=-0.1221") for x in good()])[0])
 def test_missing_all_early_zero(self):self.assertFalse(run([x for x in good() if "COAST_ALL_RPM" not in x])[0])
 def test_all_zero_wrong(self):self.assertFalse(run([x.replace("tick=222 rpm=0.0000,0.0000,0.0000,0.0000","tick=222 rpm=0.0000,0.0000,0.0000,1.0000") for x in good()])[0])
class BalanceTests(unittest.TestCase):
 def test_missing_levitite(self):self.assertFalse(run([x for x in good() if "LEVITITE_BALANCE" not in x])[0])
 def test_bad_levitite_gap(self):self.assertFalse(run([x.replace("above_com=1.0000","above_com=0.2000") for x in good()])[0])
 def test_wrong_levitite_count(self):self.assertFalse(run([x.replace("cells=4 com_y","cells=3 com_y") for x in good()])[0])

 def test_world_offset(self):self.assertFalse(run([x.replace("world_offset=0.0141","world_offset=0.3000") for x in good()])[0])
 def test_world_side(self):self.assertFalse(run([x.replace("world_side=0.0000","world_side=0.0210") for x in good()])[0])

 def test_missing(self):self.assertFalse(run([x for x in good() if "BALANCE_ACTIVE" not in x])[0])
 def test_idle_offset_outside(self):self.assertFalse(run([x.replace("dx=0.0100 dz=0.0100 offset=0.0141","dx=0.2500 dz=0.0000 offset=0.2500") for x in good()])[0])
 def test_inconsistent_offset(self):self.assertFalse(run([x.replace("offset=0.0141","offset=0.0010") for x in good()])[0])
 def test_wrong_direction(self):self.assertFalse(run([x.replace("direction_up=1.0000 world_offset=0.0141 world_side=0.0000","direction_up=0.9800") for x in good()])[0])
 def test_zero_mass(self):self.assertFalse(run([x.replace("mass=30.0000","mass=0.0000") for x in good()])[0])
if __name__=="__main__":unittest.main()

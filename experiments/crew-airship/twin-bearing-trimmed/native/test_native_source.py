import hashlib,re,sys,tempfile,unittest
from pathlib import Path
from parse_crewair import parse,MAX_LOG,P
import run_crewair as runner
B=Path(__file__).parent
TELE='tick=100 capacity=455 gas=80.00 fill=70.00 lift=100.00 up=0.980 rpm_left=0.00 rpm_right=0.00 thrust_left=0.000 thrust_right=0.000 pressure=0.9000'
MOTION='tick=250 delta_y=0.100 up=0.980 angular=0.050 forward=6.000 speed=6.000 motor_left=-128.00 motor_right=-128.00 rpm_left=-128.00 rpm_right=-128.00 raw_left=-1064.000 raw_right=-1064.000 thrust_left=600.000 thrust_right=600.000 airflow_left=-22.170 airflow_right=-22.170 scale_left=0.900 scale_right=0.900'
STRESS='ROTOR_STRESS capacity=100000.00 stress=12000.00 bearing=10000.00'
def native_network(rpm,cached):
 out=[]
 for side in ('left','right'):
  out.extend([f'ROTOR_NETWORK side={side} members=3 sources={1+cached} exact=1 roles=1',f'ROTOR_SOURCE side={side} role=motor cached=1 generator=1 generated={-rpm:.2f} capacity=50000.00',f'ROTOR_SOURCE side={side} role=bearing cached={cached} generator=0 generated=0.00 capacity=0.00',f'ROTOR_SOURCE side={side} role=clutch cached=0 generator=0 generated=0.00 capacity=0.00',f'ROTOR_NETWORK_FINAL side={side} members=3 sources={1+cached} generators=1 capacity=50000.00 stress=6000.00 bearing=5000.00'])
 return out

BALANCE='mass=250.000 com_x=0.504 com_y=5.491 com_z=0.602 arm=0.010'
FORCE='FORCE_BALANCE tick=250 line_x=0.500 arm=0.010'
def proof(mode):
 m=['NAMESPACE_LOOPBACK_ONLY',f'SCOPE mode={mode} actors=0','FORCED_HELD owned=1 actors=0','CONTAINER_BOUND owner=overworld exact_server=1']
 if mode=='seed':
  m+=['SETUP_MOTORS knob=16 generated=-16 count=2','ASSEMBLED cells=740 parent=1 workstations=4','PRE_BALANCE '+BALANCE,'ROTORS_ASSEMBLED children=2 sails_each=12 cells_each=13 fixed=714','BALANCE '+BALANCE,'ROTOR_OBS '+MOTION,*native_network(16,1),STRESS,FORCE,'ROTOR_SPIN '+TELE,'ROTOR_COAST '+TELE,'SETUP_MOTORS knob=128 generated=-128 count=2','BALANCE '+BALANCE,'MASS mass=250.000','IDLE '+TELE,'TRIM neutral_gas=50.000 strength=1.500','FILL '+TELE,'LIFT '+TELE]
  m+=['HOVER_OBS tick=200 delta_y=0.100 drift=0.100 vy=0.100 up=0.980 angular=0.050 gas=154.00 fill=154.00 neutral=154.00 target=154 stable=20']*5+['HOVER '+TELE]
  m+=['CRUISE_OBS '+MOTION,*native_network(128,0),STRESS,FORCE,'CRUISE '+TELE]*8+['SPEED_RESULT forward=49.600 span_ticks=160 mean=6.200 alignment=0.990','TRANSLATION '+TELE]
  m+=['STOP_OBS '+MOTION]*6+['STOP '+TELE,'LAND_APPROACH_OBS tick=500 delta_y=0.200 vy=0.100 speed=0.100 up=0.990 angular=0.040 gas=150.00 fill=150.00 target_y=0.120 contact=0 stable=20','LAND_FINAL_TRIM tick=520 clearance=0.483 vy=-0.140 neutral=154.00 target=152','LAND_NEAR_FLOOR stable=20','LAND_SETTLE_OBS tick=600 delta_y=0.020 vy=0.000 speed=0.000 up=1.000 angular=0.000 gas=0.00 fill=120.00 target_y=0.000 contact=1 stable=100','LANDED '+TELE,'ROTORS_RESTORED cells=26 children=0 fixed=740','SEED parent=1 cells=740 rotors_restored=26 actors=0']
 else:m+=['COLD parent=1 cells=740 rotors_restored=26 actors=0']
 return ('\n'.join(P+v for v in m+['FORCED_RELEASED remaining=0',f'PASS mode={mode}'])+'\nStopping server\nAll dimensions are saved\n').encode()
class Test(unittest.TestCase):
 def test_seed_cold(self):
  for mode in ('seed','cold'):self.assertTrue(parse(proof(mode),0,mode)[0])
 def test_refusals(self):
  for raw,rc in [(proof('seed').replace(b'TLC_CREWAIR_LIFT',b'TLC_CREWAIR_UNKNOWN'),0),(proof('seed')+b'User joined the game',0),(proof('seed').replace(b'All dimensions are saved',b''),0),(proof('seed'),1),(b'x'*(MAX_LOG+1),0)]:self.assertFalse(parse(raw,rc,'seed')[0])
 def test_required_native_children(self):
  raw=proof('seed');self.assertFalse(parse(raw.replace(b'children=2 sails_each=12',b'children=1 sails_each=12'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'sails_each=12',b'sails_each=11'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'ROTORS_RESTORED cells=26 children=0',b'ROTORS_RESTORED cells=26 children=1'),0,'seed')[0]);self.assertFalse(parse(b'\n'.join(l for l in raw.splitlines() if b'ROTOR_SPIN' not in l),0,'seed')[0])
 def test_network_stress_rejection(self):
  raw=proof('seed');self.assertFalse(parse(raw.replace(b'stress=12000.00',b'stress=120000.00'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'bearing=10000.00',b'bearing=0.00'),0,'seed')[0]);self.assertFalse(parse(b'\n'.join(l for l in raw.splitlines() if b'ROTOR_STRESS' not in l),0,'seed')[0])
 def test_native_network_exact(self):
  raw=proof('seed');self.assertFalse(parse(raw.replace(b'side=left members=3 sources=2',b'side=left members=4 sources=2'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'role=bearing cached=1 generator=0 generated=0.00 capacity=0.00',b'role=bearing cached=1 generator=1 generated=16.00 capacity=100.00'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'role=clutch cached=0 generator=0',b'role=clutch cached=1 generator=0'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'capacity=50000.00 stress=6000.00',b'capacity=5000.00 stress=6000.00'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'role=motor cached=1 generator=1 generated=-16.00',b'role=motor cached=1 generator=1 generated=-128.00'),0,'seed')[0]);src=(B/'CrewAirshipNative.java').read_text();self.assertIn('sources.keySet().equals(Set.of(m,b))',src);self.assertIn('bearingGenerated==0&&bearingCapacity==0',src);self.assertIn('members.keySet().equals(expected)',src);self.assertIn('num(n,"getSize")==3',src);self.assertNotIn('call(n,"updateNetwork")',src)
 def test_speed_not_waived(self):
  raw=proof('seed');self.assertFalse(parse(raw.replace(b'forward=49.600',b'forward=47.999'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'mean=6.200',b'mean=5.900'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'alignment=0.990',b'alignment=0.890'),0,'seed')[0])
 def test_balance_and_contact(self):
  raw=proof('seed');self.assertFalse(parse(raw.replace(b'arm=0.010',b'arm=0.051'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'contact=1 stable=100',b'contact=0 stable=100'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'LAND_NEAR_FLOOR stable=20',b'LAND_NEAR_FLOOR stable=19'),0,'seed')[0])
 def test_exact_native_apis(self):
  src=(B/'CrewAirshipNative.java').read_text();self.assertIn('setAssembleNextTick',src);self.assertIn('startDisassemblySlowdown',src);self.assertIn('getBearingEntity',src);self.assertIn('getMovedContraption',src);self.assertIn('getActualStressOf',src);self.assertIn('getActualCapacityOf',src);self.assertIn('getCenterOfMass',src);self.assertIn('must(arm<=.05)',src);self.assertIn('forward>=48',src);self.assertIn('mean>=6',src);self.assertNotRegex(src,r'(?i)fakeplayer|\.teleportTo\(|\.setDeltaMovement\(|applyLinearAndAngularImpulse\(|setTrackingSubLevel\(|setRotationSpeed\(|\.setPos\(|addFreshEntity\(')
 def test_incomplete(self):self.assertFalse(parse(proof('seed').replace((P+'CRUISE '+TELE+'\n').encode(),b'',1),0,'seed')[0])
 def test_locked_activation(self):
  data=(B/'CrewAirshipNative.java').read_bytes();self.assertEqual(data.count(b'ACTIVATION=false'),1);self.assertEqual(hashlib.sha256(runner.activate(data)).hexdigest(),runner.ACTIVE)
  with self.assertRaises(RuntimeError):runner.activate(data+b' ')
 def test_force_lifecycle(self):self.assertFalse(parse(proof('seed').replace(b'TLC_CREWAIR_FORCED_RELEASED remaining=0\n',b''),0,'seed')[0]);self.assertIn('level.setChunkForced(FORCED.x,FORCED.z,false)',(B/'CrewAirshipNative.java').read_text())
 def test_inactive_host_gate(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(RuntimeError):runner.gate(Path(d))
if __name__=='__main__':unittest.main()

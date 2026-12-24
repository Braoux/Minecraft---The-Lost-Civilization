import hashlib,re,sys,tempfile,unittest
from pathlib import Path
from parse_crewair import parse,MAX_LOG,P
import run_crewair as runner

B=Path(__file__).parent
TELE='tick=100 capacity=455 gas=80.00 fill=70.00 lift=100.00 up=0.980 rpm_left=0.00 rpm_right=0.00 thrust_left=0.000 thrust_right=0.000 pressure=0.9000'

def proof(mode):
    m=['NAMESPACE_LOOPBACK_ONLY',f'SCOPE mode={mode} actors=0','FORCED_HELD owned=1 actors=0','CONTAINER_BOUND owner=overworld exact_server=1']
    if mode=='seed':m+=['SETUP_MOTORS knob=256 generated=-256 count=2','ASSEMBLED cells=687 parent=1 workstations=4','BALANCE mass=229.000 com_x=0.504 com_y=5.404 com_z=0.563 arm=0.096','MASS mass=229.000','IDLE '+TELE,'TRIM neutral_gas=50.000 strength=1.500','FILL '+TELE,'LIFT '+TELE]+['HOVER_OBS tick=200 delta_y=0.100 drift=0.100 vy=0.100 up=0.980 angular=0.050 gas=154.00 fill=154.00 neutral=154.00 target=154 stable=20']*5+['HOVER '+TELE]+['CRUISE_OBS tick=250 delta_y=0.100 up=0.980 angular=0.050 forward=6.000 speed=6.000 motor_left=-256.00 motor_right=-256.00 rpm_left=-256.00 rpm_right=-256.00 raw_left=-256.000 raw_right=-256.000 thrust_left=150.000 thrust_right=150.000 airflow_left=-25.600 airflow_right=-25.600 scale_left=0.900 scale_right=0.900','FORCE_BALANCE tick=250 line_x=0.500 arm=0.096','CRUISE '+TELE]*8+['SAFE_JOURNEY_RESULT forward=17.306 span_ticks=160 mean=2.163 alignment=0.999 speed_requirement_open=6.0','SAFE_JOURNEY '+TELE]+['STOP_OBS tick=400 delta_y=0.100 up=0.980 angular=0.050 forward=6.000 speed=0.100 motor_left=-256.00 motor_right=-256.00 rpm_left=0.00 rpm_right=0.00 raw_left=0.000 raw_right=0.000 thrust_left=0.000 thrust_right=0.000 airflow_left=0.000 airflow_right=0.000 scale_left=1.000 scale_right=1.000']*6+['STOP '+TELE,'LAND_APPROACH_OBS tick=500 delta_y=0.200 vy=0.100 speed=0.100 up=0.990 angular=0.040 gas=150.00 fill=150.00 target_y=0.120 contact=0 stable=20','LAND_FINAL_TRIM tick=520 clearance=0.483 vy=-0.140 neutral=154.00 target=152','LAND_NEAR_FLOOR stable=20','LAND_SETTLE_OBS tick=600 delta_y=0.020 vy=0.000 speed=0.000 up=1.000 angular=0.000 gas=0.00 fill=120.00 target_y=0.000 contact=1 stable=100','LANDED '+TELE,'SEED parent=1 cells=687 actors=0 speed_requirement_open=6.0']
    else:m+=['COLD parent=1 cells=687 actors=0 speed_requirement_open=6.0']
    return ('\n'.join(P+v for v in m+['FORCED_RELEASED remaining=0',f'PASS mode={mode}'])+'\nStopping server\nAll dimensions are saved\n').encode()
class Test(unittest.TestCase):
    def test_seed_cold(self):
        for mode in ('seed','cold'):self.assertTrue(parse(proof(mode),0,mode)[0])
    def test_refusals(self):
        for raw,rc in [(proof('seed').replace(b'TLC_CREWAIR_LIFT',b'TLC_CREWAIR_UNKNOWN'),0),(proof('seed')+b'User joined the game',0),(proof('seed').replace(b'All dimensions are saved',b''),0),(proof('seed'),1),(b'x'*(MAX_LOG+1),0)]:self.assertFalse(parse(raw,rc,'seed')[0])
    def test_container_exact_abi(self):
        raw=b'TLC_CREWAIR_NAMESPACE_LOOPBACK_ONLY\nTLC_CREWAIR_SCOPE mode=seed actors=0\nTLC_CREWAIR_CONTAINER_DIAG step=setup_container_abi kind=method_missing\nTLC_CREWAIR_REFUSED stage=setup_container_abi phase=0\n'
        ok,marks=parse(raw,0,'seed');self.assertFalse(ok);self.assertEqual(marks[-2],'TLC_CREWAIR_CONTAINER_DIAG step=setup_container_abi kind=method_missing')
        self.assertFalse(parse(proof('seed').replace(b'TLC_CREWAIR_CONTAINER_BOUND owner=overworld exact_server=1\n',b''),0,'seed')[0])
        src=(B/'CrewAirshipNative.java').read_text();self.assertIn('lookup.findStatic(base,"getContainer",MethodType.methodType(serverClass,ServerLevel.class))',src)
        self.assertIn('getLevel.invoke(c)==level',src);self.assertNotIn('base.getMethod("getContainer"',src)
    def test_bounded_compile_diagnostic(self):
        raw=b'/private/location/CrewAirshipNative.java:322: error: method lowestOccupied cannot be applied to given types;\nsecret line\n/other/Unknown.java:1: error: unknown\n'
        self.assertEqual(runner.compile_diagnostics(raw),[('CrewAirshipNative',322,'arity')]);self.assertEqual(len(runner.compile_diagnostics(raw*100)),8)
        src=(B/'CrewAirshipNative.java').read_text();self.assertIn('lowestOccupied(call(body,"logicalPose")).y',src);self.assertNotIn('lowestOccupied(call(body,"logicalPose"),false)',src)
    def test_final_trim_bound(self):
        raw=proof('seed');self.assertFalse(parse(raw.replace(b'clearance=0.483',b'clearance=0.900'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'target=152',b'target=156'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'vy=-0.140',b'vy=-0.500'),0,'seed')[0])
        src=(B/'CrewAirshipNative.java').read_text();self.assertIn('Math.floor(neutralGas/2)-1',src);self.assertIn('clearance<=.20&&f.center.y-baseline.center.y<=.20',src)
    def test_landing_requires_contact(self):
        raw=proof('seed');self.assertFalse(parse(raw.replace(b'contact=1 stable=100',b'contact=0 stable=100'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'LAND_NEAR_FLOOR stable=20',b'LAND_NEAR_FLOOR stable=19'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'LANDED tick=',b'LAND tick='),0,'seed')[0])
        src=(B/'CrewAirshipNative.java').read_text();self.assertIn('must(occupied>=YMIN+.94)',src);self.assertIn('floorContact()',src);self.assertIn('f.lift*f.pressure<=mass*.97',src)
    def test_speed_requirement_remains_open(self):
        raw=proof('seed');self.assertFalse(parse(raw.replace(b'speed_requirement_open=6.0',b'speed_requirement_passed=6.0'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'forward=17.306',b'forward=15.999'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'mean=2.163',b'mean=6.000'),0,'seed')[0]);self.assertFalse(parse(raw.replace(b'alignment=0.999',b'alignment=0.899'),0,'seed')[0])
    def test_native_balance_markers(self):
        raw=proof('seed');self.assertFalse(parse(b'\n'.join(l for l in raw.splitlines() if b'CREWAIR_BALANCE' in l),0,'seed')[0]);self.assertFalse(parse(b'\n'.join(l for l in raw.splitlines() if b'FORCE_BALANCE' in l),0,'seed')[0])
        self.assertFalse(parse(raw.replace(b'arm=0.096',b'arm=0.501'),0,'seed')[0]);src=(B/'CrewAirshipNative.java').read_text();self.assertIn('lookup.findVirtual(mt,"getCenterOfMass",MethodType.methodType(vt))',src);self.assertIn('must(arm<=.5)',src)
    def test_force_lifecycle_and_cruise_observation(self):
        raw=proof('seed');self.assertFalse(parse(raw.replace(b'TLC_CREWAIR_FORCED_RELEASED remaining=0\n',b''),0,'seed')[0]);self.assertFalse(parse(b'\n'.join(l for l in raw.splitlines() if b'CRUISE_OBS' not in l),0,'seed')[0])
        src=(B/'CrewAirshipNative.java').read_text();self.assertIn('actual.size()==1&&actual.contains(FORCED.toLong())',src);self.assertIn('level.setChunkForced(FORCED.x,FORCED.z,false)',src);self.assertIn('LAB_RPM=256',src);self.assertNotIn('resetEmptyTime(',src)
    def test_hover_observation_required(self):
        raw=proof('seed');self.assertFalse(parse(b'\n'.join(l for l in raw.splitlines() if b'HOVER_OBS' not in l),0,'seed')[0])
        refusal=b'TLC_CREWAIR_NAMESPACE_LOOPBACK_ONLY\nTLC_CREWAIR_SCOPE mode=seed actors=0\nTLC_CREWAIR_REFUSED stage=hover_balloon phase=3\n'
        self.assertEqual(parse(refusal,0,'seed')[1][-1],'TLC_CREWAIR_REFUSED stage=hover_balloon phase=3')
    def test_setup_signed_refusal(self):
        raw=b'TLC_CREWAIR_NAMESPACE_LOOPBACK_ONLY\nTLC_CREWAIR_SCOPE mode=seed actors=0\nTLC_CREWAIR_REFUSED stage=setup_motor_signed phase=0\n'
        ok,marks=parse(raw,0,'seed');self.assertFalse(ok);self.assertEqual(marks[-1],'TLC_CREWAIR_REFUSED stage=setup_motor_signed phase=0')
        raw=(B/'CrewAirshipNative.java').read_text();self.assertIn('num(motor,"getGeneratedSpeed")==-LAB_RPM',raw);self.assertIn('num(knob,"getValue")==LAB_RPM',raw)
        self.assertFalse(parse(proof('seed').replace(b'generated=-256',b'generated=256'),0,'seed')[0])
    def test_incomplete(self):self.assertFalse(parse(proof('seed').replace((P+'CRUISE '+TELE+'\n').encode(),b'',1),0,'seed')[0])
    def test_locked_activation(self):
        data=(B/'CrewAirshipNative.java').read_bytes();self.assertEqual(data.count(b'ACTIVATION=false'),1);self.assertEqual(hashlib.sha256(runner.activate(data)).hexdigest(),runner.ACTIVE)
        with self.assertRaises(RuntimeError):runner.activate(data+b' ')
    def test_no_actor_or_force_injection(self):
        raw=(B/'CrewAirshipNative.java').read_text();self.assertNotRegex(raw,r'(?i)fakeplayer|\.teleportTo\(|\.setDeltaMovement\(|applyLinearAndAngularImpulse\(|setTrackingSubLevel\(')
        self.assertIn('p.serverPort==0',raw);self.assertIn('ps.getWhiteListNames().length==0',raw);self.assertIn('body.getClass().getName().equals(S+"sublevel.ServerSubLevel")',raw)
    def test_inactive_host_gate(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(RuntimeError):runner.gate(Path(d))
if __name__=='__main__':unittest.main()

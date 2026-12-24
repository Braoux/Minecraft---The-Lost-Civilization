"""Pure parser and source-safety checks; synthetic rows never native evidence."""
import unittest
from pathlib import Path
import parse_result as p
import run_local as r
def fixture():
    rows=[];burn=1500
    for i,(name,opened) in enumerate(zip(p.STAGES,p.OPEN)):
        a,b=opened;left=burn if 0<i<8 else 0;right=left
        cap=2048 if 0<i<8 else 0
        rows.append(f'TLC_AIRSURV_PHASE stage={name.decode()} ticks={50 if i in (4,6) else 25} a_rpm={-256*a} b_rpm={-256*b} a_burn={left} b_burn={right} a_cap={cap} b_cap={cap} a_load={1024*a} b_load={1024*b} a_active={a} b_active={b} actors=0'.encode())
        burn-=25
    result=b'TLC_AIRSURV_RESULT branch_capacity=2048 branch_load=1024 target_rpm=256 independent=1 stop_a_ticks=50 stop_both_ticks=50 fuel_depleted=2 actors=0 flight=0'
    return b'\n'.join([p.BUILT,rows[0],p.FUEL,*rows[1:],result,p.RELEASE,p.PASS])+b'\n'
class Proof(unittest.TestCase):
    def test_exact_and_partial_reject(self):
        raw=fixture();self.assertEqual(len(p.parse(raw)),14)
        for bad in (raw.replace(b'a_load=1024',b'a_load=2048',1),raw.replace(b'a_rpm=-256',b'a_rpm=-128',1),raw.replace(b'b_active=1',b'b_active=0',1),
          raw.replace(b'stop_a_ticks=50',b'stop_a_ticks=51'),raw.replace(b'fuel_depleted=2',b'fuel_depleted=1'),
          raw.replace(p.RELEASE,b''),raw+p.PASS+b'\n',raw+b'TLC_AIRSURV_REFUSED stage=warm ticks=20\n'):
            with self.assertRaises(ValueError):p.parse(bad)
    def test_actual_bounded_receipt(self):
        rows=p.parse((r.HERE/'NATIVE-RESULT.txt').read_bytes())
        self.assertEqual(len(rows),14)
        self.assertIn(b'stop_a_ticks=56 stop_both_ticks=56 fuel_depleted=2',rows[-3])
    def test_native_source_only(self):
        src=(r.HERE/'src/fr/tlc/crewair/AirshipSurvivalPropulsion.java').read_bytes()
        self.assertIn(b'ACTIVATION=false;',src);self.assertFalse(r.RUN_APPROVED)
        for forbidden in (b'creative_motor[',b'new FakePlayer',b'setSpeed(',b'setCurrentBurnTime(',b'applyForce(',b'setDeltaMovement(',b'getOrCreateNetwork(',b'setValue(',b'assembleBlocks('):
            self.assertNotIn(forbidden,src)
        for native in (b'inv.insertItem(0,coal,false)',b'getCurrentBurnTime()',b'BlockStressValues.getCapacity',b'BlockStressValues.getImpact',
            b'prop.isActive()',b'((LeverBlock)s.getBlock()).pull(s,level,leverPos,null)',b'!Objects.equals(a.engine.network,b.engine.network)',b'emptyStop()'):
            self.assertIn(native,src)
    def test_exact_pins(self):
        self.assertEqual(len(r.NESTED),9);self.assertEqual(len(r.ROSTER),2)
        r.exact(r.HERE/'src/fr/tlc/crewair/AirshipSurvivalPropulsion.java',r.JAVA_SOURCE);r.exact(r.HERE/'parse_result.py',r.PARSER)
if __name__=='__main__':unittest.main()

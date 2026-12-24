from pathlib import Path
import re,unittest,hashlib
from parse_result import parse,DONE,STAGES,NAMESPACE
HERE=Path(__file__).resolve().parent
def synthetic(direct='',ramp='',skip=False):
    lines=[NAMESPACE]
    for s in STAGES:
        target={'newp':90.,'newn':-90.,'direct0':0.,'ramp0':0.}[s]
        pos=s=='newp';neg=s=='newn'
        a='8,0' if pos else '0,8' if neg else '0,0'
        rx='0,8,8,0' if pos else '8,0,0,8' if neg else '0,0,0,0'
        native='-8,-8' if pos else '8,8' if neg else '0,0'
        failure=direct if s=='direct0' else ramp if s=='ramp0' else ''
        physical=-90. if failure in ('target','kinetic','tick') else target
        internal=-90. if failure in ('target','tick') else target
        held=int(pos or neg or physical!=0.)
        cached='8,8' if failure in ('cache','front') else native
        end=240 if s=='ramp0' else 100
        for i in range(3):
            ticks=end-3+i;head=0 if failure=='tick' else ticks;upd=0 if failure in ('tick','target') else ticks
            zero=upd if not(pos or neg) else 0
            front='0,0' if failure=='front' else '3,3'
            elapsed=0 if failure=='clock' else ticks
            last=cached if failure=='cache' else native
            lines.append(f'TLC_GROUND_NEUTRAL_ROW stage={s} sample={i} limit=180 target={target.hex()} angle={physical.hex()} analog={a} comparator={a} tx={a} rx={rx} native={native} cached={cached} brakes=15,15,15,15 held={held} target_internal={internal.hex()} network_speed=0x0.0p0 logical_speed=0x0.0p0 generated_speed=0x0.0p0 elapsed={elapsed} tick_head={head} tick_return={head} update_head={upd} update_return={upd} zero_update={zero} front_calls={front} offthread_calls=0,0 inuse=0,20,0 natural_last={last} update_arg={target.hex()} update_internal={internal.hex()} plot_tickable={0 if failure=="plot" else 1} ramp_inputs={6 if s=="ramp0" and not skip else 0}')
    return ('\n'.join(lines+[DONE])+'\n').encode()
class Test(unittest.TestCase):
    def test_direct_and_skip(self):self.assertEqual(parse(synthetic(skip=True),0),'direct_neutral_proven__ramp_skipped')
    def test_tick_absent_ramp_fix(self):self.assertEqual(parse(synthetic(direct='tick'),0),'direct_wheel_tick_absent__ramp_neutral_proven')
    def test_target_unconsumed(self):self.assertEqual(parse(synthetic(direct='target',ramp='target'),0),'direct_target_not_consumed__ramp_target_not_consumed')
    def test_kinetic(self):self.assertEqual(parse(synthetic(direct='kinetic'),0),'direct_kinetic_neutral_unsettled__ramp_neutral_proven')
    def test_stale(self):self.assertEqual(parse(synthetic(direct='front',ramp='cache'),0),'direct_front_not_recomputed__ramp_front_cache_stale')
    def test_clock_plot(self):self.assertEqual(parse(synthetic(direct='clock',ramp='plot'),0),'direct_world_clock_not_advancing__ramp_plot_not_tickable')
    def test_missing(self):self.assertEqual(parse(synthetic().split(b'\n',1)[1],0),'refused')
    def test_unmatched_observer(self):self.assertEqual(parse(synthetic().replace(b'tick_return=97',b'tick_return=96',1),0),'refused')
    def test_nonfinite(self):self.assertEqual(parse(synthetic().replace(b'update_arg=0x1.6800000000000p+6',b'update_arg=nan',1),0),'refused')
    def test_exit(self):self.assertEqual(parse(synthetic(),1),'refused')
    def test_source(self):
        plan=(HERE/'src/main/java/GroundPlan.java').read_bytes()
        self.assertEqual(hashlib.sha256(plan).hexdigest(),'16fb27c46c427097afcc6699c4734b6a43f966d326ac849b6e385b629e2092f5')
        probe=(HERE/'src/main/java/GroundSteeringClosedProbe.java').read_text()
        trace=(HERE/'src/main/java/NeutralTrace.java').read_text()
        mix=(HERE/'src/main/java/NeutralWheelTickMixin.java').read_text()+(HERE/'src/main/java/NeutralFrontSignalMixin.java').read_text()
        self.assertIn('if(wheel.targetAngleToUpdate!=next){input(next);rampInputs++;}',probe)
        self.assertIn('wheel.targetAngle==0f',probe)
        self.assertIn('wheel.startHolding()',probe);self.assertIn('wheel.stopHolding()',probe)
        self.assertIn('require=5,expect=5,allow=5',mix);self.assertIn('require=2,expect=2,allow=2',mix)
        self.assertIn('o!=t.wheel',trace);self.assertIn('offLeft',trace)
        for t in ('.setBlock(', '.getSteeringSignal()', '.updateTargetAngle(', '.tick()', '.sendPacket(', '.setSignal(', '.teleport', 'FakePlayer(', 'addFreshEntity(', 'ci.cancel()', 'cir.setReturnValue('):
            self.assertNotIn(t,probe+trace+mix)
if __name__=='__main__':unittest.main()

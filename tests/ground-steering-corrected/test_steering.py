from pathlib import Path
import re,unittest
from parse_result import parse,DONE,STAGES,NAMESPACE
HERE=Path(__file__).resolve().parent
def synthetic(fail='',cache=False,stuck=False):
    lines=[NAMESPACE]
    for s in STAGES:
        target={'p':90.,'n':-90.,'0':0.}[s[-1]]
        angle=-90. if stuck and s=='new0' else target
        a={'p':'8,0','n':'0,8','0':'0,0'}[s[-1]]
        co=tx=a
        rx={'p':'0,8,8,0','n':'8,0,0,8','0':'0,0,0,0'}[s[-1]]
        native={'p':'-8,-8','n':'8,8','0':'0,0'}[s[-1]]
        ca='0,0' if cache else native
        if s=='newp':
            if fail=='comp':co='0,0'
            if fail=='tx':tx='0,0'
            if fail=='rx':rx='0,0,0,0'
            if fail=='native':native='0,0'
        hx=target.hex()
        for i in range(3):
            lines.append(f'TLC_GROUND_STEERING_B_ROW stage={s} sample={i} limit=180 target={hx} angle={angle.hex()} analog={a} comparator={co} tx={tx} rx={rx} native={native} cached={ca} brakes=15,15,15,15 held={int(s!="new0" or stuck)} target_internal={hx} network_speed=0x0.0p0 logical_speed=0x0.0p0 generated_speed=0x0.0p0')
    return ('\n'.join(lines+[DONE])+'\n').encode()
class Test(unittest.TestCase):
    def test_confirmed(self):self.assertEqual(parse(synthetic(),0),'corrected_native_neutral')
    def test_physical_neutral_unsettled(self):self.assertEqual(parse(synthetic(stuck=True),0),'corrected_native_physical_neutral_unsettled')
    def test_receivers_only(self):self.assertEqual(parse(synthetic(cache=True),0),'corrected_receiver_neutral')
    def test_receivers_only_stuck(self):self.assertEqual(parse(synthetic(cache=True,stuck=True),0),'corrected_receiver_physical_neutral_unsettled')
    def test_chain_failures(self):
        for case,expected in [('comp','comparator_delivery_inconclusive'),('tx','transmitter_delivery_inconclusive'),('rx','receiver_delivery_inconclusive'),('native','adjacent_native_input_inconclusive')]:
            self.assertEqual(parse(synthetic(fail=case),0),expected)
    def test_exit(self):self.assertEqual(parse(synthetic(),1),'refused')
    def test_namespace_missing(self):self.assertEqual(parse(synthetic().replace((NAMESPACE+"\n").encode(),b"",1),0),"refused")
    def test_duplicate(self):self.assertEqual(parse(synthetic()+DONE.encode(),0),'refused')
    def test_missing(self):self.assertEqual(parse(synthetic().split(b'\n',1)[1],0),'refused')
    def test_brakes(self):self.assertEqual(parse(synthetic().replace(b'brakes=15,15,15,15',b'brakes=0,15,15,15',1),0),'refused')
    def test_nonfinite(self):self.assertEqual(parse(synthetic().replace(b'network_speed=0x0.0p0',b'network_speed=nan',1),0),'refused')
    def test_geometry(self):
        plan=(HERE/'src/main/java/GroundPlan.java').read_text()
        self.assertEqual(len(re.findall(r'new Cell\(',plan)),53)
        self.assertIn('new Cell(0,3,0,"minecraft:comparator[facing=east',plan)
        self.assertIn('new Cell(2,3,0,"minecraft:comparator[facing=west',plan)
        old=plan.replace('new Cell(0,3,0,"minecraft:comparator[facing=east','new Cell(0,3,0,"minecraft:comparator[facing=west').replace('new Cell(2,3,0,"minecraft:comparator[facing=west','new Cell(2,3,0,"minecraft:comparator[facing=east')
        import hashlib
        self.assertEqual(hashlib.sha256(old.encode()).hexdigest(),'d916ed3aa08e3cb6b50e25ea6f2d159072ef45110afac0d350ffe5fa6e889f0f')
        probe=(HERE/'src/main/java/GroundSteeringClosedProbe.java').read_text()
        for t in ('wheel.targetAngleToUpdate=angle','wheel.startHolding()','wheel.stopHolding()','if(ticks==0)input()', 'players().isEmpty()', 'inv.getStackInSlot(0).isEmpty()','ticks>=10&&Math.abs(wheel.getAngle())<.99f'):
            self.assertIn(t,probe)
        for t in ('.setBlock(', '.getSteeringSignal()', '.sendPacket(', '.setSignal(', '.teleport', 'FakePlayer(', 'addFreshEntity(', 'getDeltaMovement('):
            self.assertNotIn(t,probe)
if __name__=='__main__':unittest.main()

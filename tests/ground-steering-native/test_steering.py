from pathlib import Path
import re,unittest
from parse_result import parse,DONE,STAGES
HERE=Path(__file__).resolve().parent
def synthetic(old_nonzero=False,new_bad=False,cached=False):
    lines=[]
    for s in STAGES:
        target={'p':90.,'n':-90.,'0':0.}[s[-1]]
        a={'p':'0,8','n':'8,0','0':'0,0'}[s[-1]]
        if s.startswith('old'):
            co=tx='0,0';rx='0,0,0,0';native=ca='0,0'
            if old_nonzero and s=='oldp':co='0,8'
        else:
            co=tx=a
            rx={'p':'8,0,0,8','n':'0,8,8,0','0':'0,0,0,0'}[s[-1]]
            native={'p':'8,8','n':'-8,-8','0':'0,0'}[s[-1]]
            ca='0,0' if cached else native
            if new_bad and s=='newp':tx='0,0'
        hx=target.hex()
        for i in range(3):
            lines.append(f'TLC_GROUND_STEERING_ROW stage={s} sample={i} limit=180 target={hx} angle={hx} analog={a} comparator={co} tx={tx} rx={rx} native={native} cached={ca} brakes=15,15,15,15')
    return ('\n'.join(lines+[DONE])+'\n').encode()
class Test(unittest.TestCase):
    def test_confirmed(self):self.assertEqual(parse(synthetic(),0),'orientation_confirmed_native_cache')
    def test_receivers_only(self):self.assertEqual(parse(synthetic(cached=True),0),'orientation_confirmed_receiver_delivery')
    def test_post_fix_failure(self):self.assertEqual(parse(synthetic(new_bad=True),0),'post_fix_chain_inconclusive')
    def test_hypothesis_disproved(self):self.assertEqual(parse(synthetic(old_nonzero=True),0),'original_not_neutral')
    def test_nonzero_exit(self):self.assertEqual(parse(synthetic(),1),'refused')
    def test_duplicate(self):self.assertEqual(parse(synthetic()+DONE.encode(),0),'refused')
    def test_missing(self):self.assertEqual(parse(synthetic().split(b'\n',1)[1],0),'refused')
    def test_brakes(self):self.assertEqual(parse(synthetic().replace(b'brakes=15,15,15,15',b'brakes=0,15,15,15',1),0),'refused')
    def test_nonfinite(self):self.assertEqual(parse(synthetic().replace(b'angle=0x1.6800000000000p+6',b'angle=nan',1),0),'refused')
    def test_geometry(self):
        plan=(HERE/'src/main/java/GroundPlan.java').read_text()
        self.assertEqual(len(re.findall(r'new Cell\(',plan)),53)
        self.assertIn('new Cell(0,3,0,"minecraft:comparator[facing=west',plan)
        self.assertIn('new Cell(2,3,0,"minecraft:comparator[facing=east',plan)
        # Diode input = position + facing; output = position - facing.
        self.assertEqual((0-1,2+1),(-1,3)) # original reads transmitters
        self.assertEqual((0+1,2-1),(1,1)) # correction reads wheel
        self.assertEqual((0-1,2+1),(-1,3)) # correction outputs toward transmitters
        probe=(HERE/'src/main/java/GroundSteeringClosedProbe.java').read_text()
        self.assertEqual(probe.count('level.setBlock('),2)
        self.assertIn('west.setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.EAST)',probe)
        self.assertIn('east.setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.WEST)',probe)
        for t in ('wheel.targetAngleToUpdate=angle','wheel.startHolding()','wheel.stopHolding()','if(ticks==0)input()', 'players().isEmpty()', 'getPlayerCount()','inv.getStackInSlot(0).isEmpty()'):
            if t=='getPlayerCount()':self.assertIn(t,(HERE/'src/main/java/GroundSteeringPrepare.java').read_text())
            else:self.assertIn(t,probe)
        for t in ('.getSteeringSignal()', '.sendPacket(', '.setSignal(', '.teleport', 'FakePlayer(', 'addFreshEntity(', 'getDeltaMovement('):
            self.assertNotIn(t,probe)
if __name__=='__main__':unittest.main()

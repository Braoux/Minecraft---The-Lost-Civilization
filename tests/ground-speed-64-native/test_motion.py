from pathlib import Path
import re,unittest,hashlib,gzip,struct,tempfile
from parse_result import parse,persisted_forced_empty,NAMESPACE,TICKETS,REMOVED,STAGES,LENGTH
HERE=Path(__file__).resolve().parent
def synthetic(fail='',reason='completed'):
    lines=[NAMESPACE,TICKETS];fuel=1600
    for s in STAGES:
        if reason!='completed' and s not in ('fuel','release','straight','brake'):continue
        n=5 if s=='fuel' else 3 if s=='release' else LENGTH[s]
        for i in range(1,n+1):
            fuel-=1
            if s=='fuel':
                f=0 if i==1 else 1602-i
                fuel=f
                gen=0 if i<=2 else 32
                lit=int(i>=3);steady=max(0,i-2)
            else:gen=32;lit=1;steady=3
            q=int(s in ('straight','left','right','neutral','brake'))
            step=(.12 if fail=='slow' else .18) if s in ('straight','left','right','neutral') else 0.
            yaw=.01 if s=='left' else -.01 if s=='right' else 0.
            if fail=='heading' and s=='right':yaw=.01
            if fail=='translation' and s=='left':step=0.
            if fail=='brake' and s=='brake':step=.03;q=0
            target=45. if s=='left' else -45. if s=='right' else 0.
            sig=-4 if s=='left' else 4 if s=='right' else 0
            cached=sig
            if fail=='cache' and s=='neutral':cached=4
            if fail=='fuel' and s=='right':fuel+=1
            b15=15 if s in ('fuel','brake') else 0;b0=0 if b15==15 else 15
            def h(x):return float(x).hex()
            lines.append(f'TLC_GROUND_SPEED_F_ROW stage={s} tick={i} qualified={q} step={h(step)} yaw={h(yaw)} forward={h(step)} lateral={h(0)} speed={h(step*20)} fuel={fuel} lit={lit} steady={steady} generated={h(gen)} engine={h(gen)} input={h(gen)} axle={h(-2*gen)} stress_enabled=1 capacity={h(2048 if gen else 0)} stress={h(2048 if gen else 0)} overstress=0 rpm={h(0)},{h(0)},{h(-2*gen)},{h(-2*gen)} limit=180 brake15={b15} brake0={b0} target={h(target)} internal={h(target)} angle={h(target)} held={int(s in ("left","right"))} native={sig},{sig} cached={cached},{cached} eligible=1')
    lines+= [REMOVED,'TLC_GROUND_SPEED_F_DONE body=1 blocks=53 actor=0 fuel_inserted=1 result='+reason,'Stopping server','All dimensions are saved']
    return ('\n'.join(lines)+'\n').encode()
def nbt(values=()):
    def name(n):
        b=n.encode();return struct.pack('>H',len(b))+b
    return b'\x0a'+name('')+b'\x03'+name('DataVersion')+struct.pack('>i',3955)+b'\x0a'+name('data')+b'\x0c'+name('Forced')+struct.pack('>i',len(values))+b''.join(struct.pack('>q',x) for x in values)+b'\x00\x00'
class Test(unittest.TestCase):
    def test_motion(self):
        status,metrics=parse(synthetic(),0)
        self.assertEqual(status,'native_64_trajectory_proven_gain_at_least_1p5')
        self.assertAlmostEqual(metrics['straight']['avg_bps'],3.6)
        self.assertGreater(metrics['left']['yaw_deg'],2)
        self.assertLess(metrics['right']['yaw_deg'],-2)
    def test_gain_below_target(self):self.assertEqual(parse(synthetic('slow'),0)[0],'native_64_trajectory_proven_gain_below_target')
    def test_overstress(self):
        raw=synthetic().replace(b'stress_enabled=1 capacity=0x1.0000000000000p+11 stress=0x1.0000000000000p+11 overstress=0',b'stress_enabled=1 capacity=0x1.0000000000000p+11 stress=0x1.1000000000000p+11 overstress=1',1)
        self.assertEqual(parse(raw,0)[0],'engine_startup_unproven')
    def test_startup_lit_guard(self):
        self.assertEqual(parse(synthetic().replace(b'fuel=1599 lit=1 steady=1',b'fuel=1599 lit=0 steady=1',1),0)[0],'refused')
    def test_startup_steady(self):
        self.assertEqual(parse(synthetic().replace(b'fuel=1599 lit=1 steady=1',b'fuel=1599 lit=1 steady=2',1),0)[0],'engine_startup_unproven')
    def test_opposite(self):self.assertEqual(parse(synthetic('heading'),0)[0],'opposite_trajectory_not_proven')
    def test_translation(self):self.assertEqual(parse(synthetic('translation'),0)[0],'translation_not_proven_left')
    def test_neutral_cache(self):self.assertEqual(parse(synthetic('cache'),0)[0],'steering_window_unsettled_neutral')
    def test_brake(self):self.assertEqual(parse(synthetic('brake'),0)[0],'native_brake_unsettled')
    def test_fuel_tick(self):self.assertEqual(parse(synthetic('fuel'),0)[0],'native_engine_ticks_not_proven')
    def test_early_stop(self):self.assertEqual(parse(synthetic(reason='safety_brake'),0)[0],'diagnostic_safety_brake_brake_stopped')
    def test_cleanup_missing(self):self.assertEqual(parse(synthetic().replace((REMOVED+'\n').encode(),b''),0)[0],'refused')
    def test_clean_stop_missing(self):self.assertEqual(parse(synthetic().replace(b'All dimensions are saved',b''),0)[0],'refused')
    def test_exit(self):self.assertEqual(parse(synthetic(),1)[0],'refused')
    def test_persisted_empty(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'chunks.dat';p.write_bytes(gzip.compress(nbt()))
            self.assertTrue(persisted_forced_empty(p))
            p.write_bytes(gzip.compress(nbt((1,))));self.assertFalse(persisted_forced_empty(p))
            p.write_bytes(gzip.compress(nbt()+b'x'));self.assertFalse(persisted_forced_empty(p))
    def test_source_geometry(self):
        plan=(HERE/'src/main/java/GroundPlan.java').read_bytes()
        self.assertEqual(hashlib.sha256(plan).hexdigest(),'8145a46416e81d293873122e53d8f2baf439619e35a76ecc57bd78bf0f5e9059')
        original=plan.replace(b'new Cell(0,1,1,"simulated:white_portable_engine',b'new Cell(0,0,1,"simulated:white_portable_engine').replace(b'new Cell(1,0,1,"minecraft:oak_planks","frame"',b'new Cell(1,0,1,"create:cogwheel[axis=x]","engine_input"').replace(b'new Cell(1,1,1,"create:large_cogwheel[axis=x]","engine_input"',b'new Cell(1,1,1,"minecraft:oak_planks","frame"')
        self.assertEqual(hashlib.sha256(original).hexdigest(),'16fb27c46c427097afcc6699c4734b6a43f966d326ac849b6e385b629e2092f5')
        p=(HERE/'src/main/java/GroundMotionProbe.java').read_text()
        host=(HERE/'src/main/java/GroundSteeringPrepare.java').read_text()
        self.assertIn('emptyTime.getInt(level)==0',p)
        self.assertIn('key==BlockStateProperties.LIT&&c.role().equals("engine")&&at.equals(enginePos)',p)
        self.assertIn('motorStable>=3',p)
        self.assertIn('b==-2f*a',p);self.assertIn('!overStressed()&&stress>0f&&cap>=stress',p)
        self.assertIn('TLC_GROUND_SPEED_F_STATE_REFUSED cell=',p)
        self.assertIn('inv.insertItem(0,coal,false)',p);self.assertIn('.pull(s,level,leverPos,null)',p)
        self.assertIn('for(int x=-2;x<=1;x++)for(int z=-4;z<=3;z++)',host)
        self.assertIn('level.setChunkForced(x,z,true)',host);self.assertIn('level.setChunkForced(ChunkPos.getX(key),ChunkPos.getZ(key),false)',host)
        self.assertIn('e.getServer()==server&&ticketAttempt',host)
        for t in ('.resetEmptyTime(','.applyImpulse','.addLinearAndAngularVelocity(','.teleport(','.getSteeringSignal(','.updateTargetAngle(','.setCurrentBurnTime(','.setSuperHeated(','FakePlayer(','.sendPacket(','.setSignal('):
            self.assertNotIn(t,p+host)
if __name__=='__main__':unittest.main()

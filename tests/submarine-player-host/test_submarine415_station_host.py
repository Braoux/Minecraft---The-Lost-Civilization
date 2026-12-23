"""Pure fixture/protocol agreement, not Minecraft/Java compilation."""
import hashlib,json,re,unittest
from pathlib import Path
from submarine415_station import build,validate,HULL_PIN
ROOT=Path(__file__).parent
def verify(source,plan):
    cells=[{"at":list(map(int,p[:3])),"state":json.loads(p[3])}
      for p in re.findall(r'new Cell\((-?\d+),(-?\d+),(-?\d+),("(?:[^"\\]|\\.)*")\)',source)]
    boxes=[{"min":list(map(int,p[:3])),"max":list(map(int,p[3:6])),"state":json.loads(p[6])}
      for p in re.findall(r'new Box\((-?\d+),(-?\d+),(-?\d+),(-?\d+),(-?\d+),(-?\d+),("(?:[^"\\]|\\.)*")\)',source)]
    boards=[{"at":list(map(int,p[:3])),"lines":json.loads("["+p[3]+"]")}
      for p in re.findall(r'new Board\((-?\d+),(-?\d+),(-?\d+),new String\[\]\{([^}]+)\}\)',source)]
    assert cells==[{k:r[k] for k in ("at","state")} for r in plan["hull"]]
    assert boxes==[{k:r[k] for k in ("min","max","state")} for r in plan["static"]]
    assert boards==plan["signs"]
    assert source.count("TLC_SUB415_STATION_SETUP_ONLY_PASS")==1
    assert 'expectedCold.equals(identity)' in source
    assert 'phase=cold?5:4' in source
    cold=source[source.index('if(phase==5)'):source.index('if(phase==4)')]
    assert all(term not in cold for term in ('assemble()', 'fill()', 'setBlock(', 'installDry(', 'authorPanelTarget('))
    assert 'begin("cold_observation");identity();mappedCorners(false);coldFixed();stopped(center,true)' in cold
    assert 'if(elapsed==21)' in cold
    assert "dive=0 player_ready=0 reset=0" in source
    assert "FakePlayer" not in source and ".teleport" not in source and 'getMethod("apply"' not in source
    assert "addRegionTicket(T,c,2,c,false)" in source
    assert source.index("journal(attempt")<source.index("addRegionTicket(T,c,2,c,false)")<source.index("begin(\"dry_static_write\")")
    assert "removeRegionTicket(T,c,2,c,false)" in source
    assert "isPositionTicking(c.toLong())" in source and "now-waitStart<=200" in source
    assert "root.getFileName().toString().equals(WORLD+\"-\"+nonce)" in source
    assert "root.toRealPath().equals(root)" in source and "Path.of(\".\").toRealPath().equals(root)" in source
    assert "p.serverPort==0" in source and "players.getWhiteListNames().length==0" in source
    assert "!p.enableRcon" in source and "!p.enableQuery" in source and "!p.enableStatus" in source
    assert "level.getSeed()==SEED" in source and "instanceof FlatLevelSource" in source
    assert "mod(\"create_submarine\",\"3.4.8\")" in source and "!ModList.get().isLoaded(\"tlc_gametest\")" in source
    assert source.index("stopped(ANCHOR,false)")<source.index("for(Cell c:HULL)if(motor(c))put")
    assert "stopped(ANCHOR,true);" in source
    assert source.index("stopped(ANCHOR,true);")<source.index("begin(\"assembly\");assemble()")<source.index("begin(\"wet_install\");fill()")
    assert "Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE" in source and "Block.updateFromNeighbourShapes(initial,level,p)" in source
    assert "walls.size()==127" in source and "level.getBlockState(p).equals(resolved)" in source
    assert "Block.updateFromNeighbourShapes(planned,level,c.pos()).equals(planned)" in source
    assert "begin(\"dry_hull_shape\");verifyHullShape();need(completed==199)" in source
    assert "level.setBlock(p,wanted,Block.UPDATE_CLIENTS)" in source  # wet and motor not suppressed
    assert source.index("mappedCorners(true);stopped(center,true,false);")<source.index("private static void fill()")
    assert 'if(!mappedMotorReady)' in source and 'need(elapsed<40)' in source
    assert 'if(requireMotorNetwork)need(active)' in source
    assert 'boolean active=stopped(center,true,false);exactFixed(true);dryRing()' in source
    assert 'TLC_SUB415_MAPPED_MOTORS_READY motors=4 generated_nonzero=1 network_nonzero=1 downstream_zero=1' in source
    assert 'begin("wet_observation");identity();mappedCorners(false);stopped(center,true)' in source
    assert "now==lastTick+1" in source
    assert "need(count==1624)" in source and 'witnessedAir(new BlockPos(4,-31,-28),"reset")' in source
    witness=source[source.index('private static void witnessedAir('):source.index('private static boolean motor(')]
    assert 'BlockState observed=level.getBlockState(p);' in witness
    assert re.search(r'if\(!observed\.isAir\(\)\)\{[^{}]*need\(false\);\s*\}',witness)
    assert 'need(level.getBlockEntity(p)==null);' in witness
    assert "number(p,\"getSpeed\",float.class)==0" in source and "number(t,\"getClusterTotalAmount\",int.class)==0" in source
    assert 'number(panel,"activeTarget",int.class)==0' in source
    assert 'tag.putInt("TargetDepth",0)' in source and 'panel.loadWithComponents(tag,level.registryAccess())' in source
    assert 'number(panel,"pumpRate",float.class)==(double)0.66f' in source
    assert 'operation="panel_command";need(number(panel,"pumpCommand",int.class)==0);' in source
    assert source.index('authorPanelTarget();')<source.index('begin("dry_neighbor_notify")')
    assert 'number(prop,"getThrust",double.class)==0' in source
    assert "exactFixed(true);dryRing();" in source
    storage=source[source.index('private static BlockState stored('):source.index('private static void coldFixed()')]
    assert 'getChunkNow(p.getX()>>4,p.getZ()>>4)' in storage and 'chunk.getSections()' in storage
    assert 'section.getBlockState(p.getX()&15,p.getY()&15,p.getZ()&15)' in storage
    assert re.search(r'if\(!actual\.is\(Blocks.WATER\)\)\{[^{}]*need\(false\);\s*\}',storage)
    assert storage.index('if(!actual.is(Blocks.WATER))')<storage.index('BlockState projected=level.getBlockState(p)')
    assert 'need(projected.isAir());' in storage
    assert 'findStatic(tracker,"findSealedSublevel",' in storage and 'MethodType.methodType(UUID.class,Level.class,BlockPos.class)' in storage
    assert 'need(identity.equals(sealedAt.invoke(level,p)))' in storage
    assert 'for(BlockPos p:water){storedWater(p);count++;}' in storage and 'need(count==17383)' in storage
    assert 'exactFixed(true);dryRing();basinWater();' in source
    assert 'else {\n                        family="none";operation="cold_source_storage_air";need(stored(c.pos()).isAir());' in cold
    assert 'storage_water=17383 players=0' in source
    assert "getGeneratedSpeed" in source and 'Math.abs(number(level.getBlockEntity(mp),"getSpeed",float.class))>0' in source
class Tests(unittest.TestCase):
 def setUp(self):
  raw=(ROOT.parent.parent/"lab/playable/candidates/submarine415/submarine415-candidate.json").read_bytes()
  self.assertEqual(hashlib.sha256(raw).hexdigest(),HULL_PIN)
  self.plan=build(json.loads(raw)); self.source=(ROOT/"Submarine415StationEntry.java").read_text()
 def test_geometry(self):self.assertEqual(validate(self.plan),{"static":4117,"wet":17383,"source_hull":203,"signs":4,"verified":"geometry only"})
 def test_equivalent(self):verify(self.source,self.plan)
 def test_removed_cell(self):
  with self.assertRaises(AssertionError):verify(self.source.replace('new Cell(-3,-32,-13,"minecraft:iron_block"),','',1),self.plan)
 def test_wrong_water_gate(self):
  with self.assertRaises(AssertionError):verify(self.source.replace('stopped(ANCHOR,true);','',1),self.plan)
 def test_faked_player(self):
  with self.assertRaises(AssertionError):verify(self.source+"\nFakePlayer",self.plan)
 def test_target_setter(self):
  with self.assertRaises(AssertionError):verify(self.source+'\ngetMethod("apply")',self.plan)
 def test_false_claim(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("dive=0 player_ready=0 reset=0","dive=1 player_ready=1 reset=1"),self.plan)
 def test_tick_gap(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("now==lastTick+1","false"),self.plan)
 def test_storage_oracle_mutations(self):
  for old,new in (('if(!actual.is(Blocks.WATER)){','if(false){'),('need(identity.equals(sealedAt.invoke(level,p)))','need(true)'),('need(count==17383)','need(true)'),('exactFixed(true);dryRing();basinWater();','exactFixed(true);dryRing();')):
   with self.assertRaises(AssertionError):verify(self.source.replace(old,new,1),self.plan)
 def test_reset_inert(self):
  with self.assertRaises(AssertionError):verify(self.source.replace('witnessedAir(new BlockPos(4,-31,-28),"reset")',''),self.plan)
 def test_reset_air_and_be_guard(self):
  for old,new in (('if(!observed.isAir()){','if(false){'),('need(level.getBlockEntity(p)==null);','need(true);')):
   with self.assertRaises(AssertionError):verify(self.source.replace(old,new,1),self.plan)
 def test_root_nonce(self):
  with self.assertRaises(AssertionError):verify(self.source.replace('root.getFileName().toString().equals(WORLD+"-"+nonce)','true'),self.plan)
 def test_open_port(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("p.serverPort==0","p.serverPort==25565"),self.plan)
 def test_nonempty_whitelist(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("players.getWhiteListNames().length==0","true"),self.plan)
 def test_force_ticket(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("addRegionTicket(T,c,2,c,false)","addRegionTicket(T,c,2,c,true)"),self.plan)
 def test_enabled_rcon(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("!p.enableRcon","p.enableRcon"),self.plan)
 def test_no_wall_readback_learning(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("Block.updateFromNeighbourShapes(initial,level,p)","level.getBlockState(p)"),self.plan)
 def test_no_hull_shape_weakening(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("Block.updateFromNeighbourShapes(planned,level,c.pos()).equals(planned)","true"),self.plan)
 def test_water_unsuppressed(self):
  altered=self.source.replace("level.setBlock(p,wanted,Block.UPDATE_CLIENTS)","level.setBlock(p,wanted,Block.UPDATE_CLIENTS|Block.UPDATE_KNOWN_SHAPE)")
  with self.assertRaises(AssertionError):verify(altered,self.plan)
 def test_no_nonzero_depth(self):
  with self.assertRaises(AssertionError):verify(self.source.replace('tag.putInt("TargetDepth",0)','tag.putInt("TargetDepth",20)'),self.plan)
 def test_no_rate_zero_assumption(self):
  with self.assertRaises(AssertionError):verify(self.source.replace('number(panel,"pumpRate",float.class)==(double)0.66f','number(panel,"pumpRate",float.class)==0'),self.plan)
 def test_no_command_waiver(self):
  with self.assertRaises(AssertionError):verify(self.source.replace('operation="panel_command";need(number(panel,"pumpCommand",int.class)==0);','operation="panel_command";'),self.plan)
 def test_no_mapped_motor_warm_bound_waiver(self):
  with self.assertRaises(AssertionError):verify(self.source.replace('need(elapsed<40)','need(true)'),self.plan)
 def test_no_mapped_motor_final_waiver(self):
  with self.assertRaises(AssertionError):verify(self.source.replace('if(requireMotorNetwork)need(active)','if(requireMotorNetwork)need(true)'),self.plan)
if __name__=="__main__":unittest.main()

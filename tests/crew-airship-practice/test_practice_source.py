"""Offline exact source/geometry audit. No game, player, activation or flight proof."""
import hashlib,json,os,re,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'runtime/expedition-core/src/minecraft/java/fr/tlc/expedition/core/CrewAirshipPracticeRoles.java'
FIXTURE_SHA='cf665530da60d0a3ef0a6a5434ee5d6f036d7c3d6a8b9c18e2b83ccf52019db7'
class PracticeSource(unittest.TestCase):
 def setUp(self):self.source=SRC.read_text()
 def test_locked_practice_only(self):
    s=self.source;self.assertEqual(s.count('private static final boolean ACTIVATION=false;'),1)
    self.assertNotIn('ACTIVATION=true',s);self.assertEqual(s.count('CrewVoyageRoles.Mode.PRACTICE'),1)
    for forbidden in ('beginOrResume(','modelComplete(','observeContribution(','EVENT_BUS','teleport(','.setTrackingSubLevel(','.setPos(','setDeltaMovement(','applyImpulse','System.out','getGameProfile().getName()'):
        self.assertNotIn(forbidden,s)
 def test_server_player_identity(self):
    for required in ('p.getClass()==ServerPlayer.class','list.getPlayer(p.getUUID())==p','p.connection.isAcceptingMessages()','server.enforceSecureProfile()','props.onlineMode','list.isWhiteListed(p.getGameProfile())','!list.isOp(p.getGameProfile())','GameType.ADVENTURE','!p.isPassenger()'):
        self.assertIn(required,self.source)
 def test_independent_current_geometry(self):
    s=self.source
    for required in ('pose.transformPositionInverse(world)','Sable.HELPER.getTrackingSubLevel(p)!=b','support.equals(h.getBlockPos())','h.getDirection()==Direction.UP','Blocks.SPRUCE_PLANKS','level.clip(new ClipContext','target.equals(h.getBlockPos())','Math.min(3.0,p.blockInteractionRange())','Sable.HELPER.getContaining(level,pos)==b'):
        self.assertIn(required,s)
    self.assertNotIn('p.onGround()',s);self.assertNotIn('sable$getCollisionInfo()',s)
 def test_server_motion_not_client_flag(self):
    for required in ('RigidBodyHandle.of(b)','handle.getLinearVelocity(new Vector3d())','handle.getAngularVelocity(new Vector3d())','now==motionTick+1','stillTicks==DWELL','center.y>=80.0&&center.y<=81.0'):
        self.assertIn(required,self.source)
 def test_distinct_gestures_no_toggle(self):
    for required in ('InteractionHand.MAIN_HAND','PlayerInteractEvent.LeftClickBlock.Action.START','roles.claim(','roles.offerExchange(','roles.acceptExchange(','roles.release(','p.getMainHandItem().isEmpty()&&p.getOffhandItem().isEmpty()'):
        self.assertIn(required,self.source)
 @unittest.skipUnless(os.environ.get('TLC_CREWAIR_FIXTURE'),'supply exact geometry fixture to compare')
 def test_exact_native_fixture(self):
    raw=Path(os.environ['TLC_CREWAIR_FIXTURE']).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),FIXTURE_SHA)
    f=json.loads(raw);cells={(c['x'],c['y'],c['z']):c['state'] for c in f['cells']}
    self.assertEqual(len(cells),649)
    expected={(x,z) for x in range(-4,5) for z in range(-7,8) if cells.get((x,0,z))=='minecraft:spruce_planks' and (x,1,z) not in cells and (x,2,z) not in cells}
    candidate={(x,z) for x in range(-4,5) for z in range(-7,8) if abs(z)<=5 and abs(x)<=2 and (abs(z)<5 or abs(x)<=1)}
    self.assertEqual(len(candidate),51);self.assertEqual(candidate,expected);self.assertIn('Math.abs(z)<=5&&Math.abs(x)<=2&&(Math.abs(z)<5||Math.abs(x)<=1)',self.source)
    for k,role,block in [('lift','DRIVER','LECTERN'),('navigation','NAVIGATION','CARTOGRAPHY_TABLE'),('power','ENGINEER','BARREL'),('expedition','OPERATIONS','CRAFTING_TABLE')]:
        x,y,z=f['stations'][k];self.assertIn(f'new BlockPos({x},{y},{z}),new Station(CrewVoyageRoles.Role.{role},Blocks.{block})',self.source)
        self.assertTrue(cells[x,y,z].startswith('minecraft:'+block.lower()))
if __name__=='__main__':unittest.main()

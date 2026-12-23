"""Offline guard assertions; not runtime Minecraft verification."""
import hashlib,re,unittest
from pathlib import Path
R=Path(__file__).parent
JAVA=R/'src/main/java/fr/tlc/acoustic/lab'
HOST=(JAVA/'AcousticHost.java').read_text(); FIX=(JAVA/'AcousticFixture.java').read_text()
class Guard(unittest.TestCase):
 def test_locked(self):
  self.assertEqual(HOST.count('private static final boolean ACTIVATION=false;'),1)
  self.assertIn('if(!armed())return;',HOST); self.assertIn('return ACTIVATION&&Set.of("seed","cold","player").contains(MODE);',HOST)
 def test_closed_distinct_player_profile(self):
  self.assertEqual(HOST.count('p.onlineMode&&p.enforceSecureProfile&&(!MODE.equals("player")||s.enforceSecureProfile())'),2)
  self.assertEqual(HOST.count('p.serverIp.equals("127.0.0.1")&&(MODE.equals("player")?p.serverPort==25588:p.serverPort==0)'),2)
  self.assertEqual(HOST.count('ps.getWhiteListNames().length==0'),2)
  self.assertIn('configured=1 effective=not_tested actors=0',HOST)
  self.assertIn('!(p instanceof FakePlayer)',HOST);self.assertIn('ps.getPlayer(p.getUUID())==p&&ps.isWhiteListed(p.getGameProfile())',HOST)
 def test_closed_actor_refusal(self):
  self.assertIn('stage=Stage.ACTOR_INTERFERENCE;need(s.getPlayerList().getPlayers().isEmpty()&&l.players().isEmpty()&&l.getForcedChunks().isEmpty());',HOST)
  self.assertIn('stage=Stage.ACTOR_INTERFERENCE;refusal();active=null;l.getServer().halt(false);',HOST)
 def test_seed_pending_before_mutation(self):
  self.assertLess(HOST.index('stage=Stage.SEED_PREFLIGHT;fixture.preflight(l);'),HOST.index('newFile(root.resolve(".acoustic-pending")'))
  self.assertLess(HOST.index('newFile(root.resolve(".acoustic-pending")'),HOST.index('stage=Stage.INSTALL;fixture.install(l)'))
  self.assertIn('StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS',HOST)
  self.assertNotIn('Files.delete',HOST)
 def test_cold_and_player_no_restore_rewrite(self):
  self.assertEqual(HOST.count('fixture.install(l)'),1)
  self.assertIn('stage=Stage.COLD_VERIFY;need(absent(root.resolve(".acoustic-player-entered")));fixture.verify(l);settle=l.getGameTime()+40;',HOST)
  self.assertIn('if(absent(opened)){fixture.verify(l);newFile(opened,playerSeal);}',HOST)
  self.assertIn('else need(read(opened,160).equals(playerSeal));',HOST)
 def test_recipe_and_readback(self):
  self.assertIn('0a1661e632b0304bc46177a97f7a0676526efdc8af9a641e9f43a2c0c4cf29b1',FIX)
  self.assertIn('out.before.size()==1518&&out.writes.size()==129',FIX)
  self.assertIn('for(BlockPos p:out.writes.keySet())need(out.before.get(p).isAir());',FIX)
  self.assertIn('jukebox.getTheItem().isEmpty()',FIX);self.assertIn('ItemStack.matches(barrel.getItem(i),expected)',FIX)
  self.assertIn('Block.updateFromNeighbourShapes',FIX);self.assertIn('l.getEntitiesOfClass(Entity.class,whole()).isEmpty()',FIX)
 def test_bounded_diagnostics_no_listener_claim(self):
  self.assertIn('stage="+stage+" fixture="+(fixture==null?"NONE":fixture.phase())',HOST)
  self.assertEqual(HOST.count('players=0 listening=0'),2)
  self.assertNotIn('failure.getMessage',HOST);self.assertNotIn('printStackTrace',HOST)
  for bad in ('playSound(', 'getSoundManager(', 'DatagramSocket(', 'Socket(', 'VoiceChat', 'registerCommand', 'getName().getString()'):
   self.assertNotIn(bad,HOST+FIX)
if __name__=='__main__':unittest.main()

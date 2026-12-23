"""Static source guard checks only, no game/actor proof."""
from pathlib import Path
import unittest
BASE=Path(__file__).parent/'src/main/java/fr/tlc/camp/lab'
H=(BASE/'CampHomeHost.java').read_text();F=(BASE/'CampFixture.java').read_text()
class Guards(unittest.TestCase):
 def test_inactive(self):self.assertIn('private static final boolean ACTIVATION=false;',H)
 def test_seed_before_write(self):
  self.assertLess(H.index('fixture.preflight(l);'),H.index('newFile(root.resolve(".camp-pending")'))
  self.assertLess(H.index('newFile(root.resolve(".camp-pending")'),H.index('set(false,s)'))
  self.assertIn('need(absent(root.resolve(".camp-pending"))&&absent(root.resolve(".camp-ready"))',H)
  self.assertNotIn('Files.delete(',H)
 def test_cold_identity(self):
  for s in ('identities=ready();','fixture.verifyStatic(l,identities);','fixture.verify(l,identities);','same_uuids=2','read(root.resolve(".camp-pending"),160)'):
   self.assertIn(s,H)
  self.assertIn('need(observed.equals(ids.get(index++)))',F)
 def test_cold_two_bounded_full_checks(self):
  self.assertIn('coldInitialPending=true;settle=l.getGameTime()+40;',H)
  self.assertIn('stage=Stage.COLD_ENTITY_VERIFY;fixture.verify(l,identities);',H)
  self.assertIn('coldInitialPending=false;settle=l.getGameTime()+40;return;',H)
  self.assertIn('settle=-1;stage=Stage.SETTLE_VERIFY;fixture.verify(l,identities);',H)
  self.assertIn('void verifyStatic(ServerLevel l,List<UUID> ids)',F)
  self.assertIn('verifyStatic(l,ids);',F)
 def test_scope_and_actor(self):
  for s in ('root.isAbsolute()&&root.normalize().equals(root)','p instanceof FakePlayer','p.connection.isAcceptingMessages()','ps.isWhiteListed(p.getGameProfile())','(!MODE.equals("player")||s.enforceSecureProfile())','p.serverLevel()==active','need(scoped(l));'):
   self.assertIn(s,H)
  self.assertEqual(H.count('"unix:nlink"'),2)
 def test_native_animals_stock(self):
  for s in ('EntityType.WOLF','EntityType.CAT','a.setPersistenceRequired()','l.noCollision(a)&&l.addFreshEntity(a)','!a.isTame()','a.getOwnerUUID()==null','a.isPersistenceRequired()','!a.isBaby()','ItemStack.matches(box.getItem(i),expected)'):
   self.assertIn(s,F)
 def test_closed_config_and_no_actor(self):
  self.assertIn('p.onlineMode&&p.enforceSecureProfile&&(!MODE.equals("player")||s.enforceSecureProfile())',H)
  self.assertIn('need(p.spawnAnimals&&s.isSpawningAnimals());',H)
  self.assertIn('p.spawnAnimals&&s.isSpawningAnimals()&&(!MODE.equals("player")||s.enforceSecureProfile())',H)
  self.assertIn('need(!l.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING));',H)
  self.assertIn('"127.0.0.1".equals(s.getLocalIp())',H)
  self.assertIn('effective=not_tested actors=0',H)
  self.assertIn('stage=Stage.ACTOR_INTERFERENCE;refusal();active=null;l.getServer().halt(false);',H)
 def test_animal_lookup_diagnostic_not_acceptance(self):
  for marker in ('ANIMAL_ID_NOT_LOADED','ANIMAL_ID_NOT_ALIVE','ANIMAL_OUTSIDE_REGION','ANIMAL_QUERY_MISMATCH'):
   self.assertIn('Phase.'+marker,F)
  self.assertIn('Entity actual=l.getEntity(id);',F)
  self.assertIn('whole().intersects(actual.getBoundingBox())',F)
  self.assertIn('phase=Phase.ANIMAL_COUNT_LOW;need(false);',F)
  self.assertEqual(F.count('l.addFreshEntity(a)'),1)
 def test_terminal(self):
  self.assertIn('active=null;s.halt(false);',H)
  self.assertIn('l.getSharedSpawnPos().equals(xyz(4,1,4))',F)
  self.assertNotIn('setTame(',F)
if __name__=='__main__':unittest.main()

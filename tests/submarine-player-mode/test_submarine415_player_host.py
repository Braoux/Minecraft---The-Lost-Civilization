"""Pure source agreement checks, no Java or game runtime."""
import pathlib,re,unittest
B=pathlib.Path(__file__).parent
S=(B/'Submarine415PlayerHost.java').read_text()
REF=B.parent/'submarine-player-host/Submarine415StationEntry.java'
R=REF.read_text()
def extract(s,n):
 return re.search(r'(?ms)^    private static [^\n]*?\b'+n+r'\([^\n]*\)[^\n]*\{.*?(?=^    (?:private|public) static |^\})',s).group().strip()
class Test(unittest.TestCase):
 def test_locked(self):
  self.assertIn('ACTIVATION_REVIEWED=false',S);self.assertIn('SEED_SHA256="UNSEALED"',S)
  self.assertIn('need(ACTIVATION_REVIEWED&&Boolean.getBoolean(P+"armed")&&SEED_SHA256.matches("[a-f0-9]{64}"))',S)
 def test_geometry_pinned(self):
  for n in ('STATIC','HULL','BOARDS'):
   pat=r'(?ms)^    private static final [^\n]*?\[\] '+n+r'=\{.*?^    \};'
   self.assertEqual(re.search(pat,S).group(),re.search(pat,R).group())
 def test_exact_native_predicates(self):
  for n in ('buildMaps','dryRing','exactFixed','coldBody','stored','storedWater','basinWater','coldFixed','identity','mappedCorners','stopped'):
   self.assertEqual(extract(S,n),extract(R,n),n)
 def test_no_author_or_effect(self):
  for forbidden in ('setBlock(','assembleBlocks','authorPanelTarget','installDry(','fill()','notifyCells(','putFixture(','loadWithComponents(','setChanged(','teleport','tellTruth(','setDefaultSpawnPos','FakePlayerFactory'):
   self.assertNotIn(forbidden,S)
 def test_live_scope(self):
  self.assertIn('p.serverPort==(smoke?0:25565)',S);self.assertIn('p.maxPlayers==(smoke?1:4)',S)
  self.assertIn('readRoster().equals(roster)',S);self.assertIn('players.getOps().getUserList().length==0',S)
  self.assertIn('!ModList.get().isLoaded("tlc_sub415_station_host")',S);self.assertIn('!ModList.get().isLoaded("tlc_gametest")',S)
 def test_receipt(self):
  self.assertIn('archivePin.equals(SEED_SHA256)',S);self.assertIn('hex(raw).equals(pin)',S);self.assertIn('expectedCold.toString().equals(expected)',S)
  self.assertIn('qpin.matches("[a-f0-9]{64}")&&hex(q).equals(qpin)',S);self.assertIn('host_jar_sha256=',S)
  self.assertIn('unix:nlink',S);self.assertIn('StandardOpenOption.CREATE_NEW',S)
 def test_no_actor_and_ticket_lifecycle(self):
  self.assertIn('if(ready)return;noActors()',S);self.assertIn('if(smoke||!ready||stopping||p instanceof FakePlayer)',S)
  self.assertIn('need(now-waitStart<=200)',S);self.assertIn('need(elapsed<40)',S);self.assertIn('if(elapsed==21)',S)
  self.assertLess(S.index('journal(root.resolve("player-init.started")'),S.index('addRegionTicket(T,c,2,c,false)'))
  self.assertLess(S.index('release();need(held.isEmpty()'),S.index('journal(root.resolve("player-init.ready")'))
  self.assertLess(S.index('journal(root.resolve("player-init.ready")'),S.index('ready=true;phase=0'))
  self.assertIn('if(smoke){stopping=true;server.halt(false);}',S)
 def test_post_ready_stock(self):
  self.assertIn('guardServer();if(ready)return;noActors()',S)
  self.assertIn('list.getWhiteList().isWhiteListed(p.getGameProfile())',S)
  self.assertIn('samples=21 same_uuid=1 corners=1624 storage_water=17383 players=0 author=0',S)
if __name__=='__main__':unittest.main()

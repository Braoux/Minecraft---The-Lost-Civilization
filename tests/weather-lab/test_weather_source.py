"""Static source checks only. Native weather, client and host authority unqualified."""
from pathlib import Path
import unittest
BASE=Path(__file__).parent/'src/main/java/fr/tlc/weather/lab'
L=(BASE/'WeatherLab.java').read_text();M=(BASE/'WeatherLabMod.java').read_text()
class Guards(unittest.TestCase):
 def test_inactive(self):self.assertIn('private static final boolean ACTIVATION=false;',M)
 def test_boot_order(self):
  self.assertLess(M.index('WeatherLab.preflight(l,false);'),M.index('exclusiveMarker(installing,attempt);'))
  self.assertLess(M.index('exclusiveMarker(installing,attempt);'),M.index('WeatherLab.install(l);'))
  self.assertLess(M.index('WeatherLab.install(l);'),M.index('RULE_DOMOBSPAWNING).set(false,s)'))
  self.assertLess(M.index('RULE_DOFIRETICK).set(false,s)'),M.index('exclusiveMarker(ready,marker);'))
  self.assertIn('nativeFile(installing,attempt);nativeFile(ready,marker);',M)
 def test_root(self):
  self.assertIn('root.isAbsolute()&&root.normalize().equals(root)',M)
  self.assertEqual(M.count('"unix:nlink"'),2)
 def test_actor(self):
  for s in ('p instanceof FakePlayer','p.connection.isAcceptingMessages()','isWhiteListed(p.getGameProfile())','!p.isSpectator()','s.usesAuthentication()','s.enforceSecureProfile()','e.getLevel()!=level','e.getHitVec().getBlockPos().equals(e.getPos())'):
   self.assertIn(s,L)
 def test_secure_profile_scope(self):
  self.assertIn('props.onlineMode&&props.enforceSecureProfile',M)
  self.assertIn('if(MODE.equals("player"))need(s.enforceSecureProfile());',M)
  self.assertIn('!p.onlineMode||!p.enforceSecureProfile||(!smoke&&!s.enforceSecureProfile())',L)
  self.assertIn('if(smoke&&(!ps.getPlayers().isEmpty()||!level.players().isEmpty()))return false;',L)
  self.assertIn('ps.getPlayers().isEmpty()',M)
  self.assertIn('MODE.equals("smoke")?props.serverPort==0:props.serverPort==25586',M)
  self.assertIn('MODE.equals("smoke")?ps.getWhiteListNames().length==0',M)
 def test_shelter(self):
  self.assertIn('fixtureIntact()&&!global.isEmpty()',L)
  self.assertIn('if(a==Action.STORM&&!allSheltered())',L)
  self.assertIn('if(expectedThunder&&!allSheltered())',L)
  self.assertIn('if(!scoped()||!fixtureIntact()){refuseOwned(l);return;}',L)
 def test_weather(self):
  self.assertIn('setWeatherParameters(0,12000,true,true)',L)
  self.assertIn('setWeatherParameters(12000,0,false,false)',L)
  self.assertIn('setDayTime(6000L)',L)
  self.assertIn('level.isRainingAt(OUTSIDE)==expectedRain',L)
 def test_terminal(self):
  self.assertIn('if(++smokeStep==SMOKE.length){due=-1;System.out.println("TLC_WEATHER_SMOKE_PASS states=6 actors=0 client=0");disable();l.getServer().halt(false);}',L)
  self.assertIn('if(!l.getServer().getPlayerList().getPlayers().isEmpty()||!l.players().isEmpty())',L)
if __name__=='__main__':unittest.main()

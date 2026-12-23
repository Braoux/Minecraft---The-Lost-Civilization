#!/usr/bin/env python3
"""Static exact source checks; neither compilation nor game execution."""
import ast,hashlib,unittest
from pathlib import Path
B=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def setUp(self):self.j=(B/"CivilAirFallbackHost.java").read_text(encoding="utf-8")
 def test_receipt(self):
  self.assertIn("cf834d1d91dcf9098d8bf919989d08d8944821e37c3ff4712c857f8901f4bf15",self.j)
 def test_no_spawn_or_mutation_of_aircraft(self):
  for token in ("moveTo(","addFreshEntity(","setItem(",".setDeltaMovement("):self.assertNotIn(token,self.j)
 def test_real_native_stock_gate(self):
  for token in ("checkFuel(plane);checkFuel(airship)","e.onGround()","same_uuid=2 idle_samples=21 actors=0 fuel=64 gameplay=0","now-start==20","now-start==40"):self.assertIn(token,self.j)
 def test_offline_smoke(self):
  for token in ('mode==Mode.SMOKE)server.halt(false)','ps.getPlayerCount()==0','p.serverPort==(player?25565:0)','!p.enableRcon&&!p.enableQuery&&!p.enableStatus','ps.getOps().getUserList().length==0'):self.assertIn(token,self.j)
 def test_fresh_clone(self):
  for token in ('!exists(INIT)&&!exists(READY)','StandardOpenOption.CREATE_NEW','control.toRealPath().equals(control)'):self.assertIn(token,self.j)
 def test_player_scope(self):
  for token in ('server.usesAuthentication()','p.enforceWhitelist','GameType.ADVENTURE','!p.isCreative()&&!p.isSpectator()','phase!=Phase.DONE','e.setCanceled(true)','level.getWorldBorder().setSize(384)'):self.assertIn(token,self.j)
 def test_native_qualification(self):
  for token in ("hostJarSha256","qualificationSha256","fileDigest(root.resolve(\"mods/tlc-civilair-player-host.jar\")","same_path_docker=1","expected.equals(exact(qualification,512))","qualificationSha.equals(fileDigest(qualification,512))","!Files.exists(qualification,LinkOption.NOFOLLOW_LINKS)"):self.assertIn(token,self.j)
 def test_exact_authenticated_adventure(self):
  for token in ("p.forceGameMode","ps.isWhiteListed(p.getGameProfile())","ps.getPlayer(p.getUUID())==p","p.getUUID().equals(p.getGameProfile().getId())","p.gameMode.getGameModeForPlayer()==GameType.ADVENTURE","!admitted(p)"):self.assertIn(token,self.j)
if __name__=="__main__":unittest.main()

"""Pure exact civilian fallback source/profile checks. No native Minecraft."""
import hashlib,json,re,unittest
from pathlib import Path
ROOT=Path(__file__).parent
PROFILE=ROOT/"modrinth.index.json"
SOURCE=ROOT/"CivilAirFallbackHost.java"
def verify(source,profile):
 assert profile["dependencies"]=={"minecraft":"1.21.1","neoforge":"21.1.268"} and len(profile["files"])==1
 f=profile["files"][0]
 assert f["path"]=="mods/immersive_aircraft-neoforge-1.7.0+1.21.1.jar" and f["fileSize"]==2543237
 assert f["hashes"]["sha1"]=="5cf33cd634a88ec5728668bf13421645f11fbbe4"
 assert f["hashes"]["sha512"]=="a5dbd47dc22aaaeb7bc0151af98ae8b1c53b41e6fb14ada56586dc721142e51f95a681dff146f2f93df011e63ef74e6cc475be20124713ff2c4134cd2ce66294"
 assert f["env"]=={"client":"required","server":"required"} and f["downloads"]==["https://cdn.modrinth.com/data/x3HZvrj6/versions/xO17G766/immersive_aircraft-neoforge-1.7.0%2B1.21.1.jar"]
 ids=re.findall(r'"immersive_aircraft:([a-z_]+)"',source)
 assert sorted(ids)==["airship","biplane"]
 assert source.count("level.addFreshEntity(")==1 and "plane=place(A);airship=place(B);" in source
 assert 'new Spec(BIPLANE,"immersive_aircraft.entity.BiplaneEntity",-32.5,0.5,-90,1)' in source
 assert 'new Spec(AIRSHIP,"immersive_aircraft.entity.AirshipEntity",0.5,24.5,0,2)' in source
 assert 'new ItemStack(Items.COAL,FUEL)' in source and "FUEL=32" in source and "inv.canPlaceItem(i,coal)" in source
 assert '"boiler"' in source and "FuelSlotDescription" in source and "else must(item.isEmpty())" in source
 assert "GameType.ADVENTURE" in source and "ps.getOps().getUserList().length==0" in source and "ps.getWhiteListNames().length==0" in source
 assert 'p.serverPort==0' in source and "!p.enableRcon&&!p.enableQuery&&!p.enableStatus" in source
 assert '!ModList.get().isLoaded("create")&&!ModList.get().isLoaded("sable")' in source
 assert 'FakePlayer' not in source and '.teleport' not in source and "setInputs(" not in source and "setDeltaMovement(" not in source
 assert source.count(".moveTo(")==1 and source.index("e.moveTo(")<source.index("level.addFreshEntity(")
 assert "getPassengers().isEmpty()" in source and "getPassengerSpace" in source
 assert "root.getFileName().toString().equals(WORLD+\"-\"+nonce)" in source and "root.toRealPath().equals(root)" in source
 assert "journal(ATTEMPT" in source and source.index("journal(ATTEMPT")<source.index("addRegionTicket(T,pos,2,pos,false)")
 assert "removeRegionTicket(T,p,2,p,false)" in source and "isPositionTicking(p.toLong())" in source
 assert "held.size()==40" in source and "now-waitStart<=200" in source and "now==last+1" in source
 assert "saveEverything(true,true,true)" in source and "IOUtilities.waitUntilIOWorkerComplete()" in source
 assert "level.getEntity(planeId)" in source and "level.getEntity(airshipId)" in source
 assert "planeId.equals(plane.getUUID())" in source and "airshipId.equals(airship.getUUID())" in source
 assert "e.onGround()&&e.getDeltaMovement().length()<=0.03" in source
 assert "gameplay=0" in source and "journal(PROOF,seedReceipt())" in source and "journal(COLD," in source
 boxes=re.findall(r'rectangle\((-?\d+),(-?\d+),(-?\d+),(-?\d+),Blocks\.[A-Z_]+\.defaultBlockState\(\)\);',source)
 assert len(boxes)==5
 cells=set()
 for x0,x1,z0,z1 in (map(int,b) for b in boxes):cells.update((x,z) for x in range(x0,x1+1) for z in range(z0,z1+1))
 assert len(cells)==1617
 assert all((x,z) in cells for x in range(-48,48) for z in range(-5,6))
 assert all((x,z) in cells for x in range(-8,9) for z in range(17,32))
 assert "clearLanes();" in source and "SIGNS.keySet()" in source
class Tests(unittest.TestCase):
 def setUp(self):self.source=SOURCE.read_text();self.profile=json.loads(PROFILE.read_bytes())
 def test_good(self):verify(self.source,self.profile)
 def test_profile_extra(self):
  self.profile["files"].append(self.profile["files"][0])
  with self.assertRaises(AssertionError):verify(self.source,self.profile)
 def test_wrong_version(self):
  self.profile["dependencies"]["minecraft"]="1.21.11"
  with self.assertRaises(AssertionError):verify(self.source,self.profile)
 def test_wrong_id(self):
  with self.assertRaises(AssertionError):verify(self.source.replace('immersive_aircraft:biplane','immersive_aircraft:other'),self.profile)
 def test_fuel_bypass(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("inv.canPlaceItem(i,coal)","true"),self.profile)
 def test_op(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("ps.getOps().getUserList().length==0","true"),self.profile)
 def test_rcon(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("!p.enableRcon","p.enableRcon"),self.profile)
 def test_pilot(self):
  with self.assertRaises(AssertionError):verify(self.source+"\nFakePlayer",self.profile)
 def test_cold_identity(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("level.getEntity(planeId)","null"),self.profile)
 def test_window_gap(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("now==last+1","true"),self.profile)
 def test_busy_air(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("e.getPassengers().isEmpty()","true"),self.profile)
 def test_bad_floor(self):
  with self.assertRaises(AssertionError):verify(self.source.replace("rectangle(-48,47,-5,5","rectangle(-48,46,-5,5"),self.profile)
if __name__=="__main__":unittest.main()

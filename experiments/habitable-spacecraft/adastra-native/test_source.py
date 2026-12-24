"""Static test source scope, not Minecraft observations."""
import pathlib,tomllib,unittest
H=pathlib.Path(__file__).parent
S=(H/'AdAstraHabitatProof.java').read_text()
class Test(unittest.TestCase):
 def test_locked(self):
  self.assertEqual(S.count('ACTIVATION=false'),1);self.assertIn('if(ACTIVATION&&Boolean.getBoolean(P+"armed"))',S)
 def test_scope(self):
  for x in ('serverPort==0','!p.enableRcon','!p.enableQuery','ps.getPlayerCount()==0','root.toRealPath().equals(root)','ad_astra:moon','!ModList.get().isLoaded("create")','!ModList.get().isLoaded("sable")','!ModList.get().isLoaded("astronautics")'): self.assertIn(x,S)
 def test_native_supply(self):
  for x in ('OxygenApi.API.hasOxygen(level,p)','CoalGeneratorBlockEntity','OxygenDistributorBlockEntity','new ItemStack(Items.COAL,32)','s.insert(i,f,n,false)','UpdateManager.batch(s)','a.water<stock()','a.coal<32','a.energy>0','a.potential()<old[0].potential()'): self.assertIn(x,S)
  for x in ('FakePlayer','OxygenApi.API.setOxygen','OxygenApi.API.removeOxygen','getEnergyStorage().insert','serverTick(','EntityType.','setOxygenMoles'):self.assertNotIn(x,S)
 def test_sas_distinction(self):
  self.assertIn('if(open)must(!doorOpen(p.equals(OUTER)?INNER:OUTER))',S);self.assertIn('setOpen(null,level,old,p,open)',S);self.assertIn('RedstoneControl.NEVER_ON',S);self.assertIn('RedstoneControl.ALWAYS_ON',S);self.assertIn('sas_isolated=1 reoxygenated=1',S)
 def test_cold(self):
  for x in ('CREATE_NEW','mode.equals("cold")','a.potential()<=old[0].potential()','a.coal<=old[0].coal','supply_retained=1','native_consumption=1','stable>=20'):self.assertIn(x,S)
 def test_descriptor(self):
  d=tomllib.loads((H/'neoforge.mods.toml').read_text());self.assertEqual(d['mods'][0]['modId'],'tlc_adastra_habitat_proof');self.assertEqual(d['dependencies']['tlc_adastra_habitat_proof'][0]['versionRange'],'[1.16.26,1.16.26]')
if __name__=='__main__':unittest.main()

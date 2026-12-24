"""Static source contract tests, not Minecraft observations."""
import pathlib,unittest,tomllib
HERE=pathlib.Path(__file__).parent
S=(HERE/'HabitatProof.java').read_text()
class NativeContract(unittest.TestCase):
 def test_locked(self):
  self.assertEqual(S.count('ACTIVATION=false'),1); self.assertIn('if(ACTIVATION&&Boolean.getBoolean(P+"armed"))',S)
 def test_scope(self):
  for x in ('serverPort==0','!p.enableRcon','!p.enableQuery','ps.getPlayerCount()==0','ps.getWhiteListNames().length==0','root.toRealPath().equals(root)','astronautics:moon','!ModList.get().isLoaded("ad_astra")','WORLD="tlc-habitat-proof"'): self.assertIn(x,S)
 def test_native_machinery(self):
  for x in ('AstronauticsAtmosphereApi.atmosphereAt','insertOxygenTank','removeOxygenTank','cow.setNoAi(true)','level.addFreshEntity(cow)','scrub().isPowered()','getGeneratedSpeed()==32','cow.getHealth()==cow.getMaxHealth()'): self.assertIn(x,S)
  for x in ('FakePlayer','setOxygenMoles','setCarbonDioxideMoles','scrubCarbonDioxide(','supplyOxygen(','tickLivingEntity('): self.assertNotIn(x,S)
 def test_retention_and_no_removal_claim(self):
  for x in ('CREATE_NEW','gas_restored=1','scrub_removal_unproven=1','oxygenTank().isEmpty()','scrub().filter().isEmpty()','Math.abs(a.co2-ac)<=1e-5','Math.abs(a.co2-co2Peak)<1e-5','stable>=20'):self.assertIn(x,S)
 def test_descriptor(self):
  d=tomllib.loads((HERE/'neoforge.mods.toml').read_text()); self.assertEqual(d['mods'][0]['modId'],'tlc_habitat_proof'); self.assertEqual(d['dependencies']['tlc_habitat_proof'][0]['versionRange'],'[0.6,0.6]')
if __name__=='__main__':unittest.main()

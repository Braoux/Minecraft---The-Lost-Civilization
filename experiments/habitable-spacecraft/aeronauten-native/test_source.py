import pathlib,tomllib,unittest
S=(pathlib.Path(__file__).parent/'ShipTransferProof.java').read_text()
class T(unittest.TestCase):
 def test_locked(self):self.assertEqual(S.count('ACTIVATION=false'),1);self.assertIn('if(ACTIVATION&&Boolean.getBoolean(P+"armed"))',S)
 def test_scope(self):
  for x in ('serverPort==0','!p.enableRcon','ps.getPlayerCount()==0','root.toRealPath().equals(root)','create_aeronauten:erdorbit','!ModList.get().isLoaded("ad_astra")','!ModList.get().isLoaded("astronautics")'): self.assertIn(x,S)
 def test_native_identity(self):
  for x in ('SubLevelAssemblyHelper.assembleBlocks','SubLevelWarper.warpConnectedSubLevels','identity.equals(all.getFirst().getUniqueId())','all.size()==1','SubLevelWarper.getSubLevelGroup(b).equals(List.of(b))','CREATE_NEW','same_uuid=1 blocks=48 cargo=1','Items.IRON_INGOT,7','Items.PAPER,3','stable<20'):self.assertIn(x,S)
  for x in ('FakePlayer','teleportTo(','setPosition(','applyForce(','setLinearVelocity(','setUniqueId('): self.assertNotIn(x,S)
 def test_four_post_placeholders(self):
  for x in ('create:blue_seat','create:red_seat','create:yellow_seat','create:green_seat','navigationscomputer','flugsteuerung','sauerstoffkompressor','akku','flight=0'):self.assertIn(x,S)
 def test_exact_descriptor(self):
  d=tomllib.loads((pathlib.Path(__file__).parent/'neoforge.mods.toml').read_text());self.assertEqual([x['versionRange'] for x in d['dependencies']['tlc_ship_transfer_proof']],['[0.2.0-alpha6c]','[1.1.0]'])
if __name__=='__main__':unittest.main()

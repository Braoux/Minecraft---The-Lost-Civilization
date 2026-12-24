import pathlib,unittest,tomllib
B=pathlib.Path(__file__).parent
S=(B/'ShipSymmetricProof.java').read_text(); D=tomllib.loads((B/'neoforge.mods.toml').read_text())
class Boundary(unittest.TestCase):
 def test_locked_scope(self):
  self.assertEqual(S.count('ACTIVATION=false'),1); self.assertIn('ps.getPlayerCount()==0',S); self.assertIn('p.serverPort==0',S);self.assertIn('enableRcon',S); self.assertIn('mode.equals("seed")',S)
 def test_only_stock_motion(self):
  for s in ('SubLevelWarper','warpConnectedSubLevels','setDeltaMovement','addLinearAndAngularVelocity','applyImpulse','logicalPose().position().set','sable$physicsTick','FakePlayer','fordereLandungAn','steuere('):self.assertNotIn(s,S)
  for s in ('getSpeed()','isSpeedRequirementFulfilled()','isOverStressed()','eng.brennt()','setBlockAndUpdate','LeverBlock.POWERED','eng.tank.getFluidAmount()','body(orbit)','maxY>500'):self.assertIn(s,S)
 def test_finite_initial_fuel(self):
  self.assertEqual(S.count('.tank.fill('),1);self.assertIn('4000),IFluidHandler.FluidAction.EXECUTE)==4000',S);self.assertIn('eng.tank.getFluidAmount()<4000',S)
 def test_no_direct_player_claim(self):
  self.assertIn('automatic_orbit=1 cutoff=1 players=0 pilot=0',S);self.assertIn('burnSamples>=20',S);self.assertIn('if(++stable<20)return',S)
 def test_diagnostics_no_new_motion(self):
  for stage in ('ascent_identity','ascent_engine','ascent_finite','ascent_vertical','ascent_lateral','ascent_fuel','ascent_ignition','ascent_gain','orbit_dimension','orbit_burn','orbit_altitude','orbit_fuel','orbit_cutoff'):self.assertIn('stage="'+stage+'"',S)
  for token in ('observeFailure()','catch(LinkageError ex)','statusCode()','getBestNeighborSignal','engineState','fuelState','signalState','leverState','motionState','burnState'):self.assertIn(token,S)
  obs=S.split('private void observeFailure(){',1)[1].split('private void finish',1)[0];self.assertNotIn('.setBlock',obs);self.assertNotIn('.fill(',obs);self.assertNotIn('getClass().getName()',obs)
 def test_symmetric_game_fixture(self):
  self.assertIn('cells.size()==48',S);self.assertIn('CHEST=new BlockPos(0,1,0)',S);self.assertIn('THROTTLE_MIRROR=new BlockPos(-1,-1,0)',S);self.assertIn('add(THROTTLE_MIRROR,cells.get(THROTTLE))',S)
  for token in ('getSelfMassTracker()','getMassTracker()','getCenterOfMass()','requireCentered(b);stage="ignition"','MASS_PASS native_center=1 native_orientation=1'):self.assertIn(token,S)
  self.assertNotIn('NavigationscomputerBlockEntity',S);self.assertNotIn('FlugsteuerungBlockEntity',S)
 def test_exact_descriptor(self):
  a=D['dependencies']['tlc_ship_symmetric_proof'];self.assertEqual({x['modId']:x['versionRange'] for x in a},{'create_aeronauten':'[0.2.0-alpha6c]','dimensional_sable':'[1.1.0]'})
if __name__=='__main__':unittest.main()

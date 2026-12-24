"""Pure checks for separate source-only schema5 owner; no runtime/actor."""
from pathlib import Path
import hashlib,json,sys,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'stock'))
import stock_build as old
import joint_stock_lineage as old_lineage
sys.path.insert(0,str(ROOT))
import stock_build64 as new
import ground64_lineage as lineage
class Contract(unittest.TestCase):
    def test_actual_receipt_candidate_and_historical_32_not_inherited(self):
        self.assertEqual(lineage.candidate()['schema'],5)
        raw=b'{"archive_bytes":2558426,"archive_sha256":"af993b2c8a2cd8c7a2d05ae11ec18f69757cf56d7140c55ab77765198df741b3","canonical_cold":true,"chunks":210,"clients":0,"cold_inventory":{"directories":60,"files":182,"masks":{"hold":267645951,"region_dir":1089536,"slot":1089536,"slot_dir":0}},"cold_markers_sha256":"cc00966c22dff5d9cb33e6ccd97bddb79786e2ff25b9a83a6aebde21f67069ba","directory_count":59,"fixture":"joint_habitable_train_ground64_v1","foreign_overlap":3,"ground_plan_sha256":"8145a46416e81d293873122e53d8f2baf439619e35a76ecc57bd78bf0f5e9059","ground_variant":"64rpm","inventory_run":"51605554455","inventory_source":"9db30402e9539ae92463231c18591e5ab4d6893c","landing_points":27,"manifest_sha256":"1d5999d5782ba89d4c6404cce8c56afebbebabb9ed64753061b13d08eab008ae","marker_files":9,"native_seed_cold":true,"normalization_pages":6,"player_release":false,"players":0,"routes":0,"sable_bodies":3,"sable_overlap":3,"schema":5,"seed_inventory":{"directories":60,"files":161,"masks":{"hold":267645951,"region_dir":1089536,"slot":1089536,"slot_dir":0}},"source_commit":"9db30402e9539ae92463231c18591e5ab4d6893c","source_run":"51605554455","source_unchanged":true,"stations":11,"third_cold_inventory":{"directories":60,"files":182,"masks":{"hold":267645951,"region_dir":1089536,"slot":1089536,"slot_dir":0}},"third_cold_markers_sha256":"cc00966c22dff5d9cb33e6ccd97bddb79786e2ff25b9a83a6aebde21f67069ba","world_files":160}\n'
        self.assertEqual(lineage.proof_receipt(raw,lineage.candidate())['world_files'],160)
        self.assertEqual(old_lineage.candidate()['schema'],4)
        self.assertFalse(lineage.exact(old_lineage.candidate()))
        with self.assertRaises(new.s.Refused):lineage.proof_receipt(b'{}',old_lineage.candidate())
        self.assertFalse(new.STOCK_BUILD_ARMED);self.assertIsNone(new.STOCK_APPROVED_EXPORT)
        with patch.object(new,'STOCK_BUILD_ARMED',True),patch.object(new.s,'ARMED',True),patch.object(new.s,'APPROVED_EXPORT',old_lineage.candidate()):
            with self.assertRaises(new.s.Refused):new.approved_export()
    def test_64_plan_source_relocated_and_old_source_preserved(self):
        src=new.sources();self.assertEqual(len(src),24);self.assertEqual(len(new.ROSTER),52)
        self.assertEqual(len(old.ROSTER),41)
        self.assertNotEqual(src['GroundPlan.java'],old.sources()['GroundPlan.java'])
        self.assertIn(b'new Cell(0,1,1,"simulated:white_portable_engine',src['GroundPlan.java'])
        self.assertIn(b'new Cell(0,0,1,"simulated:white_portable_engine',old.sources()['GroundPlan.java'])
        self.assertIn(b'ENGINE=new BlockPos(0,1,1)',src['Ground64InteractionPolicy.java'])
        self.assertNotIn(b'ENGINE=new BlockPos(0,0,1)',src['Ground64InteractionPolicy.java'])
        self.assertIn(b'GROUND_CONTROLS_ACTIVE=false;',src['GroundControlAdapter.java'])
        self.assertIn(b'TRAIN_PACKET_GATE_ACTIVE=false;',src['TrainInteractionGate.java'])
        previous=old.sources()
        self.assertEqual(src['TrainInteractionGate.java'],previous['TrainInteractionGate.java'])
        for name in ('TrainContraptionPacketMixin.java','TrainControlsPacketMixin.java'):
            self.assertEqual(src[name],previous[name].replace(b'package fr.tlc.unified;',
                b'package fr.tlc.unified.trainmixin;\n\nimport fr.tlc.unified.TrainInteractionGate;'))
        cfg=json.loads(src['tlc_unified_stock_train.mixins.json'])
        self.assertTrue(cfg['required']);self.assertEqual(cfg['package'],'fr.tlc.unified.trainmixin')
        self.assertEqual(cfg['mixins'],['TrainContraptionPacketMixin','TrainControlsPacketMixin'])
        self.assertEqual(json.loads(previous['tlc_unified_stock_train.mixins.json'])['package'],'fr.tlc.unified')
        self.assertFalse('fr.tlc.unified.UnifiedPlayerHost'.startswith(cfg['package']+'.'))
        self.assertFalse('fr.tlc.unified.TrainInteractionGate'.startswith(cfg['package']+'.'))
        self.assertFalse('fr.tlc.unified.mixin.SteeringWheelGuardMixin'.startswith(cfg['package']+'.'))
        self.assertTrue(all('fr/tlc/unified/trainmixin/'+name+'.class' in new.ROSTER for name in cfg['mixins']))
        self.assertTrue(all('fr/tlc/unified/'+name+'.class' not in new.ROSTER for name in cfg['mixins']))
    def test_no_old_schema_accepted_and_ground_lease_only_after_transit(self):
        s=new.sources();owner=s['UnifiedPlayerHost.java'];route=s['StockPlayerAccess.java']
        self.assertIn(b'must("5".equals(schema)',owner)
        self.assertNotIn(b'Set.of("1","2","4")',owner)
        self.assertIn(lineage.SOURCE.encode(),route);self.assertIn(lineage.RUN.encode(),route);self.assertIn(lineage.PROOF.encode(),route)
        self.assertIn(b'owner.groundTransit(p,enter)',route)
        self.assertIn(b'groundControl.withinAuthorizedGround(player)',owner)
        self.assertIn(b'groundControl.invalidate()',owner);self.assertIn(b'groundControl.close()',owner)
        self.assertEqual(owner.count(b'TrainInteractionGate.unbind(this)'),1) # only actual stopping, refusal keeps scope deny-closed
        self.assertIn(b'groundControl.tick()',owner)
        self.assertIn(b'tlc_ground_control.mixins.json',s['neoforge.mods.toml'])
        self.assertNotIn(b'tlc_ground_control.mixins.json',old.sources()['neoforge.mods.toml'])
        self.assertTrue(json.loads(s['tlc_ground_control.mixins.json'])['required'])
    def test_ground64_real_ignition_and_native_ratio_before_release(self):
        src=new.sources();policy=src['Ground64InteractionPolicy.java']
        engine=policy.split(b'private PortableEngineBlockEntity engine(',1)[1].split(b'private boolean emptyEngine(',1)[0]
        self.assertIn(b'actual.hasProperty(BlockStateProperties.LIT)',engine)
        self.assertIn(b'actual.getValue(BlockStateProperties.LIT)',engine)
        self.assertIn(b'facing=east,lit="+lit+',engine)
        self.assertIn(b'lit!=(e.getCurrentBurnTime()>0)',engine)
        self.assertIn(b'e.isCurrentFuelInfinite()||e.isSuperHeated()',engine)
        native=policy.split(b'private boolean native64StressReady(',1)[1].split(b'private boolean oneCoalEngine(',1)[0]
        for exact in (b'e.hasNetwork()',b'getDeclaredField("capacity")',b'getDeclaredField("stress")',
                      b'capacity.getFloat(e)',b'stress.getFloat(e)',b'cap==2048f&&load==2048f',
                      b'IRotate.StressImpact.isEnabled()',b'!native64StressReady(e)',b'Math.abs(speed)!=32f',
                      b'e.getSpeed()!=speed',b'i.getSpeed()!=speed',b'a.getSpeed()!=-2f*speed',
                      b'e.isOverStressed()||i.isOverStressed()||a.isOverStressed()',
                      b'create:large_cogwheel[axis=x]',b'create:cogwheel[axis=x]',
                      b'offroad:wheel_mount[facing=',b'k.isOverStressed()',b'k.getSpeed()!=(z==2?a.getSpeed():0f)'):
            self.assertIn(exact,native)
        for forbidden in (b'getOrCreateNetwork(',b'calculateStress(',b'updateFromNetwork(',b'.setSpeed(',b'.setBlock(',
                          b'.setDeltaMovement(',b'.setFloat(',b'.setAccessible(',b'.invoke('):
            self.assertNotIn(forbidden,policy)
        coal=policy.split(b'private boolean oneCoalEngine(',1)[1].split(b'BlockAction groundClick(',1)[0]
        self.assertIn(b'(fuel.isEmpty()||stockCoal(fuel,1))&&e.getCurrentBurnTime()>0&&native64Ready(rig,e)',coal)
        self.assertNotIn(b'e.getCurrentBurnTime()>0||stockCoal(fuel,1)',coal)
        # Native lever application remains available without fuel/steady drive.
        self.assertIn(b'(!powered||brakes(rig)&&seatedDriver(p,rig)&&oneCoalEngine(rig))',policy)
        for guard in (b'owner.live(level)',b'owner.admitted(p)',b'owner.stockId(kind)',b'owner.operator(kind)',
                      b'owner.nativePacketHooksReady(kind)',b'owner.motionEnvelopeReady(kind)',b'list.getOps().getUserList().length!=0'):
            self.assertIn(guard,policy)
        for lock in (b'GROUND_CONTROLS_ACTIVE=false;',b'NATIVE_HOOK_PROVEN=false;',b'MENU_PROVEN=false;',b'MOTION_AND_EXIT_PROVEN=false;'):
            self.assertIn(lock,src['GroundControlAdapter.java'])
    def test_trial_permission_is_distinct_from_proof_and_scope_narrow(self):
        src=new.sources();ground=src['GroundControlAdapter.java'];route=src['StockPlayerAccess.java'];host=src['UnifiedPlayerHost.java']
        self.assertFalse(new.TARGET_TRIAL_BUILD_ARMED)
        for marker in (b'TARGET_TRIAL_ACTIVE=false;',b'GROUND_CONTROLS_ACTIVE=false;',b'NATIVE_HOOK_PROVEN=false;',b'MENU_PROVEN=false;',b'MOTION_AND_EXIT_PROVEN=false;'):
            self.assertIn(marker,ground)
        self.assertIn(b'TARGET_TRIAL_ACTIVE=false;',route);self.assertIn(b'HABITABLE_ROUTE_BOUND=false;',route)
        self.assertIn(b's==StockTransitWitness.Station.GROUND||s==StockTransitWitness.Station.TRAIN',route)
        self.assertIn(b'!inScope(station)',route);self.assertIn(b'groundTrialCanEnter(p)',route)
        self.assertIn(b'scope.transformedHooks()',ground);self.assertIn(b'must(trialHooks)',host)
        self.assertIn(b'!emptyInventory(p)',ground);self.assertIn(b'chest.removeItem(source,1)',ground)
        self.assertIn(b'remaining!=total-1',ground);self.assertIn(b'existing.getCount()!=1',ground)
        self.assertIn(b'!TARGET_TRIAL_ACTIVE&&action==Ground64InteractionPolicy.BlockAction.GROUND_CHEST',ground)
        self.assertIn(b'level.getGameTime()-releaseTick>=400',ground);self.assertIn(b'level.getGameTime()-brakeTick<8',ground)
        self.assertIn(b'if(policy.brakes(rig))',ground)
        self.assertIn(b'((LeverBlock)state.getBlock()).pull(state,level,pos,null)',ground)
        self.assertIn(b'!state.getValue(BlockStateProperties.POWERED)',ground)
        self.assertNotIn(b'new FakePlayer',ground);self.assertNotIn(b'teleportTo(',ground);self.assertNotIn(b'new ItemStack(Items.COAL,',ground)
        with patch.object(new,'TARGET_TRIAL_BUILD_ARMED',True):
            # Merely changing a trial build flag cannot bypass exact export approval.
            with self.assertRaises(new.s.Refused):new.sources(True)
    def test_active_build_and_owner_refuse_before_world(self):
        with self.assertRaises(new.s.Refused):new.sources(True)
        sys.path.insert(0,str(ROOT.parents[2]/'player'/'stock64'))
        import stock64_local_owner as owner
        self.assertFalse(owner.LOCAL_ACTIVE);self.assertFalse(owner.STOCK_HABITABLE_ROUTE_BOUND)
        self.assertEqual(lineage.SOURCE,owner.STOCK_ROUTE_PROOF_SOURCE)
        with self.assertRaises(owner.Refused):owner.stock_properties(None,None)
if __name__=='__main__':unittest.main()

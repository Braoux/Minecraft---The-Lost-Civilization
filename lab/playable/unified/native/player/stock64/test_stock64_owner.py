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
        for name in ('TrainInteractionGate.java','TrainContraptionPacketMixin.java','TrainControlsPacketMixin.java'):
            self.assertEqual(src[name],old.sources()[name])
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
    def test_active_build_and_owner_refuse_before_world(self):
        with self.assertRaises(new.s.Refused):new.sources(True)
        sys.path.insert(0,str(ROOT.parents[2]/'player'/'stock64'))
        import stock64_local_owner as owner
        self.assertFalse(owner.LOCAL_ACTIVE);self.assertFalse(owner.STOCK_HABITABLE_ROUTE_BOUND)
        self.assertEqual(lineage.SOURCE,owner.STOCK_ROUTE_PROOF_SOURCE)
        with self.assertRaises(owner.Refused):owner.stock_properties(None,None)
if __name__=='__main__':unittest.main()

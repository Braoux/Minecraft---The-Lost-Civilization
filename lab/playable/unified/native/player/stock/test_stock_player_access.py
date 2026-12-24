"""Offline source + marker-contract tests. No Minecraft runtime or actors."""
import base64
import re
import unittest
import uuid
import sys
import tempfile
from unittest.mock import patch
from pathlib import Path
import stock_access_roster as roster
ROOT=Path(__file__).resolve().parent
STOCK=(ROOT/'StockPlayerAccess.java').read_text();HOST=(ROOT/'UnifiedPlayerHost.java').read_text();READBACK=(ROOT/'StockReadback.java').read_text()
WITNESS=(ROOT.parent.parent/'StockTransitWitness.java').read_text()
IDS=[str(uuid.UUID(int=i+1))+'\n' for i in range(11)]
POSE='0x1.0p0\n-0x0.0p0\n0x1.0p-2\n'
MARK={'.attempt':b'ONE CLOSED INSTALL\n','.cart':IDS[0].encode(),'.stocks':''.join(IDS[1:4]).encode(),'.camp-stock':''.join(IDS[4:6]).encode(),
 '.train-stock':(IDS[6]+POSE).encode(),'.crew-train-stock':(IDS[7]+POSE).encode(),'.ground-stock':(IDS[8]+'0\n').encode(),'.naval-stock':(IDS[9]+'1\n'+POSE).encode(),'.sub415-stock':(IDS[10]+'2\n').encode()}
WORLD='12345678-1234-4234-8234-123456789abc';PROOF='a'*64
class Contract(unittest.TestCase):
 def test_roster_exact_determinism(self):
    first=roster.make(MARK,WORLD,PROOF);self.assertEqual(first,roster.make(dict(reversed(list(MARK.items()))),WORLD,PROOF))
    rows=first.decode('ascii').splitlines();self.assertEqual(rows[0],f'TLC_STOCK_ACCESS_1 {WORLD} {PROOF}');self.assertEqual(len(rows),10)
    self.assertEqual({n:base64.b64decode(v) for n,v in (row.split(' ') for row in rows[1:])},MARK)
 def test_roster_extract_from_approved_synthetic_archive(self):
    import seed_export as e
    import test_seed_export_eleven as fixtures
    fixture=fixtures.TestEleven();fixture.setUp();self.addCleanup(fixture.tearDown)
    p=fixture.export();archive=fixture.base/'out'/'seed.tar.gz';receipt=e.json_bytes(p)
    expected={'proof_sha256':e.sha(receipt),'source_commit':'a'*40,'source_run':'123','schema':2,'stations':11}
    self.assertEqual(roster.from_approved_archive(archive,receipt,expected,WORLD),roster.make(fixture.mark,WORLD,expected['proof_sha256']))
    before=archive.read_bytes()
    with self.assertRaises((ValueError,TypeError)):roster.from_approved_archive(archive,receipt,dict(expected,proof_sha256='b'*64),WORLD)
    self.assertEqual(archive.read_bytes(),before)
 def test_roster_refuses_missing_or_foreign(self):
    for changed in ({k:v for k,v in MARK.items() if k!='.sub415-stock'},dict(MARK,foreign=b'no')):
        with self.assertRaises((ValueError,TypeError)):roster.make(changed,WORLD,PROOF)
 def test_roster_refuses_duplicate_and_slot(self):
    for changed in ({**MARK,'.ground-stock':(IDS[9]+'0\n').encode()},{**MARK,'.sub415-stock':(IDS[10]+'1\n').encode()}):
        with self.assertRaises((ValueError,TypeError)):roster.make(changed,WORLD,PROOF)
 def test_roster_refuses_lineage(self):
    for world,proof in (("12345678-1234-1234-8234-123456789abc",PROOF),(WORLD,'not-a-proof')):
        with self.assertRaises(ValueError):roster.make(MARK,world,proof)
 def test_separate_build_exact_sources_and_old_owner_unchanged(self):
    import stock_build as sb
    self.assertEqual(len(sb.sources()),18);self.assertEqual(len(sb.ROSTER),41)
    self.assertFalse(sb.STOCK_BUILD_ARMED);self.assertEqual(len(sb.s.sources()),7);self.assertEqual(len(sb.s.ROSTER),17)
    self.assertIn(b'STOCK_ROUTES_ACTIVE=false',sb.sources()['StockPlayerAccess.java'])
    self.assertNotIn(b'STOCK_ROUTES_ACTIVE=true',sb.sources()['StockPlayerAccess.java'])
    with self.assertRaises(sb.s.Refused):sb.sources(True)
    self.assertIsNone(sb.CORRECTED_GROUND_EXPORT)
    plan='tests/ground-player-mode/src/main/java/GroundPlan.java'
    self.assertEqual(sb.SOURCE_PINS[plan],'d916ed3aa08e3cb6b50e25ea6f2d159072ef45110afac0d350ffe5fa6e889f0f')
    self.assertEqual(sb.LOCKED_SOURCE_PINS[plan],'16fb27c46c427097afcc6699c4734b6a43f966d326ac849b6e385b629e2092f5')
    self.assertIn(b'new Cell(0,3,0,"minecraft:comparator[facing=east',sb.sources()['GroundPlan.java'])
    self.assertIn(b'new Cell(2,3,0,"minecraft:comparator[facing=west',sb.sources()['GroundPlan.java'])
    with patch.object(sb,'STOCK_BUILD_ARMED',True),patch.object(sb.s,'ARMED',True),patch.object(sb.s,'APPROVED_EXPORT',{'schema':2}):
        with self.assertRaises(sb.s.Refused):sb.sources(True)
    self.assertFalse(sb.JOINT_SOURCE_REVIEWED)
    self.assertIsNone(sb.HABITABLE_EXPORT)
    with self.assertRaises(sb.s.Refused):sb.prepare_waiting(None,None,None,None,None,None,None,None,None,None,None)
 def test_stock_local_owner_argv_is_independently_locked_and_pinned(self):
    sys.path.insert(0,str(ROOT.parents[2]/'player'))
    import stock_local_owner as o
    self.assertFalse(o.STOCK_LOCAL_ACTIVE);self.assertFalse(o.LOCAL_ACTIVE)
    with self.assertRaises(o.Refused):o.stock_properties(None,None)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td).resolve();p=d/'.tlc-stock-access-roster';raw=roster.make(MARK,WORLD,PROOF);p.write_bytes(raw);p.chmod(0o600)
        pin=o.s.sha(raw);info={'stock_roster_sha256':pin}
        self.assertEqual(o.verify_stock_roster(d,info),pin)
        with patch.object(o,'LOCAL_ACTIVE',True),patch.object(o,'STOCK_LOCAL_ACTIVE',True),patch.object(o.sb,'STOCK_BUILD_ARMED',True),patch.object(o.s,'ARMED',True),patch.object(o.s,'APPROVED_EXPORT',{'schema':2}):
            with self.assertRaises(o.Refused):o.stock_properties(d,info)
            self.assertEqual(p.read_bytes(),raw)
        self.assertFalse(o.STOCK_HABITABLE_ROUTE_BOUND)
        self.assertIsNone(o.sb.HABITABLE_EXPORT)
 def test_independent_locks_and_proof(self):
    self.assertEqual(STOCK.count('STOCK_ROUTES_ACTIVE=false;'),1)
    self.assertIn('sourceLock()&&owner.stockAccessApproved()',STOCK)
    self.assertIn('ACTIVATION=false;',HOST);self.assertIn('"4".equals(schema)',HOST)
    self.assertIn('HABITABLE_ROUTE_BOUND=false;',STOCK)
    import joint_stock_lineage as joint
    self.assertIn(joint.SOURCE,STOCK);self.assertIn(joint.RUN,STOCK);self.assertIn(joint.PROOF,STOCK)
    self.assertIn('proof.equals(StockPlayerAccess.ROUTE_PROOF_SHA)',HOST)
    self.assertIn('filePin(roster,expectedRoster,"SHA-256")',HOST)
 def test_exact_joint_candidate_never_inherits_stable_approval(self):
    import joint_stock_lineage as joint
    import stock_build as sb
    raw=b'{"archive_bytes":2535742,"archive_sha256":"86608a3a2e977e18068f20b98ab04c416021bd5084014b72cb170d47c2efe01f","canonical_cold":true,"chunks":210,"clients":0,"directory_count":59,"fixture":"joint_habitable_train_ground_v1","foreign_overlap":3,"inventory_run":"51600866714","inventory_source":"4f2904f898e99c04beef3eaab08dfc52def026fd","landing_points":27,"manifest_sha256":"ef1a9f4f0e638baed5eaa24e33777fba85acc1025ae8c40a1d7b210da65133d3","marker_files":9,"native_seed_cold":true,"normalization_pages":6,"player_release":false,"players":0,"routes":0,"sable_bodies":3,"sable_overlap":3,"schema":4,"source_commit":"5c1a755d33a237cac77b11d4da1ac48c44dc657e","source_run":"51602114139","source_unchanged":true,"stations":11,"world_files":160}\n'
    expected=joint.candidate();self.assertEqual(joint.proof_receipt(raw,expected)['world_files'],160)
    self.assertIsNone(sb.STOCK_APPROVED_EXPORT)
    with self.assertRaises(sb.s.Refused):sb.approved_export()
    for change in ({'schema':2},{'source_run':'51600866714'},{'proof_sha256':'a'*64},{'source_commit':'b'*40}):
        with self.assertRaises(sb.s.Refused):joint.proof_receipt(raw,dict(expected,**change))
    with patch.object(sb,'STOCK_BUILD_ARMED',True),patch.object(sb.s,'ARMED',True),patch.object(sb.s,'APPROVED_EXPORT',expected):
        with self.assertRaises(sb.s.Refused):sb.approved_export()
    with patch.object(sb,'STOCK_BUILD_ARMED',True),patch.object(sb.s,'ARMED',True),patch.object(sb,'JOINT_SOURCE_REVIEWED',True),patch.object(sb,'STOCK_APPROVED_EXPORT',expected),patch.object(sb,'HABITABLE_EXPORT',expected),patch.object(sb,'CORRECTED_GROUND_EXPORT',expected):
        self.assertEqual(sb.approved_export(),expected) # pure contract, no world/runtime
 def test_train_packets_are_exact_separate_locked_gate(self):
    import json
    import stock_build as sb
    gate=(ROOT/'TrainInteractionGate.java').read_text()
    interaction=(ROOT/'TrainContraptionPacketMixin.java').read_text()
    inputs=(ROOT/'TrainControlsPacketMixin.java').read_text()
    readback=(ROOT/'StockReadback.java').read_text()
    self.assertIn('TRAIN_PACKET_GATE_ACTIVE=false;',gate)
    self.assertEqual(gate.count('if(owner==null)return true;'),2)
    self.assertIn('if(ok)pending=new Pending(packet,p.getUUID(),entityId,pos.immutable())',gate)
    self.assertIn('accepted.packet!=packet',gate)
    self.assertIn('e.getControllingPlayer().filter(p.getUUID()::equals).isEmpty()',gate)
    self.assertIn('ControlsServerHandler.receivedInputs.get(e.level()).remove(p.getUUID())',gate)
    self.assertIn('TrainHabitableSchedule.isExact(held,p.registryAccess())',gate)
    self.assertIn('t.runtime.completed&&atA(e)',gate)
    self.assertIn('e.canInteractWithBlock(p,pos,0.0)',gate)
    self.assertIn('keys.size()>6',gate)
    self.assertIn('level.getEntity(target)!=e||e.getCarriage()!=carriage',readback)
    self.assertIn('stores.keySet().equals(Set.of(localPoint(cc,TrainHabitablePlan.SCHEDULE_BARREL)',readback)
    self.assertIn('TrainInteractionGate.sweep(this)',HOST)
    self.assertEqual(HOST.count('TrainInteractionGate.unbind(this)'),2)
    self.assertIn('stockReadback.habitableEntity(id)',HOST)
    self.assertNotRegex(gate,r'\.teleportTo\(|\.setPos\(|\.setSchedule\(|\.setItemInHand\(')
    self.assertIn('value=ContraptionInteractionPacket.class,remap=false',interaction)
    self.assertIn('value=ControlsInputPacket.class,remap=false',inputs)
    for source in (interaction,inputs):
        self.assertIn('handle(Lnet/minecraft/server/level/ServerPlayer;)V',source)
        self.assertIn('cancellable=true,require=1,remap=false',source)
    cfg=json.loads(sb.sources()['tlc_unified_stock_train.mixins.json'])
    self.assertTrue(cfg['required']);self.assertEqual(cfg['mixins'],['TrainContraptionPacketMixin','TrainControlsPacketMixin'])
    self.assertIn(b'[[mixins]]',sb.sources()['neoforge.mods.toml'])
    self.assertNotIn(b'tlc_unified_stock_train.mixins.json',sb.s.sources()['neoforge.mods.toml'])
 def test_event_table_exact(self):
    names={'GROUND','TRAIN','CREW120','NAVAL','SUB415','CIVILAIR','SPACE','DISCOVERY','CAMP'}
    self.assertEqual(set(re.findall(r'SessionJournal.Event.([A-Z0-9]+)_(?:ENTER|RETURN)',STOCK)),names)
    self.assertEqual(len(re.findall(r'SessionJournal.Event.[A-Z0-9]+_(?:ENTER|RETURN)',STOCK)),18)
    self.assertNotRegex(STOCK,r'SessionJournal.Event.\w+_RESET')
 def test_ticket_rectangles_exact(self):
    host=(ROOT.parent.parent/'UnifiedCoreHost.java').read_text()
    chunks=[tuple(map(int,m)) for m in re.findall(r'addChunks\((-?\d+),(-?\d+),(-?\d+),(-?\d+)\);',host)]
    actual=[tuple(map(int,m)) for m in re.findall(r'List.of\((-?\d+),(-?\d+),(-?\d+),(-?\d+)\)',STOCK)];self.assertEqual(chunks[3:],actual)
 def test_witness_corrected_train_points(self):
    self.assertIn('TRAIN(4,624,-60,1029,622,-60,1029,Blocks.GRASS_BLOCK.defaultBlockState())',WITNESS)
    self.assertIn('CREW120(5,1776,-60,1029,1774,-60,1029,Blocks.GRASS_BLOCK.defaultBlockState())',WITNESS)
 def test_teleports_only_exact_pairs_and_postcondition(self):
    self.assertIn('from==station.pad&&to==station.entry:from==station.exit&&to==StockTransitWitness.HUB',STOCK)
    self.assertEqual(STOCK.count('p.teleportTo('),2) # exact normal route and voluntary local hub-only recovery
    self.assertIn('StockTransitWitness.stoodAtExit(level,station,p)',STOCK)
    self.assertIn('p.position().distanceToSqr(dest)>1e-12||!physicallySafe',STOCK)
    self.assertIn('StockTransitWitness.standing(point)',STOCK)
    self.assertIn('!p.isVehicle()&&p.getPassengers().isEmpty()',STOCK)
 def test_emergency_is_voluntary_hub_only_nonstation(self):
    block=STOCK.split('boolean emergencyReturn(ServerPlayer p)')[1].split('private boolean authenticatedDismountedAfter')[0]
    self.assertIn('!insideWalkRecovery(p)||!p.isShiftKeyDown()',block)
    self.assertIn('safeRecoverySource(p,p.getBoundingBox())',block)
    self.assertIn('var to=StockTransitWitness.HUB',block)
    self.assertIn('TLC_STOCK_ACCESS_ESCAPE_UNRECORDED reason=outside_schema',block)
    self.assertNotIn('recordStock(',block)
    self.assertIn('intersects(body.inflate(.25))',block)
 def test_degraded_return_and_report_failure(self):
    self.assertIn('if(enter){if(!owner.stockFixtureReady(station)',STOCK)
    self.assertIn('else if(StockTransitWitness.stoodAtExit',STOCK)
    self.assertIn('!owner.recordStock(event,result)',STOCK)
    self.assertIn('Observation non enregistrée',STOCK)
 def test_no_vehicle_or_world_mutation(self):
    for forbidden in ('setBlock(','setPos(','startRiding(','stopRiding(','addFreshEntity(','performPrefixedCommand','setDeltaMovement(','setForcedChunk('):
        self.assertNotIn(forbidden,STOCK+READBACK)
    self.assertIn('return actor(player)&&stationReady(UnifiedPlayerStations.Station.RAIL)',HOST)
    self.assertIn('boolean ok=(!enter||!p.isShiftKeyDown())&&transfer',STOCK)
 def test_disabled_candidate_keeps_base_owner(self):
    self.assertIn('add(HUB);add(CREATE);add(RAIL);',HOST)
    self.assertIn('if(stockAccess.enabled())for(var box:',HOST)
    self.assertIn('stations.onRightClick(event);',HOST)
    self.assertIn('if(!event.isCanceled()&&stockAccess!=null&&stockAccess.click(event))return;',HOST)
 def test_readback_uses_bound_identity(self):
    self.assertIn('identities.size()==11',READBACK)
    self.assertIn('nativeTrains.keySet().equals(Set.of(train.id,crew.id))',READBACK)
    self.assertIn('container.occupied().equals(slots)',READBACK)
    self.assertIn('ids.keySet().equals(Set.of(ground.id,naval.id,sub.id))',READBACK)
if __name__=='__main__':unittest.main()

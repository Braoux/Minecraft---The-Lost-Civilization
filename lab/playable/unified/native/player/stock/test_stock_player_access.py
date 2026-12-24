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
    self.assertEqual(len(sb.sources()),12);self.assertEqual(len(sb.ROSTER),32)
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
            args=o.stock_properties(d,info);self.assertEqual(args,[
                '-Dtlc.unified.player.stockRoutes=yes','-Dtlc.unified.player.stockRosterSha256='+pin,
                '-Dtlc.unified.player.stockRouteProofSource=ab673fb07f0d5670ebde742978921331bb73c759',
                '-Dtlc.unified.player.stockRouteProofRun=51587582972'])
            self.assertEqual(p.read_bytes(),raw)
            with self.assertRaises(o.Refused):o.stock_properties(d,{'stock_roster_sha256':'b'*64})
 def test_independent_locks_and_proof(self):
    self.assertEqual(STOCK.count('STOCK_ROUTES_ACTIVE=false;'),1)
    self.assertIn('STOCK_ROUTES_ACTIVE&&owner.stockAccessApproved()',STOCK)
    self.assertIn('ACTIVATION=false;',HOST);self.assertIn('"2".equals(schema)',HOST)
    self.assertIn('ab673fb07f0d5670ebde742978921331bb73c759',STOCK);self.assertIn('51587582972',STOCK)
    self.assertIn('filePin(roster,expectedRoster,"SHA-256")',HOST)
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
    self.assertIn('TRAIN(4,752,-60,1029,750,-60,1029,Blocks.GRASS_BLOCK.defaultBlockState())',WITNESS)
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

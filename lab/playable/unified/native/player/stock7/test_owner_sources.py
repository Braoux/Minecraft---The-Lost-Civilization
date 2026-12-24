"""Offline stock7 owner lineage and exact source derivation checks."""
import unittest
from unittest.mock import patch
from uuid import uuid4
import stock7_lineage as l
import owner_sources as q

class OwnerLineage(unittest.TestCase):
    def test_exact_owner_binding(self):
        world=str(uuid4());cart=str(uuid4());info=l.make_binding(world,'a'*64,'b'*64)
        self.assertEqual(l.validate_binding(info),info)
        fields=l.seal_text(info,cart).strip().split(' ')
        self.assertEqual(fields,['TLC_NATIVE_PLAYER_3',world,l.PROFILE,'7',l.SOURCE,l.ARCHIVE,l.PROOF,l.PROVENANCE,cart])
        self.assertEqual(l.properties(info)['exportProvenance'],l.PROVENANCE)
        self.assertEqual(l.properties(info)['exportArchive'],l.ARCHIVE)
        self.assertNotIn('exportRun',l.properties(info))
        self.assertNotIn('armed',l.properties(info))
        for k,v in {'export_schema':5,'export_commit':'0'*40,'export_archive_sha256':'0'*64,'export_proof_sha256':'0'*64,'export_provenance_sha256':'0'*64,'profile_sha256':'0'*64,'host_sha256':'0','stock_roster_sha256':'0','export_run':'51605554455','schema':True}.items():
            with self.assertRaises(ValueError):l.validate_binding(dict(info,**{k:v}))
        with self.assertRaises(ValueError):l.seal_text(info,world)
        with self.assertRaises(ValueError):l.active(info)
    def test_sources_and_routes_still_locked(self):
        s=q.sources();self.assertEqual({n:q.sha(b) for n,b in s.items()},{
            'UnifiedPlayerHost.java':'b8df29096a73c4d056bae79f488bcd1b4a54473b5d9ea3757aacfd16155fbd30',
            'StockPlayerAccess.java':'cecb16d22a3fd0fe31fc073a016aa1a3211c6a4e342b184ca9f21530ef24019a',
            'StockTransitWitness.java':'4d9255f00c51d260bb6a8e4b962333b7a475c65b33ff80773b03db96ccc20d29'})
        host,access=s['UnifiedPlayerHost.java'],s['StockPlayerAccess.java']
        for token in [b'ACTIVATION=false;',b'TLC_NATIVE_PLAYER_3',b'new StockReadback(level,raw,worldId,railId,archive,proof,provenance,source)',b'!stockReadback.crewAirshipReady()',b'server.enforceSecureProfile()',b'&&p.enforceWhitelist',b'TLC_STOCK7_READBACK_WAITING']:
            self.assertIn(token,host)
        for token in [b'STOCK_ROUTES_ACTIVE=false;',b'TARGET_TRIAL_ACTIVE=false;',b'HABITABLE_ROUTE_BOUND=false;',b'List.of(4598,4618,30,55)',b's==StockTransitWitness.Station.GROUND||s==StockTransitWitness.Station.TRAIN']:
            self.assertIn(token,access)
        self.assertNotIn(b'CREW_AIRSHIP_ENTRY',access)
        self.assertNotIn(b'TLC_NATIVE_PLAYER_2',host)
        self.assertNotIn(b'exportRun',host)
    def test_wrong_parent_fails(self):
        for name in q.PINS:
            with patch.dict(q.PINS,{name:'0'*64}):
                with self.assertRaises(ValueError):q.sources()

if __name__=='__main__':unittest.main()

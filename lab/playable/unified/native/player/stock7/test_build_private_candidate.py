"""Read-only proof of the derived compile-only candidate source flags."""
import unittest
from unittest.mock import patch
import build_private_candidate as b
import compile_locked as c

class PrivateBuild(unittest.TestCase):
    def test_exact_delta(self):
        raw=b.derive();self.assertEqual(b.own.sha(raw),'e24da85c6d1fbcbd16d96cd64dc8764dcadb641d49ab75c9b99a4965b8c791b6')
        scope={'__file__':str(b.HERE/'build_private_candidate.py'),'__name__':'stock7_private_test'}
        exec(compile(raw,'derived','exec'),scope)
        original,roster=c.sources();active,actual=scope['sources']()
        self.assertEqual(roster,actual)
        changes={'UnifiedPlayerHost.java':[b'ACTIVATION'],'UnifiedPlayerStations.java':[b'ACTIVATION'],
            'StockPlayerAccess.java':[b'STOCK_ROUTES_ACTIVE',b'TARGET_TRIAL_ACTIVE'],
            'GroundControlAdapter.java':[b'TARGET_TRIAL_ACTIVE'],'TrainInteractionGate.java':[b'TRAIN_PACKET_GATE_ACTIVE']}
        for n,before in original.items():
            after=before
            for key in changes.get(n,[]):after=b.own.once(after,key+b'=false;',key+b'=true;')
            self.assertEqual(active[n],after)
        self.assertIn(b'GROUND_CONTROLS_ACTIVE=false;',active['GroundControlAdapter.java'])
        self.assertIn(b'HABITABLE_ROUTE_BOUND=false;',active['StockPlayerAccess.java'])
        self.assertIn(b'server.enforceSecureProfile()',active['UnifiedPlayerHost.java'])
        self.assertNotIn(b'CREW_AIRSHIP_ENTRY',active['StockPlayerAccess.java'])
        self.assertFalse(b.l.READY)
        self.assertIn(b"'runtime_started':False",raw)
        self.assertIn(b"'player_release':False",raw)
    def test_mutated_parent_refused(self):
        for name in ('LOCKED','OWNER','LINEAGE'):
            with patch.object(b,name,'0'*64):
                with self.assertRaises(ValueError):b.derive()

if __name__=='__main__':unittest.main()

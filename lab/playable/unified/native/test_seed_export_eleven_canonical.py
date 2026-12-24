"""Synthetic canonical donor and cold-marker gates; never starts Minecraft."""
import sys,unittest,shutil
from unittest.mock import patch
from pathlib import Path
import seed_export as e
import seed_export11_canonical as c
import run_export_eleven as runner
import test_seed_export_eleven as fixtures
import test_closed
sys.path.insert(0,str(Path(__file__).resolve().parent/'player'))
import seed_import11

class TestCanonical(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.TestEleven();self.f.setUp();self.addCleanup(self.f.tearDown)
        self.root=self.f.base;self.source=self.f.source;self.cold=self.f.cold;self.donor=self.root/'donor';self.third=self.root/'third'
        marker_source=test_closed.ClosedTest()
        (self.source/'unified-private.log').write_bytes(marker_source.raw('seed'))
        (self.cold/'unified-private.log').write_bytes(marker_source.raw('cold'))
        self.raw_cold=marker_source.raw('cold')
    def stale(self):
        # Trailing unused bytes only; all native live bytes remain exact.
        n='sublevels/r.3.-3.0.slvls';p=self.f.world/n;raw=bytearray(p.read_bytes());raw[-1]=9;p.write_bytes(raw)
        return n
    def plan(self):
        original=self.f.index();wanted,receipt=c.prepare_canonical(self.source,original,self.donor,self.f.mark)
        return original,wanted,receipt
    def context(self,receipt):
        shutil.copytree(self.donor,self.third)
        (self.third/'unified-private.log').write_bytes(self.raw_cold)
        return (self.source,self.f.index(),self.cold,receipt,c.cold_receipt(self.third,self.f.mark))
    def export(self,original,wanted,receipt,context,name='out'):
        return e.export_eleven(source=self.donor,cold=self.third,original=wanted,expected_markers=self.f.mark,
           destination=self.root/name,source_commit='a'*40,source_run='123',canonical_context=context)
    def test_locked_helper_and_clean(self):
        self.assertFalse(runner.ACTIVATION)
        with self.assertRaises(e.Refused):
            runner.after_proofs(runner=None,authority=None,lab=None,nonce=None,java=None,d=None,mods=None,host=None,lib=None,entries=None,source=None,cold=None,original=None,expected=None)
        before=self.f.index()
        self.assertIsNone(c.prepare_canonical(self.source,before,self.donor,self.f.mark))
        self.assertFalse(self.donor.exists());self.assertEqual(self.f.index(),before)
    def test_proven_live_and_slot_roster_before_after(self):
        n=self.stale();original,wanted,receipt=self.plan()
        self.assertEqual(self.f.index(),original)
        self.assertEqual(set(receipt['pages']),{n})
        self.assertEqual({k for k in original if original[k]!=wanted[k]},{n})
        self.assertEqual(receipt['pages'][n]['zeroed_nonzero_bytes'],1)
        self.assertEqual(c.verify_canonical(self.source,original,self.donor,wanted,self.f.mark),receipt)
        after,dirs=e.scan(self.donor/e.WORLD,wanted,schema=2,marker_data=self.f.mark)
        self.assertEqual(set(after),set(original))
    def test_invalid_roster_before_cleanup_refused(self):
        self.stale();self.f.put('sublevels/r.3.-3.slvlr',fixtures.page(128,{11:fixtures.holding(0,102)}))
        with self.assertRaisesRegex(e.Refused,'sable_pointer_roster'):
            c.prepare_canonical(self.source,self.f.index(),self.donor,self.f.mark)
        self.assertFalse(self.donor.exists())
    def test_changed_donor_refused(self):
        self.stale();original,wanted,receipt=self.plan()
        p=self.donor/e.WORLD/'data/sable_sub_level_occupancy.dat';p.write_bytes(fixtures.occupancy([0,129,55]))
        with self.assertRaises(e.Refused):c.verify_canonical(self.source,original,self.donor,wanted,self.f.mark)
    def test_third_cold_receipt_required(self):
        self.stale();original,wanted,receipt=self.plan();context=self.context(receipt)
        (self.third/'unified-private.log').write_bytes(b'TLC_UNIFIED_CORE_COLD_PASS invalid\n')
        with self.assertRaisesRegex(e.Refused,'canonical_cold_proof'):
            self.export(original,wanted,receipt,context)
        self.assertFalse((self.root/'out').exists())
    def test_no_alias_to_first_cold(self):
        self.stale();original,wanted,receipt=self.plan();context=self.context(receipt)
        bad=(context[0],context[1],self.third,context[3],context[4])
        with self.assertRaisesRegex(e.Refused,'canonical_cold_scope'):
            self.export(original,wanted,receipt,bad)
    def test_synthetic_roundtrip_canonical(self):
        self.stale();original,wanted,receipt=self.plan();context=self.context(receipt)
        proof=self.export(original,wanted,receipt,context)
        self.assertTrue(proof['canonical_cold']);self.assertEqual(proof['normalization_pages'],1)
        self.assertEqual(self.f.index(),original)
        raw=e.json_bytes(proof);expected={'proof_sha256':e.sha(raw),'source_commit':'a'*40,'source_run':'123','schema':2,'stations':11}
        # Current 210-chunk synthetic cold sequence may not be relabelled
        # as the historical schema2 canonical archive.
        with self.assertRaisesRegex(seed_import11.Refused,'canonical_receipt'):
            seed_import11.extract_seed(self.root/'out'/'seed.tar.gz',raw,self.root/'decoded',expected)
        self.assertFalse((self.root/'decoded').exists())
        # For this purely synthetic archive transport roundtrip only, stand in
        # for the historical marker receipt. The actual current parser and
        # third-cold rejection tests above run without a mock; real historic
        # artifact import is independently exercised against pinned bytes.
        legacy=seed_import11.HISTORICAL_COLD_MARKERS_SHA256
        with patch.object(c,'cold_receipt',return_value=legacy):
            historical=self.export(original,wanted,receipt,context[:4]+(legacy,),name='legacy')
        old_raw=e.json_bytes(historical);old_expected=dict(expected,proof_sha256=e.sha(old_raw))
        cart,checked=seed_import11.extract_seed(self.root/'legacy'/'seed.tar.gz',old_raw,self.root/'decoded',old_expected)
        self.assertEqual(cart,self.f.mark['.cart'].decode().strip());self.assertEqual(historical,checked)
        self.assertFalse((self.root/'decoded'/'session.lock').exists())
if __name__=='__main__':unittest.main()

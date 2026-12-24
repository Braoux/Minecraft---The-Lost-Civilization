"""Synthetic source/receipt tests; no native execution or player."""
import pathlib,shutil,sys,unittest
from unittest.mock import patch
import seed_export as e
import ground64_export_contract as g
import joint_export_contract as old
import joint_inventory as capture
import run_export_ground64 as helper
import run_ground64_export as runner
import seed_export11_canonical as canonical
import test_seed_export_eleven as fixtures
import test_closed
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent/'player'))
import seed_import11,seed_import_joint,seed_import_ground64

class Ground64(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.TestEleven();self.f.setUp();self.addCleanup(self.f.tearDown)
        for pair in e.ELEVEN_REGIONS:
            n='sublevels/r.%d.%d.slvlr'%pair
            if not (self.f.world/n).exists():self.f.put(n,fixtures.page(128,{}))
        for p in (self.f.world/'sublevels').glob('*.s'):p.rmdir()
        marks=test_closed.ClosedTest();(self.f.source/'unified-private.log').write_bytes(marks.raw('seed'))
        shutil.rmtree(self.f.cold);shutil.copytree(self.f.source,self.f.cold)
        (self.f.cold/'unified-private.log').write_bytes(marks.raw('cold'))
        self.third=self.f.base/'third';shutil.copytree(self.f.cold,self.third)
        files,dirs,masks=capture.inspect(self.f.world)
        self.assertEqual(masks,g.SEED_MASKS)
        for k,v in [('SEED_FILES',files),('SEED_DIRS',dirs),('COLD_FILES',files),('COLD_DIRS',dirs)]:
            obj=patch.object(g,k,v);obj.start();self.addCleanup(obj.stop)
    def evidence(self):
        return g.fields('a'*40,'123',capture.inspect(self.f.world),capture.inspect(self.f.cold/e.WORLD),capture.inspect(self.third/e.WORLD),
             canonical.cold_receipt(self.f.cold,self.f.mark,schema=5),canonical.cold_receipt(self.third,self.f.mark,schema=5))
    def export(self,**kw):
        args=dict(source=self.f.source,cold=self.third,original=self.f.index(),expected_markers=self.f.mark,destination=self.f.base/'out',
           source_commit='a'*40,source_run='123',ground64_first_cold=self.f.cold,ground64_fields=self.evidence())
        args.update(kw);return e.export_ground64(**args)
    def pin(self,p):
        raw=e.json_bytes(p);return raw,{'proof_sha256':e.sha(raw),'source_commit':'a'*40,'source_run':'123','schema':5,'stations':11}
    def test_roundtrip_clean_and_old_isolation(self):
        p=self.export();raw,pin=self.pin(p);a=self.f.base/'out'/'seed.tar.gz'
        self.assertEqual(p['schema'],5);self.assertEqual(p['ground_variant'],'64rpm')
        self.assertEqual(p['inventory_run'],p['source_run']);self.assertEqual(p['inventory_source'],p['source_commit'])
        self.assertEqual(p['third_cold_inventory'],p['cold_inventory']);self.assertFalse(p['canonical_cold'])
        for reader in (seed_import11,seed_import_joint):
            with self.assertRaises(reader.Refused):reader.proof_receipt(raw,pin)
        cart,checked=seed_import_ground64.extract_seed(a,raw,self.f.base/'decoded',pin)
        self.assertEqual(checked,p);self.assertEqual(cart,self.f.mark['.cart'].decode().strip())
        self.assertEqual(old.SCHEMA,4);self.assertEqual(old.INVENTORY_RUN,'51600866714')
        with self.assertRaises(seed_import_ground64.Refused):seed_import_ground64.extract_seed(a,raw,self.f.base/'decoded',pin)
    def test_schema5_relabel_and_bad_evidence(self):
        p=self.export()
        for field,value in [('schema',4),('ground_variant','32rpm'),('ground_plan_sha256','0'*64),('inventory_run','51600866714'),
          ('inventory_source','b'*40),('cold_markers_sha256','0'*64),('third_cold_inventory',{}),
          ('seed_inventory',dict(p['seed_inventory'],masks=dict(p['seed_inventory']['masks'],slot_dir=False))),('routes',1),('player_release',True)]:
            raw,pin=self.pin(dict(p,**{field:value}))
            with self.assertRaises(seed_import_ground64.Refused):seed_import_ground64.proof_receipt(raw,pin)
    def test_clean_third_required_distinct(self):
        fields=self.evidence()
        with self.assertRaisesRegex(e.Refused,'ground64_cold_scope'):self.export(ground64_first_cold=self.third,ground64_fields=fields)
        (self.third/'unified-private.log').write_bytes(b'invalid')
        with self.assertRaises(e.Refused):self.export(ground64_fields=fields)
        self.assertFalse((self.f.base/'out').exists())
    def test_mask_mismatch_refused_without_export(self):
        fields=self.evidence();(self.f.world/'sublevels/r.-4.1.slvlr').unlink()
        with self.assertRaises(ValueError):self.export(ground64_fields=fields)
        self.assertFalse((self.f.base/'out').exists())
    def test_actual_canonical_page_third_cold(self):
        n='sublevels/r.3.-3.0.slvls';p=self.f.world/n;raw=bytearray(p.read_bytes());raw[-1]=9;p.write_bytes(raw)
        original=self.f.index();donor=self.f.base/'donor';third=self.f.base/'third2'
        wanted,receipt=canonical.prepare_canonical(self.f.source,original,donor,self.f.mark,schema=5)
        shutil.copytree(donor,third);(third/'unified-private.log').write_bytes(test_closed.ClosedTest().raw('cold'))
        f=self.evidence();p=self.export(source=donor,cold=third,original=wanted,ground64_fields=f,
           canonical_context=(self.f.source,original,self.f.cold,receipt,f['third_cold_markers_sha256']))
        self.assertTrue(p['canonical_cold']);self.assertEqual(p['normalization_pages'],1);self.assertEqual(self.f.index(),original)
        raw,pin=self.pin(p);seed_import_ground64.extract_seed(self.f.base/'out'/'seed.tar.gz',raw,self.f.base/'decoded',pin)
    def test_locked_authority_and_independent_regions(self):
        self.assertFalse(helper.ACTIVATION);self.assertFalse(runner.export_authorized(object(),self.f.base))
        self.assertEqual(e.scope_contract(5),e.scope_contract(4))
        for x,z in capture.EXTRA:
            with self.assertRaises(e.Refused):e.family(f'sublevels/r.{x}.{z}.slvlr',False,schema=5)
        with self.assertRaises(e.Refused):helper.after_proofs(runner=None,authority=None,lab=None,nonce=None,java=None,d=None,mods=None,host=None,lib=None,entries=None,source=None,cold=None,original=None,expected=None)

if __name__=='__main__':unittest.main()

"""Pure fixture tests of distinct schema4. No native runtime/player activation."""
import pathlib,shutil,sys,unittest,tarfile,json
from unittest.mock import patch
import seed_export as e
import joint_export_contract as j
import joint_inventory as capture
import run_export_joint as helper
import seed_export11_canonical as canonical
import test_seed_export_eleven as fixtures
import test_closed
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent/'player'))
import seed_import11,seed_import_joint

class Joint(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.TestEleven();self.f.setUp();self.addCleanup(self.f.tearDown)
        # Match actual finite region presence. Test file/dir counts are synthetic
        # and mocked only in this test, never in the checked-in run helper.
        for pair in e.ELEVEN_REGIONS:
            n='sublevels/r.%d.%d.slvlr'%pair
            if not (self.f.world/n).exists():self.f.put(n,fixtures.page(128,{}))
        for p in (self.f.world/'sublevels').glob('*.s'):p.rmdir()
        shutil.rmtree(self.f.cold);shutil.copytree(self.f.source,self.f.cold)
        files,dirs,masks=capture.inspect(self.f.world)
        self.assertEqual(masks,j.SEED_MASKS)
        for k,v in [('SEED_FILES',files),('SEED_DIRS',dirs),('COLD_FILES',files),('COLD_DIRS',dirs)]:
            obj=patch.object(j,k,v);obj.start();self.addCleanup(obj.stop)
    def export(self,name='out',**kw):
        args=dict(source=self.f.source,cold=self.f.cold,original=self.f.index(),expected_markers=self.f.mark,destination=self.f.base/name,source_commit='a'*40,source_run='123')
        args.update(kw);return e.export_joint(**args)
    def expected(self,p):
        raw=e.json_bytes(p);return raw,{'proof_sha256':e.sha(raw),'source_commit':'a'*40,'source_run':'123','schema':4,'stations':11}
    def test_exact_observed_scope_not_projection(self):
        self.assertEqual(e.joint_regions(),e.ELEVEN_REGIONS)
        for x,z in capture.EXTRA:
            with self.assertRaises(e.Refused):e.family(f'sublevels/r.{x}.{z}.slvlr',False,schema=4)
        self.assertFalse(helper.ACTIVATION)
        with self.assertRaises(e.Refused):helper.after_proofs(runner=None,authority=None,lab=None,nonce=None,java=None,d=None,mods=None,host=None,lib=None,entries=None,source=None,cold=None,original=None,expected=None)
    def test_joint_roundtrip_and_historical_isolation(self):
        p=self.export();raw,pin=self.expected(p)
        self.assertEqual((p['schema'],p['stations'],p['marker_files'],p['sable_bodies'],p['chunks'],p['landing_points']),(4,11,9,3,210,27))
        self.assertEqual(p['inventory_run'],'51600866714')
        archive=self.f.base/'out'/'seed.tar.gz'
        with self.assertRaises(seed_import11.Refused):seed_import11.extract_seed(archive,raw,self.f.base/'legacy',pin)
        cart,checked=seed_import_joint.extract_seed(archive,raw,self.f.base/'decoded',pin)
        self.assertEqual(cart,self.f.mark['.cart'].decode().strip());self.assertEqual(checked,p)
        self.assertFalse((self.f.base/'decoded'/'session.lock').exists())
        with self.assertRaises(seed_import_joint.Refused):seed_import_joint.extract_seed(archive,raw,self.f.base/'decoded',pin)
        for field,value in [('schema',2),('chunks',178),('landing_points',0),('inventory_run','1'),('inventory_source','b'*40),('world_files',1),('routes',1),('player_release',True)]:
            bad=dict(p,**{field:value});rb,pb=self.expected(bad)
            with self.assertRaises(seed_import_joint.Refused):seed_import_joint.proof_receipt(rb,pb)
    def test_missing_empty_hold_rejected(self):
        (self.f.world/'sublevels/r.-4.1.slvlr').unlink()
        with self.assertRaisesRegex(e.Refused,'joint_inventory'):self.export()
        self.assertFalse((self.f.base/'out').exists())
    def test_added_unqualified_region_rejected(self):
        self.f.put('sublevels/r.2.1.slvlr',fixtures.page(128,{}))
        with self.assertRaises(e.Refused):self.export()
    def test_canonical_joint_current_not_historical(self):
        # Actual canonical page implementation + synthetic parser marker logs.
        n='sublevels/r.3.-3.0.slvls';p=self.f.world/n;raw=bytearray(p.read_bytes());raw[-1]=9;p.write_bytes(raw)
        marks=test_closed.ClosedTest();(self.f.source/'unified-private.log').write_bytes(marks.raw('seed'))
        (self.f.cold/'unified-private.log').write_bytes(marks.raw('cold'))
        original=self.f.index();donor=self.f.base/'donor';third=self.f.base/'third'
        wanted,receipt=canonical.prepare_canonical(self.f.source,original,donor,self.f.mark,schema=4)
        shutil.copytree(donor,third);(third/'unified-private.log').write_bytes(marks.raw('cold'))
        cold_sha=canonical.cold_receipt(third,self.f.mark,schema=4);self.assertEqual(cold_sha,j.COLD_MARKERS_SHA256)
        p=self.export(source=donor,cold=third,original=wanted,canonical_context=(self.f.source,original,self.f.cold,receipt,cold_sha))
        raw,pin=self.expected(p)
        self.assertTrue(p['canonical_cold']);self.assertEqual(p['normalization_pages'],1)
        self.assertEqual(self.f.index(),original)
        seed_import_joint.extract_seed(self.f.base/'out'/'seed.tar.gz',raw,self.f.base/'decoded',pin)
        self.assertNotEqual(cold_sha,seed_import11.HISTORICAL_COLD_MARKERS_SHA256)

if __name__=='__main__':unittest.main()

"""Pure round-trip of synthetic eleven archive through strict consumer."""
import io,json,sys,tarfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import seed_export as e
import test_seed_export_eleven as fixtures
import seed_import11 as importer
class TestImport(unittest.TestCase):
    def setUp(self):
        self.fixture=fixtures.TestEleven();self.fixture.setUp();self.addCleanup(self.fixture.tearDown)
        self.root=self.fixture.base;self.proof=self.fixture.export();self.archive=self.root/'out'/'seed.tar.gz'
        self.raw=e.json_bytes(self.proof);self.expected={'proof_sha256':e.sha(self.raw),'source_commit':'a'*40,'source_run':'123','schema':2,'stations':11}
    def extract(self,name='world',raw=None,expected=None,archive=None):
        return importer.extract_seed(archive or self.archive,raw or self.raw,self.root/name,expected or self.expected)
    def mutate(self,change):
        with tarfile.open(self.archive,'r:gz') as t:members={n:t.extractfile(n).read() for n in t.getnames()}
        m=json.loads(members.pop('manifest.json'));change(m,members)
        m['files']={n:{'bytes':len(v),'sha256':e.sha(v)} for n,v in members.items()}
        rawman=e.json_bytes(m);out=self.root/'mutated.tar.gz'
        with tarfile.open(out,'x:gz') as t:
            for n,data in sorted({**members,'manifest.json':rawman}.items()):
                ent=tarfile.TarInfo(n);ent.size=len(data);ent.mode=0o600;ent.mtime=0;ent.uid=ent.gid=0
                t.addfile(ent,io.BytesIO(data))
        proof=dict(self.proof,archive_bytes=out.stat().st_size,archive_sha256=importer.digest(out),manifest_sha256=e.sha(rawman))
        raw=e.json_bytes(proof);expected=dict(self.expected,proof_sha256=e.sha(raw))
        return raw,expected,out
    def test_roundtrip(self):
        cart,p=self.extract()
        self.assertEqual(cart,self.fixture.mark['.cart'].decode().strip());self.assertEqual(p,self.proof)
        self.assertFalse((self.root/'world'/'session.lock').exists());self.assertFalse((self.root/'world'/'playerdata').exists())
        self.assertEqual((self.root/'world'/'entities/r.0.0.mca').read_bytes(),b'')
        self.assertTrue((self.root/'world'/'sublevels/r.3.-3.r').is_dir())
        with self.assertRaises(importer.Refused):self.extract()
    def test_exact_pin_schema_and_source(self):
        for expected in (dict(self.expected,source_commit='b'*40),dict(self.expected,source_run='124'),dict(self.expected,schema=1),dict(self.expected,stations=10)):
            with self.assertRaises(importer.Refused):self.extract(expected=expected)
        self.assertFalse((self.root/'world').exists())
    def test_schema_or_count_relabel_refused(self):
        for field,val in [('schema',1),('stations',10),('marker_files',8),('sable_bodies',2),('canonical_cold',True),('normalization_pages',1)]:
            p=dict(self.proof,**{field:val});raw=e.json_bytes(p);expected=dict(self.expected,proof_sha256=e.sha(raw))
            with self.assertRaises(importer.Refused):self.extract(raw=raw,expected=expected)
    def test_historical_canonical_receipt_independent_of_current_native_parser(self):
        # Validate manifest linkage, not live page semantics (covered by
        # canonical reader tests). A changed runtime marker sequence must
        # never silently change acceptance of an immutable schema2 archive.
        from parse_closed import MARKS,UNION_MARK
        with tarfile.open(self.archive,'r:gz') as t:
            m=json.load(t.extractfile('manifest.json'))
        p=dict(self.proof,canonical_cold=True,normalization_pages=1)
        m['canonical_cold']=True
        rel='sublevels/r.3.-3.slvlr';item=m['files']['world/'+rel]
        m['canonical_receipt']={'original_inventory_sha256':'a'*64,
          'third_cold_markers_sha256':'147f6bf9e5720af4c3eaddccd6a7e19855cca46b436f540902c41d8c9ce9b0a6',
          'pages':{rel:{'before_sha256':'b'*64,'after_sha256':item['sha256'],
            'bytes':item['bytes'],'zeroed_nonzero_bytes':1,'records':1,'live_sha256':'c'*64}}}
        importer.manifest(e.json_bytes(m),p)
        current=e.sha(e.json_bytes([UNION_MARK]+MARKS['cold']))
        self.assertNotEqual(current,importer.HISTORICAL_COLD_MARKERS_SHA256)
        for substituted in (current,'d'*64):
            m['canonical_receipt']['third_cold_markers_sha256']=substituted
            with self.assertRaises(importer.Refused):importer.manifest(e.json_bytes(m),p)
    def test_modified_marker_roster_refused_after_rehash(self):
        raw,expected,archive=self.mutate(lambda m,files:files.__setitem__('markers/.sub415-stock',self.fixture.mark['.ground-stock']))
        with self.assertRaises(importer.Refused):self.extract(raw=raw,expected=expected,archive=archive)
        self.assertFalse((self.root/'world').exists())
    def test_modified_pointer_refused_after_rehash(self):
        raw,expected,archive=self.mutate(lambda m,files:files.__setitem__('world/sublevels/r.3.-3.slvlr',fixtures.page(128,{11:fixtures.holding(0,102)})))
        with self.assertRaises(importer.Refused):self.extract(raw=raw,expected=expected,archive=archive)
        self.assertFalse((self.root/'world').exists())
    def test_private_directory_refused(self):
        def change(m,files):m['directories'][0]='playerdata';m['directories'].sort()
        raw,expected,archive=self.mutate(change)
        with self.assertRaises(importer.Refused):self.extract(raw=raw,expected=expected,archive=archive)
        self.assertFalse((self.root/'world').exists())
    def test_existing_world_never_replaced(self):
        target=self.root/'world';target.mkdir();(target/'untouched').write_bytes(b'owner data')
        with self.assertRaises(importer.Refused):self.extract()
        self.assertEqual((target/'untouched').read_bytes(),b'owner data')
    def test_publish_refuses_existing_empty_directory(self):
        stage=self.root/'stage';stage.mkdir();(stage/'fixture').write_bytes(b'synthetic')
        target=self.root/'target';target.mkdir()
        with self.assertRaises(importer.Refused):importer.publish_no_replace(stage,target)
        self.assertTrue(stage.is_dir());self.assertEqual(list(target.iterdir()),[])
if __name__=='__main__':unittest.main()

"""Synthetic filesystem contract tests only; do not start a Minecraft runtime."""
import argparse,contextlib,hashlib,io,re,subprocess,sys,tempfile,unittest
from pathlib import Path
import run_closed as r
SABLE_JAR=None
if __name__=='__main__':
    cli=argparse.ArgumentParser(add_help=False)
    cli.add_argument('--sable-jar',type=Path)
    opts,remaining=cli.parse_known_args()
    if opts.sable_jar is not None:
        SABLE_JAR=opts.sable_jar.resolve()
        if not SABLE_JAR.is_file():cli.error('--sable-jar must identify the exact local file')
    sys.argv=[sys.argv[0],*remaining]
def javap(cls,verbose=False):
    return subprocess.check_output(['java','-m','jdk.jdeps/com.sun.tools.javap.Main','-cp',str(SABLE_JAR),'-c','-p',*(['-v'] if verbose else []),cls],text=True,timeout=10)

class WeatherInventoryTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name).resolve()
        self.world=self.root/r.WORLD
        self.world.mkdir()
        (self.world/'level.dat').write_bytes(b'synthetic placeholder; no native claim')
        r.pack_install(self.world/'datapacks'/'tlc_unified_closed')
        for n in r.WEATHER_REGIONS:self.put(n,b'synthetic region placeholder')
    def tearDown(self):self.temp.cleanup()
    def put(self,n,raw):
        p=self.world/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);return p
    def read(self,which='seed_inventory'):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):files=r.inventory(self.root,which)
        return files,out.getvalue()
    def refused(self,gate,contains,which='seed_inventory'):
        out=io.StringIO()
        with contextlib.redirect_stdout(out),self.assertRaises(RuntimeError):r.inventory(self.root,which)
        self.assertEqual(r.stage,which+'_'+gate)
        self.assertIn(contains,out.getvalue())
        self.assertNotIn(str(self.root),out.getvalue())
    @unittest.skipUnless(SABLE_JAR is not None,'optional exact Sable JAR not provided; bytecode probe not executed')
    def test_exact_native_empty_header_bytecode(self):
        self.assertEqual(hashlib.sha256(SABLE_JAR.read_bytes()).hexdigest(),'9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2')
        stem='dev.ryanhcode.sable.sublevel.storage.'
        storage=javap(stem+'serialization.SubLevelStorage',True)
        region=javap(stem+'region.SubLevelRegionFile')
        file=javap(stem+'region.SubLevelStorageFile')
        config=javap('dev.ryanhcode.sable.SableServerConfig')
        self.assertIn('attemptLoadHoldingChunk',storage);self.assertIn('SubLevelRegionFile."<init>"',storage)
        self.assertIn(r'r.\u0001.\u0001',storage);self.assertIn(r'\u0001.slvlr',storage)
        self.assertIn('StandardOpenOption.CREATE',file);self.assertIn('sipush        4096',file)
        self.assertIn('padOrTruncateToFullSector',file);self.assertIn('PADDING_BUFFER',file)
        self.assertIn('ByteBuffer.allocateDirect:(I)',file)
        self.assertIn('sipush        128',region)
        self.assertRegex(config,r'String sub_level_storage_pruning\n\s+\d+: iconst_0\n')
    def test_exact_empty_native_header_preserved(self):
        self.assertEqual(r.EMPTY_SABLE_HEADER_SHA,hashlib.sha256(bytes(4096)).hexdigest())
        first,msg=self.read()
        self.assertIn('weather_regions=4 sable_empty=0 sable_other=0 player_records=0',msg)
        for n in r.WEATHER_EMPTY_HEADERS:self.put(n,bytes(4096))
        second,msg=self.read()
        self.assertEqual(set(second)-set(first),r.WEATHER_EMPTY_HEADERS)
        self.assertTrue(all(second[n]==r.EMPTY_SABLE_HEADER_SHA for n in r.WEATHER_EMPTY_HEADERS))
        self.assertIn('weather_regions=4 sable_empty=4 sable_other=0 player_records=0',msg)
        cold,_=self.read('cold_copy_inventory');self.assertEqual(second,cold)
    def test_header_payload_truncation_or_zero_length_refused(self):
        n=next(iter(r.WEATHER_EMPTY_HEADERS))
        for bad in (bytes(4095),bytes(4097),b'',b'\x01'+bytes(4095),bytes(4095)+b'\x01'):
            self.put(n,bad)
            self.refused('weather_storage','sable_empty=0 sable_other=1')
    def test_unexpected_page_region_or_external_payload_refused(self):
        for suffix in ('r.1.0.slvlr','r.-1.-1.0.slvls','r.-1.0.r/chunk','r.0.0.slvlr.extra','README'):
            path=self.put(r.WEATHER_PREFIX+'sublevels/'+suffix,bytes(4096))
            self.refused('weather_storage','sable_empty=0 sable_other=1');path.unlink()
    def test_weather_region_missing_and_pack_changed_distinguished(self):
        n=next(iter(r.WEATHER_REGIONS));p=self.world/n;p.unlink()
        self.refused('weather_regions','weather_regions=3')
        self.put(n,b'placeholder')
        q=self.world/'datapacks'/'tlc_unified_closed'/'pack.mcmeta'
        q.write_bytes(q.read_bytes()+b' ')
        self.refused('pack','weather_regions=4')
    def test_any_player_record_refused_no_raw_path(self):
        self.put(r.WEATHER_PREFIX+'playerdata/private.dat',b'no data')
        self.refused('player_records','player_records=1')
    def test_existing_tree_index_refusal_not_relaxed(self):
        p=self.world/'unexpected-link'
        p.symlink_to(self.world/'level.dat')
        out=io.StringIO()
        with contextlib.redirect_stdout(out),self.assertRaises(RuntimeError):r.inventory(self.root,'seed_inventory')
        self.assertEqual(r.stage,'seed_inventory_tree')
        self.assertIn('TLC_UNIFIED_INVENTORY_TREE_REFUSAL mode=seed_inventory',out.getvalue())
        self.assertIn('nonregular=1',out.getvalue())
        self.assertNotIn(str(self.root),out.getvalue())
if __name__=='__main__':unittest.main()

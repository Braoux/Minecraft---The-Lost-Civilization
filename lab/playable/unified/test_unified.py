"""Offline only: manifest integrity, geometry, refusal cases, generated hub sources."""
import copy, hashlib, io, json, unittest, zipfile
from audit import audit, collect, read_pack, load_json, ROOT, EXACT, CIVIL
from hub import HERE, validate, build, compile_hub, disjoint

class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.result=audit()
    def test_inventory(self):
        r=self.result;self.assertEqual(len(r['profiles']),9);self.assertEqual(len(r['projects']),10)
        self.assertEqual(sum(v['scope']=='exact-pack-bytes' for v in r['profiles'].values()),9)
        self.assertFalse(r['release_allowed']);self.assertTrue(r['profiles']['civilair']['release_source_matches'])
    def test_side_rules(self):
        a=self.result['projects']['AANobbMI']['artifact'];self.assertEqual(a['env'],{'client':'required','server':'unsupported'})
    def test_hash_refuses(self):
        with self.assertRaises(ValueError):read_pack(ROOT/EXACT['naval'],'0'*64)
    def test_duplicate_project(self):
        i=load_json(ROOT/CIVIL);i['files'].append(copy.deepcopy(i['files'][0]))
        with self.assertRaises(ValueError):collect({'a':i})
    def test_conflicting_versions(self):
        i=load_json(ROOT/CIVIL);j=copy.deepcopy(i);j['files'][0]['hashes']['sha1']='0'*40
        with self.assertRaises(ValueError):collect({'a':i,'b':j})
    def test_invalid_source(self):
        i=load_json(ROOT/CIVIL);i['files'][0]['downloads']=['https://example.com/a.jar']
        with self.assertRaises(ValueError):collect({'a':i})
    def test_runtime_mismatch(self):
        i=load_json(ROOT/CIVIL);i['dependencies']['neoforge']='21.1.0'
        with self.assertRaises(ValueError):collect({'a':i})
    def test_exact_packs_same_core(self):
        p=self.result['profiles'];self.assertEqual(len({p[x]['sha256'] for x in ('create','rail','ground','train','crew120')}),1)

class Hub(unittest.TestCase):
    def setUp(self):self.p=load_json(HERE/'plan.json');self.c=load_json(ROOT/'lab/playable/stations.json')
    def invalid(self,fn):
        fn(self.p)
        with self.assertRaises(ValueError):validate(self.p,self.c)
    def test_full_catalog(self):self.assertTrue(validate(self.p,self.c));self.assertEqual(len(self.p['stations']),19)
    def test_duplicate(self):self.invalid(lambda p:p['stations'].append(copy.deepcopy(p['stations'][0])))
    def test_overlap(self):self.invalid(lambda p:p['stations'][1].update(min=[80,65,-32],max=[255,90,31]))
    def test_hub_reserved(self):self.invalid(lambda p:p['stations'][0].update(min=[0,65,-32]))
    def test_missing_coverage(self):self.invalid(lambda p:p['stations'][0].update(covers=[]))
    def test_invalid_destination(self):self.invalid(lambda p:p['stations'][0].update(arrival=[5000,71,8]))
    def test_unreviewed_route(self):self.invalid(lambda p:p['stations'][2].update(arrival=[513,70,0],**{'return':[514,70,0]}))
    def test_touch_overlap(self):self.assertFalse(disjoint({'min':[0,0,0],'max':[2,2,2]},{'min':[2,0,0],'max':[4,2,2]}))
    def test_hub_landing_not_over_any_pad_or_sign(self):
        x,y,z=self.p['hub']['arrival']
        for n in range(len(self.p['stations'])):
            px,pz=-20+10*(n%5),-20+10*(n//5)
            self.assertNotIn((x,z),[(px,pz),(px,pz-1)])
        self.assertEqual(self.p['hub']['arrival'],[0,71,5])
        self.invalid(lambda p:p['hub'].update(arrival=[0,71,0]))
    def test_deterministic(self):self.assertEqual(build(self.p,self.c),build(self.p,self.c))
    def test_pack(self):
        with zipfile.ZipFile(io.BytesIO(build(self.p,self.c))) as z:
            self.assertIsNone(z.testzip());self.assertEqual(json.loads(z.read('pack.mcmeta'))['pack']['pack_format'],48)
            self.assertEqual(len(z.namelist()),8);self.assertFalse(any('load.json' in n for n in z.namelist()))
    def test_scope_and_no_activation(self):
        f=compile_hub(self.p,self.c);install=f['data/tlc_unified/function/install_hub.mcfunction']
        self.assertIn('execute unless data storage tlc_unified:state {authorized:1b,revision:1} run return 0',install)
        self.assertIn('execute if entity @a run return 0',install)
        self.assertLess(install.index('hub_attempted set value 1b'),install.index('fill -30 70 -30'))
        self.assertEqual(install.count('execute unless block'),61*61*4)
        alltext='\n'.join(f.values());self.assertNotIn('armed set value',alltext);self.assertNotIn('ready set value',alltext);self.assertNotIn('tp @a',alltext)
        self.assertNotIn('gamerule ',alltext);self.assertNotIn('setworldspawn',alltext)
    def test_routes_guarded(self):
        f=compile_hub(self.p,self.c);r=[v for k,v in f.items() if '/enter_' in k or '/return_' in k]
        self.assertEqual(len(r),4)
        for v in r:
            self.assertIn('armed:1b,ready:',v);self.assertIn('execute unless block',v);self.assertIn('tp @s ',v);self.assertIn('execute unless dimension minecraft:overworld',v)
    def test_no_fake_stations(self):
        f=compile_hub(self.p,self.c);i=f['data/tlc_unified/function/install_hub.mcfunction']
        self.assertEqual(i.count('Banc en attente'),19);self.assertEqual(i.count('minecraft:gray_concrete'),19)
        self.assertNotIn('summon',i);self.assertNotIn('kill ',i)

if __name__=='__main__':unittest.main()

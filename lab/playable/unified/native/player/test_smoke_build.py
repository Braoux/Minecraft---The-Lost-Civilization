import hashlib,io,json,re,tarfile,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import smoke_build as s

class TestSmoke(unittest.TestCase):
    def test_exact_source_roster_locked(self):
        self.assertEqual(len(s.sources()),7)
        self.assertEqual(len(s.ROSTER),17)
        self.assertTrue(all(b'ACTIVATION=false' in s.sources()[n] for n in s.LOCKED))
        with self.assertRaises(s.Refused):s.sources(True)
    def test_waiting_only(self):
        good=b'[Server thread/INFO] '+s.WAITING+b'\n[Server thread/INFO] Stopping server\nAll dimensions are saved\n'
        self.assertTrue(s.waiting_pass(good,0,True))
        for bad in (good.replace(s.WAITING,b'TLC_NATIVE_PLAYER_READY stations=2'),good+s.WAITING,good+b'TLC_NATIVE_PLAYER_REFUSED',
                    good+b'Player logged in with entity id',good.replace(s.SAVE,b''),good.replace(s.STOP,b''),good+s.WAITING+b'\n'):
            self.assertFalse(s.waiting_pass(bad,0,True))
        self.assertFalse(s.waiting_pass(good,143,True));self.assertFalse(s.waiting_pass(good,0,False))
        self.assertEqual(s.native_marks(b'prefix '+s.WAITING,partial=True),[])
        self.assertEqual(s.native_marks(b'prefix '+s.WAITING+b'\n',partial=True),[s.WAITING])
        self.assertIsNone(s.native_marks(b'x'*(s.CAP+1)))
    def test_names_and_docker(self):
        self.assertEqual(s.scoped_names(['synthetic_fixture_name'[:16]]),'synthetic_fixtur')
        for bad in ([],['x'],['name','NAME'],['name;stop'],['name\nstop'],['one','two','three','four','five']):
            with self.assertRaises(s.Refused):s.scoped_names(bad)
        with tempfile.TemporaryDirectory() as td,patch.object(s.os,'getuid',return_value=1000):
            root=Path(td).resolve();image='sha256:'+'1'*64
            spec=s.docker_spec(root,{'world':str(uuid.uuid4()),'session':str(uuid.uuid4()),'names':'FixtureOnly','host_sha256':'2'*64,'export_schema':2,'export_commit':'a'*40,'export_run':'123','export_proof_sha256':'b'*64},image)
            self.assertIn('--network=none',spec);self.assertIn('--read-only',spec);self.assertIn('--pull=never',spec);self.assertIn('--cap-drop=ALL',spec)
            self.assertNotIn('--publish',spec);self.assertNotIn('--privileged',spec);self.assertNotIn('whitelist add',spec)
            self.assertEqual(spec[spec.index('--log-driver'):spec.index('--log-driver')+6],['--log-driver','json-file','--log-opt','max-size=1m','--log-opt','max-file=1'])
    def test_inspect_scope_rejects_host_network_and_mount(self):
        with tempfile.TemporaryDirectory() as td,patch.object(s.os,'getuid',return_value=1000),patch.object(s.os,'getgid',return_value=1000):
            root=Path(td).resolve();image='sha256:'+'1'*64
            spec={'Image':image,'HostConfig':{'NetworkMode':'none','PortBindings':{},'PublishAllPorts':False,'Privileged':False,
                'ReadonlyRootfs':True,'CapDrop':['ALL'],'SecurityOpt':['no-new-privileges'],'Tmpfs':{'/tmp':'rw,noexec,nosuid,size=64m'},
                'LogConfig':{'Type':'json-file','Config':{'max-size':'1m','max-file':'1'}}},
                'Mounts':[{'Type':'bind','Source':str(root),'Destination':'/data/play','RW':True}],
                'Config':{'User':'1000:1000','WorkingDir':'/data/play','Entrypoint':['java']}}
            s.inspect_scope(spec,root,image)
            for name,value in [('NetworkMode','host'),('PortBindings',{'25586/tcp':[{}]}),('Privileged',True),('ReadonlyRootfs',False),('LogConfig',{'Type':'local','Config':{'max-size':'1m','max-file':'1'}}),('LogConfig',{'Type':'json-file','Config':{}}),('LogConfig',{'Type':'json-file','Config':{'max-size':'1m','max-file':'1','env':'PRIVATE'}})]:
                bad=json.loads(json.dumps(spec));bad['HostConfig'][name]=value
                with self.assertRaises(s.Refused):s.inspect_scope(bad,root,image)
            bad=json.loads(json.dumps(spec));bad['Mounts'].append({'Type':'bind','Source':'/var/run/docker.sock','Destination':'/var/run/docker.sock','RW':True})
            with self.assertRaises(s.Refused):s.inspect_scope(bad,root,image)
    def test_refused_without_arming(self):
        with self.assertRaises(s.Refused):s.prepare_waiting(None,None,None,None,None,None,None,None,None,None,None)
        with self.assertRaises(s.Refused):s.run_waiting(None,None,None,None,None)
    def test_seed_archive_checked_members(self):
        # Pure, synthetic bytes exercise extraction and proof rejection; not real Minecraft evidence.
        cart=str(uuid.uuid4())
        files={'world/level.dat':b'placeholder'}
        files.update({'markers/'+n:(cart+'\n').encode() if n=='.cart' else b'fixture\n' for n in s.EXPECTED_MARKERS})
        meta={'schema':1,'kind':'closed synthetic seed candidate only','source_commit':'a'*40,'source_run':'123','minecraft':'1.21.1','neoforge':'21.1.268',
          'java':21,'profile':'union','players':0,'clients':0,'routes':0,'player_release':False,'native_seed_cold':True,'original_unchanged':True,
          'canonical_cold':False,'canonical_receipt':None,'files':{n:{'bytes':len(v),'sha256':s.sha(v)} for n,v in files.items()}}
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve();archive=root/'seed.tar.gz';manifest=s.canonical(meta)
            with tarfile.open(archive,'w:gz') as tar:
                for n,data in sorted({**files,'manifest.json':manifest}.items()):
                    entry=tarfile.TarInfo(n);entry.size=len(data);tar.addfile(entry,io.BytesIO(data))
            proof={'schema':1,'source_commit':'a'*40,'source_run':'123','native_seed_cold':True,'source_unchanged':True,'stations':10,'world_files':1,
                 'marker_files':8,'players':0,'clients':0,'routes':0,'player_release':False,'canonical_cold':False,'normalization_pages':0,
                 'archive_bytes':archive.stat().st_size,'archive_sha256':s.digest(archive),'manifest_sha256':s.sha(manifest)}
            raw=s.canonical(proof);expected={'proof_sha256':s.sha(raw),'source_commit':'a'*40,'source_run':'123'}
            self.assertEqual(s.extract_seed(archive,raw,root/'world',expected)[0],cart)
            self.assertEqual((root/'world'/'level.dat').read_bytes(),b'placeholder')
            with self.assertRaises(s.Refused):s.extract_seed(archive,raw,root/'other',dict(expected,source_run='124'))
            with self.assertRaises(s.Refused):s.extract_seed(archive,raw,root/'world',expected)
    def test_exact_seed_provenance_seal(self):
        world=str(uuid.uuid4());cart=str(uuid.uuid4())
        receipt={'schema':2,'source_commit':'c'*40,'source_run':'456'}
        seal=s.seal_text(world,cart,receipt,'d'*64)
        self.assertEqual(seal,f'TLC_NATIVE_PLAYER_2 {world} {s.PROFILE} 2 '+('c'*40)+' 456 '+('d'*64)+' '+cart+'\n')
        self.assertNotIn('ee496cf',seal)
        with self.assertRaises(s.Refused):s.seal_text(world,cart,dict(receipt,source_commit='unknown'),'d'*64)
if __name__=='__main__':unittest.main()

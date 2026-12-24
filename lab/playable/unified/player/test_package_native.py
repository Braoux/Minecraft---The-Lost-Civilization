import os,tempfile,unittest,json,subprocess,re
from unittest.mock import patch
from pathlib import Path
from zipfile import ZipFile
import package_native as p

class Package(unittest.TestCase):
 def test_paths_and_deterministic_zip(self):
    for bad in ('../escape','source/../../escape','/absolute','source/a\\bad','source/.','a.'):
        with self.assertRaises(p.Refused):p.safe_name(bad)
    self.assertEqual(p.zip_bytes({'b':b'2','a':b'1'}),p.zip_bytes({'a':b'1','b':b'2'}))
 def test_exact_pins_and_alias_plan(self):
    pins=p.pins();self.assertEqual(len(pins),59);self.assertIn(p.RELAY,pins);self.assertIn(p.TRANSPORT,pins)
    self.assertNotIn(p.RELAY_ALIAS,pins)
 def test_pin_manifest_bound_to_source_revision(self):
    self.assertEqual(p.sha(p.PIN_FILE.read_bytes()),p.SOURCE_PINS_SHA256)
    self.assertEqual(p.SOURCE_COMMIT,'3354a9df7cb99f71752afe5b4fe55fac19081915')
    with tempfile.TemporaryDirectory() as td:
        altered=Path(td).resolve()/'pins.sha256';raw=p.PIN_FILE.read_bytes()
        altered.write_bytes(raw.replace(raw[:1],b'0' if raw[:1]!=b'0' else b'1',1))
        with patch.object(p,'PIN_FILE',altered):
            with self.assertRaises(p.Refused):p.pins()
 @unittest.skipUnless(os.environ.get('TLC_PACKAGE_GIT_REPO'),'immutable source Git objects not supplied')
 def test_all_pins_from_exact_git_commit(self):
    repo=Path(os.environ['TLC_PACKAGE_GIT_REPO']).resolve()
    def git(*args):return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.DEVNULL,timeout=10)
    self.assertEqual(git('rev-parse',p.SOURCE_COMMIT).decode().strip(),p.SOURCE_COMMIT)
    self.assertEqual(git('cat-file','-t',p.SOURCE_COMMIT).strip(),b'commit')
    for name,pin in p.pins().items():
        tree=git('ls-tree',p.SOURCE_COMMIT,'--',name).decode().strip()
        match=re.fullmatch(r'(100644|100755) blob ([a-f0-9]{40})\t'+re.escape(name),tree)
        self.assertIsNotNone(match)
        blob=git('cat-file','blob',match[2])
        self.assertEqual(p.sha(blob),pin)
        self.assertEqual(git('show',p.SOURCE_COMMIT+':'+name),blob)
 def test_never_overwrite_output(self):
    with tempfile.TemporaryDirectory() as td:
        out=Path(td).resolve()/'already.zip';out.write_bytes(b'old')
        with self.assertRaises(p.Refused):p.build_twice(None,None,None,out)
        self.assertEqual(out.read_bytes(),b'old')
 @unittest.skipUnless(os.environ.get('TLC_PACKAGE_SOURCE_ROOT'),'exact source checkout not supplied')
 def test_actual_source_lock(self):
    source=Path(os.environ['TLC_PACKAGE_SOURCE_ROOT']).resolve();data=p.content(source);p.assert_locked(data)
    broken=dict(data);broken['Demarrer.ps1']=broken['Demarrer.ps1'].replace(b'$LocalEnabled=$false',b'$LocalEnabled=$true')
    with self.assertRaises(p.Refused):p.assert_locked(broken)
 @unittest.skipUnless(os.environ.get('TLC_PACKAGE_CANDIDATE'),'actual closed package not supplied')
 def test_actual_package(self):
    path=Path(os.environ['TLC_PACKAGE_CANDIDATE'])
    with ZipFile(path) as z:
        names=z.namelist();self.assertEqual(names,sorted(set(names)));self.assertIsNone(z.testzip())
        files={n:z.read(n) for n in names}
    p.assert_locked(files)
    self.assertEqual(p.sha(files['seed.tar.gz']),p.SEED_SHA)
    self.assertEqual(p.sha(files['proof.json']),p.EXPECTED['proof_sha256'])
    self.assertEqual(p.sha(files['TLC-Lab-Unifie.mrpack']),p.PROFILE_SHA)
    self.assertEqual(files['source/'+p.RELAY],files['source/'+p.RELAY_ALIAS])
    self.assertEqual(files['Transport.ps1'],files['source/'+p.TRANSPORT])
    lock=json.loads(files['release-lock.json']);self.assertFalse(lock['release_active']);self.assertFalse(lock['player_release'])
    self.assertEqual(lock['source_commit'],p.SOURCE_COMMIT);self.assertEqual(lock['export_commit'],p.EXPECTED['source_commit']);self.assertEqual(lock['export_run'],p.EXPECTED['source_run'])
    self.assertEqual(lock['stations_stocked'],11);self.assertEqual(p.sha(files['native-source-pins.sha256']),lock['source_manifest_sha256'])
    for line in files['SHA256SUMS.txt'].decode().splitlines():
        sha,name=line.split('  ',1);self.assertEqual(p.sha(files[name]),sha)
    for line in files['native-source-pins.sha256'].decode().splitlines():
        sha,name=line.split('  ',1);self.assertEqual(p.sha(files[name]),sha)
    self.assertEqual([n for n in names if n.endswith('.mrpack')],['TLC-Lab-Unifie.mrpack'])
if __name__=='__main__':unittest.main()

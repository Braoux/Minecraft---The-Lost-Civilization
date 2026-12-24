import unittest,io,zipfile,json,hashlib
from client_candidate import *
def meta():
    return {'id':VERSION,'project_id':PROJECT,'version_type':'release','version_number':VERSION_NAME,'game_versions':['1.21.1'],'loaders':['neoforge'],
            'files':[{'filename':FILENAME,'primary':True,'url':URL,'size':PUBLISHED_SIZE,'hashes':dict(PUBLISHED_HASHES)}]}
class CandidateTest(unittest.TestCase):
    def test_exact_identity(self):
        e=replacement(meta());self.assertEqual(e['path'],'mods/'+FILENAME)
        self.assertEqual(e['env'],{'client':'required','server':'unsupported'})
    def test_wrong_version_refused(self):
        for field,value in [('id','Pb3OXVqC'),('project_id','other'),('version_type','beta'),('game_versions',['1.21.4']),('loaders',['fabric']),('version_number','mc1.21.1-0.6.13-neoforge')]:
            data=meta();data[field]=value
            with self.assertRaises(ValueError):replacement(data)
    def test_untrusted_url_and_hash_refused(self):
        for field,value in [('url','https://example.test/mod.jar'),('size',10<<20),('size',PUBLISHED_SIZE+1),('hashes',{'sha1':'a'*40,'sha512':'b'*128}),('hashes',{'sha1':'a','sha512':'b'}),('primary',False)]:
            data=meta();data['files'][0][field]=value
            with self.assertRaises(ValueError):replacement(data)
    def test_pack_is_index_only_and_reproducible(self):
        server,old=profile();e=replacement(meta());index=lock(server,e)
        self.assertEqual(len(index['files']),10)
        self.assertNotIn(old,index['files']);self.assertEqual(pack_bytes(index),pack_bytes(index))
        with zipfile.ZipFile(io.BytesIO(pack_bytes(index))) as z:
            self.assertEqual(z.namelist(),['modrinth.index.json']);self.assertEqual(json.loads(z.read('modrinth.index.json')),index)
    def test_explicit_bounded_display(self):
        src=(HERE/'run_dev.py').read_text()
        for marker in ('TLC_UNIFIED_CLIENT_XAUTH_READY','TLC_UNIFIED_CLIENT_XVFB_READY','TLC_UNIFIED_CLIENT_GRADLE_START','TLC_UNIFIED_CLIENT_GRADLE_DONE'):
            self.assertGreaterEqual(src.count(marker),2)
        self.assertIn('timeout 1s python3',src)
        self.assertIn('socket.AF_UNIX',src)
        self.assertIn('MIT-MAGIC-COOKIE-1',src)
        self.assertNotIn('xdpyinfo',src)
        self.assertIn('-nolisten tcp -auth',src)
        self.assertIn('timeout 10s xauth',src)
        self.assertNotIn('xvfb-run -a',src)
if __name__=='__main__':unittest.main()

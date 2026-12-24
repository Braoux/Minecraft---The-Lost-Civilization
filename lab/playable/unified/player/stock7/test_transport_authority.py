"""Pure test of READY receipt binding; no process/relay/player created."""
import hashlib,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import transport_authority as t

class Authority(unittest.TestCase):
    def fixture(self):
        session=str(uuid.uuid4());world=str(uuid.uuid4());raw_roster=b'closed synthetic roster'
        binding={'schema':2,'profile_sha256':t.PROFILE,'host_sha256':t.HOST,'export_schema':7,'export_commit':t.SOURCE,
            'export_archive_sha256':t.ARCHIVE,'export_proof_sha256':t.PROOF,'export_provenance_sha256':t.PROVENANCE,
            'world':world,'stock_roster_sha256':hashlib.sha256(raw_roster).hexdigest()}
        receipt={'schema':1,'session':session,'world':world,'profile_sha256':t.PROFILE,'host_sha256':t.HOST,
              'owner_pid':1,'java_pid':123,'java_start':'123456','available_stations':2,'ready':True,'release_ready':False}
        files={t.DATA/'.native-owner-session':(session+'\n').encode(),t.DATA/'native-owner.json':t.canonical(binding),
            t.DATA/t.AUTHORITY:t.canonical(receipt),t.DATA/'play'/'.tlc-stock-access-roster':raw_roster}
        return session,receipt,files
    def test_exact_ready_and_revocation(self):
        s,r,f=self.fixture()
        with patch.object(t.os,'getuid',return_value=10000),patch.object(t,'private_read',side_effect=lambda p,_:f[p]),patch.object(t,'process_start',return_value='123456'),patch.object(t,'java_listener',return_value=True):
            self.assertTrue(t.authorized(s.replace('-','')))
            for k,v in {'ready':False,'release_ready':True,'session':str(uuid.uuid4()),'host_sha256':'0'*64,'java_start':'999','owner_pid':2}.items():
                f[t.DATA/t.AUTHORITY]=t.canonical(dict(r,**{k:v}))
                with self.assertRaises((ValueError,KeyError)):t.authorized(s.replace('-',''))
            f[t.DATA/t.AUTHORITY]=t.canonical(r);del f[t.DATA/t.AUTHORITY]
            with self.assertRaises(KeyError):t.authorized(s.replace('-',''))
    def test_stale_process_or_roster_refused(self):
        s,r,f=self.fixture()
        with patch.object(t.os,'getuid',return_value=10000),patch.object(t,'private_read',side_effect=lambda p,_:f[p]),patch.object(t,'process_start',return_value='999'),patch.object(t,'java_listener',return_value=True):
            with self.assertRaises(ValueError):t.authorized(s.replace('-',''))
        with patch.object(t.os,'getuid',return_value=10000),patch.object(t,'private_read',side_effect=lambda p,_:f[p]),patch.object(t,'process_start',return_value='123456'),patch.object(t,'java_listener',return_value=False):
            with self.assertRaises(ValueError):t.authorized(s.replace('-',''))
        f[t.DATA/'play'/'.tlc-stock-access-roster']=b'mutated'
        with patch.object(t.os,'getuid',return_value=10000),patch.object(t,'private_read',side_effect=lambda p,_:f[p]),patch.object(t,'process_start',return_value='123456'),patch.object(t,'java_listener',return_value=True):
            with self.assertRaises(ValueError):t.authorized(s.replace('-',''))
    def test_no_arbitrary_session(self):
        with patch.object(t.os,'getuid',return_value=10000):
            for bad in ('abc','0'*32,'../bad'):
                with self.assertRaises(ValueError):t.authorized(bad)

if __name__=='__main__':unittest.main()

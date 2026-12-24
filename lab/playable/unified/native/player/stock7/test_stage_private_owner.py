"""Private owner staging contract, synthetic tests only."""
import tempfile,unittest
from pathlib import Path
import stage_private_owner as p

class Stage(unittest.TestCase):
    def test_secure_candidate_properties(self):
        q=p.candidate_properties()
        self.assertEqual(q['server-ip'],'127.0.0.1')
        self.assertEqual(q['server-port'],'25565')
        for n in ('online-mode','enforce-secure-profile','enforce-whitelist','white-list','force-gamemode'):
            self.assertEqual(q[n],'true')
        for n in ('enable-rcon','enable-query','enable-status','enable-jmx-monitoring'):
            self.assertEqual(q[n],'false')
        self.assertEqual(q['max-players'],'4')
        self.assertEqual(q['gamemode'],'adventure')
    def test_refuse_existing_and_real_volume(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();original=root/'original';original.write_bytes(b'preserve')
            with self.assertRaises(ValueError):p.stage(None,None,None,None,None,None,root)
            self.assertEqual(original.read_bytes(),b'preserve')
        with self.assertRaises(ValueError):p.stage(None,None,None,None,None,None,Path('/data/play'))
    def test_source_has_no_launcher(self):
        raw=Path(p.__file__).read_text()
        for key in ('roster.from_approved_archive','roster.i.extract_seed','l.seal_text','roster.i.publish','runtime_started\':False','player_release\':False','exact_build(build)'):
            self.assertIn(key,raw)
        self.assertNotIn('subprocess.Popen',raw)
        self.assertNotIn('armed=true',raw)
        self.assertFalse(p.l.READY)

if __name__=='__main__':unittest.main()

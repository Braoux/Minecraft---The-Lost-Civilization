"""Offline-only guard/command tests. Never create /data or run Java/Docker."""
import os,re,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch,Mock
import native_waiting_direct as d
class DirectWaitingTest(unittest.TestCase):
    def test_locked(self):
        self.assertFalse(d.ACTIVATION);self.assertFalse(d.EGRESS_REVIEWED)
        with self.assertRaisesRegex(d.Refused,'activation'):d.gate(Path('/fiction'),Path('/fiction'))
    def test_listener_exact(self):
        line=b'LISTEN 0 4096 127.0.0.1:25565 0.0.0.0:* users:(("java",pid=1234,fd=77))\n'
        self.assertEqual(d.listener_pid(line),1234);self.assertIsNone(d.listener_pid(b''))
        for bad in (line.replace(b'127.0.0.1',b'0.0.0.0'),line.replace(b'java',b'python'),line+line,
          line.replace(b'25565',b'25566'),line.replace(b'127.0.0.1',b'[::]'),line.replace(b'pid=1234',b'pid=0')):
            with self.assertRaisesRegex(d.Refused,'listener_scope'):d.listener_pid(bad)
    def test_status_fixed(self):
        text='Uid:\t1001 1001 1001 1001\nPPid:\t123\nNSpid:\t456 1\nNoNewPrivs:\t1\nCapEff:\t0000000000000000\nCapBnd:\t0000000000000000\nIgnored: private\n'
        st=d.status(text)
        self.assertEqual(st['NSpid'],['456','1']);self.assertNotIn('Ignored',st)
        with self.assertRaisesRegex(d.Refused,'process_scope'):d.status(text.replace('NoNewPrivs:','bad:'))
    def test_preexisting_data_refused_without_privilege(self):
        with patch.object(d,'exists',return_value=True),patch.object(d,'command') as c:
            with self.assertRaisesRegex(d.Refused,'data_preexisting'):d.OwnedData().create()
            c.assert_not_called()
    def test_owned_cleanup_only_exact_synthetic_root(self):
        with tempfile.TemporaryDirectory() as temp:
            parent=Path(temp).resolve();root=parent/'data';root.mkdir(mode=0o700)
            sentinel=parent/'untouched';sentinel.write_text('leave')
            owner=d.OwnedData();owner.root=root;owner.play=root/'play';owner.root_id=d.identity(root)
            owner.marker=root/('.tlc-owner-'+owner.nonce);d.exclusive(owner.marker,owner.marker_raw)
            owner.play.mkdir(mode=0o700);owner.bind_play();(owner.play/'synthetic').write_text('fixture')
            owner.cleanup();self.assertFalse(root.exists());self.assertEqual(sentinel.read_text(),'leave')
    def test_cleanup_refuses_unknown_sibling(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()/'data';root.mkdir(mode=0o700)
            owner=d.OwnedData();owner.root=root;owner.play=root/'play';owner.root_id=d.identity(root)
            owner.marker=root/('.tlc-owner-'+owner.nonce);d.exclusive(owner.marker,owner.marker_raw)
            owner.play.mkdir(mode=0o700);owner.bind_play();extra=root/'unexpected';extra.write_text('keep')
            with self.assertRaisesRegex(d.Refused,'data_cleanup'):owner.cleanup()
            self.assertTrue(extra.exists());self.assertTrue(owner.play.exists())
    def test_cleanup_refuses_live_or_unconfirmed_owned_jvm(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()/'data';root.mkdir(mode=0o700)
            owner=d.OwnedData();owner.root=root;owner.play=root/'play';owner.root_id=d.identity(root)
            owner.marker=root/('.tlc-owner-'+owner.nonce);d.exclusive(owner.marker,owner.marker_raw)
            owner.play.mkdir(mode=0o700);owner.bind_play();owner.runtime_stopped=False
            with self.assertRaisesRegex(d.Refused,'cleanup_live_process'):owner.cleanup()
            self.assertTrue(owner.play.exists())
    def test_namespace_credential_mask_and_no_docker(self):
        for expected in ('mount --make-rprivate /','mount --bind /data /data','mount -o remount,bind,ro /',
                         'mount -t tmpfs','/home/runner','--clear-groups','--no-new-privs','--ambient-caps=-all','env -i',
                         'HOME=/data/play/home','host_egress=reviewed'):
            self.assertIn(expected,d.NS)
        self.assertNotIn('docker',d.NS.lower());self.assertNotIn('iptables',d.NS)
        src=Path(d.__file__).read_text()
        self.assertIn("'unshare','--mount','--pid','--fork','--kill-child','--mount-proc'",src)
        self.assertIn("proc.stdin.write(b'stop\\n')",src)
        self.assertNotIn("proc.stdin.write(b'whitelist",src)
        self.assertNotIn("['sudo','-n','rm'",src)
    def test_supported_port_and_no_real_identity(self):
        s=Mock();s.lineage.return_value=('2',d.EXPORT['source_commit'],d.EXPORT['source_run'],d.EXPORT['proof_sha256']);s.v4.side_effect=lambda v:v
        info={'names':d.SYNTHETIC,'world':str(uuid.uuid4()),'session':str(uuid.uuid4()),'host_sha256':'a'*64}
        args=d.java_args(s,Path('/fiction/jdk'),info)
        self.assertIn('-Dtlc.unified.player.port=25565',args)
        self.assertIn('-Dtlc.unified.player.whitelist=TLC_Fixture_000',args)
        self.assertIn('-Dtlc.unified.player.exportSchema=2',args)
        info['names']='NotTheFixture'
        with self.assertRaisesRegex(d.Refused,'launch_scope'):d.java_args(s,Path('/fiction/jdk'),info)
    def test_properties_strict(self):
        good={'level-name':d.WORLD,'server-ip':'127.0.0.1','server-port':'25565','enable-status':'false',
              'enable-query':'false','enable-rcon':'false','enable-jmx-monitoring':'false','online-mode':'true',
              'enforce-secure-profile':'true','white-list':'true','enforce-whitelist':'true','force-gamemode':'true','gamemode':'adventure','max-players':'4'}
        def enc(x):return ''.join(f'{k}={v}\n' for k,v in x.items()).encode()
        self.assertEqual(d.properties(enc(good)),good)
        for k,v in [('server-ip','0.0.0.0'),('enable-query','true'),('online-mode','false'),('enforce-secure-profile','false'),('server-port','25586')]:
            bad=dict(good);bad[k]=v
            with self.assertRaisesRegex(d.Refused,'properties'):d.properties(enc(bad))
if __name__=='__main__':unittest.main()

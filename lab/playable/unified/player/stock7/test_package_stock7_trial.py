"""Pure source/launcher tests; no ZIP build, Docker, Java, Windows or network."""
from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
import package_stock7_trial as p
import transport_closed as t
ROOT=Path(__file__).resolve().parents[5]
H4=b' sl local_address rem_address st tx_queue rx_queue tr tm->when retrnsmt uid timeout inode\n'
H6=H4.replace(b'rem_address',b'remote_address')
Z4='00000000';Z6='0'*32
def row(local,lp,remote,rp,state):
    return f'  0: {local}:{lp:04X} {remote}:{rp:04X} {state} 0:0 00:0 0 0 0 0\n'.encode('ascii')
JAVA=row('0100007F',25565,Z4,0,'0A')
class Package(unittest.TestCase):
    def test_locked_no_output_or_reads(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'forbidden.zip'
            with patch.object(p,'base_content',side_effect=AssertionError('unexpected read')):
                with self.assertRaises(p.Refused):p.build_twice(None,None,None,None,out)
            self.assertFalse(out.exists())
        self.assertFalse(p.TRIAL_PACKAGE_ARMED);self.assertIsNone(p.OWNER_SOURCE_COMMIT);self.assertIsNone(p.TRIAL_WAITING_REFERENCE)
        self.assertEqual(len(p.OWNER_ACTIVATION),3);self.assertEqual(len(p.OWNER_FILES),5)
        self.assertIn(p.P+'stock7/transport_authority.py',p.OWNER_FILES);self.assertNotIn(p.P+'stock7/transport_authority.py',p.OWNER_ACTIVATION)
    def test_exact_base_and_launch_contract(self):
        data=p.base_content(ROOT);launch=p.launch_content(ROOT)
        self.assertEqual(len(p.base_pins()),161);self.assertEqual(len(data),162)
        self.assertEqual(data['source/'+p.RELAY_ALIAS],data['source/'+p.RELAY])
        self.assertEqual(len(p.launcher_pins()),9)
        s=launch['Demarrer.ps1'];stop=launch['Arreter.ps1'];relay=launch['Transport.ps1'];docker=launch['Dockerfile.native']
        for token in (b'$LocalEnabled=$false',b"$ApprovedReleaseSha=''",b"tlc-unified-stock7-target-trial",b"stock7-active-session.json",
                      b"'127.0.0.1:25579:25566/tcp'",b'--pull=never',b'--cap-drop',b'--read-only',b"--tag $ImageTag",
                      b"org.tlc.release.lock",b"stock7_owner_entrypoint.py",b"TLC_OWNER_STOP",b'Verify-TransportClosed',
                      b'Get-NetTCPConnection',b'rapports',b'release.provenance_sha256',b'release.host_jar_sha256',
                      b'release.build_receipt_sha256',b'release.source_manifest_sha256'):
            self.assertIn(token,s)
        self.assertIn(b'Verify-TransportClosed\n            $Owner.StandardInput.WriteLine',s)
        self.assertIn(b"tlc-unified-stock7-target-trial",stop);self.assertIn(b"stock7-active-session.json",stop)
        self.assertIn(b"'HostPort'='25579'",relay);self.assertIn(b'-LocalPort 25579 ',relay)
        self.assertIn(b'25566/tcp',relay);self.assertIn(b"tlc-stock7-net-",relay)
        self.assertIn(b'$TransportEnabled=$false',relay)
        self.assertIn(b'$active=Active-Authority',relay)
        self.assertIn(b'TLC_STOCK7_TRANSPORT_AUTHORIZED',relay)
        self.assertIn(b"stock7-active-session.json",relay)
        self.assertIn(b"(Hash $PSCommandPath) -ceq $release.transport_sha256",relay)
        self.assertIn(b"$c.Image -ceq $active.image",relay)
        self.assertIn(b"$c.ReadonlyRootfs -eq $true",relay)
        self.assertIn(b"rw,noexec,nosuid,size=64m",relay)
        self.assertIn(b"$gate=Gate",relay);self.assertIn(b"$again=Gate",relay)
        self.assertLess(relay.index(b'$gate=Gate'),relay.index(b'$Started=$Proc.Start()'))
        self.assertLess(relay.index(b'$again=Gate'),relay.index(b"$Proc.StandardInput.WriteLine('TLC_RENEW')",relay.index(b'$again=Gate')))
        emergency=s.split(b'} catch {\n    # Never stop unrelated containers.',1)[1]
        self.assertIn(b'try {Verify-TransportClosed;$closedVerified=$true} catch {}',emergency)
        self.assertIn(b'if ($closedVerified)',emergency)
        self.assertIn(b'$Owner.StandardInput.Close()',emergency)
        self.assertNotIn(b'try {$Owner.StandardInput.WriteLine',emergency)
        self.assertNotIn(b'25578',s+stop+relay)
        self.assertNotIn(b'Playit',s+stop+relay);self.assertNotIn(b'volume rm',s+stop+relay)
        self.assertIn(b'COPY --chown=10000:10000 seed.tar.gz proof.json provenance.json TLC-Lab-Unifie.mrpack tlc-unified-player-host.jar build-receipt.json /opt/tlc/release/',docker)
        self.assertIn(b'prepare_stock7_image.py',docker);self.assertIn(b'stock7_owner_entrypoint.py',docker)
        self.assertNotIn(b'COPY --chown=10000:10000 libraries',docker)
        self.assertIn(b'!source/**',launch['.dockerignore'])
    def test_transport_actual_table_predicate_synthetic(self):
        self.assertTrue(t.closed(H4+JAVA,H6))
        self.assertTrue(t.closed(H4+JAVA+row('0100007F',25565,'0100007F',45000,'06'),H6))
        self.assertFalse(t.closed(H4,H6));self.assertFalse(t.closed(H4+JAVA+JAVA,H6))
        for bad in (row('0200000A',25566,Z4,0,'0A'),row('0100007F',25565,'0100007F',45000,'01'),
          row('0100007F',49000,'0100007F',25565,'08'),row('0200000A',25566,'0100007F',45000,'05'),
          row('0200000A',25566,'0100007F',45000,'FF'),b'malformed\n'):
            self.assertFalse(t.closed(H4+JAVA+bad,H6))
        self.assertFalse(t.closed(H4+row(Z4,25565,Z4,0,'0A'),H6))
        self.assertFalse(t.closed(H4+JAVA,H6+row(Z6,25566,Z6,0,'0A')))
        self.assertFalse(t.closed(H4+JAVA,H4));self.assertFalse(t.closed(b'',H6))
    def test_legacy_and_provenance_base_pins(self):
        pins=p.base_pins()
        for n in ('native/player/stock7/stock7_lineage.py','native/player/stock7/owner_protocol.py','native/crew_airship/import_seed7.py',
          'native/player/stock64/StockReadback.java','native/player/stock7/StockReadback.java'):
            self.assertIn('lab/playable/unified/'+n,pins)
        self.assertIn('tests/crew-checkpoint-native/inputs.json',pins)
        self.assertEqual(p.IMAGE_NAME,p.VOLUME)
if __name__=='__main__':unittest.main()

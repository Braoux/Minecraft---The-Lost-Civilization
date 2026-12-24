"""Offline and synthetic owner guard tests. No game, auth or Docker."""
import json,re,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import stock7_local_owner as o
import owner_inputs as i
import stock7_owner_entrypoint as ep
import prepare_stock7_image as prep

H4=b' sl local_address rem_address st tx_queue rx_queue tr tm->when retrnsmt uid timeout inode\n'
H6=b' sl local_address remote_address st tx_queue rx_queue tr tm->when retrnsmt uid timeout inode\n'
Z4='00000000';Z6='0'*32
def row(local,lp,remote,rp,state):
    return f'  0: {local}:{lp:04X} {remote}:{rp:04X} {state} 0:0 00:0 0 0 0 0\n'.encode('ascii')
JAVA=row('0100007F',25565,Z4,0,'0A')

class Owner(unittest.TestCase):
    def test_exact_kernel_closure(self):
        self.assertTrue(o.transport_closed(H4+JAVA,H6))
        self.assertTrue(o.transport_closed(H4+JAVA+row('0100007F',25565,'0100007F',45000,'06'),H6))
        self.assertTrue(o.transport_closed(H4,H6,java_present=False))
        self.assertFalse(o.transport_closed(H4+JAVA,H6,java_present=False))
        for bad in (row('0200000A',25566,Z4,0,'0A'),row('0100007F',25565,'0100007F',45000,'01'),row('0100007F',49000,'0100007F',25565,'08'),row('0200000A',25566,'0100007F',45000,'05'),JAVA):
            self.assertFalse(o.transport_closed(H4+JAVA+bad,H6))
        self.assertFalse(o.transport_closed(H4+row(Z4,25565,Z4,0,'0A'),H6))
        self.assertFalse(o.transport_closed(H4,H6+row(Z6,25565,Z6,0,'0A')))
        self.assertFalse(o.transport_closed(H4+JAVA,H6+row(Z6,25566,Z6,0,'0A')))
        for x,y in ((b'',H6),(H4+b'malformed',H6),(H4+JAVA,H4),(H4+row(Z6,25565,Z6,0,'0A'),H6)):
            with self.assertRaises((ValueError,RuntimeError)):o.transport_closed(x,y)
    def test_property_and_whitelist(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();o.stage.exclusive(root/'ops.json',b'[]\n')
            body=''.join(f'{k}={v}\n' for k,v in o.stage.candidate_properties().items()).encode('ascii')
            o.stage.exclusive(root/'server.properties',body);self.assertEqual(o.verify_props(root)['online-mode'],'true')
            n='Tester_7';a=str(uuid.uuid4());o.stage.exclusive(root/'whitelist.json',i.canonical([{'uuid':a,'name':n}]))
            self.assertTrue(o.verify_whitelist(root,(n,)))
            self.assertFalse(o.verify_whitelist(root,('Other_7',)))
            with self.assertRaises((ValueError,RuntimeError)):o.verify_whitelist(root,(n,n))
            o.reset_whitelist(root);self.assertEqual((root/'whitelist.json').read_bytes(),b'[]\n')
            (root/'server.properties').write_bytes(body.replace(b'online-mode=true',b'online-mode=false'))
            with self.assertRaises(RuntimeError):o.verify_props(root)
    def test_java_property_aliases_and_continuation_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();p=root/'server.properties'
            base=b'online-mode=true\nenable-rcon=false\n'
            for bad in (b'online\\u002dmode=false\n',b' online-mode=false\n',b'enable-rcon:true\n',b'enable-rcon =true\n',b'junk=one\\\n online-mode=false\n',b'online-mode=false\n'):
                p.write_bytes(base+bad)
                with self.assertRaises((ValueError,RuntimeError)):o.props_file(p)
            p.write_bytes(base+b'generator-settings={\\:foo}\n')
            self.assertEqual(o.props_file(p)['online-mode'],'true')
    def test_no_runtime_activation(self):
        self.assertFalse(o.LOCAL_ACTIVE);self.assertFalse(ep.ENTRY_ACTIVE);self.assertFalse(prep.BUILD_ACTIVE)
        with self.assertRaises(RuntimeError):ep.main()
        with self.assertRaises((ValueError,RuntimeError)):prep.prepare()
        with self.assertRaises(RuntimeError):o.run_owner(Path('/data'),i.PREP,i.RELEASE,Path('/bad'),'',())
    def test_duplicate_json_and_unsafe_names(self):
        with self.assertRaises(ValueError):i.exact_json(b'{"x":1,"x":2}')
        for n in ('','x','A_1,a_1','A_1;stop','ABC,DEF,EFG,HIJ,KLM'):
            with self.assertRaises((ValueError,RuntimeError)):o.names_input(n)
        self.assertEqual(o.names_input(' ABC, DEF '),('ABC','DEF'))
    def test_owner_failure_preserves(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();s=str(uuid.uuid4());o.stage.exclusive(root/'.native-owner-session',(s+'\n').encode())
            (root/'play').mkdir();(root/'play'/'original').write_bytes(b'preserve')
            with patch.object(i,'verify_prepared',return_value={}):
                with self.assertRaises(RuntimeError):o.prepare_volume(root,None,None,s)
            self.assertEqual((root/'play'/'original').read_bytes(),b'preserve')
            self.assertTrue((root/'.native-owner-session').exists())

if __name__=='__main__':unittest.main()

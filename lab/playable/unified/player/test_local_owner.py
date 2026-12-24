import json,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import local_owner as o

class Owner(unittest.TestCase):
 def test_names_and_native_sequence(self):
    p=o.Protocol(('FixtureOne','FixtureTwo'),lambda n:n==('FixtureOne','FixtureTwo'))
    self.assertEqual(p.mark(b'[Server thread] TLC_NATIVE_PLAYER_WAITING\n')[0],['whitelist add FixtureOne','whitelist add FixtureTwo'])
    self.assertEqual(p.mark(b'TLC_NATIVE_PLAYER_READY stations=2\n'),([],['TLC_LOCAL_OWNER_READY stations=2']))
    self.assertEqual(p.mark(b'Player logged in with entity id\n'),([],[]))
    self.assertEqual(p.stop(),['stop']);self.assertEqual(p.stop(),[])
    p.mark(b'Stopping server');p.mark(b'All dimensions are saved')
    self.assertTrue(p.success(0));self.assertFalse(p.success(137))
    for raw in ('','X','Aaa,AaA','name;stop','abc,def,ghi,jkl,mno'):
        with self.assertRaises((o.Refused,o.s.Refused)):o.names_input(raw)
 def test_ready_before_wait_or_bad_whitelist_never_admits(self):
    p=o.Protocol(('FixtureOne',),lambda _:True)
    self.assertEqual(p.mark(b'TLC_NATIVE_PLAYER_READY stations=2'),(['stop'],['TLC_LOCAL_OWNER_REFUSED']))
    self.assertEqual(p.ready,0)
    p=o.Protocol(('FixtureOne',),lambda _:False);p.mark(o.WAIT)
    self.assertEqual(p.mark(b'TLC_NATIVE_PLAYER_READY stations=1 rail_degraded=1')[0],['stop']);self.assertEqual(p.ready,0)
    p=o.Protocol(('FixtureOne',),lambda _:True);p.mark(o.WAIT)
    self.assertEqual(p.mark(o.WAIT)[0],['stop'])
 def test_refusal_after_ready_and_ordered_save(self):
    p=o.Protocol(('FixtureOne',),lambda _:True);p.mark(o.WAIT);p.mark(b'TLC_NATIVE_PLAYER_READY stations=1 rail_degraded=1')
    self.assertEqual(p.mark(b'TLC_NATIVE_PLAYER_ESCAPE_UNRECORDED reason=outside_schema'),([],[]))
    self.assertEqual(p.mark(b'TLC_NATIVE_PLAYER_REFUSED')[0],['stop'])
    p.mark(b'All dimensions are saved');self.assertFalse(p.clean(0))
    p.mark(b'Stopping server');p.mark(b'All dimensions are saved');self.assertTrue(p.clean(0));self.assertFalse(p.success(0))
 def test_actual_whitelist_exact_no_ops(self):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td).resolve();(root/'ops.json').write_text('[]')
        (root/'whitelist.json').write_text(json.dumps([{'name':'FixtureOne','uuid':str(uuid.uuid4())}]))
        self.assertTrue(o.verify_whitelist(root,('fixtureone',)))
        with self.assertRaises(o.Refused):o.verify_whitelist(root,('FixtureTwo',))
        o.reset_whitelist(root);self.assertEqual(json.loads((root/'whitelist.json').read_text()),[])
        (root/'ops.json').write_text('[{}]')
        with self.assertRaises(o.Refused):o.verify_whitelist(root,())
 def test_props_and_only_port_change(self):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td).resolve();props=dict(o.REQUIRED,**{'server-port':str(o.s.PORT)})
        data=''.join(f'{k}={v}\n' for k,v in props.items())
        (root/'server.properties').write_text(data)
        o.initialize_local_port(root);self.assertEqual((root/'server.properties').read_text(),data.replace('server-port='+str(o.s.PORT),'server-port=25565'))
        (root/'server.properties').write_text(data.replace('online-mode=true','online-mode=false'))
        with self.assertRaises(o.Refused):o.verify_props(root)
 def test_locked(self):
    with self.assertRaises(o.Refused):o.run_owner(None,None,None,None,None,None,None,None,None,None,None,None,None)
 def test_no_default_active(self):
    src=Path(o.__file__).read_text()
    self.assertIn('LOCAL_ACTIVE=False',src);self.assertIn('finalizer.finalize',src)
    self.assertIn('if not root.exists()',src) if 'if not root.exists()' in src else self.assertIn('need(not root.exists()',src)
    self.assertNotIn('tlc_player_routes',src);self.assertNotIn('gamemode\':\'creative',src)


class WindowsSource(unittest.TestCase):
 def test_local_windows_contract(self):
    here=Path(o.__file__).parent;src=(here/'Demarrer.ps1').read_text();stop=(here/'Arreter.ps1').read_text()
    self.assertIn('$LocalEnabled=$false',src);self.assertIn('$LocalEnabled=$false',stop)
    self.assertIn('127.0.0.1:25565:25566/tcp',src);self.assertNotIn('127.0.0.1:25565:25565',src)
    self.assertIn('native-source-pins.sha256',src);self.assertIn('org.tlc.release.lock',src)
    self.assertIn('TLC_LOCAL_OWNER_READY',src);self.assertIn('TLC_TRANSPORT_READY',src)
    self.assertIn("WriteLine('TLC_OWNER_STOP')",src);self.assertIn('owner-stop-',stop)
    self.assertNotIn('docker stop',stop);self.assertNotIn('volume rm',src);self.assertNotIn('braucks',src)
    self.assertIn('TLC_EULA=accepted',src);self.assertNotIn('Avez-vous lu',src)
    self.assertIn('[IO.File]::Move($candidate,$dest)',src)

if __name__=='__main__':unittest.main()

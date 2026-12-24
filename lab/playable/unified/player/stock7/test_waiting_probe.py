"""Static source/pin tests for the actual closed probe; no JVM/egress."""
import unittest
from pathlib import Path
import probe_stock7_waiting as p

class Waiting(unittest.TestCase):
    def test_exact_source_and_isolation(self):
        self.assertEqual(p.o.q.sha(p.INNER),p.INNER_SHA)
        self.assertEqual(p.o.q.sha(p.HERE/'stock7_local_owner.py'),p.OWNER_SHA)
        self.assertEqual(p.o.q.sha(p.HERE/'owner_inputs.py'),p.INPUTS_SHA)
        outer=Path(p.__file__).read_text();inner=p.INNER.read_text()
        for token in ('common.enable_isolated_loopback()', 'common.namespace_guard(ns)', "'--unshare-user'","'--unshare-pid'","'--clearenv'","'--tmpfs','/'"):
            self.assertIn(token,outer)
        for token in ('isolated_namespace()', 'whitelist\':\'TLCProbe7\'','check_listeners(proc.pid)','b\'stop\\n\'','markers==[WAIT,BODY,TRIAL]','fault.set()'):
            self.assertIn(token,inner)
        self.assertNotIn('whitelist add',inner.replace('No whitelist add,',''))
        self.assertIn('auth_public_key_fetch=unavailable',outer)
    def test_inner_refusal_remains(self):
        text=p.INNER.read_text()
        self.assertIn('TLC_STOCK7_SECURE_WAITING_REFUSED',text)
        self.assertIn('proc.returncode==0 and not fault.is_set() and passed',text)
        self.assertIn('api.minecraftservices.com',Path(p.__file__).read_text())
        self.assertFalse(p.o.LOCAL_ACTIVE)
if __name__=='__main__':unittest.main()

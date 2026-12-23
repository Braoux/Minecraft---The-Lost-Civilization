"""Offline-only checks for bounded inert jail result parser."""
import contextlib,importlib.util,io,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('runner',Path(__file__).with_name('run.py'))
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
V='openjdk version "21.0.10" 2026-01-20 LTS'
class Parser(unittest.TestCase):
 def verdict(self,marks,rc=0,aborted=False,version=V,ok=True):
  raw=('\n'.join([*marks,version])+'\n').encode()
  out=io.StringIO()
  with contextlib.redirect_stdout(out):
   if ok:r.validate_jail(raw,rc,aborted)
   else:
    with self.assertRaises(RuntimeError):r.validate_jail(raw,rc,aborted)
  self.assertNotIn('private_sentinel',out.getvalue())
  self.assertEqual('TLC_264_JAVA_VERSION_PASS' in out.getvalue(),ok)
 def test_valid(self):self.verdict(r.JAIL_MARKS)
 def test_missing(self):self.verdict(r.JAIL_MARKS[:-1],ok=False)
 def test_wrong_order(self):self.verdict(r.JAIL_MARKS[::-1],ok=False)
 def test_failure_rc(self):self.verdict(r.JAIL_MARKS,rc=1,ok=False)
 def test_aborted(self):self.verdict(r.JAIL_MARKS,aborted=True,ok=False)
 def test_wrong_version(self):self.verdict(r.JAIL_MARKS,version='openjdk version "17"',ok=False)
 def test_valid_refusal(self):self.verdict([*r.JAIL_MARKS,'TLC_264_ELF_REFUSED target=LIBJAVA reason=DEP_MISSING'],ok=False)
 def test_untrusted_refusal(self):self.verdict([*r.JAIL_MARKS,'TLC_264_ELF_REFUSED target=LIBJAVA reason=private_sentinel'],ok=False)
 def test_malformed_target(self):self.verdict([m if m!='TLC_264_ELF_TARGET LIBJAVA' else 'TLC_264_ELF_TARGET OTHER' for m in r.JAIL_MARKS],ok=False)
 def test_untrusted_marker(self):self.verdict([*r.JAIL_MARKS,'TLC_264_JAIL_STEP private_sentinel'],ok=False)
if __name__=='__main__':unittest.main()

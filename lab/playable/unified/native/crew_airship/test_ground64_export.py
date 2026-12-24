"""Offline schema separation, proof scope and provenance source binding."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import export_joint_ground64 as x
import verify_joint_ground64_export as a
import run_joint_ground64 as v

class Ground64Export(unittest.TestCase):
    def test_exact_derivation(self):
        for mod,h in ((x,'81886739719763cc07e76724b0fb033b3c738fbe230f5038c141c7d1832fa1d0'),(a,'b9a35adb8e6aabbb95b7e2ded3deaa4689a65d3c4fec0ba4947088d45c612442')):
            raw=mod.derive();self.assertEqual(v.digest(raw),h);compile(raw,'derived','exec')
            self.assertIn(b"'schema':7",raw)
            self.assertIn(b"joint_crew_airship_ground64_v1",raw)
            self.assertIn(b"seed-export-v7",raw)
            self.assertNotIn(b"seed-export-v6",raw)
            self.assertIn(b"'compiled_jar_prelaunch_sha256'",raw)
            self.assertIn(b"'player_release':False",raw)
    def test_mutation_refusal(self):
        for mod,field in ((x,'EXPORT_SHA'),(x,'RUNNER_SHA'),(x,'DERIVED_RUNNER_SHA'),(a,'PARENT')):
            with patch.object(mod,field,'0'*64):
                with self.assertRaises(ValueError):mod.derive()
    def test_old_schema_prefix_refused(self):
        with patch.dict('sys.modules'):
            __import__('sys').modules.pop('run_joint_local',None)
            m=x.module()
            with tempfile.TemporaryDirectory(prefix='tlc-crew-joint407-',dir='/tmp') as tmp:
                with self.assertRaisesRegex(ValueError,'proof_base'):m.get_proof(Path(tmp))
    def test_prelaunch_and_canonical_gates(self):
        raw=x.derive()
        for token in [b"==(2,False,0,0,12,4,29)",b"proof['archive_schema'] is None",b"q.sha(root/'mods'/jar.name)==proof['compiled_jar_prelaunch_sha256']",b"q.sha(third/'mods'/jar.name)==q.sha(jar)==proof['compiled_jar_prelaunch_sha256']",b"need(bool(receipt),'canonical_pages_required')",b"q.run(third,nonce,'cold'",b"q.inventory(source/q.WORLD)==original",b"q.parse(log,0,mode,'union') is not None"]:
            self.assertIn(token,raw)
        self.assertIn(b"'compiled_jar_prelaunch_digest_recorded':True",a.derive())

if __name__=='__main__':unittest.main()

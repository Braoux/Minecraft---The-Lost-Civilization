"""Offline checks for distinct 64 geometry lineage; no game launch."""
import unittest
from unittest.mock import patch
import run_joint_ground64 as v

class Ground64Joint(unittest.TestCase):
    def test_exact_parent_and_derived(self):
        raw=v.derive()
        self.assertEqual(raw,v.derive())
        self.assertEqual(v.digest(raw),'27dde8fd81ab4010090e1b27006974daeefcd5705d6e01625f37fa46a974879b')
        compile(raw,'derived','exec')
        self.assertEqual(v.digest((v.HERE/'run_joint_local.py').read_bytes()),v.PARENT_SHA)
        for token in [b"new Cell(0,1,1,\"simulated:white_portable_engine",b"new Cell(1,1,1,\"create:large_cogwheel",
                      b"ground_plan_sha256",b"compiled_jar_prelaunch_sha256",b"'archive_schema':None",
                      b"prefix='tlc-joint64-407-'",b"geometry_only=1 target_rpm=64",
                      b"'derived_runner_sha256':DERIVED_SHA",
                      b"common.enable_isolated_loopback()",b"--bounding-set=-all",b"stock_fixtures=12 sable_bodies=4 points=29",
                      b"receipts(root)==receipts(cold)==marks",b"sha(cold/'mods'/jar.name)==compiled_sha"]:
            self.assertIn(token,raw)
        self.assertNotIn(b"prefix='tlc-crew-joint407-'",raw)
        self.assertNotIn(b"new Cell(0,0,1,\"simulated:white_portable_engine",raw)
    def test_exact_mutations_fail(self):
        for attr in ('PARENT_SHA','OVERLAY_SHA','PLAN_SHA','WITNESS_SHA'):
            with patch.object(v,attr,'0'*64):
                with self.assertRaises(ValueError):v.derive()
        with self.assertRaises(ValueError):v.once(b'aaa',b'a',b'b')
    def test_never_selects_old_export(self):
        raw=v.derive()
        self.assertIn(b"'variant':'joint_crew_airship_ground64_v1'",raw)
        self.assertIn(b"'schema':2,'variant'",raw)
        export=(v.HERE/'export_joint_seed.py').read_bytes()
        self.assertIn(b"tlc-crew-joint407-",export)
        self.assertIn(b"q.sha(HERE/'run_joint_local.py')",export)
        self.assertNotIn(b"export_joint_seed",raw)

if __name__=='__main__':unittest.main()

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import stat
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"server"))
from check_anvil_absence import LAYERS, SECTOR, verify, checked

SCRIPT = Path(__file__).resolve().parents[1]/"server"/"check_anvil_absence.py"
REQUEST = {"chunks": [[-1, -1]], "halo": 0}


class AbsenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.world = Path(temp.name).resolve()
        (self.world / "level.dat").write_bytes(b"fixture marker only")
        for layer in LAYERS:
            (self.world / layer).mkdir()

    def region(self, layer, slots=None, timestamp=1):
        content = bytearray(3 * SECTOR)
        for slot, location in (slots or {}).items():
            content[4 * slot:4 * slot + 4] = location.to_bytes(4, "big")
            content[SECTOR + 4 * slot:SECTOR + 4 * slot + 4] = timestamp.to_bytes(4, "big")
        path = self.world / layer / "r.-1.-1.mca"
        path.write_bytes(content)
        return path

    def cli(self, request=REQUEST):
        return subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.world)],
                              input=json.dumps(request), capture_output=True, text=True, timeout=5)

    def test_hash_stable_and_only_touched_regions_inspected(self):
        self.region("region")
        (self.world / "region" / "r.9.9.mca").write_bytes(b"ignored")
        try:(self.world / "playerdata").symlink_to(self.world / "level.dat")
        except OSError:(self.world / "playerdata").write_bytes(b"ignored")
        outcome = self.cli()
        self.assertEqual(outcome.returncode, 0)
        data = json.loads(outcome.stdout)
        self.assertEqual(data["status"], "absent")
        self.assertFalse(data["placement_authorized"])
        self.assertEqual(self.cli().stdout, outcome.stdout)
        self.assertEqual(json.loads(self.cli({**REQUEST, "halo": 1}).stdout)["selected_chunks"], 9)

    def test_selected_negative_chunk_occupied_independently_per_layer(self):
        for layer in LAYERS:
            with self.subTest(layer=layer):
                region = self.region(layer, {1023: 0x0201})
                result = self.cli()
                self.assertEqual(result.returncode, 1)
                self.assertEqual(json.loads(result.stdout)["occupied_slots"], 1)
                region.unlink()

    def test_sidecar_lock_and_links_refused(self):
        path = self.world / "session.lock"
        path.touch()
        self.assertEqual(self.cli().returncode, 2)
        path.unlink()
        for layer in LAYERS:
            path = self.world / layer / "c.-1.-1.mcc"
            path.touch()
            self.assertEqual(self.cli().returncode, 2)
            path.unlink()
        path = self.region("poi")
        copy = path.with_suffix(".hardlink")
        copy.hardlink_to(path)
        self.assertEqual(self.cli().returncode, 2)
        copy.unlink()
        path.unlink()
        try:path.symlink_to(self.world / "level.dat")
        except OSError:return  # Windows runner may deny symlink creation.
        self.assertEqual(self.cli().returncode, 2)

    def test_malformed_headers_even_outside_selected_slot(self):
        cases = (({0: 0x0201}, 0, "orphan"), ({0: 0}, 1, "orphan"),
                 ({0: 0x0301}, 1, "invalid-location"), ({0: 0x0201, 1: 0x0201}, 1, "overlapping"))
        for slots, stamp, reason in cases:
            self.region("region", slots, stamp)
            with self.assertRaisesRegex(ValueError, reason):
                verify(self.world, REQUEST)

    def test_reparse_ancestor_and_target_refused(self):
        actual=Path.lstat
        region=self.world/"region"
        file=self.region("region")
        for fake in (region,file):
            def lstat(path, *args, **kwargs):
                info=actual(path,*args,**kwargs)
                if path==fake:return SimpleNamespace(st_mode=info.st_mode,st_file_attributes=0x400)
                return info
            with self.subTest(fake=fake),patch.object(Path,"lstat",lstat):
                with self.assertRaisesRegex(ValueError,"unsafe"):
                    checked(file)
    def test_missing_layer_created_between_refused(self):
        d=self.world/"poi";d.rmdir()
        with self.assertRaisesRegex(ValueError,"source-changed"):
            verify(self.world,REQUEST,_between=d.mkdir)
    def test_mutation_and_limits(self):
        path = self.region("region")
        def mutate():
            with path.open("r+b") as stream:
                stream.seek(2 * SECTOR)
                stream.write(b"changed")
        with self.assertRaisesRegex(ValueError, "source-changed"):
            verify(self.world, REQUEST, _between=mutate)
        self.assertEqual(self.cli({**REQUEST, "halo": 5}).returncode, 2)
        self.assertEqual(self.cli({"chunks": [[64 * i, 0] for i in range(64)], "halo": 0}).returncode, 2)


if __name__ == "__main__":
    unittest.main()

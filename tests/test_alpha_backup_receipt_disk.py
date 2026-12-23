"""Filesystem integration for an invented TAR; no Docker, real world or player."""
from dataclasses import replace
import hashlib
import io
from pathlib import Path
import tempfile
import sys
import tarfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"server"))
import alpha_backup_receipt as B

def closed():
    return B.ClosedObservation('a'*64,'fake-volume','2026-01-01T00:00:00Z',
      '2026-01-01T00:01:00Z','0.0.1','fixture-lineage','b'*64,'c'*64,
      'd'*64,'e'*64,True,0)

def fake_backup(root):
    archive = root/'alpha-20260101-000000-01234567.tar'
    with tarfile.open(archive, 'x:', format=tarfile.USTAR_FORMAT) as t:
        for name, content in [('world/level.dat', b'not real NBT'),('world/data/sample.dat',b'opaque fixture')]:
            entry = tarfile.TarInfo(name); entry.size=len(content)
            t.addfile(entry,io.BytesIO(content))
    sha=hashlib.sha256(archive.read_bytes()).hexdigest()
    B.sidecar_for(archive).write_bytes((sha+'  '+archive.name+'\n').encode())
    return archive,sha

def verify(archive,sha):
    try:
        return B.exact_verify_tar(archive,sha)
    except (ValueError,OSError,tarfile.TarError):
        return False

class RealDisk(unittest.TestCase):
    def test_roundtrip_exact_tar_recheck_and_refuse_changed_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve(); paths=[]
            def backup(obs):
                arc,sha=fake_backup(root); paths.append((arc,sha));return arc,sha
            target=B.make_receipt(root,closed,backup,verify)
            arc,sha=paths[0]; self.assertEqual(B.verify_receipt_locally(target,arc,verify)['archive_sha256'],sha)
            prior=target.read_bytes();raw=arc.read_bytes()
            # Changed bytes without changing length; expected digest must still refuse.
            arc.write_bytes(raw[:512]+b'X'+raw[513:])
            self.assertEqual(len(raw),arc.stat().st_size)
            with self.assertRaises((ValueError,OSError)):
                B.verify_receipt_locally(target,arc,verify)
            self.assertEqual(target.read_bytes(),prior)
    def test_changed_epoch_keeps_archive_but_no_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve(); obs=iter([closed(),replace(closed(),finished_at='2026-01-01T00:02:00Z')]);paths=[]
            def backup(before):
                arc,sha=fake_backup(root);paths.append((arc,sha));return arc,sha
            with self.assertRaises((ValueError,OSError)):
                B.make_receipt(root,lambda:next(obs),backup,verify)
            arc,sha=paths[0];self.assertTrue(verify(arc,sha));self.assertFalse(B.receipt_for(arc).exists())
if __name__=='__main__':unittest.main()

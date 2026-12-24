"""Synthetic import guard tests; real archive/cold proof is separate."""
import hashlib,pathlib,tarfile,tempfile,unittest
import import_seed6 as s
class InputGuards(unittest.TestCase):
 def test_hash_and_symlink(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d).resolve();p=root/'file';raw=b'exact';p.write_bytes(raw);pin=hashlib.sha256(raw).hexdigest();self.assertEqual(s.file_pin(p,pin,100),raw)
   link=root/'link';link.symlink_to(p)
   with self.assertRaises(s.Refused):s.file_pin(link,pin,100)
   p.write_bytes(raw+b'!')
   with self.assertRaises(s.Refused):s.file_pin(p,pin,100)
 def test_tar_member_metadata(self):
  i=tarfile.TarInfo('world/level.dat');i.size=42;i.mode=0o600;i.uid=i.gid=0;i.mtime=0
  self.assertTrue(s.member(i,'world/level.dat',42));self.assertFalse(s.member(i,'world/other.dat',42));self.assertFalse(s.member(i,'world/level.dat',43));i.type=tarfile.SYMTYPE;self.assertFalse(s.member(i,'world/level.dat',42))
 def test_atomic_no_replace(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d).resolve();st=root/'stage';dst=root/'target';st.mkdir();(st/'a').write_bytes(b'a');dst.mkdir();(dst/'original').write_bytes(b'preserve')
   with self.assertRaises((s.Refused,OSError)):s.publish(st,dst)
   self.assertEqual((dst/'original').read_bytes(),b'preserve');self.assertTrue(st.exists());(dst/'original').unlink();dst.rmdir();s.publish(st,dst);self.assertEqual((dst/'a').read_bytes(),b'a');self.assertFalse(st.exists())
 def test_candidate_pin(self):
  self.assertEqual(s.ARCHIVE_BYTES,2798992);self.assertEqual(len(s.ARCHIVE_SHA),64);self.assertEqual(len(s.PROOF_SHA),64);self.assertEqual(len(s.PROVENANCE_SHA),64)
  with self.assertRaises((s.Refused,KeyError)):s.expected_source({'source_commit':'0'*40})
if __name__=='__main__':unittest.main()

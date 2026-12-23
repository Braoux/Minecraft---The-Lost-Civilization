import os,struct,tempfile,unittest
from pathlib import Path
import sub415_archive as a
class Archive(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name).resolve();self.source=self.root/'source';self.source.mkdir()
  (self.source/'level.dat').write_bytes(b'synthetic')
  (self.source/'session.lock').write_bytes(bytes.fromhex('e29883'))
  (self.source/'sublevels').mkdir()
  for f,sector in [('r.0.0.slvlr',128),('r.0.0.0.slvls',4096)]:
   head=bytearray(4096);struct.pack_into('>I',head,0,(4096//sector<<8)|1)
   (self.source/'sublevels'/f).write_bytes(head+bytes(sector))
 def tearDown(self):self.t.cleanup()
 def test_candidate(self):
  initial=a.inventory(self.source);clean=self.root/'clean';expected=a.stage_world(self.source,clean)
  self.assertNotIn('session.lock',expected)
  p=self.root/'candidate.tar.gz';self.assertEqual(a.archive(clean,p),expected)
  a.extract_verified(p,self.root/'cold',expected);self.assertEqual(a.inventory(self.source),initial)
 def test_lock_same_size_mutation(self):
  initial=a.inventory(self.source)
  self.assertEqual(initial['session.lock'],(3,a.sha(self.source/'session.lock')))
  (self.source/'session.lock').write_bytes(b'bad')
  with self.assertRaises(ValueError):a.inventory(self.source)
  with self.assertRaises(ValueError):a.stage_world(self.source,self.root/'clean')
 def test_occupied_destination(self):
  with self.assertRaises(ValueError):a.stage_world(self.source,self.source)
 def test_bounded_reason_no_path(self):
  (self.source/'data').mkdir();(self.source/'data'/'synthetic-sensitive.dat').write_bytes(b'bad')
  with self.assertRaises(a.ArchiveRefusal) as cm:a.inventory(self.source)
  self.assertEqual(cm.exception.reason,'data_filename')
  self.assertNotIn('synthetic-sensitive',str(cm.exception))
 def test_bounded_sable_empty_reason(self):
  (self.source/'sublevels'/'r.0.0.0.slvls').write_bytes(bytes(4096))
  with self.assertRaises(a.ArchiveRefusal) as cm:a.stage_world(self.source,self.root/'clean')
  self.assertEqual(cm.exception.reason,'sable_storage_empty')
 def test_unknown(self):
  (self.source/'secret.txt').write_bytes(b'bad')
  with self.assertRaises(ValueError):a.inventory(self.source)
 def test_player(self):
  (self.source/'playerdata').mkdir();(self.source/'playerdata'/'fake.dat').write_bytes(b'bad')
  with self.assertRaises(ValueError):a.inventory(self.source)
 def test_alias(self):
  (self.source/'LEVEL.DAT').write_bytes(b'bad')
  with self.assertRaises(ValueError):a.inventory(self.source)
 def test_link(self):
  os.link(self.source/'level.dat',self.source/'level.dat_old')
  with self.assertRaises(ValueError):a.inventory(self.source)
 def test_dimension_sublevel(self):
  (self.source/'DIM1'/'sublevels').mkdir(parents=True)
  with self.assertRaises(ValueError):a.inventory(self.source)
 def test_empty_storage(self):
  (self.source/'sublevels'/'r.0.0.0.slvls').write_bytes(bytes(4096))
  with self.assertRaises(ValueError):a.stage_world(self.source,self.root/'clean')
 def test_bad_span(self):
  p=self.source/'sublevels'/'r.0.0.slvlr';b=bytearray(p.read_bytes());struct.pack_into('>I',b,4,0x2001);p.write_bytes(b)
  with self.assertRaises(ValueError):a.stage_world(self.source,self.root/'clean')
if __name__=='__main__':unittest.main()

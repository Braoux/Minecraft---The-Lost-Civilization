import os,struct,tempfile,unittest,gzip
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
 def test_dimension_empty_dir(self):
  for d in ('DIM1','DIM-1'):(self.source/d/'sublevels').mkdir(parents=True)
  initial=a.inventory(self.source);expected=a.stage_world(self.source,self.root/'clean')
  self.assertNotIn('DIM1/sublevels',expected);self.assertEqual(a.inventory(self.source),initial)
 def dim_page(self,name='r.0.0.slvlr',raw=bytes(4096)):
  p=self.source/'DIM1'/'sublevels'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);return p
 def test_dim_zero_pages(self):
  paths=[self.dim_page(),self.dim_page('r.-1.0.1023.slvls')]
  expected=a.stage_world(self.source,self.root/'clean');self.assertTrue(all(p.relative_to(self.source).as_posix() in expected for p in paths))
 def test_dim_active_refused(self):
  b=bytearray(4096);struct.pack_into('>I',b,0,0x2001);self.dim_page(raw=b)
  with self.assertRaisesRegex(a.ArchiveRefusal,'non_overworld_sublevel'):a.inventory(self.source)
 def test_dim_trailing_refused(self):
  self.dim_page(raw=bytes(4224))
  with self.assertRaisesRegex(a.ArchiveRefusal,'non_overworld_sublevel'):a.inventory(self.source)
 def test_dim_external_refused(self):
  (self.source/'DIM1'/'sublevels'/'r.0.0.r').mkdir(parents=True)
  with self.assertRaisesRegex(a.ArchiveRefusal,'non_overworld_sublevel'):a.inventory(self.source)
 def test_dim_filename_index_refused(self):
  self.dim_page('r.0.0.1024.slvls')
  with self.assertRaisesRegex(a.ArchiveRefusal,'non_overworld_sublevel'):a.inventory(self.source)
 def test_dim_far_refused(self):
  self.dim_page('r.1.0.slvlr')
  with self.assertRaisesRegex(a.ArchiveRefusal,'non_overworld_sublevel'):a.inventory(self.source)
 def dim_meta(self,kind,raw):
  p=self.source/'DIM-1'/'data'/('sable_sub_level_'+kind+'.dat');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
 def test_dim_empty_tickets(self):
  raw=bytes.fromhex('0a00000a0004646174610900077469636b65747300000000000003000b4461746156657273696f6e00000f7300')
  self.dim_meta('force_load_tickets',gzip.compress(raw));a.inventory(self.source)
 def test_dim_nonempty_tickets(self):
  raw=bytes.fromhex('0a00000a0004646174610900077469636b6574730100000001000003000b4461746156657273696f6e00000f7300')
  self.dim_meta('force_load_tickets',gzip.compress(raw))
  with self.assertRaisesRegex(a.ArchiveRefusal,'non_overworld_sublevel'):a.inventory(self.source)
 def test_dim_empty_occupancy(self):
  raw=bytes.fromhex('0a00000a0004646174610c00137375625f6c6576656c5f6f63637570616e6379000000000003000b4461746156657273696f6e00000f7300')
  self.dim_meta('occupancy',gzip.compress(raw));a.inventory(self.source)
 def test_dim_active_occupancy(self):
  raw=bytes.fromhex('0a00000a0004646174610c00137375625f6c6576656c5f6f63637570616e63790000000100000000000000010003000b4461746156657273696f6e00000f7300')
  self.dim_meta('occupancy',gzip.compress(raw))
  with self.assertRaisesRegex(a.ArchiveRefusal,'non_overworld_sublevel'):a.inventory(self.source)
 def test_dim_metadata_trailing(self):
  raw=bytes.fromhex('0a00000a0004646174610900077469636b65747300000000000003000b4461746156657273696f6e00000f7300')
  self.dim_meta('force_load_tickets',gzip.compress(raw)+b'x')
  with self.assertRaisesRegex(a.ArchiveRefusal,'non_overworld_sublevel'):a.inventory(self.source)
 def test_empty_storage(self):
  (self.source/'sublevels'/'r.0.0.0.slvls').write_bytes(bytes(4096))
  with self.assertRaises(ValueError):a.stage_world(self.source,self.root/'clean')
 def test_bad_span(self):
  p=self.source/'sublevels'/'r.0.0.slvlr';b=bytearray(p.read_bytes());struct.pack_into('>I',b,4,0x2001);p.write_bytes(b)
  with self.assertRaises(ValueError):a.stage_world(self.source,self.root/'clean')
if __name__=='__main__':unittest.main()

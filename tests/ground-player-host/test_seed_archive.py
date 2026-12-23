from pathlib import Path
import tempfile,unittest,os
import seed_archive as s
class Archive(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()
  self.src=self.root/'source';self.src.mkdir();(self.src/'level.dat').write_bytes(b'fixture')
  (self.src/'session.lock').write_bytes(b'lock')
  (self.src/'.tlc-ground-prepare-started').write_bytes(b'')
  (self.src/'.tlc-ground-prepare-candidate').write_bytes(b'fixture-id')
 def tearDown(self):self.tmp.cleanup()
 def test_full_copy_archive(self):
  snap=s.inventory(self.src);clean=self.root/'clean'
  want=s.stage_world(self.src,clean);self.assertEqual(set(want),{'level.dat'})
  a=self.root/'a.tar.gz';self.assertEqual(want,s.archive(clean,a))
  cold=self.root/'cold';s.extract_verified(a,cold,want)
  self.assertEqual(s.inventory(cold),want);self.assertEqual(s.inventory(self.src),snap)
 def test_existing_destination(self):
  with self.assertRaises(ValueError):s.stage_world(self.src,self.src)
 def test_symlink(self):
  (self.src/'alias').symlink_to(self.src/'level.dat')
  with self.assertRaises(ValueError):s.inventory(self.src)
 def test_hardlink(self):
  os.link(self.src/'level.dat',self.src/'alias')
  with self.assertRaises(ValueError):s.inventory(self.src)
 def test_playerdata_refused(self):
  (self.src/'playerdata').mkdir();(self.src/'playerdata'/'fixture.dat').write_bytes(b'x')
  with self.assertRaises(ValueError):s.inventory(self.src)
 def test_digest_mismatch(self):
  clean=self.root/'clean';want=s.stage_world(self.src,clean)
  a=self.root/'a.tar.gz';s.archive(clean,a)
  with self.assertRaises(ValueError):s.extract_verified(a,self.root/'cold',{'level.dat':(7,'0'*64)})
 def test_clean_log(self):
  p=self.root/'log';p.write_text('foo actual-marker\nAll dimensions are saved\n')
  s.checked_log(p,0,'actual-marker')
  with self.assertRaises(ValueError):s.checked_log(p,1,'actual-marker')
  p.write_text('foo actual-marker\n')
  with self.assertRaises(ValueError):s.checked_log(p,0,'actual-marker')
 def test_unknown_world_refused(self):
  (self.src/'unapproved.bin').write_bytes(b'x')
  with self.assertRaises(ValueError):s.inventory(self.src)
 def test_case_alias_reserved(self):
  (self.src/'PlayerData').mkdir()
  with self.assertRaises(ValueError):s.inventory(self.src)
 def test_sable_nonempty_spans(self):
  import struct
  q=self.src/'sublevels';q.mkdir()
  # Header/framing fixture only; not a valid native payload.
  (q/'r.0.0.slvlr').write_bytes(struct.pack('>I',32<<8|1)+bytes(4092+128))
  (q/'r.0.0.0.slvls').write_bytes(struct.pack('>I',1<<8|1)+bytes(4092+4096))
  s.sable_pages(self.src,s.inventory(self.src))
  (q/'r.0.0.0.slvls').write_bytes(bytes(4096))
  with self.assertRaises(ValueError):s.sable_pages(self.src,s.inventory(self.src))
 def test_sable_outside_span(self):
  import struct
  q=self.src/'sublevels';q.mkdir()
  (q/'r.0.0.slvlr').write_bytes(struct.pack('>I',31<<8|1)+bytes(4092+128))
  (q/'r.0.0.0.slvls').write_bytes(struct.pack('>I',1<<8|1)+bytes(4092+4096))
  with self.assertRaises(ValueError):s.sable_pages(self.src,s.inventory(self.src))

 def test_non_overworld_sable_payload_refused(self):
  for dim in ("DIM1","DIM-1","dim1"):
   d=self.src/dim/'sublevels';d.mkdir(parents=True)
   f=d/'r.0.0.slvlr';f.write_bytes(bytes(4096))
   with self.assertRaises(ValueError):s.inventory(self.src)
   f.unlink();d.rmdir();d.parent.rmdir()
 def test_empty_dimension_sable_directory_allowed(self):
  (self.src/'DIM1'/'sublevels').mkdir(parents=True)
  self.assertIn('level.dat',s.inventory(self.src))
 def test_owned_group_clean_exit(self):
  import sys
  with (self.root/'process.log').open('xb') as f:
   self.assertEqual(s.owned_run([sys.executable,'-c','print("benign fixture")'],self.root,f,2),0)
 def test_owned_group_nonzero(self):
  import sys
  with (self.root/'process.log').open('xb') as f:
   self.assertEqual(s.owned_run([sys.executable,'-c','raise SystemExit(4)'],self.root,f,2),4)
 def test_own_group_survivor_refuses(self):
  import sys
  script="import os,signal; p=os.fork(); (signal.pause() if p==0 else os._exit(0))"
  with (self.root/'process.log').open('xb') as f:
   with self.assertRaises(ValueError):s.owned_run([sys.executable,'-c',script],self.root,f,2)
if __name__=='__main__':unittest.main()

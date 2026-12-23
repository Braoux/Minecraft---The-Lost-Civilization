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
 def test_native_summary_fixed_only(self):
  p=self.root/'safe.log';p.write_text('foo /private/uuid 123 456\nTLC_GROUND_PREPARE refused stage=2 step=source_brake_neutral candidate=0\nAll dimensions are saved\n')
  out=s.native_summary(p,'prepare',0,'absent')
  self.assertIn('refused=stage_2_step_source_brake_neutral',out)
  self.assertIn('clean_save=1',out)
  self.assertNotIn('/private',out);self.assertNotIn('123',out)
 def test_native_summary_malformed_duplicate(self):
  p=self.root/'safe.log';p.write_text('TLC_GROUND_PREPARE refused stage=2 step=secretPath candidate=0\n')
  self.assertIn('refused=invalid_or_duplicate',s.native_summary(p,'prepare',1,'refused'))
  row='TLC_GROUND_PREPARE refused stage=2 step=scope candidate=0\n'
  p.write_text(row+row)
  self.assertIn('refused=invalid_or_duplicate',s.native_summary(p,'prepare',1,'refused'))
 def test_native_summary_startup_and_unavailable(self):
  p=self.root/'safe.log';p.write_text('Exception in server tick loop /secret\n')
  out=s.native_summary(p,'cold',1,'absent')
  self.assertIn('categories=server_exception',out);self.assertNotIn('/secret',out)
  p.unlink();self.assertIn('log=unavailable',s.native_summary(p,'cold',None,'refused'))
 def test_native_summary_symlink_refused(self):
  p=self.root/'safe.log';q=self.root/'target';q.write_text('do not read')
  p.symlink_to(q)
  self.assertIn('log=unavailable',s.native_summary(p,'cold',None,'refused'))
 def test_native_link_stage_categories(self):
  p=self.root/'safe.log'
  for stage in ('fresh_link_lifecycle','stock_tire_insert','link_lookup','link_frequency_first','link_frequency_second'):
   p.write_text(f'TLC_GROUND_PREPARE refused stage=1 step={stage} candidate=0\n')
   self.assertIn('step_'+stage,s.native_summary(p,'prepare',0,'absent'))
if __name__=='__main__':unittest.main()

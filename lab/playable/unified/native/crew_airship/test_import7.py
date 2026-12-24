"""Synthetic import guard tests; real archive/cold proof is separate."""
import hashlib,pathlib,tarfile,tempfile,unittest
import import_seed7 as s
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
  self.assertEqual(s.ARCHIVE_BYTES,2795296);self.assertEqual(len(s.ARCHIVE_SHA),64);self.assertEqual(len(s.PROOF_SHA),64);self.assertEqual(len(s.PROVENANCE_SHA),64)
  with self.assertRaises((s.Refused,KeyError)):s.expected_source({'source_commit':'0'*40})
 def test_variant_and_prelaunch_binding(self):
  base={'schema':2,'fixture':'joint_crew_airship_ground64_v1','ground_target_rpm':64,'ground_plan_sha256':s.g.v.PLAN_SHA,'derived_runner_sha256':s.g.DERIVED_RUNNER_SHA,'source_commit':s.SOURCE_COMMIT,'archive_sha256':s.ARCHIVE_SHA,'manifest_sha256':s.MANIFEST_SHA,'archive_bytes':s.ARCHIVE_BYTES,'player_release':False,'players':0,'routes':0,'source_files_sha256':{n:s.q.sha(s.q.ROOT/n) for n in s.SOURCE_FILES},'native_trace_sha256':{n:'1'*64 for n in ('seed','cold','canonical_cold')},'native_markers_sha256':{n:'2'*64 for n in ('seed','cold','canonical_cold')},'compiled_jar_observed_sha256':s.JAR_SHA,'compiled_jar_prelaunch_digest_recorded':True,'canonical_inventory_sha256':'3'*64}
  self.assertEqual(len(base['source_files_sha256']),22)
  self.assertEqual(s.expected_source(base)['compiled_jar_prelaunch_sha256'],s.JAR_SHA)
  for k,val in {'schema':1,'fixture':'joint_crew_airship_v1','ground_target_rpm':32,'ground_plan_sha256':'0'*64,'derived_runner_sha256':'0'*64,'compiled_jar_observed_sha256':'0'*64,'compiled_jar_prelaunch_digest_recorded':False,'source_files_sha256':{}}.items():
   with self.assertRaises((s.Refused,KeyError)):s.expected_source(dict(base,**{k:val}))
  self.assertEqual(s.expected_report(s.ARCHIVE_SHA,s.ARCHIVE_BYTES,s.MANIFEST_SHA,173,8)['schema'],7)
  self.assertTrue(s.expected_report(s.ARCHIVE_SHA,s.ARCHIVE_BYTES,s.MANIFEST_SHA,173,8)['geometry_only'])
if __name__=='__main__':unittest.main()

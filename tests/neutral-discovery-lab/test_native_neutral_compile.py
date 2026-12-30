"""Pure class roster and bounded compile-gate tests; no Java/game launch."""
import unittest, tempfile, contextlib, io
from pathlib import Path
from native_neutral import CLASS_SET,class_counts,cg,Refused,COMPILE_GATES,verify_pins,load_helper,source_inventory
SYNTHETIC="fr/tlc/expedition/core/AuthoredTrialConsentCommands$1.class"
REFERENCE_CLASSES={
 "fr/tlc/expedition/core/AuthoredPhaseObservationProvider$Loaded.class",
 "fr/tlc/expedition/core/AuthoredPhaseObservationProvider$Reference.class",
 "fr/tlc/expedition/core/TrialClock$ReferenceContinuity.class",
}
class Tests(unittest.TestCase):
 def test_javac_exact_roster(self):
  self.assertEqual(len(CLASS_SET),58);self.assertIn(SYNTHETIC,CLASS_SET);self.assertEqual(class_counts(CLASS_SET),(0,0))
 def test_reference_candidate_exact_roster(self):
  self.assertTrue(REFERENCE_CLASSES<=CLASS_SET);self.assertEqual(class_counts(CLASS_SET-REFERENCE_CLASSES),(3,0))
  self.assertEqual(class_counts(CLASS_SET|{"fr/tlc/expedition/core/AuthoredPhaseObservationProvider$Other.class"}),(0,1))
 def test_ecj_roster_not_accepted(self):self.assertEqual(class_counts(CLASS_SET-{SYNTHETIC}),(1,0))
 def test_unknown_nested_not_accepted(self):self.assertEqual(class_counts(CLASS_SET|{"fr/tlc/expedition/core/AuthoredTrialConsentCommands$2.class"}),(0,1))
 def test_mismatch_same_count(self):self.assertEqual(class_counts(CLASS_SET-{SYNTHETIC}|{"fr/tlc/expedition/core/AuthoredTrialConsentCommands$2.class"}),(1,1))
 def test_unknown_gate(self):
  with self.assertRaises(Refused):cg("arbitrary")
 def test_bounded_gates(self):
  self.assertEqual(COMPILE_GATES,{"pins","source_copy","classpath","javac","class_roster","jar_write","jar_verify","final_pins"})
  for g in COMPILE_GATES:cg(g)
class SharedArchive(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  verify_pins();cls.w=load_helper()
 def test_empty_dimension_sable_and_lock(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve();(root/'level.dat').write_bytes(b'synthetic');(root/'session.lock').write_bytes(bytes.fromhex('e29883'))
   for name in ('DIM1','DIM-1'):(root/name/'sublevels').mkdir(parents=True)
   self.assertEqual(set(source_inventory(self.w,root)),{'level.dat','session.lock'})
 def test_nonempty_sable_refusal_bounded(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve();(root/'level.dat').write_bytes(b'synthetic');d=root/'DIM1'/'sublevels';d.mkdir(parents=True);(d/'r.0.0.slvlr').write_bytes(bytes(4096))
   out=io.StringIO()
   with contextlib.redirect_stderr(out),self.assertRaises(self.w.archive.ArchiveRefusal):source_inventory(self.w,root)
   self.assertEqual(out.getvalue().strip(),'TLC_NEUTRAL_DISCOVERY_ARCHIVE_DIAG reason=archive_non_overworld_sublevel_nonempty family=not_applicable')
   self.assertNotIn(str(root),out.getvalue())
 def test_private_storage_still_refused(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve();(root/'level.dat').write_bytes(b'synthetic');(root/'data').mkdir();(root/'data'/'command_storage_tlc.dat').write_bytes(b'private')
   out=io.StringIO()
   with contextlib.redirect_stderr(out),self.assertRaises(self.w.archive.ArchiveRefusal):source_inventory(self.w,root)
   self.assertIn('reason=archive_data_filename',out.getvalue());self.assertNotIn('command_storage_tlc',out.getvalue())
if __name__=="__main__":unittest.main()

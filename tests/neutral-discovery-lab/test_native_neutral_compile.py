"""Pure class roster and bounded compile-gate tests; no Java/game launch."""
import unittest
from native_neutral import CLASS_SET,class_counts,cg,Refused,COMPILE_GATES
SYNTHETIC="fr/tlc/expedition/core/AuthoredTrialConsentCommands$1.class"
class Tests(unittest.TestCase):
 def test_javac_exact_roster(self):
  self.assertEqual(len(CLASS_SET),55);self.assertIn(SYNTHETIC,CLASS_SET);self.assertEqual(class_counts(CLASS_SET),(0,0))
 def test_ecj_roster_not_accepted(self):self.assertEqual(class_counts(CLASS_SET-{SYNTHETIC}),(1,0))
 def test_unknown_nested_not_accepted(self):self.assertEqual(class_counts(CLASS_SET|{"fr/tlc/expedition/core/AuthoredTrialConsentCommands$2.class"}),(0,1))
 def test_mismatch_same_count(self):self.assertEqual(class_counts(CLASS_SET-{SYNTHETIC}|{"fr/tlc/expedition/core/AuthoredTrialConsentCommands$2.class"}),(1,1))
 def test_unknown_gate(self):
  with self.assertRaises(Refused):cg("arbitrary")
 def test_bounded_gates(self):
  self.assertEqual(COMPILE_GATES,{"pins","source_copy","classpath","javac","class_roster","jar_write","jar_verify","final_pins"})
  for g in COMPILE_GATES:cg(g)
if __name__=="__main__":unittest.main()

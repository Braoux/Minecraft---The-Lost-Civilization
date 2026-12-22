import unittest
import importlib.util,sys
from pathlib import Path
path=Path(__file__).resolve().parents[1]/"tools"/"expedition-observation-contract.py"
spec=importlib.util.spec_from_file_location("expedition_observation_contract",path)
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
from expedition_observation_contract import *
PATTERN=((Value.VALUE_B,Value.VALUE_B),(Value.VALUE_A,Value.VALUE_A),(Value.VALUE_B,Value.VALUE_B))
class Tests(unittest.TestCase):
 def setUp(self):self.l=Ledger('sample-trial')
 def phase(self,n,stable=True):p=Phase('sample-trial',n,stable);self.assertTrue(self.l.set_phase(p));return p
 def record(self,p,post,value,actor='a',publish=True):
  self.assertTrue(self.l.capture(Witness(p,post,value,actor,True,True,True,True)));self.assertTrue(self.l.record(actor))
  if publish:self.assertTrue(self.l.publish(actor,True))
 def full(self,n,v,actor='b'):
  p=self.phase(n);self.record(p,Post.POST_A,v);self.record(p,Post.POST_B,v,actor)
 def test_pattern_and_repeat(self):
  for i,v in enumerate((Value.VALUE_B,Value.VALUE_A,Value.VALUE_B)):self.full(i,v)
  self.assertEqual(self.l.compare(PATTERN),'pattern-observed')
  self.assertEqual(self.l.compare(PATTERN),'pattern-observed')
 def test_solo_possible(self):
  for i,v in enumerate((Value.VALUE_B,Value.VALUE_A,Value.VALUE_B)):self.full(i,v,'a')
  self.assertEqual(self.l.compare(PATTERN),'pattern-observed')
 def test_only_one_station(self):
  for i,v in enumerate((Value.VALUE_B,Value.VALUE_A,Value.VALUE_B)):self.record(self.phase(i),Post.POST_A,v)
  self.assertEqual(self.l.compare(PATTERN),'insufficient')
 def test_gap(self):
  for i,v in ((0,Value.VALUE_B),(2,Value.VALUE_A),(3,Value.VALUE_B)):self.full(i,v)
  self.assertEqual(self.l.compare(PATTERN),'insufficient')
 def test_unknown_not_off(self):
  p=self.phase(0)
  self.assertFalse(self.l.capture(Witness(p,Post.POST_A,Value.UNKNOWN,'a',True,True,True,True)))
  self.assertEqual(self.l.compare(PATTERN),'insufficient')
 def test_reject_unstable(self):
  p=self.phase(0,False)
  self.assertFalse(self.l.capture(Witness(p,Post.POST_A,Value.VALUE_A,'a',True,True,True,True)))
 def test_reject_wrong_trial(self):self.assertFalse(self.l.set_phase(Phase('other',0,True)))
 def test_reject_stale_phase(self):
  p=self.phase(0);self.phase(1)
  self.assertFalse(self.l.capture(Witness(p,Post.POST_A,Value.VALUE_A,'a',True,True,True,True)))
 def test_uncommitted_invalidated(self):
  p=self.phase(0);self.assertTrue(self.l.capture(Witness(p,Post.POST_A,Value.VALUE_A,'a',True,True,True,True)));self.phase(0,False);self.assertFalse(self.l.record('a'))
 def test_unknown_cannot_revalidate_same_revision(self):self.phase(0);self.phase(0,False);self.assertFalse(self.l.set_phase(Phase('sample-trial',0,True)))
 def test_eligibility(self):
  p=self.phase(0)
  for i in range(4):
   args=[True]*4;args[i]=False
   self.assertFalse(self.l.capture(Witness(p,Post.POST_A,Value.VALUE_A,'a',*args)))
 def test_no_implicit_publish(self):
  p=self.phase(0);self.record(p,Post.POST_A,Value.VALUE_A,publish=False);self.record(p,Post.POST_B,Value.VALUE_B,'b',publish=False)
  self.assertEqual(self.l.compare(PATTERN),'insufficient');self.assertFalse(self.l.publish('a',False))
 def test_divergence(self):
  p=self.phase(0);self.record(p,Post.POST_A,Value.VALUE_B);self.record(p,Post.POST_A,Value.VALUE_A,'b')
  self.assertEqual(self.l.compare(PATTERN),'divergent-observations')
 def test_observed_mismatch(self):
  p=self.phase(0);self.record(p,Post.POST_A,Value.VALUE_B);self.record(p,Post.POST_B,Value.VALUE_A,'b')
  self.assertEqual(self.l.compare(PATTERN),'disagreement-observed')
 def test_same_revision_no_overwrite(self):
  p=self.phase(0);self.record(p,Post.POST_A,Value.VALUE_B);self.assertTrue(self.l.capture(Witness(p,Post.POST_A,Value.VALUE_A,'a',True,True,True,True)));self.assertFalse(self.l.record('a'))
 def test_withdraw(self):
  for i,v in enumerate((Value.VALUE_B,Value.VALUE_A,Value.VALUE_B)):self.full(i,v)
  self.assertTrue(self.l.withdraw('b'));self.assertEqual(self.l.compare(PATTERN),'insufficient');self.assertTrue(self.l.publish('b',True));self.assertEqual(self.l.compare(PATTERN),'pattern-observed')
 def test_forget(self):
  for i,v in enumerate((Value.VALUE_B,Value.VALUE_A,Value.VALUE_B)):self.full(i,v)
  self.assertTrue(self.l.forget('b'));self.assertFalse(self.l.publish('b',True));self.assertEqual(self.l.compare(PATTERN),'insufficient')
 def test_unknown_valid_attempt_invalidates_own_pending(self):
  p=self.phase(0)
  self.assertTrue(self.l.capture(Witness(p,Post.POST_A,Value.VALUE_A,'a',True,True,True,True)))
  self.assertFalse(self.l.capture(Witness(p,Post.POST_B,Value.UNKNOWN,'a',True,True,True,True)))
  self.assertFalse(self.l.record('a'))
 def test_unknown_ineligible_cannot_clear(self):
  p=self.phase(0)
  self.assertTrue(self.l.capture(Witness(p,Post.POST_A,Value.VALUE_A,'a',True,True,True,True)))
  self.assertFalse(self.l.capture(Witness(p,Post.POST_B,Value.UNKNOWN,'a',True,False,True,True)))
  self.assertTrue(self.l.record('a'))
 def test_divergence_not_masked_by_prior_pattern(self):
  for i,v in enumerate((Value.VALUE_B,Value.VALUE_A,Value.VALUE_B)):self.full(i,v)
  p=self.phase(3);self.record(p,Post.POST_A,Value.VALUE_A);self.record(p,Post.POST_A,Value.VALUE_B,'b')
  self.assertEqual(self.l.compare(PATTERN),'divergent-observations')
 def test_malformed(self):
  self.assertFalse(self.l.capture(Witness(None,Post.POST_A,Value.VALUE_A,'a',True,True,True,True)))
  self.assertFalse(self.l.record([]));self.assertFalse(self.l.publish([],True));self.assertFalse(self.l.withdraw([]));self.assertFalse(self.l.forget([]))
if __name__=='__main__':unittest.main(verbosity=2)

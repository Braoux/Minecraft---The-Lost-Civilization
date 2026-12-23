"""Fixed no-actor native evidence and rejection paths, no Minecraft execution."""
import unittest
from parse_neutral import parse,progress,diagnostic,Refused,NS,SECURITY,READY,HOST_GATES
P="[23Dec2026 12:00:00.000] [Server thread/INFO] [minecraft/MinecraftServer]: "
LINES=[NS,P+'Done (0.123s)! For help, type "help"',P+SECURITY,P+READY,
       P+"There are 0 of a max of 1 players online: ",P+"Saving the game (this may take a moment!)",
       P+"ThreadedAnvilChunkStorage: All dimensions are saved",P+"Saved the game",
       P+"Stopping server",P+"ThreadedAnvilChunkStorage: All dimensions are saved"]
def log(lines):return ("\n".join(lines)+"\n").encode()
class Tests(unittest.TestCase):
 def test_positive(self):self.assertTrue(parse(log(LINES),0))
 def test_actual_console_order(self):
  self.assertEqual([progress(log(LINES[:n])) for n in (1,4,5,6,8,9,10)],[0,1,2,2,3,4,4])
 def bad(self,lines,rc=0):
  with self.assertRaises(Refused):parse(log(lines),rc)
 def test_exit(self):self.bad(LINES,1)
 def test_missing_native(self):self.bad(LINES[:3]+LINES[4:])
 def test_duplicate_native(self):self.bad(LINES[:4]+[LINES[3]]+LINES[4:])
 def test_malformed_native(self):self.bad(LINES[:3]+[P+READY+" PRIVATE"]+LINES[4:])
 def test_refused_native(self):self.bad(LINES[:3]+[P+"TLC_NEUTRAL_DISCOVERY_LAB_REFUSED gate=install"]+LINES[4:])
 def test_list_one(self):self.bad(LINES[:4]+[P+"There are 1 of a max of 1 players online: fake"]+LINES[5:])
 def test_actor(self):self.bad(LINES[:5]+[P+"X joined the game"]+LINES[5:])
 def test_reordered_save(self):self.bad(LINES[:4]+[LINES[5],LINES[4]]+LINES[6:])
 def test_duplicate_stop(self):self.bad(LINES+[LINES[-2]])
 def test_missing_final_save(self):self.bad(LINES[:-1])
 def test_duplicate_final_save(self):self.bad(LINES+[LINES[-1]])
 def test_no_save_ack(self):self.bad(LINES[:7]+LINES[8:])
 def test_alternate_done_order(self):
  self.assertTrue(parse(log([LINES[0],LINES[2],LINES[3],LINES[1]]+LINES[4:]),0))
 def test_nested_stdout_prefix(self):
  self.assertTrue(parse(log(LINES[:3]+[P+"[fr.tlc.discovery.lab.NeutralDiscoveryLabMod:start:90]: "+READY]+LINES[4:]),0))
 def test_unknown_mark(self):self.bad([LINES[0],P+"TLC_NEUTRAL_DISCOVERY_PUBLIC=1"]+LINES[1:])
 def test_no_namespace(self):self.bad(LINES[1:])
 def test_security_missing(self):self.bad(LINES[:2]+LINES[3:])
 def test_effective_key_overclaim(self):self.bad(LINES[:2]+[P+SECURITY.replace("effective_tested=0","effective_tested=1")]+LINES[3:])
 def test_security_config_false(self):self.bad(LINES[:2]+[P+SECURITY.replace("configured=1","configured=0")]+LINES[3:])
 def test_security_order(self):self.bad(LINES[:2]+[LINES[3],LINES[2]]+LINES[4:])
 def test_diagnostic_all_bounded_gates(self):
  for gate in HOST_GATES:self.assertEqual(diagnostic(log([NS,P+"TLC_NEUTRAL_DISCOVERY_LAB_REFUSED gate="+gate])),gate)
 def test_diagnostic_unknown_and_duplicate(self):
  self.assertIsNone(diagnostic(log([P+"TLC_NEUTRAL_DISCOVERY_LAB_REFUSED gate=unknown"])))
  self.assertIsNone(diagnostic(log([P+"TLC_NEUTRAL_DISCOVERY_LAB_REFUSED gate=install"]*2)))
 def test_diagnostic_raw_not_exposed(self):
  self.assertIsNone(diagnostic(log([P+"TLC_NEUTRAL_DISCOVERY_LAB_REFUSED gate=install private text"])))
if __name__=="__main__":unittest.main()

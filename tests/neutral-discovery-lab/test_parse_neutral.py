"""No game launch. Parser controls, exact activation and command order model only."""
import unittest
from parse_neutral import parse,progress,Refused,NS,READY
P="[23Dec2026 12:00:00.000] [Server thread/INFO] [minecraft/MinecraftServer]: "
LINES=[NS,P+'Done (0.123s)! For help, type "help"',P+READY,
       P+"There are 0 of a max of 1 players online: ",P+"Saving the game (this may take a moment!)",
       P+"ThreadedAnvilChunkStorage: All dimensions are saved",P+"Saved the game",
       P+"Stopping server",P+"ThreadedAnvilChunkStorage: All dimensions are saved"]
def log(lines):return ("\n".join(lines)+"\n").encode()
class Tests(unittest.TestCase):
 def test_positive(self):self.assertTrue(parse(log(LINES),0))
 def test_actual_console_order(self):
  self.assertEqual([progress(log(LINES[:n])) for n in (1,3,4,5,7,8,9)],[0,1,2,2,3,4,4])
 def bad(self,lines,rc=0):
  with self.assertRaises(Refused):parse(log(lines),rc)
 def test_exit(self):self.bad(LINES,1)
 def test_missing_native(self):self.bad(LINES[:2]+LINES[3:])
 def test_duplicate_native(self):self.bad(LINES[:3]+[LINES[2]]+LINES[3:])
 def test_malformed_native(self):self.bad(LINES[:2]+[P+READY+" PRIVATE"]+LINES[3:])
 def test_refused_native(self):self.bad(LINES[:2]+[P+"TLC_NEUTRAL_DISCOVERY_LAB_REFUSED"]+LINES[3:])
 def test_list_one(self):self.bad(LINES[:3]+[P+"There are 1 of a max of 1 players online: fake"]+LINES[4:])
 def test_actor(self):self.bad(LINES[:4]+[P+"X joined the game"]+LINES[4:])
 def test_reordered_save(self):self.bad(LINES[:3]+[LINES[4],LINES[3]]+LINES[5:])
 def test_duplicate_stop(self):self.bad(LINES+[LINES[-2]])
 def test_missing_final_save(self):self.bad(LINES[:-1])
 def test_duplicate_final_save(self):self.bad(LINES+[LINES[-1]])
 def test_no_save_ack(self):self.bad(LINES[:6]+LINES[7:])
 def test_alternate_done_order(self):
  self.assertTrue(parse(log([LINES[0],LINES[2],LINES[1]]+LINES[3:]),0))
 def test_nested_stdout_prefix(self):
  self.assertTrue(parse(log(LINES[:2]+[P+"[fr.tlc.discovery.lab.NeutralDiscoveryLabMod:start:90]: "+READY]+LINES[3:]),0))
 def test_unknown_mark(self):self.bad([LINES[0],P+"TLC_NEUTRAL_DISCOVERY_PUBLIC=1"]+LINES[1:])
 def test_no_namespace(self):self.bad(LINES[1:])
if __name__=="__main__":unittest.main()

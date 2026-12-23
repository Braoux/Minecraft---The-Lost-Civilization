"""Pure parser tests; no server or filesystem fixture."""
import unittest
from run import count,exact_tickets,ordered_stop,lock_valid,LOCK_SHA
P='[15:58:15] [Server thread/INFO] [minecraft/MinecraftServer]: '
class Tests(unittest.TestCase):
 def test_exact_native_say(self):
  self.assertEqual(count([P+'[Not Secure] [Server] TLC_FOURPOST_EDGE_LATCHED'],'TLC_FOURPOST_EDGE_LATCHED'),1)
 def test_other_logger_refused(self):
  self.assertEqual(count(['[15:58:15] [main/INFO] [minecraft/MinecraftServer]: [Not Secure] [Server] X',P+'[Not Secure] [Server] XX'],'X'),0)
 def test_tickets_exact_and_reordered(self):
  for x in ('[1, 0], [2, 0]','[2, 0], [1, 0]'):
   self.assertTrue(exact_tickets([P+'2 force loaded chunks were found in Overworld at: '+x]))
 def test_ticket_duplicates_and_foreign(self):
  for x in ('[1, 0], [1, 0]','[2, 0], [3, 0]','[1, 0], [2, 0], [3, 0]'):
   self.assertFalse(exact_tickets([P+'2 force loaded chunks were found in Overworld at: '+x]))
 def test_duplicate_reply(self):
  x=P+'2 force loaded chunks were found in Overworld at: [1, 0], [2, 0]'
  self.assertFalse(exact_tickets([x,x]))
 def test_ordered_stop(self):
  p=['[Not Secure] [Server] TLC_FOURPOST_TERMINAL','Saved the game','Stopping server','ThreadedAnvilChunkStorage: All dimensions are saved']
  self.assertTrue(ordered_stop(p))
  for q in (p[:-1],p[::-1],p+[p[0]],p[:2]+[p[3],p[2]],p+[p[-1]]):self.assertFalse(ordered_stop(q))
 def test_exact_lock(self):
  self.assertTrue(lock_valid({'session.lock':LOCK_SHA},True))
  self.assertTrue(lock_valid({'level.dat':'abc'},False))
  for x in ({},{'session.lock':'0'*64},{'SESSION.LOCK':LOCK_SHA},{'x/session.lock':LOCK_SHA},{'session.lock':LOCK_SHA,'x/Session.lock':LOCK_SHA}):
   self.assertFalse(lock_valid(x,True))
  self.assertFalse(lock_valid({'session.lock':LOCK_SHA},False))
if __name__=='__main__':unittest.main()

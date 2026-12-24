"""Synthetic ordering tests for stock7 owner handshake, no player or JVM."""
import unittest
import owner_protocol as p

LOGGER=b"[20:33:59] [Server thread/INFO] [minecraft/MinecraftServer]: "
STOP=LOGGER+p.STOP
SAVE=LOGGER+b"ThreadedAnvilChunkStorage: "+p.SAVE

class Protocol(unittest.TestCase):
    def make(self,verify=lambda names:names==('Tester_7',)):
        return p.Protocol(('Tester_7',),verify)
    def test_exact_handshake(self):
        h=self.make();self.assertEqual(h.mark(p.WAIT+b'\n')[0],['whitelist add Tester_7'])
        self.assertEqual(h.mark(p.BODY)[0],[]);self.assertEqual(h.mark(p.TRIAL)[0],[])
        self.assertEqual(h.mark(next(iter(p.READY)))[1],['TLC_LOCAL_OWNER_READY stations=2'])
        self.assertFalse(h.success(0));h.observed_closed_transport()
        self.assertEqual(h.stop(),['stop']);h.mark(STOP);h.mark(SAVE)
        self.assertTrue(h.success(0));self.assertFalse(h.success(1))
    def test_missing_duplicate_or_reordered_proof(self):
        ready=next(iter(p.READY))
        for seq in ((p.WAIT,ready),(p.WAIT,p.TRIAL,ready),(p.BODY,p.WAIT),(p.WAIT,p.BODY,p.BODY),(p.WAIT,p.BODY,ready),(p.WAIT,b'chat '+p.BODY),(p.WAIT,p.BODY,p.TRIAL,p.TRIAL),(p.WAIT,b'fake player joined the game')):
            h=self.make()
            for row in seq:h.mark(row)
            self.assertTrue(h.fault,seq);self.assertFalse(h.ready);self.assertTrue(h.sent_stop)
    def test_bad_whitelist_and_unrequested_stop(self):
        h=self.make(lambda _:False)
        for row in (p.WAIT,p.BODY,p.TRIAL,next(iter(p.READY))):h.mark(row)
        self.assertTrue(h.fault);self.assertFalse(h.ready)
        h=self.make();h.mark(STOP);self.assertTrue(h.fault)
        for n in ((),('a;stop',),('aAa','AAA'),('bad name',),('x',),('a_1','a_2','a_3','a_4','a_5')):
            with self.assertRaises(ValueError):p.Protocol(n,lambda _:True)
    def test_native_stop_and_save_not_chat(self):
        h=self.make()
        for row in (p.WAIT,p.BODY,p.TRIAL,next(iter(p.READY))):h.mark(row)
        h.mark(LOGGER+b'<Tester_7> Stopping server');self.assertFalse(h.fault);self.assertFalse(h.stopping)
        h.mark(SAVE);self.assertFalse(h.saved)  # real periodic save is not stop evidence
        h.observed_closed_transport();h.stop();h.mark(STOP);h.mark(LOGGER+b'<Tester_7> All dimensions are saved');self.assertFalse(h.saved)
        h.mark(SAVE);self.assertTrue(h.success(0))
        h.mark(SAVE);self.assertTrue(h.fault)
        h=self.make();h.stop();h.mark(STOP);h.mark(STOP);self.assertTrue(h.fault)
        h=self.make();h.stop();h.mark(STOP);h.mark(SAVE);h.observed_closed_transport();self.assertFalse(h.clean(0))
    def test_observe_all_native_gates(self):
        self.assertTrue(all(p.observe(x) for x in (p.WAIT,p.BODY,p.TRIAL,*p.READY,p.STOP,p.SAVE)))
        self.assertFalse(p.observe(b'ordinary log'))
        self.assertFalse(p.ACTIVATION)

if __name__=='__main__':unittest.main()

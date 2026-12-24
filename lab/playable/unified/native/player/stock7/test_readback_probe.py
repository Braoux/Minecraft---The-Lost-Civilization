"""Static exact source and proof roster checks only."""
import unittest
from unittest.mock import patch
import run_readback_probe as p

class Probe(unittest.TestCase):
    def test_exact_probe(self):
        raw=p.probe_source()
        self.assertEqual(p.own.sha(raw),'10be910a4a22300c270eb30af5ea520c6aea76070e52eb4ff48308158bbf61a4')
        self.assertEqual(raw.count(b'probeStock7Readback();'),1)
        self.assertIn(b'w.ready(StockTransitWitness.Station.GROUND)',raw)
        self.assertIn(b'w.ready(StockTransitWitness.Station.TRAIN)',raw)
        self.assertIn(b'w.crewAirshipReady()',raw)
        self.assertIn(b'must(ground&&train&&crew)',raw)
        self.assertIn(b'level.getServer().getPlayerList().getPlayers().isEmpty()',raw)
        self.assertIn(b'ACTIVATION=true;',raw)
        self.assertNotIn(b'tlc_unified_player_host',raw)
        self.assertEqual(len(p.EXTRA),10)
    def test_exact_order_and_failure(self):
        def log(*lines):return b'\n'.join(lines)
        b,g,m,a=p.BEFORE,p.GATES,p.PROBE_MARK,p.AFTER
        self.assertTrue(p.probe_markers(log(b,g,m,a)))
        for seq in ((b,m,g,a),(g,b,m,a),(b,g,a,m),(b,g,g,m,a),(b,g,m+b' extra',a),(b,g.replace(b'crew=1',b'crew=0'),m,a),(b,g,m,a,a)):
            self.assertFalse(p.probe_markers(log(*seq)))
    def test_original_guard(self):
        with patch.object(p.q,'HOST','0'*64):
            with self.assertRaises(ValueError):p.probe_source()

if __name__=='__main__':unittest.main()

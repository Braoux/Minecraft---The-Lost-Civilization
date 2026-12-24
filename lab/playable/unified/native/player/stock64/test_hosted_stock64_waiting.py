"""Pure exact source/preflight tests. No Docker, network, JVM, or player."""
from pathlib import Path
import tempfile,unittest,hashlib
import hosted_stock64_waiting as h
import download_ground64 as dl
ROOT=Path(__file__).resolve().parents[6]
class Locked(unittest.TestCase):
    def test_inert_exact_receipt(self):
        self.assertFalse(h.ACTIVATION);self.assertFalse(h.EGRESS_REVIEWED)
        self.assertEqual(h.EXPORT,dl.APPROVED_EXPORT)
        self.assertEqual(h.ARCHIVE_SHA,dl.MEMBERS['seed.tar.gz'][1])
        self.assertEqual(h.EXPORT['schema'],5)
        with self.assertRaises(h.Refused):h.gate(None,None)
        with self.assertRaises(dl.Refused):dl.decode(b'not archive')
    def test_exact_private_preflight_and_no_owner_activation(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'source';h.source_copy(ROOT,p);native=h.activate_build(p);v=native/'stock64';owner=p/h.P/'stock64'
            raw=(v/'UnifiedPlayerHost.java').read_bytes()
            self.assertIn(h.PREFLIGHT,raw);self.assertIn(b'new StockReadback(level,preflightRaw,worldId,railId,proof);',raw)
            self.assertIn(b'!StockPlayerAccess.sourceLock()',raw)
            self.assertIn(b'getDeclaredMethods()',raw)
            self.assertIn(b'HABITABLE_ROUTE_BOUND=false;', (v/'StockPlayerAccess.java').read_bytes())
            self.assertIn(b'TRAIN_PACKET_GATE_ACTIVE=false;', (native/'stock'/'TrainInteractionGate.java').read_bytes())
            for k in (b'GROUND_CONTROLS_ACTIVE',b'NATIVE_HOOK_PROVEN',b'MENU_PROVEN',b'MOTION_AND_EXIT_PROVEN'):
                self.assertIn(k+b'=false;', (v/'GroundControlAdapter.java').read_bytes())
            self.assertIn(b'ENTRY_ACTIVE=False', (owner/'stock64_owner_entrypoint.py').read_bytes())
            self.assertIn(b'ENTRY_ACTIVE=False', (p/h.P/'owner_entrypoint.py').read_bytes())
            self.assertIn(b'ENTRY_ACTIVE=False', (p/h.P/'stock_owner_entrypoint.py').read_bytes())
            h.activate_waiting(p,'sha256:'+'1'*64)
            bridge=(native/'bridge_waiting.py').read_bytes()
            self.assertIn(b'stockRoutes=no',bridge);self.assertIn(h.PREFLIGHT,bridge)
            self.assertNotIn(b'whitelist add',bridge.replace(b'No account login, whitelist add, port or relay.',b''))
    def test_foundation_exact_tail(self):
        raw=(ROOT/h.P/'foundation/Dockerfile.native').read_bytes();candidate=h.stock_dockerfile(raw)
        self.assertIn(b'player/stock64/prepare_stock64_image.py',candidate)
        self.assertIn(b'player/stock64/stock64_owner_entrypoint.py',candidate)
        self.assertEqual(hashlib.sha256(candidate.split(b'COPY --chown=10000:10000 source /opt/tlc/source')[0]).hexdigest(),h.FOUNDATION_PREFIX_PIN)
        with self.assertRaises(h.Refused):h.stock_dockerfile(raw+b'\n')
if __name__=='__main__':unittest.main()

"""Pure exact source/preflight tests. No Docker, network, JVM, or player."""
from pathlib import Path
import tempfile,unittest,hashlib,subprocess,os,datetime as dt
from unittest.mock import patch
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
    def test_actual_git_sole_child_path_exact_and_old_paths_refused(self):
        # Actual new local synthetic commit graph, not mocked git responses.
        # This regression is pure gate execution; never runs a JVM or Docker.
        self.assertEqual(h.BRANCH,dl.BRANCH)
        self.assertEqual(h.WORKFLOW,'.github/workflows/unified546-ground64-stock-owner-waiting-path-once.yml')
        self.assertEqual(h.BRANCH,'refs/heads/ci/546-unified-ground64-stock-owner-waiting-path-once-20261224')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();repo=root/'repo';repo.mkdir();lab=root/'tlc-native-waiting.fixture';lab.mkdir(mode=0o700)
            (lab/'artifact').mkdir();(lab/'active-orchestrator.py').write_bytes(b'locked synthetic')
            def git(*args):
                return subprocess.check_output(['git','-C',str(repo),'-c','user.name=TLC Test','-c','user.email=tlc-test@example.invalid',*args],stderr=subprocess.DEVNULL).decode().strip()
            git('init','-q');git('commit','--allow-empty','-qm','parent');parent=git('rev-parse','HEAD')
            env={'GITHUB_ACTIONS':'true','GITHUB_EVENT_NAME':'push','GITHUB_REPOSITORY':'Braoux/Minecraft---The-Lost-Civilization',
                'GITHUB_REPOSITORY_OWNER':'Braoux','GITHUB_ACTOR':'Braoux','GITHUB_TRIGGERING_ACTOR':'Braoux',
                'GITHUB_REF':h.BRANCH,'GITHUB_RUN_ATTEMPT':'1','RUNNER_ENVIRONMENT':'github-hosted','RUNNER_OS':'Linux',
                'GITHUB_WORKSPACE':str(repo),'RUNNER_TEMP':str(root),'PIN':parent,
                'DEADLINE_UTC':(dt.datetime.now(dt.timezone.utc)+dt.timedelta(minutes=30)).isoformat()}
            for path,good in ((h.WORKFLOW,True),('.github/workflows/unified546-eleven-stock-owner-waiting-once.yml',False),
                  ('.github/workflows/unified546-eleven-native-waiting-foundation-locale-once.yml',False)):
                git('reset','--hard',parent)
                target=repo/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_text('synthetic')
                git('add',path);git('commit','-qm','sole child')
                with patch.dict(os.environ,dict(env,GITHUB_SHA=git('rev-parse','HEAD')),clear=True),patch.object(h,'ACTIVATION',True),patch.object(h,'EGRESS_REVIEWED',True):
                    if good:h.gate(repo,lab)
                    else:
                        with self.assertRaisesRegex(h.Refused,'sole_child'):h.gate(repo,lab)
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

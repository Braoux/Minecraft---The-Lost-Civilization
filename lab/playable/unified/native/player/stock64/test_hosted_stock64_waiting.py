"""Pure exact source/preflight tests. No Docker, network, JVM, or player."""
from pathlib import Path
import tempfile,unittest,hashlib,subprocess,os,datetime as dt,io,contextlib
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
        self.assertEqual(h.WORKFLOW,'.github/workflows/unified546-ground64-stock-owner-waiting-target-trial-once.yml')
        self.assertEqual(h.BRANCH,'refs/heads/ci/546-unified-ground64-stock-owner-waiting-target-trial-once-20261224')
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
    def test_owner_image_receipt_reports_actual_subgates_without_acceptance_relaxation(self):
        import foundation_diagnostics as diag
        # The previously successful foundation parser format, exact stage order.
        raw=b'\n'.join(b'#5 1.234 TLC_FOUNDATION_STAGE '+x.encode() for x in diag.STAGES)
        raw+=b'\n#5 2.34 TLC_FOUNDATION_INSTALL_RESULT dpkg_exact_ok\n#8 1.23 TLC_NATIVE_IMAGE_PREPARED\n'
        with tempfile.TemporaryDirectory() as td:
            iid=Path(td)/'iid';iid.write_text('sha256:'+'1'*64)
            def capture(data,path=iid):
                text=io.StringIO()
                with contextlib.redirect_stdout(text):result=h.owner_image_receipt(data,path,diag)
                return result,text.getvalue()
            ok,line=capture(raw);self.assertTrue(ok);self.assertIn('phase=ready install=dpkg_exact_ok prepared=1 prepared_token=1 stages=46 expected_stages=46 iid=regular clipped=0',line)
            for data,expected in ((raw.replace(b'#8 1.23 TLC_NATIVE_IMAGE_PREPARED',b'odd-prefix TLC_NATIVE_IMAGE_PREPARED'),'prepared=0 prepared_token=1'),
                  (raw.replace(b'TLC_FOUNDATION_INSTALL_RESULT dpkg_exact_ok',b'ignored'),'install=none'),
                  (raw.replace(b'#5 1.234 TLC_FOUNDATION_STAGE ready',b'ignored'),'phase=owner_permissions'),
                  (raw+b'#8 1.23 TLC_NATIVE_IMAGE_PREPARED\n','prepared=many'),
                  (raw.replace(b'#8 1.23 TLC_NATIVE_IMAGE_PREPARED',b'[output clipped, log limit]'),'clipped=1')):
                ok,line=capture(data);self.assertFalse(ok);self.assertIn(expected,line)
            ok,line=capture(raw,Path(td)/'absent');self.assertFalse(ok);self.assertIn('iid=missing',line)
            self.assertNotIn(str(iid),line)
    def test_bounded_post_image_failure_types_and_stage(self):
        for error,kind in ((FileNotFoundError('/private/path'),'missing_file'),(PermissionError('/private/path'),'permission'),
                (subprocess.CalledProcessError(1,['private-token']),'subprocess_exit'),(KeyError('private'),'key'),
                (AttributeError('private'),'attribute'),(ImportError('private'),'import'),(RuntimeError('private'),'runtime')):
            self.assertEqual(h.failure_label(error),(kind,'unknown'))
        self.assertEqual(h.failure_label(h.Refused('owner_image_receipt')),('refused','owner_image_receipt'))
        self.assertEqual(h.failure_label(h.Refused('/private/path')),('refused','unknown'))
        self.assertEqual(h.failure_label(h.Refused('stock64_preflight')),('refused','stock64_preflight'))
        self.assertEqual(h.failure_label(h.Refused('native_refusal')),('refused','native_refusal'))
        self.assertEqual(h.failure_label(h.Refused('private_identifier')),('refused','unknown'))
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve();log=root/'bridge-smoke-private.log'
            self.assertEqual(h.runtime_log_diagnostic(root),'absent')
            log.write_bytes(b'private name token: IllegalClassLoadError details')
            self.assertEqual(h.runtime_log_diagnostic(root),'mixin_package')
            log.write_bytes(b'private name token: no fixed marker')
            self.assertEqual(h.runtime_log_diagnostic(root),'no_fixed_marker')
        with patch.object(h,'stage','gate'):
            h.step('extract_libraries');self.assertEqual(h.stage,'extract_libraries')
            with self.assertRaises(RuntimeError):h.step('/private/path')
    def test_exact_private_preflight_and_no_owner_activation(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'source';h.source_copy(ROOT,p);native=h.activate_build(p);v=native/'stock64';owner=p/h.P/'stock64'
            raw=(v/'UnifiedPlayerHost.java').read_bytes()
            self.assertIn(h.PREFLIGHT,raw);self.assertIn(b'new StockReadback(level,raw,worldId,railId,proof);',raw)
            self.assertIn(b'trialFixtureObserved&&trialCandidatesReady()',raw)
            self.assertIn(b'getDeclaredMethods()',raw)
            self.assertIn(b'HABITABLE_ROUTE_BOUND=false;', (v/'StockPlayerAccess.java').read_bytes())
            self.assertIn(b'TRAIN_PACKET_GATE_ACTIVE=false;', (native/'stock'/'TrainInteractionGate.java').read_bytes())
            for k in (b'GROUND_CONTROLS_ACTIVE',b'NATIVE_HOOK_PROVEN',b'MENU_PROVEN',b'MOTION_AND_EXIT_PROVEN'):
                self.assertIn(k+b'=false;', (v/'GroundControlAdapter.java').read_bytes())
            self.assertIn(b'ENTRY_ACTIVE=True', (owner/'stock64_owner_entrypoint.py').read_bytes())
            self.assertIn(b'ENTRY_ACTIVE=False', (p/h.P/'owner_entrypoint.py').read_bytes())
            self.assertIn(b'ENTRY_ACTIVE=False', (p/h.P/'stock_owner_entrypoint.py').read_bytes())
            h.activate_waiting(p,'sha256:'+'1'*64)
            bridge=(native/'bridge_waiting.py').read_bytes()
            self.assertIn(b'stockRoutes=yes',bridge);self.assertIn(h.PREFLIGHT,bridge);self.assertIn(b'if raw.count(',bridge);self.assertIn(b'time.sleep(.5);continue',bridge)
            compile(bridge,'private_bridge_waiting.py','exec')
            for k in (b'create',b'inspect',b'start',b'waiting_verified',b'final_stop'):self.assertIn(b'TLC_NATIVE_STOCK64_BRIDGE_STAGE '+k,bridge)
            self.assertNotIn(b'whitelist add',bridge.replace(b'No account login, whitelist add, port or relay.',b''))
    def test_foundation_exact_tail(self):
        raw=(ROOT/h.P/'foundation/Dockerfile.native').read_bytes();candidate=h.stock_dockerfile(raw)
        self.assertIn(b'player/stock64/prepare_stock64_image.py',candidate)
        self.assertIn(b'player/stock64/stock64_owner_entrypoint.py',candidate)
        self.assertEqual(hashlib.sha256(candidate.split(b'COPY --chown=10000:10000 source /opt/tlc/source')[0]).hexdigest(),h.FOUNDATION_PREFIX_PIN)
        with self.assertRaises(h.Refused):h.stock_dockerfile(raw+b'\n')
if __name__=='__main__':unittest.main()

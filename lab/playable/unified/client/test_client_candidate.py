import unittest,io,zipfile,json,hashlib,tempfile
from unittest.mock import patch
from contextlib import redirect_stdout
import run_dev
from pathlib import Path
from run_dev import repeat_fingerprints,phase_fingerprints,failure_fingerprints,private_diagnostic_log,linker_fingerprints,watch_fingerprints,screen_fingerprints,render_markers,MARK,ONBOARDING,SAFETY,PRESSURE,pressure_config_ok
from client_candidate import *
def meta():
    return {'id':VERSION,'project_id':PROJECT,'version_type':'release','version_number':VERSION_NAME,'game_versions':['1.21.1'],'loaders':['neoforge'],
            'files':[{'filename':FILENAME,'primary':True,'url':URL,'size':PUBLISHED_SIZE,'hashes':dict(PUBLISHED_HASHES)}]}
class CandidateTest(unittest.TestCase):
    def test_exact_identity(self):
        e=replacement(meta());self.assertEqual(e['path'],'mods/'+FILENAME)
        self.assertEqual(e['env'],{'client':'required','server':'unsupported'})
    def test_wrong_version_refused(self):
        for field,value in [('id','Pb3OXVqC'),('project_id','other'),('version_type','beta'),('game_versions',['1.21.4']),('loaders',['fabric']),('version_number','mc1.21.1-0.6.13-neoforge')]:
            data=meta();data[field]=value
            with self.assertRaises(ValueError):replacement(data)
    def test_untrusted_url_and_hash_refused(self):
        for field,value in [('url','https://example.test/mod.jar'),('size',10<<20),('size',PUBLISHED_SIZE+1),('hashes',{'sha1':'a'*40,'sha512':'b'*128}),('hashes',{'sha1':'a','sha512':'b'}),('primary',False)]:
            data=meta();data['files'][0][field]=value
            with self.assertRaises(ValueError):replacement(data)
    def test_pack_is_index_only_and_reproducible(self):
        server,old=profile();e=replacement(meta());index=lock(server,e)
        self.assertEqual(len(index['files']),10)
        self.assertNotIn(old,index['files']);self.assertEqual(pack_bytes(index),pack_bytes(index))
        with zipfile.ZipFile(io.BytesIO(pack_bytes(index))) as z:
            self.assertEqual(z.namelist(),['modrinth.index.json']);self.assertEqual(json.loads(z.read('modrinth.index.json')),index)
    def test_explicit_bounded_display(self):
        src=(HERE/'run_dev.py').read_text()
        for marker in ('TLC_UNIFIED_CLIENT_XAUTH_READY','TLC_UNIFIED_CLIENT_XVFB_READY','TLC_UNIFIED_CLIENT_GRADLE_START','TLC_UNIFIED_CLIENT_GRADLE_DONE'):
            self.assertGreaterEqual(src.count(marker),2)
        self.assertIn('timeout 1s python3',src)
        self.assertIn('socket.AF_UNIX',src)
        self.assertIn('MIT-MAGIC-COOKIE-1',src)
        self.assertNotIn('xdpyinfo',src)
        self.assertIn('-nolisten tcp -auth',src)
        self.assertIn('timeout 10s xauth',src)
        self.assertNotIn('xvfb-run -a',src)
    def test_runtime_fingerprints_are_bounded_and_prioritized(self):
        raw=b'''[Render thread/WARN] optional ClassNotFoundException: other.sensitive.Name
[Render thread/ERROR] java.lang.NoSuchMethodError: 'void net.minecraft.client.Minecraft.foo()' /home/secret
        at foundry.veil.api.client.render.VeilRenderSystem.init(VeilRenderSystem.java:42)
[Render thread/INFO] OpenGL version string: 4.5
[Render thread/ERROR] GLFW error: private message
'''
        hits=failure_fingerprints(raw)
        self.assertIn(('ERROR','NoSuchMethodError','net.minecraft.client.Minecraft.foo'),hits)
        self.assertIn(('ERROR','NoSuchMethodError','foundry.veil.api.client.render.VeilRenderSystem.init'),hits)
        self.assertIn(('WARN','ClassNotFoundException','-'),hits)
        self.assertIn(('ERROR','glfw_error','-'),hits)
        self.assertTrue(all('secret' not in str(h) and 'sensitive' not in str(h) for h in hits))
        self.assertEqual(failure_fingerprints(b'[Render thread/INFO] OpenGL 4.5'),[])
        self.assertEqual(len(failure_fingerprints(b'[ERROR] NoSuchMethodError: net.minecraft.X\n'*100)),1)
        many=b'\n'.join(b'[ERROR] NoSuchMethodError: net.minecraft.X'+str(i).encode() for i in range(120))
        self.assertEqual(len(failure_fingerprints(many)),24)
        warning_spam=many.replace(b'[ERROR]',b'[WARN]')
        late=warning_spam+b'\n[ERROR] java.lang.UnsatisfiedLinkError: org.lwjgl.glfw.GLFW'
        self.assertEqual(failure_fingerprints(late)[0],('ERROR','UnsatisfiedLinkError','org.lwjgl.glfw.GLFW'))
    def test_native_linker_reason_and_family_are_fixed_labels(self):
        raw=b'''[Render thread/ERROR] startup issue
Caused by: java.lang.UnsatisfiedLinkError: /private/home/liblwjgl.so: libGL.so.1: cannot open shared object file
[main/WARN] java.lang.UnsatisfiedLinkError: /private/libsecretname.so: undefined symbol: private_user
[main/INFO] unrelated libopenal.so
'''
        h=linker_fingerprints(raw)
        self.assertIn(('render','ERROR','lwjgl','missing_shared_object'),h)
        self.assertIn(('render','ERROR','opengl','missing_shared_object'),h)
        self.assertIn(('main','WARN','unknown','undefined_symbol'),h)
        self.assertFalse(any('private' in str(x) or 'secret' in str(x) for x in h))
        self.assertFalse(any('openal' in x for x in h))
        self.assertEqual(linker_fingerprints(b'java.lang.UnsatisfiedLinkError: unknown'),[('unknown','UNKNOWN','unknown','unknown')])
    def test_watch_and_audio_linker_allowlist(self):
        raw=b'[Render thread/ERROR] UnsatisfiedLinkError: libflite.so.1: cannot open shared object file'
        self.assertIn(('render','ERROR','speech','missing_shared_object'),linker_fingerprints(raw))
        valid=b'TLC_CLIENT_WATCH sample=1 state=WAITING family=resource_reload screen=none'
        bad=b'TLC_CLIENT_WATCH sample=2 state=RUNNABLE family=/private/path screen=title'
        self.assertEqual(watch_fingerprints(b'\n'.join([valid,valid,bad])),[valid])
        src=(HERE/'src/main/java/fr/tlc/unified/client/ClientMenuProof.java').read_text()
        self.assertIn('bean.getThreadInfo(info.getThreadId(),24)',src)
        self.assertIn('sample<=12',src)
        self.assertIn('Thread.ofPlatform().daemon()',src)
        self.assertNotIn('printStackTrace',src)
    def test_native_first_run_onboarding_then_title(self):
        pre=[b'TLC_UNIFIED_CLIENT_NAMESPACE_LOOPBACK_ONLY',b'TLC_UNIFIED_CLIENT_XAUTH_READY',b'TLC_UNIFIED_CLIENT_XVFB_READY',b'TLC_UNIFIED_CLIENT_GRADLE_START']
        post=[MARK,b'TLC_UNIFIED_CLIENT_GRADLE_DONE']
        self.assertEqual(render_markers(b'\n'.join(pre+post)),'direct')
        self.assertEqual(render_markers(b'\n'.join(pre+[ONBOARDING]+post)),'onboarding_closed')
        for bad in (pre+[ONBOARDING],pre+[ONBOARDING,ONBOARDING]+post,pre+[MARK,ONBOARDING,post[-1]],pre+[ONBOARDING.replace(b'frames=20',b'frames=1')]+post):
            self.assertIsNone(render_markers(b'\n'.join(bad)))
        src=(HERE/'src/main/java/fr/tlc/unified/client/ClientMenuProof.java').read_text()
        self.assertIn('instanceof AccessibilityOnboardingScreen',src)
        self.assertIn('!onboardingClosed&&++onboardingFrames==20',src)
        self.assertIn('e.getScreen().onClose()',src)
        self.assertIn('mc.screen!=e.getScreen()',src)
        self.assertIn('if(++frames==40)',src)
        self.assertIn('onboardAccessibility:true',(HERE/'run_dev.py').read_text())
        self.assertEqual(watch_fingerprints(b'TLC_CLIENT_WATCH sample=1 state=RUNNABLE family=graphics screen=onboarding'),[b'TLC_CLIENT_WATCH sample=1 state=RUNNABLE family=graphics screen=onboarding'])
    def test_deep_seas_native_safety_qa_only(self):
        pre=[b'TLC_UNIFIED_CLIENT_NAMESPACE_LOOPBACK_ONLY',b'TLC_UNIFIED_CLIENT_XAUTH_READY',b'TLC_UNIFIED_CLIENT_XVFB_READY',b'TLC_UNIFIED_CLIENT_GRADLE_START']
        post=[MARK,b'TLC_UNIFIED_CLIENT_GRADLE_DONE']
        self.assertEqual(render_markers(b'\n'.join(pre+[SAFETY]+post)),'deep_seas_safety_closed')
        self.assertEqual(render_markers(b'\n'.join(pre+[ONBOARDING,SAFETY]+post)),'onboarding_and_safety_closed')
        for bad in ([SAFETY],[SAFETY,SAFETY]+post,[SAFETY,ONBOARDING]+post,[SAFETY.replace(b'checkbox_selected=1',b'checkbox_selected=0')]+post):
            self.assertIsNone(render_markers(b'\n'.join(pre+bad)))
        src=(HERE/'src/main/java/fr/tlc/unified/client/ClientMenuProof.java').read_text()
        self.assertIn('com.maxenonyme.createsubmarine.submarine.client.DeepSeasSafetyScreen',src)
        self.assertIn('create_submarine.safety.checkbox',src)
        self.assertIn('if(!option.selected())option.onPress()',src)
        self.assertIn('!safetyClosed&&++safetyFrames==20',src)
    def test_native_pressure_default_requires_exact_route_and_config(self):
        pre=[b'TLC_UNIFIED_CLIENT_NAMESPACE_LOOPBACK_ONLY',b'TLC_UNIFIED_CLIENT_XAUTH_READY',b'TLC_UNIFIED_CLIENT_XVFB_READY',b'TLC_UNIFIED_CLIENT_GRADLE_START']
        post=[MARK,b'TLC_UNIFIED_CLIENT_GRADLE_DONE']
        self.assertEqual(render_markers(b'\n'.join(pre+[SAFETY,PRESSURE]+post)),'deep_seas_safety_pressure_closed')
        self.assertEqual(render_markers(b'\n'.join(pre+[ONBOARDING,SAFETY,PRESSURE]+post)),'onboarding_safety_pressure_closed')
        for bad in ([PRESSURE]+post,[PRESSURE,SAFETY]+post,[SAFETY,PRESSURE,PRESSURE]+post,[SAFETY,PRESSURE]):
            self.assertIsNone(render_markers(b'\n'.join(pre+bad)))
        self.assertTrue(pressure_config_ok(b'[hullStrength]\n  pressureModel = "HYBRID"\n'))
        self.assertFalse(pressure_config_ok(b'pressureModel = "REALISTIC"'))
        self.assertFalse(pressure_config_ok(b'pressureModel = "HYBRID"\npressureModel = "HYBRID"'))
        src=(HERE/'src/main/java/fr/tlc/unified/client/ClientMenuProof.java').read_text()
        self.assertIn('create_submarine.pressure_choice.confirm',src)
        self.assertIn('!safetyClosed||confirm!=1',src)
    def test_exact_native_screen_and_bounded_refusal(self):
        row=b'TLC_CLIENT_SCREEN event=net.minecraft.client.gui.screens.ConfirmScreen actual=net.minecraft.client.gui.screens.ConfirmScreen overlay=none key=gui.test'
        bad=row.replace(b'gui.test',b'/private/user')
        self.assertEqual(screen_fingerprints(b'\n'.join([row,row,bad])),[row])
        unknown=row.replace(b'net.minecraft.client.gui.screens.ConfirmScreen',b'com.example.publicmod.StartScreen')
        self.assertEqual(screen_fingerprints(unknown),[unknown])
        self.assertEqual(screen_fingerprints(row.replace(b'ConfirmScreen',b'../outside')),[])
        self.assertEqual(len(screen_fingerprints(b'\n'.join(row+str(i).encode() for i in range(20)))),8)
        self.assertIsNone(render_markers(b'TLC_UNIFIED_CLIENT_REFUSED stage=stable_other_screen'))
        src=(HERE/'src/main/java/fr/tlc/unified/client/ClientMenuProof.java').read_text()
        self.assertIn('mc.getOverlay()',src)
        self.assertIn('getContents() instanceof TranslatableContents',src)
        self.assertIn('System.nanoTime()-otherSince>=45_000_000_000L',src)
        self.assertIn('screenTuples.size()<8',src)
    def test_private_diagnostic_logs_refuse_symlink_and_limit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();p=root/'latest.log';p.write_bytes(b'abc')
            self.assertEqual(private_diagnostic_log(p,3),b'abc')
            self.assertEqual(private_diagnostic_log(p,2),b'')
            q=root/'alias.log';q.symlink_to(p)
            self.assertEqual(private_diagnostic_log(q),b'')
            self.assertEqual(private_diagnostic_log(root),b'')
            self.assertEqual(private_diagnostic_log(root/'absent'),b'')
    def test_repeat_heavy_hitters_exact_and_bounded(self):
        spam=b'[Render thread/ERROR] java.lang.NoSuchMethodError: foundry.veil.Render.foo private/path\n'
        noisy=b'\n'.join(b'[WARN] ClassNotFoundException: net.minecraft.X'+str(i).encode() for i in range(500))
        raw=noisy+b'\n'+spam*125+b'[Render thread/WARN] /private/secret\n'*3
        self.assertIn((('render','ERROR','NoSuchMethodError','foundry.veil.Render.foo'),125),repeat_fingerprints(raw))
        self.assertFalse(any('secret' in str(x) or 'private' in str(x) for x in repeat_fingerprints(raw)))
        self.assertEqual(len(repeat_fingerprints(b'\n'.join((b'[ERROR] NoSuchMethodError: net.minecraft.X'+str(i).encode()+b'\n')*10 for i in range(30)))),12)
        self.assertEqual(repeat_fingerprints(b'[Render thread/INFO] unrelated\n'*200),[])
    def test_phase_witness_native_return_order(self):
        a=b'TLC_CLIENT_PHASE stage=pressure_callback_enter screen=pressure'
        b=b'TLC_CLIENT_PHASE stage=pressure_callback_return screen=title'
        self.assertEqual(phase_fingerprints(b'\n'.join([a,a,b,b.replace(b'title',b'/private')])),[a,b])
        self.assertEqual(phase_fingerprints(a+b' trailing'),[])
        src=(HERE/'src/main/java/fr/tlc/unified/client/ClientMenuProof.java').read_text()
        p=src.index('phase("pressure_callback_enter"')
        self.assertLess(p,src.index('e.getScreen().onClose()',p))
        self.assertLess(src.index('e.getScreen().onClose()',p),src.index('phase("pressure_callback_return"',p))
        self.assertLess(src.index('phase("pressure_callback_return"',p),src.index('TLC_UNIFIED_CLIENT_PRESSURE_PASS',p))
    def test_native_empty_saves_only_post_render(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();run_dev.run_root(root)
            self.assertEqual(run_dev.saves_state(root,allow_empty=False),'absent')
            saves=root/'saves';saves.mkdir()
            with self.assertRaises(RuntimeError):run_dev.saves_state(root,allow_empty=False)
            self.assertEqual(run_dev.saves_state(root,allow_empty=True),'empty')
            (saves/'.hidden').write_bytes(b'')
            with self.assertRaises(RuntimeError):run_dev.saves_state(root,allow_empty=True)
            (saves/'.hidden').unlink();(saves/'world').mkdir()
            with self.assertRaises(RuntimeError):run_dev.saves_state(root,allow_empty=True)
    def test_saves_links_files_and_aliases_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();other=root/'other';other.mkdir();saves=root/'saves'
            for target in (other,root/'missing'):
                saves.symlink_to(target,target_is_directory=True)
                with self.assertRaises(RuntimeError):run_dev.saves_state(root,allow_empty=True)
                saves.unlink()
            saves.write_bytes(b'')
            with self.assertRaises(RuntimeError):run_dev.saves_state(root,allow_empty=True)
            saves.unlink();(root/'Saves').mkdir()
            with self.assertRaises(RuntimeError):run_dev.saves_state(root,allow_empty=True)
    def test_account_server_paths_and_aliases_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            run_dev.absent_paths(root,run_dev.SERVER_PATHS);run_dev.absent_paths(root,run_dev.ACCOUNT_PATHS)
            for name in (*run_dev.SERVER_PATHS,*run_dev.ACCOUNT_PATHS,'Servers.DAT'):
                x=root/name;x.symlink_to(root/'missing')
                with self.assertRaises(RuntimeError):run_dev.absent_paths(root,run_dev.SERVER_PATHS+run_dev.ACCOUNT_PATHS)
                x.unlink()
    def test_route_observed_before_postcheck_refusal_no_final_marker(self):
        pre=[b'TLC_UNIFIED_CLIENT_NAMESPACE_LOOPBACK_ONLY',b'TLC_UNIFIED_CLIENT_XAUTH_READY',b'TLC_UNIFIED_CLIENT_XVFB_READY',b'TLC_UNIFIED_CLIENT_GRADLE_START']
        raw=b'\n'.join(pre+[MARK,b'TLC_UNIFIED_CLIENT_GRADLE_DONE'])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();sink=io.StringIO()
            with patch.object(run_dev,'verify',side_effect=ValueError('/private/path')),redirect_stdout(sink):
                route=run_dev.render_outcome(0,None,raw);self.assertEqual(route,'direct')
                with self.assertRaises(ValueError):run_dev.post_render(root,{},route,raw)
            out=sink.getvalue()
            self.assertIn('ROUTE_OBSERVED route=direct qualified=0',out)
            self.assertIn('POSTCHECK_REFUSED gate=mod_pins kind=ValueError',out)
            self.assertIn('NOT_PROVEN reason=postcheck_mod_pins exit=0',out)
            self.assertNotIn(MARK.decode(),out);self.assertNotIn('/private/path',out)
            self.assertLess(out.index('ROUTE_OBSERVED'),out.index('POSTCHECK_REFUSED'))
    def test_post_render_empty_saves_success_and_exact_pressure_refusal(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();(root/'saves').mkdir();sink=io.StringIO()
            with patch.object(run_dev,'verify') as probe,redirect_stdout(sink):
                self.assertEqual(run_dev.post_render(root,{},'direct',b''),[])
                probe.assert_called_once_with(root/'mods',{})
                with self.assertRaises(RuntimeError):run_dev.post_render(root,{},'deep_seas_safety_pressure_closed',b'')
            out=sink.getvalue()
            self.assertIn('SAVE_SCOPE state=empty entries=0',out)
            self.assertIn('POSTCHECK_REFUSED gate=pressure_config',out)
            self.assertIn('NOT_PROVEN reason=postcheck_pressure_config',out)
            self.assertNotIn(MARK.decode(),out)
    def test_abort_receipt_before_any_parse_or_diagnostic(self):
        sink=io.StringIO()
        with patch.object(run_dev,'render_markers',side_effect=MemoryError('/private/path')) as probe, redirect_stdout(sink):
            self.assertIsNone(run_dev.render_outcome(143,'log_limit',b'x'))
            probe.assert_not_called()
            self.assertIsNone(run_dev.render_outcome(0,None,b'x'))
            probe.assert_called_once()
        raw=sink.getvalue()
        self.assertIn('RENDER_OUTCOME bytes=1 reason=log_limit exit=143',raw)
        self.assertIn('NOT_PROVEN reason=log_limit exit=143',raw)
        self.assertIn('DIAGNOSTIC_REFUSED part=route kind=MemoryError',raw)
        self.assertNotIn('/private/path',raw)
    def test_diagnostics_sections_survive_repeat_failure(self):
        sink=io.StringIO()
        raw=b'[Render thread/ERROR] NoSuchMethodError: foundry.veil.Render.foo\n'
        with patch.object(run_dev,'repeat_fingerprints',side_effect=ValueError('/private/path')),redirect_stdout(sink):
            run_dev.diagnostics(raw)
        out=sink.getvalue()
        self.assertIn('DIAGNOSTIC_START bytes=',out)
        self.assertIn('OBSERVATION bytes=',out)
        self.assertIn('kind=NoSuchMethodError symbol=foundry.veil.Render.foo',out)
        self.assertIn('DIAGNOSTIC_REFUSED part=repeat_console kind=ValueError',out)
        self.assertNotIn('/private/path',out)
    def test_capture_limit_line_flood_and_oversized_markers(self):
        cap=(24<<20)+1
        flood=b'x\n'*(cap//2)
        pre=[b'TLC_UNIFIED_CLIENT_NAMESPACE_LOOPBACK_ONLY',b'TLC_UNIFIED_CLIENT_XAUTH_READY',b'TLC_UNIFIED_CLIENT_XVFB_READY',b'TLC_UNIFIED_CLIENT_GRADLE_START']
        post=[MARK,b'TLC_UNIFIED_CLIENT_GRADLE_DONE']
        self.assertEqual(render_markers(flood+b'\n'.join(pre+[SAFETY,PRESSURE]+post)),'deep_seas_safety_pressure_closed')
        self.assertIsNone(render_markers(MARK+b'x'*cap))
        self.assertIsNone(render_markers((MARK+b'\n')*10))
        self.assertEqual(list(run_dev.diagnostic_lines(b'x'*cap+b'\nvalid')), [b'valid'])
        self.assertEqual(list(run_dev.diagnostic_lines(flood)),[])
if __name__=='__main__':unittest.main()


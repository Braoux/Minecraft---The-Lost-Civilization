"""Offline evidence snapshot consistency only; no runtime claim."""
import json,re,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(n):return json.loads((HERE/n).read_text())
class EvidenceTest(unittest.TestCase):
    def test_exact_station_coverage(self):
        plan=read('plan.json');data=read('evidence.json')
        ids=[s['id'] for s in data['stations']]
        self.assertEqual(ids,[s['id'] for s in plan['stations']])
        self.assertEqual(len(ids),len(set(ids)))
        self.assertEqual(len(ids),19)
    def test_native_scope_not_player_ready(self):
        data=read('evidence.json')
        self.assertEqual(data['scope'],'unified-lab-closed-evidence-not-release')
        self.assertTrue(all(v is False for v in data['release'].values()))
        self.assertEqual(data['server']['players'],0)
        self.assertEqual(data['server']['jars'],9)
        self.assertEqual(data['server']['loaded_mod_ids'],10)
        self.assertEqual(data['server']['space_dimensions'],11)
        self.assertRegex(data['server']['source'],r'^[a-f0-9]{40}$')
        self.assertRegex(data['client']['index_sha256'],r'^[a-f0-9]{64}$')
        self.assertFalse(data['client']['account']);self.assertFalse(data['client']['connection'])
    def test_previous_client_failures_preserved(self):
        c=read('evidence.json')['client']
        self.assertEqual(c['initial_attempt']['run'],51540153283)
        self.assertEqual(c['initial_attempt']['render_exit'],-9)
        self.assertEqual(c['initial_attempt']['diagnostic_run'],51542266879)
        old=c['previous_log_limit']
        self.assertEqual(old['run'],51570742112)
        self.assertEqual(old['exit'],143)
        self.assertEqual(old['render_seconds'],38)
        self.assertEqual(old['log_bytes'],24*(1<<20)+1)
        self.assertEqual(old['result'],'log_limit_refusal')
        self.assertIsNone(old['screen'])
        self.assertFalse(old['pressure_selection_proven'])
        self.assertEqual(old['title_frames'],0)
        self.assertEqual(c['previous_pressure_screen']['run'],51569620918)
        self.assertTrue(c['previous_pressure_screen']['safety_checkbox_callback_proven'])
        self.assertFalse(c['previous_pressure_screen']['pressure_selection_proven'])
        self.assertEqual(set(old['categories']),{'linkage','dependency','graphics'})
        self.assertEqual({f['kind'] for f in old['fingerprints']},{'ModLoadingException','UnsatisfiedLinkError','ClassNotFoundException'})
        self.assertIn('render_thread',old['phases'])
        self.assertFalse(c['linker_reason_resolved'])
        self.assertIn('missing_shared_object',{r['reason'] for r in c['linker_diagnostic']})
        self.assertEqual({f['kind'] for f in c['fingerprints']},{'UnsatisfiedLinkError','ClassNotFoundException'})
        self.assertEqual(c['previous_capture_refusal']['run'],51578712906)
        self.assertFalse(c['previous_capture_refusal']['exact_cause_proven'])
        self.assertEqual(c['previous_post_render_refusal'],{
            'run':51580428051,'exit':0,'log_bytes':139767,'result':'generic_post_render_refusal',
            'postcheck_gate':None,'qualified':False,'exact_cause_proven':False})
    def test_exact_native_menu_not_player_release(self):
        data=read('evidence.json');c=data['client']
        self.assertEqual(c['status'],'exact_dev_menu_native_proven')
        self.assertEqual(c['run'],c['latest_render_run'])
        self.assertEqual(c['run'],51582181085)
        self.assertEqual(c['job'],159426704510)
        self.assertEqual(c['source'],'cc3e38c71d5398186cb12a6a096ee4657f96899e')
        self.assertEqual(c['index_sha256'],'19878fdb3cc71b81566270623810df06f2c5167d7cf7c0ac7fbbfb51e8cdc588')
        self.assertEqual(c['latest_render_seconds'],34)
        self.assertEqual(c['latest_render_exit'],0)
        self.assertEqual(c['latest_render_log_bytes'],136515)
        self.assertEqual(c['latest_render_result'],'native_dev_menu_pass')
        self.assertEqual(c['latest_render_screen'],'title')
        self.assertEqual(c['latest_render_route'],'deep_seas_safety_pressure_closed')
        self.assertEqual(c['latest_render_title_frames'],40)
        self.assertEqual(c['latest_render_phases'],[
          {'stage':'first_render','screen':'safety'},{'stage':'safety_observed','screen':'safety'},
          {'stage':'safety_callback_enter','screen':'safety'},{'stage':'safety_callback_return','screen':'pressure'},
          {'stage':'pressure_observed','screen':'pressure'},{'stage':'pressure_widget_verified','screen':'pressure'},
          {'stage':'pressure_callback_enter','screen':'pressure'},{'stage':'pressure_callback_return','screen':'title'}])
        self.assertEqual(c['postchecks_passed'],['run_root','mod_pins','server_paths','account_paths','saves','pressure_config','phase_evidence'])
        self.assertEqual(c['save_scope'],{'state':'empty','entries':0})
        self.assertEqual(c['safety_screen_frames'],20)
        self.assertEqual(c['pressure_screen_frames'],20)
        self.assertEqual(c['pressure_config'],{'model':'HYBRID','synthetic':True})
        self.assertEqual(c['official_artifact_jars'],10);self.assertEqual(c['loaded_mod_ids_marker'],11)
        for k in ('safety_qa_only','pressure_qa_only','pressure_selection_proven','title_proven','clean_exit','native_dev_menu_proven'):self.assertTrue(c[k])
        for k in ('onboarding_observed','world','connection','account','gpu_qualified','player_release','windows_prism_test','authenticated_player_test'):self.assertFalse(c[k])
        self.assertTrue(all(v is False for v in data['release'].values()))
    def test_states_distinct(self):
        data=read('evidence.json');states={s['id']:s for s in data['stations']}
        self.assertEqual(data['server']['entity_chunks'],162)
        self.assertEqual(data['server']['files'],149)
        for s in states.values():
            self.assertIn(s['state'],('native_mechanical','native_stock','native_fixture','candidate','reserved'))
            self.assertTrue(s['proof'])
            if s['state'].startswith('native_'):
                self.assertEqual(s['run'],data['server']['run'])
        self.assertEqual({i for i,s in states.items() if s['state']=='native_mechanical'},{'create','rail'})
        self.assertEqual({i for i,s in states.items() if s['state']=='native_stock'},{'civilair','space','train','crew120','ground','naval'})
        self.assertEqual({i for i,s in states.items() if s['state']=='native_fixture'},{'camp','discovery'})
if __name__=='__main__':unittest.main()

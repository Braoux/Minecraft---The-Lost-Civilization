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
    def test_latest_client_failure_is_not_readiness(self):
        c=read('evidence.json')['client']
        self.assertEqual(c['latest_render_run'],51570742112)
        self.assertEqual(c['latest_render_exit'],143)
        self.assertEqual(c['latest_render_seconds'],38)
        self.assertEqual(c['latest_render_log_bytes'],24*(1<<20)+1)
        self.assertEqual(c['latest_render_result'],'log_limit_refusal')
        self.assertIsNone(c['latest_render_screen'])
        self.assertFalse(c['pressure_selection_proven'])
        self.assertEqual(c['latest_render_title_frames'],0)
        self.assertEqual(c['previous_pressure_screen']['run'],51569620918)
        self.assertTrue(c['previous_pressure_screen']['safety_checkbox_callback_proven'])
        self.assertFalse(c['previous_pressure_screen']['pressure_selection_proven'])
        self.assertEqual(set(c['latest_render_categories']),{'linkage','dependency','graphics'})
        self.assertEqual({f['kind'] for f in c['latest_render_fingerprints']},{'ModLoadingException','UnsatisfiedLinkError','ClassNotFoundException'})
        self.assertFalse(c['onboarding_observed'])
        self.assertIn('render_thread',c['latest_render_phases'])
        self.assertFalse(c['title_proven'])
        self.assertFalse(c['linker_reason_resolved'])
        self.assertIn('missing_shared_object',{r['reason'] for r in c['linker_diagnostic']})
        self.assertEqual({f['kind'] for f in c['fingerprints']},{'UnsatisfiedLinkError','ClassNotFoundException'})
        self.assertEqual(c['status'],'exact_candidate_client_unproven')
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

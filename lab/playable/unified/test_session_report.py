import json,tempfile,unittest
from pathlib import Path
from session_report import aggregate,read_journal,write_report,station_ids

START={'event':'session_start','session':'11111111-1111-4111-8111-111111111111','world':'22222222-2222-4222-8222-222222222222','profile_sha256':'a'*64,'utc':'2026-12-24T10:00:00Z'}
END={'event':'session_end','utc':'2026-12-24T10:01:00Z','reason':'completed'}
def result(station='create',source='player_feedback',outcome='pass',check='controls'):
    return {'event':'station_result','utc':'2026-12-24T10:00:30Z','station':station,'source':source,'check':check,'outcome':outcome}
class SessionReportTest(unittest.TestCase):
    def test_all_stations_separate_evidence(self):
        r=aggregate([START,result(),result(source='server_observation',outcome='fail'),END])
        self.assertEqual([x['station'] for x in r['stations']],station_ids())
        self.assertEqual(len(r['stations']),19)
        self.assertEqual(r['stations'][0]['player_feedback']['status'],'observed_pass')
        self.assertEqual(r['stations'][0]['server_observation']['status'],'failed')
        self.assertEqual(r['stations'][1]['player_feedback']['status'],'not_tested')
        self.assertEqual(r['duration_seconds'],60);self.assertTrue(r['complete']);self.assertFalse(r['release_ready'])
    def test_interruption_and_retries(self):
        r=aggregate([START,result(outcome='fail'),result(outcome='pass')])
        self.assertFalse(r['complete']);self.assertIsNone(r['ended_utc']);self.assertEqual(r['end_reason'],'interrupted')
        self.assertEqual(len(r['stations'][0]['player_feedback']['checks']['controls']),2)
    def test_refusals(self):
        for event in (result(station='unknown'),result(source='trusted'),result(outcome='qualified'),result(check='/private/path'),
                      dict(result(),nickname='Alice'),dict(result(),utc='2026-12-24T09:00:00Z')):
            with self.assertRaises((ValueError,TypeError)):aggregate([START,event,END])
        with self.assertRaises(ValueError):aggregate([START,END,result()])
        with self.assertRaises(ValueError):aggregate([dict(START,profile_sha256='wrong')])
    def test_exclusive_single_json_file(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);journal=root/'events.ndjson';out=root/'session-report.json'
            journal.write_text('\n'.join(json.dumps(e) for e in [START,result(),END]))
            report=aggregate(read_journal(journal));write_report(out,report)
            self.assertEqual(json.loads(out.read_text()),report)
            with self.assertRaises(FileExistsError):write_report(out,report)
            self.assertEqual(set(root.iterdir()),{journal,out})
            journal.write_text('{"event":"one","event":"two"}')
            with self.assertRaises(ValueError):read_journal(journal)
if __name__=='__main__':unittest.main()

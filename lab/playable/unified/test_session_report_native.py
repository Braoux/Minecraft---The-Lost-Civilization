"""Compile the exact Java21 sink and exercise real local files, never a game run."""
import json,os,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
from session_report import aggregate,read_journal,NATIVE_KIND,station_ids

HERE=Path(__file__).resolve().parent
SID='11111111-1111-4111-8111-111111111111'
START={'event':'session_start','journal_kind':NATIVE_KIND,'session':SID,'world':'22222222-2222-4222-8222-222222222222','profile_sha256':'a'*64,'utc':'2026-12-24T10:00:00Z'}
RESULT={'event':'station_result','utc':'2026-12-24T10:00:01Z','station':'create','source':'server_observation','check':'enter','outcome':'pass'}
END={'event':'session_end','utc':'2026-12-24T10:00:02Z','reason':'server_stop'}

class NativeSessionReportTest(unittest.TestCase):
    def test_strict_native_vocabulary(self):
        for header in (dict(START,journal_kind='runtime_proven'),dict(START,session=START['world']),dict(START,world='00000000-0000-0000-0000-000000000000')):
            with self.assertRaises((ValueError,TypeError)):aggregate([header])
        for result in (dict(RESULT,source='player_feedback'),dict(RESULT,station='weather'),dict(RESULT,check='commands'),
                       dict(RESULT,outcome='skipped'),dict(RESULT,nickname='Alice'),dict(RESULT,x=2),dict(RESULT,text='chat')):
            with self.assertRaises((ValueError,TypeError)):aggregate([START,result,END])
        for reason in ('completed','user_stop'):
            with self.assertRaises((ValueError,TypeError)):aggregate([START,dict(END,reason=reason)])
        report=aggregate([START,RESULT,END])
        self.assertEqual(report['journal_kind'],NATIVE_KIND)
        self.assertFalse(report['release_ready'])
        self.assertEqual(report['scope'],'supplied_session_observations_not_release_qualification')

    def test_java21_real_journal_cli(self):
        home=os.environ.get('JAVA_HOME_21_X64')
        java=str(Path(home)/'bin/java') if home else shutil.which('java')
        self.assertIsNotNone(java,'Java21 with jdk.compiler is required')
        version=subprocess.run([java,'-version'],capture_output=True,check=True,timeout=10)
        self.assertIn(b'version "21.',version.stderr)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();classes=root/'classes';classes.mkdir()
            subprocess.run([java,'-m','jdk.compiler/com.sun.tools.javac.Main','-source','21','-target','21','-d',str(classes),
                  str(HERE/'native/SessionJournal.java'),str(HERE/'native/SessionJournalTest.java')],check=True,timeout=45)
            subprocess.run([java,'-cp',str(classes),'fr.tlc.unified.SessionJournalTest',str(root)],check=True,timeout=90)
            def journal(name):return root/name/f'session-{SID}'/'events.ndjson'
            events=read_journal(journal('good'))
            self.assertEqual(len(events),6)
            self.assertEqual(set(events[0]),set(START));self.assertEqual(events[0]['journal_kind'],NATIVE_KIND)
            self.assertTrue(all(set(e)==set(RESULT) for e in events[1:-1]))
            self.assertEqual(events[-1]['reason'],'server_stop')
            out=root/'session-report.json'
            cli=[sys.executable,'-B',str(HERE/'session_report.py'),'--journal',str(journal('good')),'--out',str(out)]
            subprocess.run(cli,check=True,timeout=10)
            report=json.loads(out.read_text())
            self.assertEqual(report,aggregate(events));self.assertTrue(report['complete']);self.assertFalse(report['release_ready'])
            self.assertEqual([r['station'] for r in report['stations']],station_ids())
            rows={r['station']:r for r in report['stations']}
            self.assertEqual([r['outcome'] for r in rows['create']['server_observation']['checks']['reset']],['blocked','pass'])
            self.assertEqual(rows['rail']['server_observation']['status'],'failed')
            self.assertTrue(all(r['player_feedback']['status']=='not_tested' for r in rows.values()))
            self.assertTrue(all(r['server_observation']['status']=='not_tested' for key,r in rows.items() if key not in ('create','rail')))
            original=out.read_bytes()
            self.assertEqual(subprocess.run(cli,capture_output=True,timeout=10).returncode,2)
            self.assertEqual(out.read_bytes(),original)
            incomplete=aggregate(read_journal(journal('interrupted')))
            self.assertFalse(incomplete['complete']);self.assertEqual(incomplete['end_reason'],'interrupted')
            capped=read_journal(journal('cap'));self.assertEqual(len(capped),4096)
            self.assertEqual(capped[-1]['reason'],'error')
            self.assertEqual(len(aggregate(capped)['stations'][0]['server_observation']['checks']['enter']),4094)
            self.assertEqual(len(read_journal(journal('changed').with_name('old.ndjson'))),1)
            self.assertEqual(len(read_journal(journal('linked'))),1)

if __name__=='__main__':unittest.main()

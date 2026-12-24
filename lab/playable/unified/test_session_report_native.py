"""Compile the exact Java21 sink and exercise real local files, never a game run."""
import hashlib,json,os,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
from session_report import aggregate,read_journal,NATIVE_KIND,NATIVE_CHECKS,STOCK_TRANSIT_IDS,station_ids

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

    def test_legacy_and_previous_native_receipt_fingerprints(self):
        # Canonical JSON digest captured from exact parent 8cb0d1c. No shape
        # or meaning changes for previously accepted events (sample fixtures).
        def digest(events):
            raw=json.dumps(aggregate(events),sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
            return hashlib.sha256(raw).hexdigest()
        self.assertEqual(digest([START,RESULT,END]),'9f1f29d427a355b66c835a7c3e41a42892a296c749d7824a35a2fc02db062d25')
        legacy=dict(START);legacy.pop('journal_kind')
        self.assertEqual(digest([legacy,dict(RESULT,source='player_feedback',check='controls'),END]),
                         '64576f3fe50584341e3304474bbd9ca1610bdd535059a3066739ed65a3cee519')

    def test_extended_vocabulary_routes_only(self):
        self.assertEqual(STOCK_TRANSIT_IDS,('ground','train','crew120','naval','sub415','civilair','space','discovery','camp'))
        self.assertEqual(set(NATIVE_CHECKS),{'create','rail',*STOCK_TRANSIT_IDS})
        self.assertEqual(NATIVE_CHECKS['create'],{'enter','return','reset'})
        self.assertEqual(NATIVE_CHECKS['rail'],{'enter','return','reset'})
        self.assertTrue(set(STOCK_TRANSIT_IDS)<=set(station_ids()))
        events=[START]
        for station in STOCK_TRANSIT_IDS:
            self.assertEqual(NATIVE_CHECKS[station],{'enter','return'})
            for check in ('enter','return'):
                for outcome in ('pass','fail','blocked'):events.append(dict(RESULT,station=station,check=check,outcome=outcome))
            for bad in ('reset','pilot','flight','drive','dive','controls','vehicle','save','feedback'):
                with self.assertRaises((ValueError,TypeError)):aggregate([START,dict(RESULT,station=station,check=bad),END])
            for bad in (dict(RESULT,station=station,source='player_feedback'),dict(RESULT,station=station,outcome='skipped'),
                        dict(RESULT,station=station,player='PRIVATE'),dict(RESULT,station=station,position='PRIVATE')):
                with self.assertRaises((ValueError,TypeError)):aggregate([START,bad,END])
        for station in set(station_ids())-set(NATIVE_CHECKS)|{'space_surface','unknown'}:
            with self.assertRaises((ValueError,TypeError)):aggregate([START,dict(RESULT,station=station),END])
        result=aggregate(events+[END])
        self.assertEqual(result['schema'],1);self.assertEqual(result['journal_kind'],NATIVE_KIND)
        self.assertTrue(result['complete']);self.assertFalse(result['release_ready'])
        rows={r['station']:r for r in result['stations']}
        for station in STOCK_TRANSIT_IDS:
            observed=rows[station]['server_observation']
            self.assertEqual(observed['status'],'blocked');self.assertEqual(set(observed['checks']),{'enter','return'})
            for attempts in observed['checks'].values():self.assertEqual([x['outcome'] for x in attempts],['pass','fail','blocked'])
        self.assertTrue(all(r['player_feedback']['status']=='not_tested' for r in rows.values()))
        self.assertTrue(all(r['server_observation']['status']=='not_tested' for key,r in rows.items() if key not in STOCK_TRANSIT_IDS))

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
            extended_events=read_journal(journal('extended'))
            self.assertEqual(len(extended_events),20)
            extended=aggregate(extended_events)
            self.assertEqual(set(extended),set(report));self.assertTrue(extended['complete']);self.assertFalse(extended['release_ready'])
            ex_rows={r['station']:r for r in extended['stations']}
            for station in STOCK_TRANSIT_IDS:
                observed=ex_rows[station]['server_observation']
                self.assertEqual(set(observed['checks']),{'enter','return'})
                self.assertEqual(observed['checks']['enter'][0]['outcome'],'pass')
                self.assertEqual(observed['checks']['return'][0]['outcome'],'blocked')
                self.assertEqual(observed['status'],'blocked')
            self.assertTrue(all(r['player_feedback']['status']=='not_tested' for r in ex_rows.values()))
            self.assertTrue(all(r['server_observation']['status']=='not_tested' for key,r in ex_rows.items() if key not in STOCK_TRANSIT_IDS))
            stock_partial=aggregate(read_journal(journal('stock-interrupted')))
            self.assertFalse(stock_partial['complete']);self.assertEqual(stock_partial['end_reason'],'interrupted')
            self.assertFalse(stock_partial['release_ready'])
            partial_rows={r['station']:r for r in stock_partial['stations']}
            self.assertEqual(partial_rows['sub415']['server_observation']['checks']['enter'][0]['outcome'],'pass')
            self.assertEqual(partial_rows['space']['server_observation']['checks']['return'][0]['outcome'],'fail')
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

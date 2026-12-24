import json,tempfile,unittest,uuid
from pathlib import Path
import finalize_session as s
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve(); self.r=self.root/'reports';self.r.mkdir();self.o=self.root/'out';self.o.mkdir()
        self.session=str(uuid.uuid4());self.world=str(uuid.uuid4());self.profile='1'*64
        self.d=self.r/('session-'+self.session);self.d.mkdir();self.p=self.d/'events.ndjson'
    def rows(self):
        return [{'event':'session_start','journal_kind':'unified_native_player_host','session':self.session,'world':self.world,'profile_sha256':self.profile,'utc':'2026-12-24T12:00:00Z'},{'event':'station_result','utc':'2026-12-24T12:00:01Z','station':'create','source':'server_observation','check':'enter','outcome':'pass'},{'event':'session_end','utc':'2026-12-24T12:00:02Z','reason':'server_stop'}]
    def write(self,rows):self.p.write_text(''.join(json.dumps(x)+'\n' for x in rows))
    def get(self):
        p,scope=s.finalize(self.r,self.o,self.session,self.world,self.profile)
        return p,json.loads(p.read_bytes())
    def test_native(self):
        self.write(self.rows());p,out=self.get();self.assertTrue(out['complete']);self.assertFalse(out['release_ready']);self.assertNotIn('clean_save',out);self.assertEqual(out['journal_kind'],'unified_native_player_host')
        with self.assertRaises(FileExistsError):self.get()
        self.assertTrue(p.exists())
    def test_missing(self):
        _,out=self.get();self.assertEqual(out['end_reason'],'journal_missing');self.assertEqual(out['scope'],'native_session_report_unavailable');self.assertFalse(out['complete']);self.assertEqual(len(out['stations']),19)
    def test_binding_mismatch(self):
        rows=self.rows();rows[0]['world']=str(uuid.uuid4());self.write(rows);_,out=self.get();self.assertEqual(out['end_reason'],'journal_invalid');self.assertNotIn('journal_kind',out)
    def test_symlink(self):
        other=self.root/'alien';other.write_text('PRIVATE');self.p.symlink_to(other);_,out=self.get();self.assertEqual(out['end_reason'],'journal_invalid');self.assertNotIn('PRIVATE',json.dumps(out))
    def test_duplicate_invalid(self):
        self.p.write_text('{"event":"x","event":"y"}\n');_,out=self.get();self.assertEqual(out['end_reason'],'journal_invalid')
    def test_interrupted(self):
        self.write(self.rows()[:-1]);_,out=self.get();self.assertEqual(out['end_reason'],'interrupted');self.assertFalse(out['complete'])
    def test_stock_route_receipt_schema_and_scope(self):
        rows=self.rows();route=[]
        ids=s.report.STOCK_TRANSIT_IDS
        for station in ids:
            route.extend(dict(rows[1],station=station,check=check,outcome=outcome)
                         for check,outcome in [('enter','pass'),('return','blocked')])
        self.write([rows[0],*route,rows[-1]])
        path,out=self.get();self.assertEqual(path.name,'tlc-session-'+self.session+'.json')
        self.assertEqual(out['schema'],1);self.assertTrue(out['complete']);self.assertFalse(out['release_ready'])
        self.assertEqual(out['scope'],'supplied_session_observations_not_release_qualification')
        self.assertEqual(out['journal_kind'],'unified_native_player_host');self.assertNotIn('clean_save',out)
        by_id={r['station']:r for r in out['stations']}
        for station in ids:
            checks=by_id[station]['server_observation']['checks']
            self.assertEqual(set(checks),{'enter','return'})
            self.assertEqual(checks['enter'][0]['outcome'],'pass')
            self.assertEqual(checks['return'][0]['outcome'],'blocked')
        self.assertTrue(all(r['player_feedback']['status']=='not_tested' for r in by_id.values()))
        self.assertTrue(all(r['server_observation']['status']=='not_tested' for k,r in by_id.items() if k not in ids))
        self.assertEqual(len(by_id),19)
        with self.assertRaises(FileExistsError):self.get()
    def test_stock_invalid_pilot_refuses_without_leak(self):
        rows=self.rows();rows[1]=dict(rows[1],station='sub415',check='pilot',nickname='PRIVATE')
        self.write(rows);_,out=self.get()
        self.assertEqual(out['end_reason'],'journal_invalid');self.assertFalse(out['complete']);self.assertFalse(out['release_ready'])
        self.assertNotIn('PRIVATE',json.dumps(out));self.assertNotIn('journal_kind',out)
        self.assertTrue(all(r['server_observation']['status']=='not_tested' for r in out['stations']))
    def test_stock_interrupted_preserves_only_observed_route(self):
        rows=self.rows();self.write([rows[0],dict(rows[1],station='space',check='enter')])
        _,out=self.get();self.assertEqual(out['end_reason'],'interrupted');self.assertFalse(out['complete']);self.assertFalse(out['release_ready'])
        space=next(r for r in out['stations'] if r['station']=='space')
        self.assertEqual(set(space['server_observation']['checks']),{'enter'})
        self.assertEqual(space['player_feedback']['status'],'not_tested')
if __name__=='__main__':unittest.main()

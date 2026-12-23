import hashlib,tempfile,unittest,uuid
from pathlib import Path
import reset_contract as r
class Reset(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name).resolve()
  old=self.root/'old';ctl=self.root/'ctl';new=self.root/'new'
  for d in (old,ctl,new):d.mkdir()
  (old/'sentinel').write_bytes(b'old preserved')
  body=str(uuid.UUID(int=42));sha='a'*64
  common=f'schema=1\narchive_sha256={sha}\nuuid={body}\n'.encode()
  stop=common+b'clean_stop=1\nowned_group_absent=1\n'
  (ctl/'reset.request').write_bytes(common);(ctl/'clean-stop.txt').write_bytes(stop)
  self.args=dict(old_world=old,control=ctl,new_root=new,new_id='x'*16,archive_sha=sha,body_uuid=body,request_sha=hashlib.sha256(common).hexdigest(),stop_sha=hashlib.sha256(stop).hexdigest())
 def tearDown(self):self.t.cleanup()
 def test_plan_no_mutation(self):
  q=r.plan_reset(**self.args);self.assertFalse(q['new_world'].exists())
  self.assertEqual((q['old_world']/'sentinel').read_bytes(),b'old preserved')
 def test_missing_stop(self):
  (self.args['control']/'clean-stop.txt').unlink()
  with self.assertRaises(ValueError):r.plan_reset(**self.args)
 def test_occupied_destination(self):
  (self.args['new_root']/('ground-'+self.args['new_id'])).mkdir()
  with self.assertRaises(ValueError):r.plan_reset(**self.args)
 def test_overlapping(self):
  self.args['new_root']=self.args['old_world']
  with self.assertRaises(ValueError):r.plan_reset(**self.args)
 def test_activation_refused(self):
  with self.assertRaises(ValueError):r.materialize_reset(**self.args)
if __name__=='__main__':unittest.main()

"""Synthetic format/roster gates; real scan and cold proof separate."""
import unittest,uuid
import export_joint_seed as x
import sable_roster4 as r
import verify_joint_export as v
class Scope(unittest.TestCase):
 def test_new_finite_regions(self):
  for n in ('sublevels/r.9.0.slvlr','sublevels/r.9.-1.slvlr','sublevels/r.9.0.0.slvls'):self.assertIn(x.family(n,False),('slvlr','slvls'))
  self.assertEqual(x.family('sublevels/r.9.0.r',True),'dir')
  for n in ('sublevels/r.10.0.slvlr','sublevels/r.9.2.slvlr','sublevels/r.9.0.1024.slvls','DIM1/sublevels/r.9.0.slvlr','playerdata/secret.dat','../world/level.dat'):
   with self.assertRaises((ValueError,x.e.Refused)):x.family(n,False)
 def test_marker_roster(self):
  ids=[str(uuid.UUID(int=i+1)).encode() for i in range(4)];data={n:ids[i]+b'\n'+str(i).encode()+b'\n' for i,n in enumerate(r.BODY_MARKERS[:3])};data[r.BODY_MARKERS[3]]=ids[3]+b' 3 91\n';self.assertEqual(len(r.marker_roster(data)),4)
  for bad in (ids[3]+b' 2 91\n',ids[2]+b' 3 91\n',ids[3]+b' 16384 91\n',ids[3]+b' 3 90\n',ids[3]+b' 03 91\n'):
   with self.assertRaises(r.Refused):r.marker_roster(dict(data,**{r.BODY_MARKERS[3]:bad}))
class ProvenanceContract(unittest.TestCase):
 def test_entire_manifest_and_report(self):
  proof={k:'a'*64 for k in ('host_sha256','adapter_sha256','runner_sha256','parser_sha256','plan_sha256')};manifest=v.expected_manifest(proof,{'data','playerdata'},{'world/level.dat':{'bytes':1,'sha256':'b'*64}},{'page':{}})
  report=v.expected_report('c'*64,123,'d'*64,1,1)
  for good in (manifest,report):
   v.exact_json(x.json_bytes(good),good,'contract')
   for key in good:
    bad=dict(good);bad[key]=None
    with self.assertRaises(ValueError):v.exact_json(x.json_bytes(bad),good,'mutated')
    bad=dict(good);bad.pop(key)
    with self.assertRaises(ValueError):v.exact_json(x.json_bytes(bad),good,'missing')
   with self.assertRaises(ValueError):v.exact_json(x.json_bytes(dict(good,extra=True)),good,'extra')
if __name__=='__main__':unittest.main()

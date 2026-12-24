"""Synthetic parser/static runner contracts; native runtime not invoked."""
import hashlib,os,pathlib,tempfile,unittest
import parse_adastra_habitat as p
import run_adastra_habitat as r
HERE=pathlib.Path(__file__).parent
class T(unittest.TestCase):
 def log(self,mode='seed',last=None):
  return ('\n'.join([p.N,'[15:42:00] [Server thread/INFO]: '+p.P+f'SCOPE mode={mode} players=0',last or (p.SEED if mode=='seed' else p.COLD),'[Server thread/INFO]: Stopping server','[Server thread/INFO]: All dimensions are saved'])+'\n').encode()
 def test_valid(self):
  for mode in ('seed','cold'):self.assertTrue(p.parse(self.log(mode),0,mode)[0])
 def test_refused(self):
  raw=self.log();cases=[raw.replace(b'sas_isolated=1',b'sas_isolated=0'),raw.replace(b'players=0',b'players=1'),raw.replace(b'All dimensions are saved',b'not saved'),raw+b'joined the game\n',raw.replace(b'SCOPE',b'UNKNOWN'),raw+b'\xff',raw+p.SEED.encode()]
  for data in cases:self.assertFalse(p.parse(data,0,'seed')[0])
  self.assertFalse(p.parse(raw,1,'seed')[0]);self.assertFalse(p.parse(raw,0,'cold')[0]);self.assertFalse(p.parse(self.log(last=p.P+'REFUSED stage=oxygen'),0,'seed')[0])
 def test_private_diagnostic(self):
  x=b'InvalidInjectionException /private/secret\n'+p.N.encode();self.assertEqual(p.diagnostic(x,1),'phase=namespace signature=mixin_target');self.assertNotIn('secret',p.diagnostic(x,1));self.assertEqual(p.diagnostic(b'x'*(p.MAX_LOG+1),1),'phase=unknown signature=log_limit')
 def test_marker(self):
  yes=b'0 1000 2000 31 200 1200 2300 31\n';self.assertTrue(r.proof_marker(yes))
  for v in (yes.replace(b'1000',b'0'),yes[:-1],yes+b'\n',yes.replace(b'31',b'32'),yes.replace(b'2000',b'-1')):self.assertFalse(r.proof_marker(v))
 def test_exact_activation(self):
  raw=(HERE/'AdAstraHabitatProof.java').read_bytes();self.assertEqual(hashlib.sha256(r.activate(raw)).hexdigest(),r.ACTIVE)
  with self.assertRaises(RuntimeError):r.activate(raw+b'\n')
 def test_scope_and_material(self):
  self.assertEqual(r.WORLD,'tlc-adastra-habitat');self.assertEqual(r.BRANCH,'refs/heads/ci/558-adastra-habitat-v2-once-20261224');self.assertEqual(len(r.CLASS_NAMES),2)
  self.assertEqual(set(r.profile()),set(r.STOCK));self.assertEqual(len(r.STOCK),4);self.assertEqual(len(r.NESTED),3);self.assertEqual(len(r.RANGE_LIBS),5);self.assertIn('duplicate_endpoint_refused=1 singleton_exact=1',r.RANGE_PASS)
  self.assertTrue(all(hashlib.sha256(path.read_bytes()).hexdigest()==digest for path,digest in r.PINS.items()))
  for token in ('--no-new-privs','--bounding-set=-all','env -i','ip -o -4 route show default','ip -o -6 route show default','-Dtlc.adastra.habitat.armed=true'):self.assertIn(token,r.NS)
  for x in ('r.CORE','ASTRO_URL','ponder_bytes','c.prefetch('):self.assertNotIn(x,(HERE/'run_adastra_habitat.py').read_text())
 def test_nested_refused(self):
  with tempfile.TemporaryDirectory() as d:
   x=pathlib.Path(d)/r.CSL;x.write_bytes(b'wrong')
   with self.assertRaises(RuntimeError):r.nested_bytes(x)
 def test_exact_local_stock_when_available(self):
  path=os.environ.get('TLC_ADASTRA_HABITAT_TEST_STOCK')
  if not path:self.skipTest('exact local artifacts not yet prefetched')
  root=pathlib.Path(path); self.assertTrue(all(r.verify_asset(a,(root/name).read_bytes()) for name,a in r.profile().items()));self.assertFalse(r.verify_asset(next(iter(r.profile().values())),b'wrong'));self.assertEqual(len(r.nested_bytes(root/r.CSL)),3)
if __name__=='__main__':unittest.main()

"""No runtime, download, or activation. Native output is not fabricated as proof."""
import hashlib,pathlib,unittest
import parse_habitat as p
import run_habitat as r
HERE=pathlib.Path(__file__).parent
class RunnerContract(unittest.TestCase):
 def log(self,mode='seed',last=None):
  # Synthetic parser fixture ONLY.
  return ('\n'.join([p.N,'[15:42:00] [Server thread/INFO]: '+p.P+f'SCOPE mode={mode} players=0',last or (p.SEED if mode=='seed' else p.COLD),'[Server thread/INFO]: Stopping server','[Server thread/INFO]: All dimensions are saved'])+'\n').encode()
 def test_valid(self):
  for mode in ('seed','cold'):self.assertTrue(p.parse(self.log(mode),0,mode)[0])
 def test_refused(self):
  raw=self.log();cases=[raw.replace(b'scrub_removal_unproven=1',b'scrub_removal=1'),raw.replace(b'actors=0',b'actors=1'),raw.replace(b'All dimensions are saved',b'not saved'),raw+b'joined the game\n',raw.replace(b'SCOPE',b'UNKNOWN'),raw+b'\xff',raw+p.SEED.encode()]
  for data in cases:self.assertFalse(p.parse(data,0,'seed')[0])
  self.assertFalse(p.parse(raw,1,'seed')[0]);self.assertFalse(p.parse(raw,0,'cold')[0]);self.assertFalse(p.parse(self.log(last=p.P+'REFUSED stage=oxygen_fill'),0,'seed')[0])
 def test_marker(self):
  yes=b'1.000000000000 0.000100000000 2.000000000000 0.000000000000\n';self.assertTrue(r.proof_marker(yes))
  for v in (yes.replace(b'0.000100000000',b'0.000000000000'),yes[:-1],yes+b'\n',yes.replace(b'1.000000000000',b'NaN')):self.assertFalse(r.proof_marker(v))
 def test_exact_activation(self):
  raw=(HERE/'HabitatProof.java').read_bytes();self.assertEqual(hashlib.sha256(r.activate(raw)).hexdigest(),r.ACTIVE)
  with self.assertRaises(RuntimeError):r.activate(raw+b'\n')
 def test_scope_and_material(self):
  self.assertEqual(r.WORLD,'tlc-habitat-proof');self.assertEqual(r.BRANCH,'refs/heads/ci/558-habitat-native-once-20261224');self.assertEqual(len(r.CLASS_NAMES),2)
  for x in ('--no-new-privs','--bounding-set=-all','env -i','ip -o -4 route show default','ip -o -6 route show default'):self.assertIn(x,r.NS)
  self.assertIn('TLC_HABITAT '+ '{mode} {nonce}',(HERE/'run_habitat.py').read_text());self.assertNotIn('TLC_CREW_AIRSHIP',(HERE/'run_habitat.py').read_text())
  self.assertTrue(all(hashlib.sha256(path.read_bytes()).hexdigest()==digest for path,digest in r.PINS.items()))
if __name__=='__main__':unittest.main()

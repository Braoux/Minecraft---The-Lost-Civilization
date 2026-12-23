"""Real benign local child checks; no dependency fetch, installer or Minecraft."""
import os,sys,tempfile,unittest,time
from pathlib import Path
import prepare_native_input as a
class NativeInput(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve()
 def tearDown(self):self.tmp.cleanup()
 def invoke(self,script,seconds=5):
  a.run([sys.executable,'-c',script],self.root,self.root/'child.log',dict(os.environ),seconds)
 def test_success(self):
  self.invoke('print("synthetic")');self.assertEqual((self.root/'child.log').read_bytes(),b'synthetic\n')
 def test_nonzero(self):
  with self.assertRaises(ValueError):self.invoke('raise SystemExit(1)')
 def test_overflow(self):
  with self.assertRaises(ValueError):self.invoke('import os; b=b"x"*65536; [os.write(1,b) for i in range(300)]')
  self.assertLessEqual((self.root/'child.log').stat().st_size,16<<20)
 def test_timeout(self):
  t=time.monotonic()
  with self.assertRaises(ValueError):self.invoke('import time; time.sleep(10)',.15)
  self.assertLess(time.monotonic()-t,5)
if __name__=='__main__':unittest.main()

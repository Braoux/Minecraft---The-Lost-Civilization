import math,unittest
from acoustic_dsp_reference import reference,tone,rms,cue,RATE
class DSP(unittest.TestCase):
 def test_silence_no_signal(self):self.assertEqual(reference(tone(1000,100),0),[0.0]*100)
 def test_shape(self):self.assertEqual(len(reference(tone(1000,100),1)),100)
 def test_filter(self):
  center=rms(reference(tone(1000,RATE),1)[1000:])
  low=rms(reference(tone(50,RATE),1)[1000:])
  high=rms(reference(tone(7000,RATE),1)[1000:])
  self.assertGreater(center,low*3);self.assertGreater(center,high*1.6)
 def test_noise_deterministic(self):
  x=[0.0]*1000;self.assertEqual(reference(x,.4,3),reference(x,.4,3))
  self.assertGreater(rms(reference(x,.2,3)),rms(reference(x,.8,3)))
  self.assertEqual(rms(reference(x,1,3)),0)
 def test_ceiling(self):self.assertLessEqual(max(abs(v) for v in reference(tone(1000,RATE,1),1)),.85)
 def test_cues(self):
  a,b=cue("begin"),cue("end");self.assertEqual(len(a),len(b));self.assertNotEqual(a,b);self.assertEqual(a[0],0);self.assertEqual(a[-1],0)
 def test_invalid(self):
  for level in (-1,2,float("nan"),True):
   with self.assertRaises(ValueError):reference([.1],level)
  for samples in ([],[float("nan")],[2.0],[True]):
   with self.assertRaises(ValueError):reference(samples,.5)
if __name__=="__main__":unittest.main()

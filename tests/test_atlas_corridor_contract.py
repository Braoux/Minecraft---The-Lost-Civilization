import importlib.util,sys,unittest
from pathlib import Path
path=Path(__file__).resolve().parents[1]/"tools"/"atlas-corridor-contract.py"
spec=importlib.util.spec_from_file_location("atlas_corridor_contract",path);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
class Tests(unittest.TestCase):
 def setUp(self):self.profile=m.Profile([80,81,82,82,83],8,.125);self.band=m.Band(self.profile,2,6,8,2,7)
 def test_immutable(self):
  h=[80,81];p=m.Profile(h,8,.125);h[0]=100;self.assertEqual(p.heights,(80,81))
 def test_grade(self):self.assertRaises(ValueError,m.Profile,[80,90],8,.125)
 def test_core(self):self.assertEqual(self.band.weight(16,0,82),1)
 def test_fades(self):
  for x,z,y in [(0,0,80),(32,0,83),(16,8,82),(16,-8,82),(16,0,91),(16,0,73)]:self.assertEqual(self.band.weight(x,z,y),0)
 def test_interpolation(self):self.assertEqual(self.profile.elevation(4),80.5)
 def test_unknown(self):self.assertEqual(m.reserve(["ground-profile-candidate","unknown","span-review"],[],0)[1],(1,2,"unknown"))
 def test_hydrology_wins(self):self.assertEqual(m.reserve(["ground-profile-candidate"]*5,[2],1),((0,1,"ground-profile-candidate"),(1,4,"hydrology-hold"),(4,5,"ground-profile-candidate")))
 def test_partition(self):self.assertEqual(sum(b-a for a,b,_ in m.reserve(["span-review"]*9,[0,8],2)),9)
 def test_invalid(self):self.assertRaises(ValueError,m.reserve,["ground-profile-candidate"],[1],0)
 def test_nonfinite(self):self.assertRaises(ValueError,self.band.weight,float("nan"),0,80)
if __name__=="__main__":unittest.main()

import tempfile
from pathlib import Path
import unittest
import joint_inventory as j

class JointInventory(unittest.TestCase):
    def test_exact_candidates(self):
        for x,z in j.EXTRA:
            self.assertEqual(j.classify(f'sublevels/r.{x}.{z}.slvlr',False),((x,z),'hold'))
            self.assertEqual(j.classify(f'sublevels/r.{x}.{z}.r',True),((x,z),'region_dir'))
        for n in ('sublevels/r.99.99.slvlr','sublevels/r.2.1.1024.slvls','DIM1/sublevels/r.2.1.slvlr','playerdata/a.dat'):
            with self.assertRaises((ValueError,j.e.Refused)):j.classify(n,False)
    def test_masks_and_unexpected_slot(self):
        with tempfile.TemporaryDirectory() as tmp:
            world=Path(tmp);(world/'sublevels').mkdir();(world/'sublevels/r.2.1.r').mkdir()
            (world/'sublevels/r.2.1.slvlr').write_bytes(b'x')
            f,d,m=j.inspect(world);self.assertEqual((f,d),(1,2))
            self.assertEqual(m['hold'],1<<j.PAIRS.index((2,1)));self.assertEqual(m['hold'],m['region_dir'])
            (world/'sublevels/r.2.1.0.slvls').write_bytes(b'x')
            with self.assertRaises(ValueError):j.inspect(world)
    def test_links_and_personal_never_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            world=Path(tmp);(world/'playerdata').mkdir();(world/'playerdata/alice.dat').write_bytes(b'x')
            with self.assertRaises(ValueError):j.inspect(world)
        with tempfile.TemporaryDirectory() as tmp:
            world=Path(tmp);(world/'level.dat').symlink_to('/dev/null')
            with self.assertRaises(ValueError):j.inspect(world)

if __name__=='__main__':unittest.main()

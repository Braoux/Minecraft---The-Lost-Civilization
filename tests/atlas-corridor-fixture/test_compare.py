import csv
import tempfile
import unittest
from pathlib import Path
from compare import HEADER,EXPECTED,bands,read,compare,profile_shape

def row(x,z):
    return [x,z,-65,80,*(['minecraft:plains']*11),'true']

class TestPair(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.rows=[row(x,z) for x,z in sorted(EXPECTED)]
    def write(self, name, rows, header=HEADER):
        dest=self.root/name
        with dest.open('w',newline='') as f:
            w=csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
        return dest
    def test_exact_profiles_and_order(self):
        a=read(self.write('a',self.rows))
        b=read(self.write('b',reversed(self.rows)))
        r=compare(a,b)
        self.assertEqual({k:v['n'] for k,v in r.items()},
                         {'all':14080,'axis':127,'core':679,'edge':3004,'outside':10397})
        self.assertTrue(all(not v for g in r.values() for v in g['changed'].values()))
        self.assertEqual(r['axis']['water'],{'1->1':127})
        shape=profile_shape(a,b)
        self.assertEqual(shape['axisFloorNeighborDelta']['control']['n'],126)
        self.assertEqual(shape['transverseFloorNeighborDelta']['candidate']['n'],3556)
        self.assertEqual(shape['axisFloorNeighborDelta']['candidate']['max'],0)
    def test_axis_and_outside_witnesses(self):
        a=read(self.write('a',self.rows))
        b=dict(a)
        p=(90,64); v=list(b[p]);v[0]+=1;v[1]+=2;v[6]='minecraft:desert';v[9]='minecraft:stone';v[-1]=False;b[p]=tuple(v)
        q=(48,32);v=list(b[q]);v[1]+=1;b[q]=tuple(v)
        r=compare(a,b)
        self.assertEqual(r['axis']['changed']['surface'],1)
        self.assertEqual(r['core']['changed']['biomeY40'],1)
        self.assertEqual(r['core']['changed']['blockY0'],1)
        self.assertEqual(r['all']['changed']['surface'],2)
        self.assertEqual(r['outside']['changed']['surface'],1)
        self.assertEqual(r['axis']['water']['1->0'],1)
    def test_missing_duplicate_outside_and_header(self):
        for rows,head in [(self.rows[:-1],HEADER),
            (self.rows[:-1]+[self.rows[0]],HEADER),
            (self.rows[:-1]+[row(224,111)],HEADER),
            (self.rows,list(reversed(HEADER)))]:
            with self.subTest(head=head[:2], n=len(rows)), self.assertRaises(ValueError):
                read(self.write('x',rows,head))
    def test_invalid_fields(self):
        for i,v in [(11,'BAD'),(15,'True'),(2,'81'),(3,'320'),(0,'+48'),(3,'NaN')]:
            rows=[r[:] for r in self.rows];rows[0][i]=v
            with self.subTest(i=i,v=v),self.assertRaises(ValueError):read(self.write('x',rows))
    def test_pair_requires_coverage(self):
        a=read(self.write('a',self.rows))
        b=dict(a);b.pop((48,32))
        with self.assertRaises(ValueError):compare(a,b)

if __name__=='__main__':
    unittest.main()

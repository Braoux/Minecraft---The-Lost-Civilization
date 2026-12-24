import hashlib,json,unittest
from pathlib import Path
import run_local as p
FIXTURE=Path(__file__).resolve().parents[2]/'experiments/crew-airship/balanced/crew-airship-balanced-fixture.json'
def trace(means=(1.9,2.4,2.45,3.8,4.2,4.22),speed=4.23):
    rows=[];total=0;base=0
    for i,mean in enumerate(means,1):
        step=mean*4;total+=step
        nums=(step,total,mean,speed if i==6 else mean,.9999,.995,.02,.1)
        active=i>3;vectors=((-25.6,-25.6,-25.6 if active else 0,-25.6 if active else 0),(.9,.9,.8 if active else 1,.8 if active else 1),(207,207,200 if active else 0,200 if active else 0),(-256,-256,-256 if active else 0,-256 if active else 0))
        rows.append(f"TLC_AIRBOOST_WINDOW band={'boost' if active else 'inner'} ticks={80*i}".encode()+b"".join(b" "+n+b"="+f"{v:.4f}".encode() for n,v in zip(p.FIELDS,nums))+b"".join(b" "+n+b"="+b",".join(f"{v:.4f}".encode() for v in vec) for n,vec in zip(p.VECTOR_FIELDS,vectors)))
        if i==3:base=total
    measured=f"TLC_AIRBOOST_MEASURED ticks=480 windows=6 forward={total:.4f} base_forward={base:.4f} boost_forward={total-base:.4f} inner_late_a={means[1]:.4f} inner_late_b={means[2]:.4f} boost_late_a={means[4]:.4f} boost_late_b={means[5]:.4f} native_speed={speed:.4f} target=6.0 actors=0 player=0".encode()
    stops=[f"TLC_AIRBOOST_STOP_OBS ticks={t} horizontal_speed=0.1000 vertical_speed=0.1000 angular=0.0400 up=0.9950 rpm=0.0000,0.0000,0.0000,0.0000 raw=0.0000,0.0000,0.0000,0.0000 force=0.0000,0.0000,0.0000,0.0000 stable={max(0,t-80)}".encode() for t in (20,40,60,80,100)]
    return b"\n".join((*p.FIXED[:5],*rows[:3],p.FIXED[5],*rows[3:],measured,p.FIXED[6],*stops,*p.FIXED[7:]))+b"\n"
class Parser(unittest.TestCase):
    def test_slow_target_gain(self):self.assertIn(b"target6_late=0 plateau_candidate=1 late_gain=1",p.parse(trace())[-1])
    def test_late_target(self):self.assertIn(b"target6_late=1 plateau_candidate=1",p.parse(trace((2.1,2.5,2.55,5.1,6.1,6.2),6.21))[-1])
    def test_late_no_gain(self):self.assertIn(b"target6_late=0 plateau_candidate=1 late_gain=0",p.parse(trace((2.1,2.5,2.55,2.4,2.51,2.55),2.56))[-1])
    def test_malformed_refused(self):
        raw=trace()
        for altered in (raw.replace(b'ticks=160',b'ticks=80'),raw.replace(b'band=inner',b'band=boost',1),raw.replace(b'up=0.9950',b'up=0.9000',1),raw.replace(b' rpm=-256.0000,-256.0000,0.0000,0.0000',b' rpm=-256.0000,-256.0000,-256.0000,0.0000',1),raw.replace(b'force=0.0000,0.0000,0.0000,0.0000',b'force=0.0000,0.0000,1.0000,0.0000',1),raw+b'TLC_CREWAIR_REFUSED stage=boost phase=6\n',raw+raw.splitlines()[5]+b'\n',raw.replace(b' boost_late_b=4.2200',b' boost_late_b=7.0000'),raw.replace(b' target=6.0',b' target=2.0'),raw.replace(p.FIXED[6],b'')):
            with self.assertRaises(ValueError):p.parse(altered)
    def test_initial_plateau_required(self):
        with self.assertRaises(ValueError):p.parse(trace((1,2,3,4,4.2,4.3),4.3))
    def test_exact_geometry_offline(self):
        raw=FIXTURE.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),'127bf13f533179e39631dc0d0176e6d3c33c7412f451eb8cca34654a52982182');f=json.loads(raw);cells={(c['x'],c['y'],c['z']):c['state'] for c in f['cells']}
        add={}
        def put(pos,name):self.assertNotIn(pos,cells);self.assertNotIn(pos,add);add[pos]=name
        for x in (-1,0,1):put((x,12,0),'planks')
        put((0,13,0),'roof');put((1,13,0),'lever')
        for side in (-1,1):
            cells[(side*7,4,0)]='torch';put((side,1,-5),'lever');put((side,1,-7),'link');put((side*7,3,-1),'link')
        self.assertEqual(len(cells)+len(add),698)
        for side in (-1,1):
            for x in range(8,12):put((side*x,3,0),'planks')
            for x in range(8,11):put((side*x,5,0),'planks')
            for y,z,name in ((5,-1,'prop'),(5,0,'clutch'),(5,1,'motor'),(4,0,'torch'),(3,-1,'receiver')):put((side*11,y,z),name)
        put((2,1,-4),'lever');put((4,1,-4),'sender');all_cells=set(cells)|set(add);self.assertEqual(len(all_cells),724)
        self.assertIn((3,1,-4),cells);self.assertTrue(all((0,y,z) not in all_cells for y in (1,2) for z in range(-4,6)))
        seen=set();todo=[(0,0,0)]
        while todo:
            c=todo.pop()
            if c in seen or c not in all_cells:continue
            seen.add(c)
            for axis in range(3):
                for d in (-1,1):v=list(c);v[axis]+=d;todo.append(tuple(v))
        self.assertEqual(seen,all_cells)
        for x in (-7,7,-11,11):
            for a,b,c in all_cells:
                if c!=-1 or (a,b,c)==(x,5,-1):continue
                self.assertGreaterEqual(max(0,abs(a-x)-.5)**2+max(0,abs(b-5)-.5)**2,2.25)
if __name__=='__main__':unittest.main()

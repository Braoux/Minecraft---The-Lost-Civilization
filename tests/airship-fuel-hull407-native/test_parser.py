"""Synthetic parser fixture; never player or flight evidence."""
import unittest
import run_local as p
def trace():
    rows=[];total=0
    for i,mean in enumerate((1.7,2.4),1):
        step=mean*4;total+=step
        nums=(step,total,mean,2.4 if i==2 else mean,.9999,.995,.02,.1,-25.6,-25.6,.8,.8,200,200,256,256)
        rows.append(f"TLC_AIRFUEL_WINDOW ticks={80*i}".encode()+b"".join(b" "+n+b"="+f"{v:.4f}".encode() for n,v in zip(p.FIELDS,nums)))
    measured=f"TLC_AIRFUEL_MEASURED ticks=160 windows=2 forward={total:.4f} mean={total/8:.4f} late_a=1.7000 late_b=2.4000 native_speed=2.4000 target=6.0 actors=0 player=0".encode()
    warm=b"TLC_AIRFUEL_WARM engines=2 rpm=-32 gear=256 capacity=2048 load=0 burn_left=1560 burn_right=1560"
    drive=b"TLC_AIRFUEL_DRIVE engines=2 prop_rpm=256 capacity=2048 load=1024 burn_left=1000 burn_right=1000"
    stop=b"TLC_AIRFUEL_STOP engines=2 prop_rpm=0 capacity=2048 load=0 burn_left=880 burn_right=880 coal_inserted=2 coal_remaining=0"
    return b"\n".join((*p.FIXED[:4],warm,*p.FIXED[4:6],*rows,measured,drive,stop,*p.FIXED[6:]))+b"\n"
class Parser(unittest.TestCase):
    def test_scope(self):self.assertIn(b"target6_qualified=0",p.parse(trace())[-1])
    def test_no_fake_fuel(self):
        for old,new in ((b"burn_left=880",b"burn_left=1000"),(b"load=1024",b"load=0"),(b"coal_remaining=0",b"coal_remaining=2"),(b"cabin_ports=2",b"cabin_ports=1"),(b"prop_rpm=256",b"prop_rpm=-256"),(b"actors=0",b"actors=1")):
            with self.assertRaises(ValueError):p.parse(trace().replace(old,new,1))
    def test_no_bad_motion(self):
        for old,new in ((b"ticks=160",b"ticks=80"),(b"up=0.9950",b"up=0.9000"),(b"rpm_left=256.0000",b"rpm_left=-256.0000"),(b"scale_left=0.8000",b"scale_left=1.1000")):
            with self.assertRaises(ValueError):p.parse(trace().replace(old,new,1))
    def test_duplicate_and_refused(self):
        for suffix in (b"TLC_CREWAIR_REFUSED stage=straight phase=6\n",p.FIXED[0]+b"\n"):
            with self.assertRaises(ValueError):p.parse(trace()+suffix)
if __name__=="__main__":unittest.main()

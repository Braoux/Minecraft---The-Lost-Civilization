import unittest
import run_local as p

def trace(means=(2,3,4,4.2,4.25,4.26),speed=4.27):
    rows=[];total=0
    for i,mean in enumerate(means,1):
        step=mean*4;total+=step
        nums=(step,total,mean,speed if i==6 else mean,.9999,.995,.02,.1,-25.6,-25.6,.8,.8,200,200,-256,-256)
        rows.append(f"TLC_AIRCRUISE_WINDOW ticks={80*i}".encode()+b"".join(b" "+n+b"="+f"{v:.4f}".encode() for n,v in zip(p.FIELDS,nums)))
    measured=f"TLC_AIRCRUISE_MEASURED ticks=480 windows=6 forward={total:.4f} mean={total/24:.4f} late_a={means[-2]:.4f} late_b={means[-1]:.4f} native_speed={speed:.4f} target=6.0 actors=0 player=0".encode()
    return b"\n".join((*p.FIXED[:3],*rows,measured,*p.FIXED[3:]))+b"\n"
class Parser(unittest.TestCase):
    def test_slow_is_observation_not_target(self):self.assertIn(b"target6_late=0 plateau_candidate=1",p.parse(trace())[-1])
    def test_target_sustained(self):self.assertIn(b"target6_late=1 plateau_candidate=1",p.parse(trace((2,4,5,5.9,6.1,6.2),6.21))[-1])
    def test_acceleration_not_plateau(self):self.assertIn(b"target6_late=0 plateau_candidate=0",p.parse(trace((2,3,4,5,5.4,5.9),6.1))[-1])
    def test_malformed_and_duplicate_refused(self):
        raw=trace()
        for altered in (raw.replace(b'ticks=160',b'ticks=80'),raw.replace(b'up=0.9950',b'up=0.9000',1),raw.replace(b'ang' ,b'bad',1),raw+b'TLC_CREWAIR_REFUSED stage=straight phase=6\n',raw+raw.splitlines()[3]+b'\n',raw.replace(b' late_b=4.2600',b' late_b=7.0000'),raw.replace(b' target=6.0',b' target=2.0'),raw.replace(b' rpm_left=-256.0000',b' rpm_left=-32.0000',1),raw.replace(b' scale_left=0.8000',b' scale_left=1.1000',1),raw.replace(p.FIXED[4],b'')):
            with self.assertRaises(ValueError):p.parse(altered)
    def test_rounding_does_not_credit_exact_printed_boundary(self):self.assertIn(b"target6_late=0",p.parse(trace((2,4,5,5.9,6,6),6))[-1])
if __name__=='__main__':unittest.main()

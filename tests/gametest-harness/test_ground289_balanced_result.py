#!/usr/bin/env python3
"""Offline synthetic marker fixtures against the exact balanced parser, no game."""
import contextlib,hashlib,io,unittest
from pathlib import Path
SOURCE=Path(__file__).with_name("parse_ground289_balanced_result.py")
raw=SOURCE.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="d3363d527f71cd6885d2f12c1bb11acfeeaf4fd1fd8debe6a1a08b3774d4fd7b"
E={"__name__":"balanced_parser","__file__":str(SOURCE)};exec(compile(raw,str(SOURCE),"exec"),E)
A="11111111-2222-3333-4444-555555555555";B="66666666-7777-8888-9999-aaaaaaaaaaaa"
P="TLC_GROUND289_BALANCED"
def fixture():
 lines=[E["ISOLATION"],*E["SETUP_OK"],P+"_STAGE NEAR_ORIGIN x=0 z=0",P+"_STAGE BUILD_PAIR",P+"_STAGE PAIR_IDENTIFIED",*[f"{P}_STAGE SAMPLE tick={t}" for t in (20,40,60,140)]]
 v="0.00000,0.00000,0.00000"
 for tick,role,index in E["PHYS_ORDER"]:
  tail=(f"BODY tick={tick} role={role} handle=valid backend=rapier pose={v} linear={v}" if index is None
        else f"WHEEL tick={tick} role={role} wheel={index} extension=0.00000 last_friction=1.00000 yaw=0.00000 last_queued_local={v} last_submitted_local_batch={v}")
  lines.append(E["PHYS_PREFIX"]+tail)
 for tick in range(60,141):
  lines.append(f"{P}_DRIVE tick={tick} role=control uuid={B} burn=0 gen=0.000 motor=0.000 input=0.000 axle=0.000 front_left=0.000 front_right=0.000 rear_left=0.000 rear_right=0.000 brake_mask=0 signal_mask=0")
  lines.append(f"{P}_DRIVE tick={tick} role=candidate uuid={A} burn=100 gen=32.000 motor=32.000 input=32.000 axle=-32.000 front_left=0.000 front_right=0.000 rear_left=-32.000 rear_right=-32.000 brake_mask=0 signal_mask=0")
 for t in (40,60,140):
  for role,uid,x in (("candidate",A,0),("control",B,26)):
   d=1.2 if role=="candidate" and t==140 else 0
   burn,g,rr=(100,32,-32) if role=="candidate" and t>=60 else (0,0,0)
   lines.append(f"{P} tick={t} role={role} uuid={uid} x={x:.5f} y=70.00000 z={d:.5f} horizontal={d:.5f} burn={burn} engine_rpm={g:.3f} rear_left={rr:.3f} rear_right={rr:.3f} original_tires=4")
 for t in (60,140):
  for uid in (A,B):
   for w in range(4):lines.append(f"{P}_EXTENSION tick={t} uuid={uid} wheel={w} value=0.65000")
 lines.extend([f"{P}_DIAGNOSTIC from=60 to=140 horizontal=1.20000",P+"_STAGE WORLD_FOOTPRINT powered_projection=1.20000 control=0.01000",E["PASS"],E["NATIVE_PASSED"]])
 return lines
def run(lines,rc=0):
 class Fake:
  def open(self,*_):return io.BytesIO(("\n".join(lines)+"\n").encode())
 out=io.StringIO()
 with contextlib.redirect_stdout(out):
  try:E["main"](Fake(),rc);result=True
  except SystemExit:result=False
 return result,out.getvalue()
class BalancedParserTests(unittest.TestCase):
 def changed(self,needle,old,new):
  lines=fixture();i=next(i for i,l in enumerate(lines) if needle in l);self.assertIn(old,lines[i]);lines[i]=lines[i].replace(old,new)
  self.assertFalse(run(lines)[0])
 def test_positive(self):self.assertTrue(run(fixture())[0])
 def test_opposed_wheels(self):self.changed("tick=75 role=candidate","rear_right=-32.000","rear_right=32.000")
 def test_single_wheel(self):self.changed("tick=75 role=candidate","rear_left=-32.000","rear_left=0.000")
 def test_cog_ratio(self):self.changed("tick=75 role=candidate","axle=-32.000","axle=-64.000")
 def test_brake(self):self.changed("tick=75 role=candidate","brake_mask=0","brake_mask=4")
 def test_steer(self):self.changed("tick=75 role=candidate","signal_mask=0","signal_mask=8")
 def test_control_driven(self):self.changed("tick=75 role=control","rear_left=0.000","rear_left=32.000")
 def test_direction_flip(self):
  lines=fixture();i=next(i for i,l in enumerate(lines) if "tick=75 role=candidate" in l)
  lines[i]=lines[i].replace("32.000","X").replace("-X","32.000").replace("X","-32.000")
  self.assertFalse(run(lines)[0])
 def test_missing_tick(self):self.assertFalse(run([x for x in fixture() if "tick=75 role=candidate" not in x])[0])
 def test_duplicate_tick(self):
  lines=fixture();i=next(i for i,l in enumerate(lines) if "tick=75 role=candidate" in l);lines.insert(i,lines[i]);self.assertFalse(run(lines)[0])
 def test_endpoint_mismatch(self):self.changed(f"{P} tick=140 role=candidate","burn=100","burn=99")
 def test_distance_mismatch(self):self.changed(f"{P} tick=140 role=candidate","horizontal=1.20000","horizontal=0.90000")
 def test_player(self):self.assertFalse(run(fixture()+["someone joined the game"])[0])
 def test_nonzero_rc(self):self.assertFalse(run(fixture(),1)[0])
 def test_physics_missing(self):self.assertFalse(run([x for x in fixture() if "PHYSICS_BODY tick=140 role=control" not in x])[0])
 def test_physics_duplicate_or_reordered(self):
  lines=fixture();i=next(i for i,l in enumerate(lines) if "PHYSICS_WHEEL" in l)
  self.assertFalse(run(lines[:i]+[lines[i]]+lines[i:])[0])
  self.assertFalse(run(lines[:i]+[lines[i+1],lines[i]]+lines[i+2:])[0])
 def test_physics_malformed_prefix_bounds(self):
  lines=fixture();i=next(i for i,l in enumerate(lines) if "PHYSICS_WHEEL" in l)
  lines[i+1]+=" forbidden fixture tail"
  ok,out=run(lines,1);self.assertFalse(ok);self.assertNotIn("forbidden fixture tail",out)
  self.assertIn("wheel=0",out);self.assertNotIn("PHYSICS_WHEEL tick=20 role=candidate wheel=2",out)
 def test_physics_refusal_reason(self):
  lines=fixture();i=next(i for i,l in enumerate(lines) if "PHYSICS_WHEEL" in l)
  lines[i]=E["PHYS_PREFIX"]+"REFUSED tick=20 role=candidate cause=removed_body"
  ok,out=run(lines[:i+1],1);self.assertFalse(ok);self.assertIn("physics=refused",out);self.assertIn("cause=removed_body",out)
 def test_physics_later_rows_after_refusal(self):
  lines=fixture();i=next(i for i,l in enumerate(lines) if "PHYSICS_WHEEL" in l)
  lines[i]=E["PHYS_PREFIX"]+"REFUSED tick=20 role=candidate cause=removed_body"
  ok,out=run(lines,1);self.assertFalse(ok);self.assertIn("physics=invalid",out)
  self.assertNotIn("PHYSICS_BODY tick=20",out)
 def test_near_origin_bound(self):self.changed("NEAR_ORIGIN x=0 z=0","x=0","x=81")
 def test_footprint_bound(self):self.changed("WORLD_FOOTPRINT","1.20000","0.99000")
 def test_native_missing(self):self.assertFalse(run([x for x in fixture() if x!=E["NATIVE_PASSED"]])[0])
 def test_native_conflict(self):self.assertFalse(run(fixture()+[E["NATIVE_FAILED"]])[0])
 def test_native_out_of_order(self):
  lines=fixture();lines[-1],lines[-2]=lines[-2],lines[-1];self.assertFalse(run(lines)[0])
if __name__=="__main__":unittest.main()

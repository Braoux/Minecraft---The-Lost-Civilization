#!/usr/bin/env python3
"""Synthetic parser regression only, no game or network."""
import ast,io,contextlib,hashlib
from pathlib import Path
import parse_ground289_result as target
here=Path(__file__).resolve().parent
src=here.parent.parent/"lab/playable/candidates/ground289/Ground289ReferenceTests.java"
if hashlib.sha256(src.read_bytes()).hexdigest()!="9755766e6838a4d0dcda484fed051e8ee8d6126388ca35b76d659619018d50f7":
 raise AssertionError("unexpected revised witness source")
ns=vars(target)
I="11111111-1111-1111-1111-111111111111";J="22222222-2222-2222-2222-222222222222"
class P:
 def __init__(self,l):self.l=l
 def open(self,mode):return io.BytesIO(("\n".join(self.l)+"\n").encode())
def fixture(end=12.1,ctrl=36.0,ticks=None):
 if ticks is None:ticks=list(range(60,141))
 l=[ns['ISOLATION'],*ns["SETUP_OK"],"TLC_GROUND289_STAGE BUILD_PAIR","TLC_GROUND289_STAGE PAIR_IDENTIFIED"]
 l+=[f"TLC_GROUND289_STAGE SAMPLE tick={t}" for t in (20,40,60,140)]
 for t,x in [(40,10),(60,11),(140,end)]:
  for role,uid,pos in [("candidate",I,x),("control",J,ctrl if t==140 else 36.0)]:
   d=abs(pos-(11 if role=="candidate" else 36.0)) if t==140 else 0
   fed=(role=="candidate" and t>=60)
   l.append(f"TLC_GROUND289 tick={t} role={role} uuid={uid} x={pos:.5f} y=64.0 z=0.0 horizontal={d:.5f} burn={20 if fed else 0} engine_rpm={32 if fed else 0:.3f} driven_rpm={32 if fed else 0:.3f} original_tires=4")
 l+= [f"TLC_GROUND289_POWER_ORACLE tick={t} uuid={I} burn=20 engine_rpm=32.000 driven_rpm=32.000" for t in ticks]
 l+=[f"TLC_GROUND289_EXTENSION tick={t} uuid={u} wheel={w} value=0.2" for t in (60,140) for u in (I,J) for w in range(4)]
 l += [f"TLC_GROUND289_DIAGNOSTIC from=60 to=140 horizontal={abs(end-11):.5f}",ns['PASS'],"All 2 required tests passed :)"]
 return l
def run(rows,ok,reason=None):
 buf=io.StringIO()
 try:
  with contextlib.redirect_stdout(buf):ns['main'](P(rows),0)
  assert ok,buf.getvalue()
 except SystemExit as e:
  assert not ok and e.code==3,buf.getvalue()
  if reason:assert reason in buf.getvalue(),buf.getvalue()
 return buf.getvalue()
run(fixture(),True)
run(fixture(ticks=list(range(60,140))),False,"POWER_WINDOW_TICKS_INVALID")
run(fixture(ticks=list(range(60,140))+[139]),False,"POWER_WINDOW_TICKS_INVALID")
run(fixture(ticks=[60]*81),False,"POWER_WINDOW_TICKS_INVALID")
t=list(range(60,141));t[10],t[11]=t[11],t[10];run(fixture(ticks=t),False,"POWER_WINDOW_TICKS_INVALID")
run(fixture(end=11.3),False,"POWERED_ENDPOINT")
run(fixture(ctrl=36.3),False,"CONTROL_DRIFT")
rows=fixture();rows.append("joined the game");run(rows,False,"PLAYER_INTERFERENCE")
for marker in ns["SETUP_OK"][1:5]:
 rows=fixture();rows.remove(marker);run(rows,False,"STAGE_MARKERS_INVALID")
 rows=fixture();rows.insert(rows.index(marker),marker);run(rows,False,"STAGE_MARKERS_INVALID")
rows=fixture();i=rows.index(ns["SETUP_OK"][1]);j=rows.index(ns["SETUP_OK"][2]);rows[i],rows[j]=rows[j],rows[i];run(rows,False,"STAGE_MARKERS_INVALID")
rows=fixture();rows[rows.index(ns["SETUP_OK"][-2])]="TLC_GROUND289_STAGE CONTAINER_COUNTS loaded=1 occupied=0";run(rows,False,"STAGE_MARKERS_INVALID")
rows=fixture();rows[rows.index(ns["SETUP_OK"][-2])]="TLC_GROUND289_STAGE CONTAINER_COUNTS loaded=0000 occupied=0";run(rows,False,"STAGE_MARKERS_INVALID")
rows=fixture();rows.append("TLC_GROUND289_SETUP_REFUSED step=CONTAINER_LOADS cause=ACCESS")
assert "DIAGNOSTIC_ONLY TLC_GROUND289_SETUP_REFUSED step=CONTAINER_LOADS cause=ACCESS" in run(rows,False,"UNEXPECTED_OR_MALFORMED_MARKER")
rows=fixture();rows.append("TLC_GROUND289_SETUP_REFUSED step=CONTAINER_LOADS cause=RAW_PRIVATE_SENTINEL")
assert "RAW_PRIVATE_SENTINEL" not in run(rows,False,"UNEXPECTED_OR_MALFORMED_MARKER")
for step,cause in [
 ("CONTAINER_CLASS_LOAD","NO_CLASS_DEF"),
 ("CONTAINER_HANDLE_RESOLVE","INACCESSIBLE_OBJECT"),
 ("CONTAINER_HANDLE_RESOLVE","ILLEGAL_ARGUMENT"),
 ("CONTAINER_INVOKE","WRONG_METHOD_TYPE"),
 ("CONTAINER_INVOKE","LINKAGE"),
 ("CONTAINER_IDENTITY","GUARD_OR_OTHER")]:
 marker=f"TLC_GROUND289_SETUP_REFUSED step={step} cause={cause}"
 rows=fixture();rows.append(marker)
 assert "DIAGNOSTIC_ONLY "+marker in run(rows,False,"UNEXPECTED_OR_MALFORMED_MARKER")
print("Ground289 parser fixture: 27 cases passed (not runtime)")


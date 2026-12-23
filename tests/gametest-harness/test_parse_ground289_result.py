#!/usr/bin/env python3
"""Synthetic parser regression only, no game or network."""
import ast,io,contextlib,hashlib
from pathlib import Path
import parse_ground289_result as target
here=Path(__file__).resolve().parent
src=here.parent.parent/"lab/playable/candidates/ground289/Ground289ReferenceTests.java"
if hashlib.sha256(src.read_bytes()).hexdigest()!="0c458eb7fd21a7e40aca999dda94bbd4639e1959cca99d70e57d000dea6d5c7d":
 raise AssertionError("unexpected revised witness source")
ns=vars(target)
I="11111111-1111-1111-1111-111111111111";J="22222222-2222-2222-2222-222222222222"
class P:
 def __init__(self,l):self.l=l
 def open(self,mode):return io.BytesIO(("\n".join(self.l)+"\n").encode())
def fixture(end=12.1,ctrl=36.0,ticks=None):
 if ticks is None:ticks=list(range(60,141))
 l=[ns['ISOLATION'],"TLC_GROUND289_STAGE PRECONTAINER","TLC_GROUND289_STAGE BUILD_PAIR","TLC_GROUND289_STAGE PAIR_IDENTIFIED"]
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
run(fixture(),True)
run(fixture(ticks=list(range(60,140))),False,"POWER_WINDOW_TICKS_INVALID")
run(fixture(ticks=list(range(60,140))+[139]),False,"POWER_WINDOW_TICKS_INVALID")
run(fixture(ticks=[60]*81),False,"POWER_WINDOW_TICKS_INVALID")
t=list(range(60,141));t[10],t[11]=t[11],t[10];run(fixture(ticks=t),False,"POWER_WINDOW_TICKS_INVALID")
run(fixture(end=11.3),False,"POWERED_ENDPOINT")
run(fixture(ctrl=36.3),False,"CONTROL_DRIFT")
rows=fixture();rows.append("joined the game");run(rows,False,"PLAYER_INTERFERENCE")
print("Ground289 parser fixture: 8 cases passed (not runtime)")


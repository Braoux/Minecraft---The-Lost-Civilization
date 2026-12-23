#!/usr/bin/env python3
"""Synthetic parser/ABI guard regression; no network, JVM or game."""
import io, contextlib, re, hashlib, json
def fixture(ns,initial=3.0,final=1.0,drop=2.0):
 return [ns['ISOLATION'],*ns['STAGES'],ns['INSTALL'],ns['ASSEMBLY'],
  f"{ns['PREFIX']}INITIAL relative_y={initial:.4f}",
  f"{ns['PREFIX']}SETTLED_POSE_DIAGNOSTIC_PASS samples=81 relative_y={final:.4f} drop={drop:.4f}",
  "All 2 required tests passed :)"]
class P:
 def __init__(self,l):self.l=l
 def open(self,mode):return io.BytesIO(("\n".join(self.l)+"\n").encode())
def exercise(ns,abi,core,optional,javasrc):
 cases=0
 def run(rows,ok,reason=None,rc=0):
  nonlocal cases
  buf=io.StringIO()
  try:
   with contextlib.redirect_stdout(buf):ns['main'](P(rows),rc)
   assert ok,buf.getvalue()
  except SystemExit as e:
   assert not ok and e.code==3,buf.getvalue()
   if reason:assert reason in buf.getvalue(),buf.getvalue()
  cases+=1
  return buf.getvalue()
 rows=fixture(ns);assert 'flotation_proof=0' in run(rows,True)
 run(fixture(ns,initial=2.5000,final=1.0000,drop=1.5000),True)
 for marker in [ns['ISOLATION'],*ns['STAGES'],ns['INSTALL'],ns['ASSEMBLY'],rows[-3],rows[-2]]:
  bad=rows.copy();bad.remove(marker);run(bad,False)
  bad=rows.copy();bad.insert(bad.index(marker),marker);run(bad,False)
 bad=rows.copy();bad[2],bad[3]=bad[3],bad[2];run(bad,False,"STAGE_MARKERS_INVALID")
 bad=rows.copy();bad[7],bad[8]=bad[8],bad[7];run(bad,False,"INSTALL_ASSEMBLY_ORDER_INVALID")
 bad=rows.copy();bad[6]=ns['PREFIX']+'STAGE CONTAINER_COUNTS loaded=1 occupied=0';run(bad,False,"STAGE_MARKERS_INVALID")
 bad=rows.copy();bad[6]=ns['PREFIX']+'STAGE CONTAINER_COUNTS loaded=0000 occupied=0';run(bad,False,"UNEXPECTED_OR_MALFORMED_MARKER")
 bad=rows.copy();bad[-2]=bad[-2].replace('samples=81','samples=80');run(bad,False,"UNEXPECTED_OR_MALFORMED_MARKER")
 bad=rows.copy();bad[-2]=bad[-2].replace('relative_y=1.0000','relative_y=NaN');run(bad,False,"UNEXPECTED_OR_MALFORMED_MARKER")
 run(fixture(ns,initial=2.5,final=1.4,drop=1.1),False,"POSE_DIAGNOSTIC_BOUNDS_OR_CONSISTENCY")
 run(fixture(ns,initial=4,final=2,drop=2),False,"POSE_DIAGNOSTIC_BOUNDS_OR_CONSISTENCY")
 run(fixture(ns,initial=1,final=-1.1,drop=2.1),False,"POSE_DIAGNOSTIC_BOUNDS_OR_CONSISTENCY")
 run(fixture(ns,initial=3,final=1,drop=1.8),False,"POSE_DIAGNOSTIC_BOUNDS_OR_CONSISTENCY")
 bad=rows.copy();bad[-1]="All 3 required tests passed";run(bad,False,"REQUIRED_TEST_VERDICT_INVALID")
 run(rows+["All 2 required tests passed"],False,"REQUIRED_TEST_VERDICT_INVALID")
 bad=rows.copy();bad[-1]="All 2 required tests passed";bad.insert(1,bad.pop());run(bad,False,"VERDICT_ORDER_INVALID")
 run(rows+["required tests failed"],False,"REQUIRED_TEST_VERDICT_INVALID")
 run(rows+["Steve joined the game"],False,"PLAYER_INTERFERENCE")
 run(rows,False,"GAME_OR_LAUNCH_FAILED",rc=124)
 for step,cause in [("CONTAINER_CLASS_LOAD","NO_CLASS_DEF"),("CONTAINER_HANDLE_RESOLVE","WRONG_METHOD_TYPE"),("FRESHNESS","GUARD_OR_OTHER")]:
  mark=f"{ns['PREFIX']}SETUP_REFUSED step={step} cause={cause}"
  out=run(rows+[mark],False);assert "DIAGNOSTIC_ONLY "+mark in out
 mark=f"{ns['PREFIX']}SETUP_REFUSED step=CONTAINER_LOADS cause=RAW_PRIVATE_SENTINEL"
 out=run(rows+[mark],False,"UNEXPECTED_OR_MALFORMED_MARKER");assert 'RAW_PRIVATE_SENTINEL' not in out
 # Final guard diagnostic is failure-only, one fixed shape and no raw data.
 mark=ns['PREFIX']+'FINAL_GUARD_REFUSED tick=200 samples=81 role=WATER observed=WATER_FLOW relative_y=0.1000 drop=3.7909 horizontal_drift=0.0100 vertical_drift=0.0200'
 fail=rows[:-2]+[mark,'exact fixture state differs','1 required test failed']
 out=run(fail,False,'GAME_OR_LAUNCH_FAILED',rc=1)
 assert 'DIAGNOSTIC_ONLY '+mark in out and 'REAL_RESULT=' not in out
 out=run(rows[:-1]+[mark,rows[-1]],False,'MARKER_COUNT');assert 'REAL_RESULT=' not in out
 for badmark in [mark.replace('role=WATER','role=RAW_PRIVATE_SENTINEL'),mark.replace('observed=WATER_FLOW','observed=RAW_PRIVATE_SENTINEL'),mark+' RAW_PRIVATE_SENTINEL=1,2,3',mark.replace('relative_y=0.1000','relative_y=NaN'),mark.replace('tick=200','tick=199'),mark.replace('samples=81','samples=80')]:
  out=run(rows[:-2]+[badmark],False,'GAME_OR_LAUNCH_FAILED',rc=1)
  assert 'DIAGNOSTIC_ONLY '+badmark not in out and 'RAW_PRIVATE_SENTINEL' not in out
 for stage in ("NO_ACTORS","RIG_IDENTITY","RIG_HULL","ENGINE_BE","ENGINE_INPUT","RIG_COUNTS","POSE_READ","BOUNDS","SETTLE","FINAL_GUARD","FINAL_BAND"):
  mark=ns["PREFIX"]+"TICK_FAILURE tick=200 samples=81 stage="+stage
  out=run(rows[:-2]+[mark],False,"GAME_OR_LAUNCH_FAILED",rc=1);assert mark in out and "REAL_RESULT=" not in out
  out=run(rows[:-1]+[mark,rows[-1]],False,"MARKER_COUNT");assert "REAL_RESULT=" not in out
 for suffix in ("tick=20 samples=81 stage=BOUNDS","tick=201 samples=81 stage=BOUNDS","tick=200 samples=82 stage=BOUNDS","tick=200 samples=81 stage=RAW_PRIVATE_SENTINEL","tick=200 samples=81 stage=BOUNDS RAW_PRIVATE_SENTINEL"):
  mark=ns["PREFIX"]+"TICK_FAILURE "+suffix
  out=run(rows[:-2]+[mark],False,"GAME_OR_LAUNCH_FAILED",rc=1);assert mark not in out and "RAW_PRIVATE_SENTINEL" not in out
 assert hashlib.sha256(javasrc).hexdigest()=="896812d34727e35622e31a37c8d67b359ad1d7efb12eb470fe0f013d01eadf90"
 # No-argument exact engine ABI accepted; float-only aliases refused.
 checks=abi["CHECKS"]["com.maxenonyme.highseas.block.entity.BoatEngineBlockEntity"]
 expected=["public net.minecraft.world.SimpleContainer getFuelSlot();","public boolean hasDriver();","public boolean hasFuel();","public float getThrottle();","public float getSteer();"]
 assert all(sum(bool(re.fullmatch(p,x)) for x in expected)==1 for p in checks);cases+=1
 wrong=[x.replace('getThrottle()','getThrottle(float)').replace('getSteer()','getSteer(float)') for x in expected]
 assert not all(sum(bool(re.fullmatch(p,x)) for x in wrong)==1 for p in checks);cases+=1
 class Fake:
  def __init__(self,x):self.x=x
  def read_bytes(self):return self.x
 abi["validate_profile"](Fake(core),Fake(optional));cases+=1
 try:abi["validate_profile"](Fake(core+b' '),Fake(optional));raise AssertionError('modified profile accepted')
 except ValueError:cases+=1
 print(f"Naval294 synthetic parser/ABI cases={cases} passed; no runtime")
 return cases

if __name__=='__main__':
 from pathlib import Path
 import parse_naval294_result as parser
 import check_naval294_abi as abi
 import check_naval294_348_abi as abi348
 root=Path(__file__).resolve().parents[2]
 exercise(vars(parser),vars(abi),(root/'pack/core.index.json').read_bytes(),(root/'pack/optional.index.json').read_bytes(),(root/'tests/gametest-harness/src/naval294Probe/java/fr/tlc/lab/Naval294ReferenceTests.java').read_bytes())
 exercise(vars(parser),vars(abi348),(root/'pack/core.index.json').read_bytes(),(root/'lab/playable/candidates/naval294/naval-deep-seas-3.4.8-profile.json').read_bytes(),(root/'tests/gametest-harness/src/naval294Probe/java/fr/tlc/lab/Naval294ReferenceTests.java').read_bytes())

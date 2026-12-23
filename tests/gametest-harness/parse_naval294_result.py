#!/usr/bin/env python3
"""Naval294 initial assembly + settled-pose diagnostic only.
Allowlisted bounded markers, no raw log export, no claim of flotation.
"""
import math,re,sys
from pathlib import Path
PREFIX="TLC_NAVAL294_"
ISOLATION=PREFIX+"NETPID_LOOPBACK_ONLY"
STAGES=[
 PREFIX+"STAGE ORIGIN_OK",
 PREFIX+"STAGE CONTAINER_CLASS_LOAD_OK",
 PREFIX+"STAGE CONTAINER_HANDLE_RESOLVE_OK",
 PREFIX+"STAGE CONTAINER_INVOKE_OK",
 PREFIX+"STAGE CONTAINER_LOOKUP_OK",
 PREFIX+"STAGE CONTAINER_COUNTS loaded=0 occupied=0"]
INSTALL=PREFIX+"INSTALL_PASS guard=18060 solids=2319 waters=6003 hull=58"
ASSEMBLY=PREFIX+"ASSEMBLY_PASS hull=58 seats=3 engine=1 source_empty=58"
SCHEDULE=PREFIX+"SCHEDULE_ARMED callbacks=181"
FIRST_TICK=PREFIX+"FIRST_TICK tick=21"
BUILD_LIFECYCLE_REFUSED=PREFIX+"BUILD_LIFECYCLE_REFUSED"
BUILD_FAILURE=re.compile(PREFIX+r"BUILD_FAILURE stage=(?:BUILD_LIFECYCLE|NO_ACTORS|SOURCE_GUARD|CAPTURE|ASSEMBLE|IDENTITY|SOURCE_AFTER|RIG_IDENTITY|RIG_HULL|ENGINE_BE|ENGINE_INPUT|RIG_COUNTS|POSE_READ)")
DEC=r"(-?\d{1,8}\.\d{4})"
INITIAL=re.compile(PREFIX+"INITIAL relative_y="+DEC)
FINAL=re.compile(PREFIX+"SETTLED_POSE_DIAGNOSTIC_PASS samples=81 relative_y="+DEC+" drop="+DEC)
FINAL_GUARD_REFUSED=re.compile(PREFIX+"FINAL_GUARD_REFUSED tick=200 samples=81 role=(?:HULL_SOURCE_AIR|WATER|SOLID|GUARD_AIR) observed=(?:AIR|WATER_SOURCE|WATER_FLOW|OTHER) relative_y="+DEC+" drop="+DEC+" horizontal_drift="+DEC+" vertical_drift="+DEC)
TICK_FAILURE=re.compile(PREFIX+r"TICK_FAILURE tick=(?:2[1-9]|[3-9][0-9]|1[0-9]{2}|200) samples=(?:[0-9]|[1-7][0-9]|8[01]) stage=(?:SCHEDULE|NO_ACTORS|RIG_IDENTITY|RIG_HULL|ENGINE_BE|ENGINE_INPUT|RIG_COUNTS|POSE_READ|BOUNDS|SETTLE|FINAL_GUARD|FINAL_BAND)")
COUNTS=re.compile(PREFIX+r"STAGE CONTAINER_COUNTS loaded=[0-9]{1,3} occupied=[0-9]{1,3}")
SETUP_REFUSED=re.compile(PREFIX+r"SETUP_REFUSED step=(?:CONTAINER_CLASS_LOAD|CONTAINER_HANDLE_RESOLVE|CONTAINER_INVOKE|NULL_CONTAINER|CONTAINER_IDENTITY|CONTAINER_LOADS|CONTAINER_OCCUPANCY|FRESHNESS) cause=(?:WRONG_METHOD_TYPE|INACCESSIBLE_OBJECT|ILLEGAL_ARGUMENT|NO_CLASS_DEF|NO_METHOD|ACCESS|INVOCATION|CLASS_MISSING|LINKAGE|TYPE|NULL_VALUE|GUARD_OR_OTHER)")
MAX_LOG=16<<20
class Refused(Exception):pass
def need(test,reason):
 if not test:raise Refused(reason)
def markers(lines):
 return [line[line.index(PREFIX):] for line in lines if PREFIX in line]
def allowed(mark):
 return mark in (ISOLATION,*STAGES,INSTALL,SCHEDULE,ASSEMBLY,FIRST_TICK,BUILD_LIFECYCLE_REFUSED) or any(x.fullmatch(mark) for x in (COUNTS,INITIAL,FINAL,SETUP_REFUSED,FINAL_GUARD_REFUSED,TICK_FAILURE,BUILD_FAILURE))
def main(path,rc):
 # Read at most cap plus one byte; never print raw data.
 with path.open('rb') as f:raw=f.read(MAX_LOG+1)
 text=raw.decode('utf-8','replace');lines=text.splitlines();marks=markers(lines)
 try:
  need(len(raw)<=MAX_LOG,"LOG_LIMIT")
  need(rc==0,"GAME_OR_LAUNCH_FAILED")
  need(lines.count(ISOLATION)==1,"ISOLATION_MARKER_INVALID")
  need(not re.search(r"joined the game|logged in with entity id",text,re.I),"PLAYER_INTERFERENCE")
  verdict=[l for l in lines if re.search(r"\bAll \d+ required tests passed\b",l)]
  need(len(verdict)==1 and re.search(r"\bAll 2 required tests passed\b",verdict[0]) is not None
       and not any(re.search(r"required tests? failed|optional tests? failed|gametest.*(?:exception|crash)",l,re.I) for l in lines),"REQUIRED_TEST_VERDICT_INVALID")
  need(all(allowed(m) for m in marks),"UNEXPECTED_OR_MALFORMED_MARKER")
  need(len(marks)==1+len(STAGES)+6,"MARKER_COUNT")
  need(marks[:1+len(STAGES)]==[ISOLATION,*STAGES],"STAGE_MARKERS_INVALID")
  need(marks[1+len(STAGES):4+len(STAGES)]==[INSTALL,SCHEDULE,ASSEMBLY],"INSTALL_ASSEMBLY_ORDER_INVALID")
  a=INITIAL.fullmatch(marks[-3]);b=FINAL.fullmatch(marks[-1])
  need(a is not None and marks[-2]==FIRST_TICK and b is not None,"DIAGNOSTIC_MARKERS_INVALID")
  initial=float(a[1]);final=float(b[1]);drop=float(b[2])
  need(all(map(math.isfinite,(initial,final,drop))),"POSE_NONFINITE")
  # Source emits four decimals; the difference of two rounded endpoints
  # and rounded drop may differ by <= 0.00015. No weaker source threshold.
  need(-1.00005<=final<=1.50005 and drop>=1.49995 and abs(initial-final-drop)<=0.000151,
       "POSE_DIAGNOSTIC_BOUNDS_OR_CONSISTENCY")
  # Successful required test verdict must follow all marker emission, not a
  # forged earlier summary. Other non-marker log lines are not exported.
  last_marker=max(i for i,l in enumerate(lines) if PREFIX in l)
  verdict_i=lines.index(verdict[0]);need(verdict_i>last_marker,"VERDICT_ORDER_INVALID")
  print("TLC_NAVAL294_REAL_RESULT=SETTLED_POSE_DIAGNOSTIC_PASS required=2 hull=58 seats=3 engine=1 source_empty=58 samples=81 players=0")
  print(f"TLC_NAVAL294_METRICS relative_y={final:.4f} drop={drop:.4f} flotation_proof=0 clearance_proof=0 propulsion_proof=0")
 except Refused as e:
  print(f"TLC_NAVAL294_NOT_PROVEN reason={e} game_exit={rc}")
  categories=[name for name,needle in [
   ("registry","registry block absent"),("guard","exact fixture state differs"),("capture","dry capture volume changed"),
   ("identity","assembly identity changed"),("engine","unexpected fuel/driver/input state"),("occupancy","no players or external entities permitted"),
   ("settle","no-input pose did not settle"),("descent","no settled surface-band descent observed"),
   ("bounds","body escaped conservative diagnostic bounds"),("runtime_exception","ReflectiveOperationException"),
   ("container","Pinned container setup refused")] if needle in text]
  print("TLC_NAVAL294_CATEGORIES="+",".join(categories or ["unknown"]))
  safe=[m for m in marks if allowed(m)]
  # Stage/refusal markers only, bounded; no untrusted raw content or coordinates.
  for mark in safe[:16]+safe[-4:] if len(safe)>16 else safe:print("TLC_NAVAL294_DIAGNOSTIC_ONLY "+mark)
  raise SystemExit(3)
if __name__=="__main__":
 if len(sys.argv)!=3:raise SystemExit(2)
 try:rc=int(sys.argv[2])
 except ValueError:raise SystemExit(2)
 if not -255<=rc<=255:raise SystemExit(2)
 main(Path(sys.argv[1]),rc)

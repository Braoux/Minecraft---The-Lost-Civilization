#!/usr/bin/env python3
"""Read only bounded synthetic GameTest markers. No raw log export."""
import math,re,sys,uuid
from pathlib import Path
NUM=r"(-?\d+\.\d+)"
UID=r"([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})"
ROW=re.compile(r"TLC_GROUND289_BALANCED tick=(40|60|140) role=(candidate|control) uuid="+UID+r" x="+NUM+r" y="+NUM+r" z="+NUM+r" horizontal="+NUM+r" burn=(\d+) engine_rpm="+NUM+r" rear_left="+NUM+r" rear_right="+NUM+r" original_tires=4")
DRIVE=re.compile(r"TLC_GROUND289_BALANCED_DRIVE tick=(\d+) role=(candidate|control) uuid="+UID+r" burn=(\d+) gen="+NUM+r" motor="+NUM+r" input="+NUM+r" axle="+NUM+r" front_left="+NUM+r" front_right="+NUM+r" rear_left="+NUM+r" rear_right="+NUM+r" brake_mask=(\d+) signal_mask=(\d+)")
EXT=re.compile(r"TLC_GROUND289_BALANCED_EXTENSION tick=(60|140) uuid="+UID+r" wheel=([0-3]) value="+NUM)
FINAL=re.compile(r"TLC_GROUND289_BALANCED_DIAGNOSTIC from=60 to=140 horizontal="+NUM)
STAGE=re.compile(r"TLC_GROUND289_BALANCED_STAGE (?:PRECONTAINER|CONTAINER_CLASS_LOAD_OK|CONTAINER_HANDLE_RESOLVE_OK|CONTAINER_INVOKE_OK|CONTAINER_LOOKUP_OK|CONTAINER_COUNTS loaded=[0-9]{1,3} occupied=[0-9]{1,3}|ORIGIN_CONTROLLER_OK|BUILD_PAIR|PAIR_IDENTIFIED|SAMPLE tick=(?:20|40|60|140))")
PHYS_PREFIX="TLC_GROUND289_BALANCED_STAGE PHYSICS_"
PHYS_TICKS=(20,40,41,45,50,60,100,140)
ORIGIN=re.compile(r"TLC_GROUND289_BALANCED_STAGE NEAR_ORIGIN x=(-?\d{1,3}) z=(-?\d{1,3})")
FOOTPRINT=re.compile(r"TLC_GROUND289_BALANCED_STAGE WORLD_FOOTPRINT powered_projection="+NUM+r" control="+NUM)
NATIVE_PASSED="TLC_GROUND289_BALANCED_STAGE NATIVE_VERDICT passed=1 failed=0"
NATIVE_FAILED="TLC_GROUND289_BALANCED_STAGE NATIVE_VERDICT passed=0 failed=1"
PTICK=r"(20|40|41|45|50|60|100|140)"
ROLE=r"(candidate|control)"
PDEC=r"-?\d{1,15}\.\d{5,7}"
PVEC=PDEC+r","+PDEC+r","+PDEC
BODY=re.compile(PHYS_PREFIX+r"BODY tick="+PTICK+r" role="+ROLE+r" handle=valid backend=(?:rapier|static|other) pose="+PVEC+r" linear="+PVEC)
WHEEL=re.compile(PHYS_PREFIX+r"WHEEL tick="+PTICK+r" role="+ROLE+r" wheel=([0-3]) extension="+PDEC+r" last_friction="+PDEC+r" yaw="+PDEC+r" last_queued_local="+PVEC+r" last_submitted_local_batch="+PVEC)
PHYS_REFUSED=re.compile(PHYS_PREFIX+r"REFUSED tick="+PTICK+r" role="+ROLE+r" cause=(?:missing_handle|removed_body|abi_or_value)")
PHYS_ORDER=[(str(tick),role,index) for tick in PHYS_TICKS for role in ("candidate","control") for index in ("0","1","2","3",None)]
LANE=re.compile(r"TLC_GROUND289_BALANCED_INCONCLUSIVE lane uuid="+UID+r" x="+NUM+r" y="+NUM+r" z="+NUM)
FLOOR=re.compile(r"TLC_GROUND289_BALANCED_INCONCLUSIVE floor uuid="+UID+r" pos=BlockPos\{x=-?\d+, y=-?\d+, z=-?\d+\}")
PASS="TLC_GROUND289_BALANCED_PASS pair=2 powered_window=60-140 rpm_samples=81 rear_pair_signed=1 neutral_signals=1 endpoint_positive=1 control_bounded=1"
ISOLATION="TLC_GROUND289_BALANCED_NETPID_LOOPBACK_ONLY"
SETUP_REFUSED=re.compile(r"TLC_GROUND289_BALANCED_SETUP_REFUSED step=(?:CONTAINER_LOOKUP|CONTAINER_CLASS_LOAD|CONTAINER_HANDLE_RESOLVE|CONTAINER_INVOKE|CONTAINER_IDENTITY|NULL_CONTAINER|CONTAINER_LOADS|CONTAINER_OCCUPANCY|FRESHNESS|ORIGIN_CONTROLLER) cause=(?:NO_METHOD|ACCESS|INVOCATION|CLASS_MISSING|NO_CLASS_DEF|LINKAGE|TYPE|WRONG_METHOD_TYPE|ILLEGAL_ARGUMENT|INACCESSIBLE_OBJECT|NULL_VALUE|GUARD_OR_OTHER)")
ALLOW=(ROW,DRIVE,EXT,FINAL,STAGE,LANE,FLOOR,SETUP_REFUSED)
SETUP_OK=["TLC_GROUND289_BALANCED_STAGE PRECONTAINER","TLC_GROUND289_BALANCED_STAGE CONTAINER_CLASS_LOAD_OK",
          "TLC_GROUND289_BALANCED_STAGE CONTAINER_HANDLE_RESOLVE_OK","TLC_GROUND289_BALANCED_STAGE CONTAINER_INVOKE_OK","TLC_GROUND289_BALANCED_STAGE CONTAINER_LOOKUP_OK",
          "TLC_GROUND289_BALANCED_STAGE CONTAINER_COUNTS loaded=0 occupied=0","TLC_GROUND289_BALANCED_STAGE ORIGIN_CONTROLLER_OK"]
MAX_LOG=16<<20
class Refused(Exception):pass
def need(test,reason):
 if not test:raise Refused(reason)
def markers(lines):
 return [line[line.index("TLC_GROUND289_BALANCED_"):] if "TLC_GROUND289_BALANCED_" in line else line[line.index("TLC_GROUND289_BALANCED "):] for line in lines if "TLC_GROUND289_BALANCED_" in line or "TLC_GROUND289_BALANCED " in line]
def physics_prefix(marks):
 rows=[]
 terminal=False
 for mark in marks:
  if not mark.startswith(PHYS_PREFIX):continue
  if terminal:return rows,"invalid"
  if len(rows)>=len(PHYS_ORDER): return rows,"invalid"
  t,role,index=PHYS_ORDER[len(rows)]
  if refused:=PHYS_REFUSED.fullmatch(mark):
   if refused.groups()==(t,role):
    rows.append(mark);terminal=True;continue
   return rows,"invalid"
  if index is None:
   m=BODY.fullmatch(mark);expected=(t,role)
  else:
   m=WHEEL.fullmatch(mark);expected=(t,role,index)
  if not m or m.groups()!=expected:return rows,"invalid"
  rows.append(mark)
 return rows,"refused" if terminal else "complete" if len(rows)==len(PHYS_ORDER) else "missing"
def main(path,rc):
 with path.open('rb') as f:raw=f.read(MAX_LOG+1)
 lines=raw.decode('utf-8','replace').splitlines();marks=markers(lines)
 physics,physics_status=physics_prefix(marks) if len(raw)<=MAX_LOG else ([],"invalid")
 try:
  need(len(raw)<=MAX_LOG,"LOG_LIMIT")
  need(rc==0,"GAME_OR_LAUNCH_FAILED")
  need(physics_status=="complete","PHYSICS_SEQUENCE_"+physics_status.upper())
  need(lines.count(ISOLATION)==1,"ISOLATION_MARKER_INVALID")
  need(not re.search(r"joined the game|logged in with entity id",raw.decode('utf-8','replace'),re.I),"PLAYER_INTERFERENCE")
  origin=[m for m in marks if ORIGIN.fullmatch(m)]
  footprint=[m for m in marks if FOOTPRINT.fullmatch(m)]
  need(len(origin)==len(footprint)==1,"WORLD_WITNESS_MISSING_OR_DUPLICATED")
  need(all(abs(int(v))<=80 for v in ORIGIN.fullmatch(origin[0]).groups()),"NEAR_ORIGIN_INVALID")
  powered_projection,control_projection=map(float,FOOTPRINT.fullmatch(footprint[0]).groups())
  need(math.isfinite(powered_projection) and 1<=powered_projection<=24
       and 0<=control_projection<=.20,"WORLD_FOOTPRINT_INVALID")
  need(marks.count(NATIVE_PASSED)==1 and NATIVE_FAILED not in marks
       and marks.count(PASS)==1 and [m for m in marks if STAGE.fullmatch(m)
        or m in (*origin,*footprint,PASS,NATIVE_PASSED)]==[
        *SETUP_OK,*origin,"TLC_GROUND289_BALANCED_STAGE BUILD_PAIR",
        "TLC_GROUND289_BALANCED_STAGE PAIR_IDENTIFIED",
        *[f"TLC_GROUND289_BALANCED_STAGE SAMPLE tick={t}" for t in (20,40,60,140)],
        *footprint,PASS,NATIVE_PASSED],"NATIVE_VERDICT_OR_STAGE_INVALID")
  obs={};ids={};drive=[];extensions={};final=[]
  for mark in marks:
   if mark in (ISOLATION,PASS,NATIVE_PASSED,*origin,*footprint) or STAGE.fullmatch(mark) or BODY.fullmatch(mark) or WHEEL.fullmatch(mark):continue
   if m:=ROW.fullmatch(mark):
    t,role,identity,*raw=m.groups();k=(int(t),role);v=tuple(map(float,raw))
    need(k not in obs and uuid.UUID(identity).int!=0 and ids.setdefault(role,identity)==identity and all(map(math.isfinite,v)),"ROW_IDENTITY")
    obs[k]=v
   elif m:=DRIVE.fullmatch(mark):
    tick,role,identity,*raw=m.groups();v=tuple(map(float,raw));need(all(map(math.isfinite,v)),"DRIVE_NONFINITE")
    drive.append((int(tick),role,identity,*v))
   elif m:=EXT.fullmatch(mark):
    t,identity,w,val=m.groups();k=(int(t),identity,int(w));v=float(val)
    need(k not in extensions and math.isfinite(v),"EXTENSION_INVALID");extensions[k]=v
   elif m:=FINAL.fullmatch(mark):final.append(float(m[1]))
   else:raise Refused("UNEXPECTED_OR_MALFORMED_MARKER")
  need(set(obs)=={(t,r) for t in (40,60,140) for r in ("candidate","control")} and len(set(ids.values()))==2,"OBSERVATIONS_INCOMPLETE")
  need([(tick,role) for tick,role,*_ in drive]==[(t,r) for t in range(60,141) for r in ("control","candidate")],"DRIVE_WINDOW_TICKS_INVALID")
  sign=None;sample={}
  def close(a,b):return abs(a-b)<=0.101
  for tick,role,identity,burn,gen,motor,inp,axle,fl,fr,rl,rr,brake,signal in drive:
   need(identity==ids[role] and brake==signal==0,"DRIVE_IDENTITY_OR_SIGNAL")
   if role=="control":
    need(burn==0 and all(close(v,0) for v in (gen,motor,inp,axle,fl,fr,rl,rr)),"CONTROL_DRIVE_NOT_IDLE")
   else:
    need(burn>0 and close(abs(gen),32) and close(motor,gen) and close(inp,motor)
      and close(axle,-inp) and close(rl,axle) and close(rr,axle) and close(rl,rr)
      and close(fl,0) and close(fr,0),"SIGNED_DRIVE_PATH_INVALID")
    current=math.copysign(1,gen)
    if sign is None:sign=current
    need(current==sign,"DRIVE_SIGN_CHANGED")
   sample[tick,role]=(burn,gen,rl,rr)
  need(set(extensions)=={(t,identity,w) for t in (60,140) for identity in ids.values() for w in range(4)},"EXTENSIONS_INCOMPLETE")
  def horizontal(a,b):return math.hypot(a[0]-b[0],a[2]-b[2])
  for (t,r),v in obs.items():
   x,y,z,d,burn,engine,rl,rr=v
   base=obs[(60 if t==140 else t,r)]
   need(abs(horizontal(v,base)-d)<0.00004,"ENDPOINT_DISTANCE_INCONSISTENT")
   if r=="control" or t==40:
    need(burn==0 and abs(engine)<=0.1005 and abs(rl)<=0.1005 and abs(rr)<=0.1005,"CONTROL_NOT_IDLE")
   else:need(burn>0 and abs(abs(engine)-32)<=0.1005 and close(rl,rr) and close(rl,-engine),"POWER_ENDPOINT_WRONG")
   if t in (60,140):need(all(abs(a-b)<=.001 for a,b in zip((burn,engine,rl,rr),sample[t,r],strict=True)),"ENDPOINT_DRIVE_MISMATCH")
  for r in ("candidate","control"):
   initial=obs[40,r];power_start=obs[60,r];end=obs[140,r]
   bound=0.20 if r=="control" else 0.50
   need(max(abs(power_start[1]-initial[1]),abs(end[1]-initial[1]),abs(end[1]-power_start[1]))<=bound+0.00002,"VERTICAL_BOUND")
   if r=="control":
    need(max(horizontal(power_start,initial),horizontal(end,initial),horizontal(end,power_start))<=0.20002,"CONTROL_DRIFT")
  target=horizontal(obs[140,"candidate"],obs[60,"candidate"])
  need(len(final)==1 and math.isfinite(final[0]) and abs(target-final[0])<0.00004 and target>=0.99998,"POWERED_ENDPOINT")
  print("TLC_GROUND289_BALANCED_REAL_RESULT=PASS native_tests=1 paired_rigs=2 rpm_samples=81 paired_drive_samples=162 powered_window=60-140 players=0")
  print(f"TLC_GROUND289_BALANCED_METRICS candidate_horizontal={target:.5f} control_horizontal={horizontal(obs[140,'control'],obs[60,'control']):.5f} extension_samples={len(extensions)} contact_proof=0 player_vehicle_proof=0")
  for mark in marks:
   if ROW.fullmatch(mark) or FINAL.fullmatch(mark):print(mark)
  print(origin[0]);print(footprint[0]);print(NATIVE_PASSED)
  for mark in physics:print(mark)
 except Refused as e:
  print(f"TLC_GROUND289_BALANCED_NOT_PROVEN reason={e} game_exit={rc} physics={physics_status}")
  text="\n".join(lines)
  categories=[name for name,needle in [
   ("lane","exited finite lane"),("balance","both rigs must settle"),("clearance","sampled floor or clearance changed"),
   ("Sable isolation","dimension must be fresh"),("below threshold","insufficient X/Z endpoint displacement"),
   ("signed drivetrain","balanced signed drivetrain RPM path failed"),("neutral signal","braking or steering signal invalidates"),("direction","balanced engine direction changed"),("vertical","vertical motion exceeded"),
   ("runtime exception","ReflectiveOperationException")] if needle in text]
  print("TLC_GROUND289_BALANCED_CATEGORIES="+",".join(categories or ["unknown"]))
  safe=[m for m in marks if any(p.fullmatch(m) for p in ALLOW)]
  stages=[m for m in safe if STAGE.fullmatch(m)]
  for m in stages[:16]+[m for m in safe if not STAGE.fullmatch(m)][-24:]:print("TLC_GROUND289_BALANCED_DIAGNOSTIC_ONLY "+m)
  for m in [m for m in marks if (ORIGIN.fullmatch(m) and all(abs(int(v))<=80 for v in ORIGIN.fullmatch(m).groups())) or m==NATIVE_FAILED][:2]:
   print("TLC_GROUND289_BALANCED_DIAGNOSTIC_ONLY "+m)
  for m in physics:print("TLC_GROUND289_BALANCED_DIAGNOSTIC_ONLY "+m)
  raise SystemExit(3)
if __name__=="__main__":
 if len(sys.argv)!=3:raise SystemExit(2)
 main(Path(sys.argv[1]),int(sys.argv[2]))

#!/usr/bin/env python3
"""Strict ordered Air407 synthetic native result reader. No raw log export."""
import re,sys
from pathlib import Path
MAX_LOG=16<<20
PREFIX="TLC_AIR407_"
MARKS=[PREFIX+s for s in ("NEAR_ORIGIN","LIFT_SETTING_32","CONVENTION_352","BALANCE_IDLE","LEVITITE_BALANCE","LIFT_REQUESTED","BALANCE_ACTIVE","FORCE_UP","PREFORWARD_DWELL","TAKEOFF","FORCE_NORTH","FORWARD_PROGRESS","FORWARD","COAST_RPM_FIRST","COAST_SETTLED_FIRST","FIRST_TURN","COAST_RPM_REVERSE","COAST_SETTLED_REVERSE","REVERSE_TURN","LIFT_PULSES","COAST_ALL_RPM","STOP_AND_SETTLE","NATIVE_VERDICT passed=1 failed=0")]
ISOLATION=PREFIX+"NETPID_LOOPBACK_ONLY"
# Log messages may be bare stdout or Minecraft's STDOUT logger. No substring
# matches in arbitrary exception text. Exact source markers contain no user data.
LOGGER=re.compile(r"^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_AIR407_[A-Za-z0-9_=,. -]+)$")
GATES=set(["PLAYERS","CONTAINER","ORIGIN","ORIGIN_LANE","ROTATION","SETUP_FLOOR","SETUP_CLEAR","SOURCE_STATE","ASSEMBLY","IDENTITY","SOURCE_AIR","MAPPED_BE","MAPPED_LEVER","LEVER","LEVER_CHANGE","CONVENTION","CONVENTION_COUNT","MAPPED_STATE","SCALE","ROLL","HULL_LANE","FLOOR","HULL_CLEAR","HULL_COUNT","POSE_VALUE","CENTER_LANE","PITCH","PRE_FORWARD_PITCH","ENTITY","CONTROL","CLUTCH","HORIZONTAL_VALUE","HORIZONTAL_DRIVE","HORIZONTAL_STOP","MOTOR","PROP_VALUE","PROP_DRIVE","PROP_STOP","COAST_RPM","IDLE_DRIFT","TAKEOFF","HEIGHT","FORWARD","FORWARD_DIRECTION","FIRST_TURN","REVERSE_TURN","STOP_SETTLE","LOW_CENTER","MOTOR_SETTING","MOTOR_ISOLATION","LIFT_OVERSHOOT","PROP_DIRECTION","SCALED_THRUST","MASS_BALANCE","BALANCE_MASS","BALANCE_LOCAL_UNIT","BALANCE_WORLD_DIRECTION","BALANCE_WORLD_OFFSET","LEVITITE_BALANCE","OTHER_GUARD","ABI_OR_OTHER"])
VALUE=r"(?:NA|-?\d{1,6}\.\d{4})"
QUAD=VALUE+r"(?:,"+VALUE+r"){3}"
FAILURE=re.compile(r"TLC_AIR407_FAILURE tick=(\d{1,3}) gate=([A-Z_]+) lever=(NA|[0-7]) clutch=(NA|[0-9]|1[0-5]) motor=("+QUAD+r") prop=("+QUAD+r") thrust=("+QUAD+r") scaled=("+QUAD+r") airflow=("+QUAD+r") pressure=("+QUAD+r") dy=("+VALUE+r") dxz=("+VALUE+r") up=("+VALUE+r") min_y=("+VALUE+r") max_y=("+VALUE+r") mass=("+VALUE+r") com_dx=("+VALUE+r") com_dz=("+VALUE+r") com_offset=("+VALUE+r") com_y=("+VALUE+r") pitch_y=("+VALUE+r") angular_x=("+VALUE+r") angular_y=("+VALUE+r") angular_z=("+VALUE+r") horizontal_moment_x=("+VALUE+r") world_lift_up=("+VALUE+r") world_lift_side=("+VALUE+r") world_line_offset=("+VALUE+r") phase_forward=("+VALUE+r")")
FAIL_VERDICT=PREFIX+"NATIVE_VERDICT passed=0 failed=1"
PULSE=re.compile(r"TLC_AIR407_LIFT_PULSES count=(0|[1-9]|[1-6][0-9]|7[0-8])")
SETUP=re.compile(r"TLC_AIR407_SETUP_REFUSED gate=([A-Z_]+)")
PAIR=r"(-?\d{1,6}\.\d{4}),(-?\d{1,6}\.\d{4})"
FORCE=re.compile(r"TLC_AIR407_FORCE_(UP|NORTH) rpm="+PAIR+r" raw="+PAIR+r" scaled="+PAIR+r" airflow="+PAIR+r" pressure="+PAIR)

BALANCE=re.compile(r"TLC_AIR407_BALANCE_(IDLE|ACTIVE) mass=(\d{1,6}\.\d{4}) dx=(-?\d{1,6}\.\d{4}) dz=(-?\d{1,6}\.\d{4}) offset=(\d{1,6}\.\d{4}) direction_up=(\d{1,6}\.\d{4}) world_offset=(\d{1,6}\.\d{4}) world_side=(\d{1,6}\.\d{4})")
DWELL=re.compile(r"TLC_AIR407_PREFORWARD_DWELL samples=([3-6]) com_y=(\d{1,2}\.\d{4}) horizontal_arm_y=(-?\d{1,2}\.\d{4})")
LEVITITE=re.compile(r"TLC_AIR407_LEVITITE_BALANCE cells=4 com_y=(\d{1,2}\.\d{4}) centroid_y=(\d{1,2}\.\d{4}) above_com=(\d{1,2}\.\d{4}) offset=(\d{1,6}\.\d{4})")
PROGRESS=re.compile(r"TLC_AIR407_FORWARD_PROGRESS tick=110 along=(-?\d{1,6}\.\d{4})")
FORWARD_DISTANCE=re.compile(r"TLC_AIR407_FORWARD tick=130 along=(-?\d{1,6}\.\d{4})")
COAST_RPM=re.compile(r"TLC_AIR407_COAST_RPM tick=(134|178) left=(-?\d{1,6}\.\d{4}) right=(-?\d{1,6}\.\d{4})")
COAST_SETTLED=re.compile(r"TLC_AIR407_COAST_SETTLED tick=(172|216) rpm=(-?\d{1,6}\.\d{4}) raw=(-?\d{1,6}\.\d{4}) scaled=(-?\d{1,6}\.\d{4})")
COAST_ALL_RPM=re.compile(r"TLC_AIR407_COAST_ALL_RPM tick=222 rpm="+PAIR+","+PAIR)
def normalize(mark):
    if m:=COAST_RPM.fullmatch(mark):
        left,right=map(float,m.groups()[1:])
        if m[1]=="134" and .1<abs(left)<=100000 and right==0:return PREFIX+"COAST_RPM_FIRST"
        if m[1]=="178" and left==0 and .1<abs(right)<=100000:return PREFIX+"COAST_RPM_REVERSE"
    if m:=COAST_SETTLED.fullmatch(mark):
        rpm,raw,scaled=map(float,m.groups()[1:])
        if abs(rpm)<.1 and abs(raw)<.05 and abs(scaled)<.05:
            return PREFIX+("COAST_SETTLED_FIRST" if m[1]=="172" else "COAST_SETTLED_REVERSE")
    if m:=COAST_ALL_RPM.fullmatch(mark):
        if all(float(v)==0 for v in m.groups()):return PREFIX+"COAST_ALL_RPM"
    if m:=FORWARD_DISTANCE.fullmatch(mark):
        if .5<=float(m[1])<=100000:return PREFIX+"FORWARD"
    if m:=PROGRESS.fullmatch(mark):
        if .02<=float(m[1])<=100000:return PREFIX+"FORWARD_PROGRESS"

    if m:=LEVITITE.fullmatch(mark):
        cy,centroid,gap,offset=map(float,m.groups())
        if 0<=cy<=4 and abs(centroid-2.5)<=.0001 and gap>=.25 and abs(gap-(centroid-cy))<=.0002 and 0<=offset<=.20:return PREFIX+"LEVITITE_BALANCE"

    if m:=DWELL.fullmatch(mark):
        cy,arm=map(float,m.groups()[1:])
        if 0<=cy<=4 and abs(arm-(1.5-cy))<=.0002:return PREFIX+"PREFORWARD_DWELL"

    if m:=BALANCE.fullmatch(mark):
        mass,dx,dz,offset,up,world_offset,side=map(float,m.groups()[1:])
        limit=.20 if m[1]=="IDLE" else .25
        if 0<mass<=100000 and 0<=offset<=limit and abs(offset-(dx*dx+dz*dz)**.5)<=.0002 and .99<=up<=1.01 and 0<=world_offset<=limit and 0<=side<=.02:
            return PREFIX+"BALANCE_"+m[1]
    if PULSE.fullmatch(mark):return PREFIX+"LIFT_PULSES"
    if m:=FORCE.fullmatch(mark):
        v=list(map(float,m.groups()[1:]))
        if (all(.1<abs(x)<=100000 for x in v[:2])
            and all(-100000<=x<-.01 for x in v[2:4])
            and all(.01<x<=100000 for x in v[4:6])
            and all(0<x<=1 for x in v[6:8])
            and all(0<x<=100000 for x in v[8:10])):
            return PREFIX+"FORCE_"+m[1]
    if mark in tuple(PREFIX+x for x in ("FORWARD_PROGRESS","FORWARD","COAST_RPM_FIRST","COAST_RPM_REVERSE","COAST_SETTLED_FIRST","COAST_SETTLED_REVERSE","COAST_ALL_RPM")):return "INVALID_FORWARD_MARKER"
    return mark
def forces_present(raw):
    marks=[]
    for line in raw.decode("utf-8",errors="strict").splitlines():
        if line.startswith(PREFIX):mark=line
        elif m:=LOGGER.fullmatch(line):mark=m.group(1)
        else:continue
        if FORCE.fullmatch(mark) and normalize(mark) in (PREFIX+"FORCE_UP",PREFIX+"FORCE_NORTH"):marks.append(mark)
    return marks

def actual_pulses(raw):
    lines=raw.decode("utf-8",errors="strict").splitlines();counts=[]
    for line in lines:
        if line.startswith(PREFIX):mark=line
        elif m:=LOGGER.fullmatch(line):mark=m.group(1)
        else:continue
        if m:=PULSE.fullmatch(mark):counts.append(int(m[1]))
    return counts[0] if len(counts)==1 else None

def diagnostic(raw):
    if len(raw)>MAX_LOG:return None
    try:lines=raw.decode("utf-8",errors="strict").splitlines()
    except UnicodeError:return None
    seen=[]
    for line in lines:
        if line.startswith(PREFIX):mark=line
        elif m:=LOGGER.fullmatch(line):mark=m.group(1)
        elif PREFIX in line:return None
        else:continue
        seen.append(normalize(mark))
    setup=[(i,SETUP.fullmatch(m),m) for i,m in enumerate(seen) if m.startswith(PREFIX+"SETUP_REFUSED ")]
    if setup:
        if len(setup)!=1:return None
        i,m,mark=setup[0]
        if m and m[1] in GATES and 1<=i<=3 and seen[:i]==[ISOLATION,*MARKS][:i] and seen[i+1:] in ([],[FAIL_VERDICT]):return mark
        return None
    rows=[(i,FAILURE.fullmatch(m),m) for i,m in enumerate(seen) if m.startswith(PREFIX+"FAILURE ")]
    if len(rows)!=1:return None
    i,m,mark=rows[0]
    if m is None or not 1<=i<len([ISOLATION,*MARKS]) or seen[:i]!=[ISOLATION,*MARKS][:i] or seen[i+1:] not in ([],[FAIL_VERDICT]):return None
    tick=int(m[1])
    if not 20<=tick<=296 or tick%2 or m[2] not in GATES:return None
    vals=[v for part in m.groups()[4:] for v in part.split(",") if v!="NA"]
    if any(abs(float(v))>100000 for v in vals):return None
    return mark

PLAYER=re.compile(r"joined the game|logged in with entity id",re.I)
STOP=re.compile(r"\bStopping server\b")
SAVE=re.compile(r"\bAll dimensions are saved\b")
def result(raw,rc):
    if len(raw)>MAX_LOG:return False,"LOG_LIMIT",0
    try:lines=raw.decode("utf-8",errors="strict").splitlines()
    except UnicodeError:return False,"LOG_ENCODING",0
    seen=[];indices=[]
    for i,line in enumerate(lines):
        if line.startswith(PREFIX):mark=line
        elif m:=LOGGER.fullmatch(line):mark=m.group(1)
        elif PREFIX in line:return False,"MALFORMED_MARKER",len(seen)
        else:continue
        seen.append(normalize(mark));indices.append(i)
    sequence=[ISOLATION,*MARKS]
    count=0
    for a,b in zip(seen,sequence):
        if a!=b:break
        count+=1
    if rc!=0:return False,"NATIVE_EXIT",count
    if any(PLAYER.search(l) for l in lines):return False,"PLAYER_INTERFERENCE",count
    if seen!=sequence or actual_pulses(raw) is None or len(forces_present(raw))!=2:return False,"STAGE_SEQUENCE",count
    # Verifiable normal stop after the listener's terminal verdict, not just 0 exit.
    stops=[i for i in range(indices[-1]+1,len(lines)) if STOP.search(lines[i])]
    if len(stops)!=1:return False,"STOP_MISSING",count
    saves=[i for i in range(stops[0]+1,len(lines)) if SAVE.search(lines[i])]
    if len(saves)!=1:return False,"SAVE_MISSING",count
    return True,"PASS",count
def main(path,rc):
    try:
        if path.is_symlink() or not path.is_file():raise ValueError()
        with path.open("rb") as f:raw=f.read(MAX_LOG+1)
        ok,reason,n=result(raw,rc)
    except Exception:ok,reason,n=False,"LOG_READ_REFUSED",0
    if ok:
        for line in raw.decode("utf-8").splitlines():
            mark=line if line.startswith(PREFIX) else (m.group(1) if (m:=LOGGER.fullmatch(line)) else "")
            if (BALANCE.fullmatch(mark) or DWELL.fullmatch(mark) or LEVITITE.fullmatch(mark) or PROGRESS.fullmatch(mark) or FORWARD_DISTANCE.fullmatch(mark) or COAST_RPM.fullmatch(mark) or COAST_SETTLED.fullmatch(mark) or COAST_ALL_RPM.fullmatch(mark)) and normalize(mark) in (PREFIX+"BALANCE_IDLE",PREFIX+"BALANCE_ACTIVE",PREFIX+"PREFORWARD_DWELL",PREFIX+"LEVITITE_BALANCE",PREFIX+"FORWARD_PROGRESS",PREFIX+"FORWARD",PREFIX+"COAST_RPM_FIRST",PREFIX+"COAST_RPM_REVERSE",PREFIX+"COAST_SETTLED_FIRST",PREFIX+"COAST_SETTLED_REVERSE",PREFIX+"COAST_ALL_RPM"):print(mark)
        for row in forces_present(raw):print(row)
        print(f"TLC_AIR407_NATIVE_PASS near_origin=1 corner_checks=352 lift_vertical_rpm=32 horizontal_rpm=16 polarity_reversed=4 balanced_geometry=1 lift_pulses={actual_pulses(raw)} ascent=1 forward=1 opposite_yaw=1 low_stationary=1 players=0 explicit_player_pilot=0")
        return 0
    print(f"TLC_AIR407_NATIVE_NOT_PROVEN reason={reason} ordered_markers={n} game_exit={rc if -255<=rc<=255 else 'other'}")
    row=diagnostic(raw) if "raw" in locals() else None
    if row is not None:print(row)
    return 2
if __name__=="__main__":
    if len(sys.argv)!=3:raise SystemExit(2)
    raise SystemExit(main(Path(sys.argv[1]),int(sys.argv[2])))

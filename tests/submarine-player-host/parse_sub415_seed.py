#!/usr/bin/env python3
"""Strict #415 setup-only log verification, no native execution or raw log export."""
import re
MAX_LOG=8<<20
P="TLC_SUB415_"
ISOLATION=P+"HOST_NAMESPACE_LOOPBACK_ONLY"
MARKS=[ISOLATION,
  P+"HOST_ARMED tickets=16 players=0",
  P+"DRY_NO_MOTOR_PASS static=4117 hull=199 signs=4 pumps=2 tanks=2 target_zero=1",
  P+"DRY_MOTOR_STOP_PASS hull=203 motors=4 pump_rpm_zero=1 prop_thrust_zero=1",
  P+"ASSEMBLY_PASS cells=203 corners=1624 same_uuid=1",
  P+"WET_INSTALL_PASS water=17383 wet_ladders=32",
  P+"STATION_SETUP_ONLY_PASS samples=21 same_uuid=1 corners=1624 players=0 dive=0 player_ready=0 reset=0"]
LOGGER=re.compile(r"^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_SUB415_[A-Za-z0-9_= -]+)$")
PLAYER=re.compile(r"joined the game|logged in with entity id",re.I)
STOP=re.compile(r"\bStopping server\b")
SAVE=re.compile(r"\bAll dimensions are saved\b")
REFUSED={"host_guard","chunk_wait","dry_preflight","dry_install","dry_no_motor","dry_motor_stop","assembly","wet_install","wet_observation"}
def parse(raw,rc):
    if len(raw)>MAX_LOG:return False,"LOG_LIMIT",0
    try:lines=raw.decode("utf-8","strict").splitlines()
    except UnicodeError:return False,"LOG_ENCODING",0
    if any(PLAYER.search(l) for l in lines):return False,"PLAYER_INTERFERENCE",0
    seen=[];indices=[]
    for i,line in enumerate(lines):
        if line.startswith(P):mark=line
        elif m:=LOGGER.fullmatch(line):mark=m.group(1)
        elif P in line:return False,"MALFORMED_MARKER",len(seen)
        else:continue
        seen.append(mark);indices.append(i)
    count=0
    for a,b in zip(seen,MARKS):
        if a!=b:break
        count+=1
    if len(seen)==count+1 and seen[-1].startswith(P+"STATION_REFUSED stage="):
        stage=seen[-1].removeprefix(P+"STATION_REFUSED stage=")
        if stage in REFUSED:return False,"REFUSED_"+stage,count
    if rc!=0:return False,"NATIVE_EXIT",count
    if seen!=MARKS:return False,"STAGE_SEQUENCE",count
    stop=[i for i in range(indices[-1]+1,len(lines)) if STOP.search(lines[i])]
    if len(stop)!=1:return False,"STOP_COUNT",count
    saved=[i for i in range(stop[0]+1,len(lines)) if SAVE.search(lines[i])]
    if len(saved)!=1:return False,"SAVE_COUNT_OR_ORDER",count
    return True,"PASS",count

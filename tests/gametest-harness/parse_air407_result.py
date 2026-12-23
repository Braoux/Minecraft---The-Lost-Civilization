#!/usr/bin/env python3
"""Strict ordered Air407 synthetic native result reader. No raw log export."""
import re,sys
from pathlib import Path
MAX_LOG=16<<20
PREFIX="TLC_AIR407_"
MARKS=[PREFIX+s for s in ("NEAR_ORIGIN","CONVENTION_352","LIFT_REQUESTED","TAKEOFF","FORWARD","FIRST_TURN","REVERSE_TURN","STOP_AND_SETTLE","NATIVE_VERDICT passed=1 failed=0")]
ISOLATION=PREFIX+"NETPID_LOOPBACK_ONLY"
# Log messages may be bare stdout or Minecraft's STDOUT logger. No substring
# matches in arbitrary exception text. Exact source markers contain no user data.
LOGGER=re.compile(r"^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_AIR407_[A-Za-z0-9_= -]+)$")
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
        seen.append(mark);indices.append(i)
    sequence=[ISOLATION,*MARKS]
    count=0
    for a,b in zip(seen,sequence):
        if a!=b:break
        count+=1
    if rc!=0:return False,"NATIVE_EXIT",count
    if any(PLAYER.search(l) for l in lines):return False,"PLAYER_INTERFERENCE",count
    if seen!=sequence:return False,"STAGE_SEQUENCE",count
    # Verifiable normal stop after the listener's terminal verdict, not just 0 exit.
    if not any(STOP.search(l) for l in lines[indices[-1]+1:]):return False,"STOP_MISSING",count
    if not any(SAVE.search(l) for l in lines[indices[-1]+1:]):return False,"SAVE_MISSING",count
    return True,"PASS",count
def main(path,rc):
    try:
        if path.is_symlink() or not path.is_file():raise ValueError()
        with path.open("rb") as f:raw=f.read(MAX_LOG+1)
        ok,reason,n=result(raw,rc)
    except Exception:ok,reason,n=False,"LOG_READ_REFUSED",0
    if ok:
        print("TLC_AIR407_NATIVE_PASS near_origin=1 corner_checks=352 ascent=1 forward=1 opposite_yaw=1 low_stationary=1 players=0 explicit_player_pilot=0")
        return 0
    print(f"TLC_AIR407_NATIVE_NOT_PROVEN reason={reason} ordered_markers={n} game_exit={rc if -255<=rc<=255 else 'other'}")
    return 2
if __name__=="__main__":
    if len(sys.argv)!=3:raise SystemExit(2)
    raise SystemExit(main(Path(sys.argv[1]),int(sys.argv[2])))

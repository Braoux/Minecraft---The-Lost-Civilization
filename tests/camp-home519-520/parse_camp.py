"""Exact bounded no-actor camp seed/cold log sequence, no raw log export."""
import re
MAX_LOG=8<<20
P="TLC_CAMP_"
MARKS={
 "seed":[P+"NAMESPACE_LOOPBACK_ONLY",P+"SEED_CHECKED blocks=307 guards=3136 containers=4 untamed_animals=2 players=0"],
 "cold":[P+"NAMESPACE_LOOPBACK_ONLY",P+"COLD_CHECKED same_uuids=2 untamed_animals=2 players=0"]}
LOGGER=re.compile(r"^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_CAMP_[A-Za-z0-9_= -]+)$")
PLAYER=re.compile(r"joined the game|logged in with entity id",re.I)
STOP=re.compile(r"\bStopping server\b");SAVE=re.compile(r"\bAll dimensions are saved\b")
def parse(raw,rc,mode):
    if mode not in MARKS:return False,"MODE",0
    expected=MARKS[mode]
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
    for a,b in zip(seen,expected):
        if a!=b:break
        count+=1
    if len(seen)==count+1 and seen[-1]==P+"HOST_REFUSED":return False,"HOST_REFUSED",count
    if rc!=0:return False,"NATIVE_EXIT",count
    if seen!=expected:return False,"STAGE_SEQUENCE",count
    stop=[i for i in range(indices[-1]+1,len(lines)) if STOP.search(lines[i])]
    if len(stop)!=1:return False,"STOP_COUNT",count
    saved=[i for i in range(stop[0]+1,len(lines)) if SAVE.search(lines[i])]
    if len(saved)!=1:return False,"SAVE_COUNT_OR_ORDER",count
    return True,"PASS",count

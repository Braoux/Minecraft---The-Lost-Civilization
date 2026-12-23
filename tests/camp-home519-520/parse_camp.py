"""Exact bounded no-actor camp seed/cold log sequence, no raw log export."""
import re
MAX_LOG=8<<20
P="TLC_CAMP_"
MARKS={
 "seed":[P+"NAMESPACE_LOOPBACK_ONLY",P+"CLOSED_PROFILE mode=seed configured=1 effective=not_tested actors=0",P+"SEED_CHECKED blocks=307 guards=3136 containers=4 untamed_animals=2 players=0"],
 "cold":[P+"NAMESPACE_LOOPBACK_ONLY",P+"CLOSED_PROFILE mode=cold configured=1 effective=not_tested actors=0",P+"COLD_CHECKED same_uuids=2 untamed_animals=2 players=0"]}
LOGGER=re.compile(r"^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_CAMP_[A-Za-z0-9_= -]+)$")
PLAYER=re.compile(r"joined the game|logged in with entity id",re.I)
STOP=re.compile(r"\bStopping server\b");SAVE=re.compile(r"\bAll dimensions are saved\b")
STAGES={"AUTH_CONFIG","ROOT","SEAL","SERVER_SCOPE","LEVEL_SCOPE","RECIPE","SEED_PREFLIGHT","JOURNAL","RULES","INSTALL","COLD_VERIFY","COLD_ENTITY_VERIFY","PLAYER_OPEN","TICK_SCOPE","ACTOR_INTERFERENCE","SETTLE_VERIFY","READY_MARKER","SHUTDOWN"}
FIXTURE={"NONE","PRECHECK_ENTITY","PRECHECK_BLOCK","WRITE","SHAPE","BLOCKS","STOCK","SPAWN","ANIMAL","VERIFY_BLOCKS","VERIFY_STOCK","VERIFY_ANIMALS","ANIMAL_COUNT","ANIMAL_COUNT_LOW","ANIMAL_ID_NOT_LOADED","ANIMAL_ID_NOT_ALIVE","ANIMAL_OUTSIDE_REGION","ANIMAL_QUERY_MISMATCH","ANIMAL_COUNT_HIGH","ANIMAL_PEN_COUNT","ANIMAL_PEN_EMPTY","ANIMAL_PEN_MULTIPLE","ANIMAL_KIND","ANIMAL_ALIVE","ANIMAL_TYPE","ANIMAL_TAME","ANIMAL_OWNER","ANIMAL_PERSISTENCE","ANIMAL_AGE","ANIMAL_POSITION","ANIMAL_UUID"}
REFUSAL=re.compile(r"TLC_CAMP_HOST_REFUSED stage=([A-Z_]+) fixture=([A-Z_]+)")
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
    if len(seen)==count+1:
        m=REFUSAL.fullmatch(seen[-1])
        if m and m[1] in STAGES and m[2] in FIXTURE:return False,"HOST_REFUSED_"+m[1]+"_"+m[2],count
    if rc!=0:return False,"NATIVE_EXIT",count
    if seen!=expected:return False,"STAGE_SEQUENCE",count
    stop=[i for i in range(indices[-1]+1,len(lines)) if STOP.search(lines[i])]
    if len(stop)!=1:return False,"STOP_COUNT",count
    saved=[i for i in range(stop[0]+1,len(lines)) if SAVE.search(lines[i])]
    if len(saved)!=1:return False,"SAVE_COUNT_OR_ORDER",count
    return True,"PASS",count

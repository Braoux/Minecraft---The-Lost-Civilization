"""Exact bounded no-actor weather smoke sequence, no raw log export."""
import re
MAX_LOG=8<<20
P="TLC_WEATHER_"
MARKS=[P+"NAMESPACE_LOOPBACK_ONLY",P+"LAB_READY fixture=1 actors=0 client=0",
       *[P+f"SMOKE_STATE step={i} native=1 actors=0 client=0" for i in range(6)],
       P+"SMOKE_PASS states=6 actors=0 client=0"]
LOGGER=re.compile(r"^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_WEATHER_[A-Za-z0-9_= -]+)$")
LAB_STAGES=set("AUTH PROFILE_CONFIG PROFILE_EFFECTIVE NONCE ROOT WORLD_PATH SEAL BIND GAME_MODE WHITELIST SERVICES ROSTER WORLD_ID EXISTING_MARKERS EXISTING_RULES PREFLIGHT_EXISTING INSTALL_GUARD PREFLIGHT_NEW INSTALLING_MARKER INSTALL RULES READY_MARKER ENABLE".split())
LAB_DETAILS=set("GUARD_OR_OTHER THREAD CHUNK_ABSENT GROUND BLOCK_ENTITY BLOCK_STATE ENTITY_PRESENT SET_BLOCK SPAWN ENABLE_ACTORS ENABLE_SCOPE ENABLE_FIXTURE".split())
def diagnostic(mark):
    m=re.fullmatch(P+r"LAB_DIAG stage=([A-Z_]+) detail=([A-Z_]+)",mark)
    if m and m.group(1) in LAB_STAGES and m.group(2) in LAB_DETAILS:
        # Non-generic details originate only in preflight/install/enable.
        stage,detail=m.groups()
        if detail!="GUARD_OR_OTHER":
            expected={"PREFLIGHT_EXISTING":{"THREAD","CHUNK_ABSENT","GROUND","BLOCK_ENTITY","BLOCK_STATE","ENTITY_PRESENT"},
                      "PREFLIGHT_NEW":{"THREAD","CHUNK_ABSENT","GROUND","BLOCK_ENTITY","BLOCK_STATE","ENTITY_PRESENT"},
                      "INSTALL":{"THREAD","CHUNK_ABSENT","GROUND","BLOCK_ENTITY","BLOCK_STATE","ENTITY_PRESENT","SET_BLOCK","SPAWN"},
                      "ENABLE":{"ENABLE_ACTORS","ENABLE_SCOPE","ENABLE_FIXTURE"}}
            if detail not in expected.get(stage,set()):return None
        return stage+"_"+detail
    return None
PLAYER=re.compile(r"joined the game|logged in with entity id",re.I)
STOP=re.compile(r"\bStopping server\b");SAVE=re.compile(r"\bAll dimensions are saved\b")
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
    if len(seen)==count+2 and seen[-1]==P+"LAB_REFUSED" and count==1:
        d=diagnostic(seen[-2]);return False,("LAB_REFUSED_"+d if d is not None else "LAB_DIAG_INVALID"),count
    if len(seen)==count+1 and seen[-1]==P+"LAB_REFUSED":return False,"LAB_DIAG_MISSING",count
    if len(seen)==count+1 and seen[-1] in (P+"SMOKE_REFUSED",P+"STATE_REFUSED"):return False,seen[-1].removeprefix(P),count
    if any(m.startswith(P+"LAB_DIAG") for m in seen):return False,"LAB_DIAG_INVALID",count
    if rc!=0:return False,"NATIVE_EXIT",count
    if seen!=MARKS:return False,"STAGE_SEQUENCE",count
    stop=[i for i in range(indices[-1]+1,len(lines)) if STOP.search(lines[i])]
    if len(stop)!=1:return False,"STOP_COUNT",count
    saved=[i for i in range(stop[0]+1,len(lines)) if SAVE.search(lines[i])]
    if len(saved)!=1:return False,"SAVE_COUNT_OR_ORDER",count
    return True,"PASS",count

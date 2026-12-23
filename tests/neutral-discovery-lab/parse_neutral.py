"""Strict ordered aggregate evidence for no-actor neutral fixture boot.
Does not prove clicks, consent, public publication or client behavior."""
import re
MAX_LOG=16<<20
READY="TLC_NEUTRAL_DISCOVERY_LAB_READY fixture=8 actors=0 role_proof=0"
NS="TLC_NEUTRAL_DISCOVERY_NAMESPACE_LOOPBACK_ONLY"
SECURITY="TLC_NEUTRAL_DISCOVERY_SMOKE_SECURITY configured=1 effective_tested=0 players=0"
# Vanilla ordinary dedicated log, optionally wrapped by bounded NeoForge prefixes.
PREFIX=r"(?:\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: )?"
DONE=re.compile(PREFIX+r'Done \([0-9]+(?:\.[0-9]+)?s\)! For help, type "help"')
LIST=re.compile(PREFIX+r'There are 0 of a max of 1 players online:[ ]?')
SAVE_START=re.compile(PREFIX+r'Saving the game \(this may take a moment!\)')
SAVE_ACK=re.compile(PREFIX+r'Saved the game')
STOP=re.compile(PREFIX+r'Stopping server')
DIM_SAVE=re.compile(PREFIX+r'(?:ThreadedAnvilChunkStorage: )?All dimensions are saved')
MARKER=re.compile(PREFIX+r'(?:\[[^\r\n\]]{1,240}\]: )?(TLC_NEUTRAL_DISCOVERY_[A-Za-z0-9_=,. -]+)')
PLAYER=re.compile(r'joined the game|logged in with entity id|lost connection:',re.I)
class Refused(ValueError):pass
HOST_GATES={"server_auth","root","world_path","seal","server_properties","world_scope","markers","cold_fixture","cold_recap",
            "preflight","recap","attempt_marker","install","ready_marker","enable","runtime_auth"}
def diagnostic(raw):
    # For refusal only: fixed stage labels, no arbitrary content or location.
    if len(raw)>MAX_LOG:return None
    try:lines=raw.decode("utf8","strict").splitlines()
    except UnicodeError:return None
    hits=[]
    for line in lines:
        m=MARKER.fullmatch(line)
        if not m:continue
        gate=re.fullmatch(r"TLC_NEUTRAL_DISCOVERY_LAB_REFUSED gate=([a-z_]+)",m[1])
        if gate:hits.append(gate[1])
    return hits[0] if len(hits)==1 and hits[0] in HOST_GATES else None
def scan(raw):
    if len(raw)>MAX_LOG:raise Refused("log_limit")
    try:lines=raw.decode("utf8","strict").splitlines()
    except UnicodeError:raise Refused("log_utf8") from None
    if any(PLAYER.search(line) for line in lines):raise Refused("actor_or_connection")
    marks=[]
    for i,line in enumerate(lines):
        if "TLC_NEUTRAL_DISCOVERY_" not in line:continue
        m=MARKER.fullmatch(line)
        if not m:raise Refused("marker_format")
        marks.append((i,m[1]))
    expected=[NS,SECURITY,READY]
    if [m for _,m in marks]!=expected[:len(marks)] or len(marks)>3:raise Refused("marker_order")
    hits={k:[i for i,line in enumerate(lines) if pat.fullmatch(line)] for k,pat in
          (("done",DONE),("list",LIST),("save_start",SAVE_START),("save_ack",SAVE_ACK),("stop",STOP),("dimension_save",DIM_SAVE))}
    if any(len(hits[k])>1 for k in ("done","list","save_start","save_ack","stop")):raise Refused("duplicate_console")
    # Earlier vanilla save messages may occur; final after stop must be unique.
    tail_save=[i for i in hits["dimension_save"] if hits["stop"] and i>hits["stop"][0]]
    if len(tail_save)>1:raise Refused("duplicate_final_save")
    return marks,hits,tail_save
def progress(raw):
    marks,hits,_=scan(raw)
    if len(marks)<3 or not hits["done"]:return 0
    base=max(marks[-1][0],hits["done"][0])
    if not hits["list"]:return 1
    if hits["list"][0]<=base:raise Refused("list_order")
    if not hits["save_start"] and not hits["save_ack"]:return 2
    if hits["save_start"] and not hits["save_ack"]:
        if hits["save_start"][0]<=hits["list"][0]:raise Refused("save_order")
        return 2
    if not hits["save_start"] or not hits["save_ack"] or not hits["list"][0]<hits["save_start"][0]<hits["save_ack"][0]:raise Refused("save_order")
    if not hits["stop"]:return 3
    if hits["stop"][0]<=hits["save_ack"][0]:raise Refused("stop_order")
    return 4
def parse(raw,rc):
    if type(rc) is not int or rc!=0:raise Refused("game_exit")
    marks,hits,tail_save=scan(raw)
    if progress(raw)!=4 or len(tail_save)!=1:raise Refused("incomplete")
    return True

"""Independent, pure receiver for TLC launcher reports; no I/O, network or game.
Validation never authenticates the collector or establishes server/player proof.
No raw log text, device or player identity permitted. Receipts stay untrusted.
"""
import hashlib,json,re
from collections.abc import Mapping

MAX_BYTES=16<<10
PINS={
  "create": {
    "version": "0.1.1",
    "package_sha256": "eb65fad742929de252460e40756bca19cfdaf0b721a933eea5438265d484b439",
    "launcher_sha256": "538a2c9f7704eaa1c070efad7ea64adf96426a2ed5163887109304840479867e"
  },
  "rail": {
    "version": "0.1.0",
    "package_sha256": "479d584957209bbafdc1ea553df42c743d4ff915dd54d42d3cd10b314047b9b2",
    "launcher_sha256": "171024e60e1a19ea99a22221de62b399c1f8724db6d457279cacec3d6834fa0c"
  },
  "civilair": {
    "version": "0.1.0",
    "package_sha256": "f8d07fc7bc0516c388b4284da48e8161480f8bc8c889c60d3946546fac363f36",
    "launcher_sha256": "c50a5ca0b906582f1b933520a34022cc790ee4b7f392c4517f7e2fb093900002"
  },
  "naval": {
    "version": "0.1.0",
    "package_sha256": "e45e44b3ccfb0f05a27148ea9749b69f4b67584551a12979a3a6eb1df0b0ef2c",
    "launcher_sha256": "0480672454ff6a7b07d257ea02adf9a9cc18b4d321167790d7bef18d79a3cfae"
  },
  "ground": {
    "version": "0.1.0",
    "package_sha256": "a03e347e0e730c34b127c2458a5c8be2cf9605b2a7381413ab97bd64db5c1fc5",
    "launcher_sha256": "676f600512f0ef2a68f2d8841a8de024e2a170cf330aa3f096e806b18b675e80"
  },
  "train": {
    "version": "0.1.0",
    "package_sha256": "6f0f78f0a7160c992e98361b16efbc4c98f0911f9d4970979a2d0eee5db33a7e",
    "launcher_sha256": "72c3860c35436506e17b6a24144e338c1fa7cc0b028c6a690e52c27ce47370cc"
  },
  "crew120": {
    "version": "0.1.0",
    "package_sha256": "9d8ebaa6c3044338161bf8821daa28c1ec6d5f5ffcb7655503ca50efad48ea77",
    "launcher_sha256": "7674b181593563a3188e83d0902c49d0ff751853f86b8425837659bd739cf99b"
  },
  "sub415": {
    "version": "0.1.0",
    "package_sha256": "9db9b9411a8499d6415da2dc23ce94b904fd654f73fe7d56c49cfd5df6fa3f48",
    "launcher_sha256": "a51803bc27ed21175149700e04b00efa0c20b89cfc1e4aa435bde3ab5dd42d33"
  },
  "adastra-stock": {
    "version": "0.1.0",
    "package_sha256": "17cb7d192e719b8a0b0a113262fa3267c3c9d41c1f3d2a48c6676c61ca5ee09b",
    "launcher_sha256": "a2781dcd09e6d8cd77911b4493c99e3a8c0b8adfb59a01783d58e49b2dce7324"
  }
}
LABELS={"create":"Atelier Create","rail":"Wagonnet Vanilla","civilair":"Vol civil","naval":"Bateau","ground":"Véhicule terrestre","train":"Train Create","crew120":"Train d'équipage","sub415":"Sous-marin","adastra-stock":"Espace — Ad Astra stock"}
TOP={"schema","profile","version","package_sha256","launcher_sha256","session_id","state","observations"}
OBS={"action","result","exit_code","elapsed_seconds","package_verified","markers"}
HEX32=re.compile(r"[0-9a-f]{32}")
STAGES=set("local_config local_engine sealed_artifacts image_guard volume_guard prefetch verified_root create boot stop closed_create closed_boot closed_clean_stop closed_recheck player_create player_boot player_up player_ready player_access player_reset smoke_up smoke_ready smoke_access install closed_stop stock_exercise unknown".split())
SPACE_STAGES=set("guard local_engine sealed_artifacts image_guard prefetch prefetch_unpack prefetch_mods prefetch_installer prefetch_stage_copy prefetch_install verified_root create boot stop closed_stop_fifo closed_stop_inspect closed_stop_java_exit closed_stop_deadline closed_state_inspect closed_state_running closed_state_oom closed_state_pid closed_state_exit closed_log_read closed_log_stop closed_log_save closed_attachment unknown".split())
POS={"launcher_ready_message","launcher_stop_message","config_pass","player_up","player_ready","player_access","stop_pass"}
MARKERS=POS|{"refused_"+s for s in STAGES|SPACE_STAGES}
READY={"launcher_ready_message","player_ready","player_access"}
STOP={"launcher_stop_message","stop_pass"}
RESULTS={"running","exit","launch_refused","interrupted"}
STATES={"in_progress","awaiting_stop","ended","incomplete"}
class Refused(ValueError): pass
def need(test,reason):
    if not test:raise Refused(reason)
def integer(x,low,high):return type(x) is int and low<=x<=high
def strict_object(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,"DUPLICATE_KEY");out[k]=v
    return out
def strict_int(s):
    need(len(s)<=11,"INTEGER_SIZE")
    return int(s)
def no_number(_):raise Refused("NON_INTEGER")
def parse(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"INPUT_SIZE")
    try:
        # UTF-8 strict; do not strip a BOM, reinterpret or accept appended text.
        return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=strict_object,
                          parse_int=strict_int,parse_float=no_number,parse_constant=no_number)
    except (UnicodeError,json.JSONDecodeError,RecursionError):raise Refused("FORMAT") from None
def success(o,profile):
    marks=set(o["markers"])
    if o["action"]=="start":
        terminal="launcher_ready_message" in marks or (profile=="create" and {"player_ready","player_access"}<=marks)
    else:
        terminal="launcher_stop_message" in marks or (profile=="create" and "stop_pass" in marks)
    return o["result"]=="exit" and o["exit_code"]==0 and o["package_verified"] is True and terminal and not any(m.startswith("refused_") for m in marks)
def expected_state(obs,profile):
    last=obs[-1]
    if last["result"]=="running":return "in_progress"
    if last["action"]=="stop" and success(last,profile):return "ended"
    if len(obs)==1 and last["action"]=="start" and success(last,profile):return "awaiting_stop"
    return "incomplete"
def check_obs(o,profile):
    need(type(o) is dict and set(o)==OBS,"OBS_FIELDS")
    need(o["action"] in ("start","stop") and o["result"] in RESULTS,"OBS_ENUM")
    need(type(o["package_verified"]) is bool,"PACKAGE_TYPE")
    need(o["elapsed_seconds"] is None or integer(o["elapsed_seconds"],0,86400),"ELAPSED")
    if o["result"]=="exit":
        need(integer(o["exit_code"],-(1<<31),(1<<31)-1) and o["package_verified"] and integer(o["elapsed_seconds"],0,86400),"EXIT")
    else:need(o["exit_code"] is None,"EXIT_UNEXPECTED")
    if o["result"] in ("running","launch_refused"):need(o["elapsed_seconds"] is None,"ELAPSED_UNEXPECTED")
    marks=o["markers"]
    need(type(marks) is list and len(marks)<=20 and all(type(m) is str and m in MARKERS for m in marks) and len(set(marks))==len(marks),"MARKERS")
    need(all(not m.startswith("refused_") or m[8:] in (SPACE_STAGES if profile=="adastra-stock" else STAGES) for m in marks),"PROFILE_REFUSAL_STAGE")
    need(o["package_verified"] or not marks,"UNVERIFIED_MARKER")
    if profile!="create":need(not any(m in ("config_pass","player_up","player_ready","player_access","stop_pass") for m in marks),"PROFILE_MARKER")
    if o["result"] in ("running","launch_refused"):need(not marks,"NON_SPAWN_MARKERS")
    if o["action"]=="start":need(not any(m in STOP for m in marks),"START_STOP_MARKER")
    if o["action"]=="stop":need(not any(m in READY or m in ("player_up","config_pass") for m in marks),"STOP_START_MARKER")
    return {"action":o["action"],"result":o["result"],"exit_code":o["exit_code"],"elapsed_seconds":o["elapsed_seconds"],"package_verified":o["package_verified"],"markers":list(marks)}
def validate_receipt(data):
    """Normalize strict schema, not verify source or certify gameplay."""
    try:
        need(type(data) is dict and set(data)==TOP,"FIELDS")
        need(type(data["schema"]) is int and data["schema"]==1,"SCHEMA")
        profile=data["profile"];need(type(profile) is str and profile in PINS,"PROFILE")
        for field,pin in PINS[profile].items():need(type(data[field]) is str and data[field]==pin,"PIN")
        sid=data["session_id"];need(type(sid) is str and HEX32.fullmatch(sid) is not None,"SESSION")
        need(data["state"] in STATES,"STATE")
        raw_obs=data["observations"];need(type(raw_obs) is list and 1<=len(raw_obs)<=2,"LENGTH")
        obs=[check_obs(o,profile) for o in raw_obs]
        if len(obs)==2:need([o["action"] for o in obs]==["start","stop"] and obs[0]["result"]!="running","ORDER")
        need(data["state"]==expected_state(obs,profile),"STATE_CONFLICT")
        return {"schema":1,"profile":profile,**PINS[profile],"session_id":sid,"state":data["state"],"observations":obs}
    except (KeyError,TypeError,AttributeError):raise Refused("INPUT") from None
def load_receipt(raw):return validate_receipt(parse(raw))
def canonical(data):return (json.dumps(validate_receipt(data),sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")
def fingerprint(data):return hashlib.sha256(canonical(data)).hexdigest()
def compare_receipts(previous,current):
    """Classify duplicate/change for a single session. No state storage.
    Only exact monotone start->stop transition or running completion accepted.
    """
    a=validate_receipt(previous);b=validate_receipt(current)
    if a["session_id"]!=b["session_id"]:return "NEW_SESSION"
    if fingerprint(a)==fingerprint(b):return "DUPLICATE"
    if any(a[k]!=b[k] for k in ("profile","version","package_sha256","launcher_sha256")):return "CONFLICT"
    ao,bo=a["observations"],b["observations"]
    if len(ao)==1 and len(bo)==2 and ao[0]==bo[0] and ao[0]["action"]=="start" and ao[0]["result"]!="running":
        return "ADVANCE"
    if a["state"]=="in_progress" and len(ao)==len(bo) and ao[:-1]==bo[:-1]:
        old,new=ao[-1],bo[-1]
        if (old["action"]==new["action"] and old["result"]=="running"
            and (not old["package_verified"] or new["package_verified"])
            and set(old["markers"])<=set(new["markers"])
            and (old["elapsed_seconds"] is None or (new["elapsed_seconds"] is not None and new["elapsed_seconds"]>=old["elapsed_seconds"]))):
            return "ADVANCE"
    return "CONFLICT"
def render_summary(data):
    """Fixed French labels only; never render raw log text or IDs."""
    r=validate_receipt(data)
    lines=[LABELS[r["profile"]]+" "+r["version"]+" — rapport de lanceur (non preuve de jeu)"]
    by={o["action"]:o for o in r["observations"]}
    for key,label in (("start","Démarrage"),("stop","Arrêt")):
        o=by.get(key)
        if o is None:lines.append(label+" : NT (non observé)");continue
        if success(o,r["profile"]):lines.append(label+" : message du lanceur observé, sortie 0")
        elif o["result"]=="running":lines.append(label+" : en cours")
        elif o["result"]=="interrupted":lines.append(label+" : interrompu (résultat non confirmé)")
        elif o["result"]=="launch_refused" or o["exit_code"] not in (0,None) or any(m.startswith("refused_") for m in o["markers"]):
            lines.append(label+" : KO (refus ou sortie non nulle)")
        else:lines.append(label+" : NT (aucun marqueur terminal pertinent)")
    lines.append("Connexion joueur, conduite, rendu/audio, jeu à plusieurs : NT sans observations humaines ou preuve distincte.")
    return "\n".join(lines)
# Optional separate, volunteered manual feedback. It is not a collector field.
MANUAL_FIELDS={"connexion","mécanique","pilotage","arrêt","reset","rendu","audio","coopération"}
MANUAL_LABELS={"connexion":"Connexion","mécanique":"Mécanique","pilotage":"Pilotage","arrêt":"Arrêt en jeu","reset":"Reset","rendu":"Rendu","audio":"Audio","coopération":"Coopération"}
MANUAL_ALLOWED={
    "create":{"connexion","mécanique","reset","rendu"},
    "rail":{"connexion","pilotage","arrêt","reset","rendu"},
    "civilair":{"connexion","pilotage","arrêt","rendu"},
    "naval":{"connexion","pilotage","arrêt","reset","rendu"},
    "ground":{"connexion","pilotage","arrêt","reset","rendu"},
    "train":{"connexion","pilotage","arrêt","rendu"},
    "crew120":{"connexion","pilotage","arrêt","rendu"},
    "sub415":{"connexion","pilotage","arrêt","rendu"},
    "adastra-stock":{"connexion","pilotage","arrêt","rendu"},
}
def load_manual(raw,receipt):
    r=validate_receipt(receipt);data=parse(raw)
    try:
        need(type(data) is dict and set(data)=={"schema","profile","session_id","observations"},"MANUAL_FIELDS")
        need(type(data["schema"]) is int and data["schema"]==1 and data["profile"]==r["profile"] and data["session_id"]==r["session_id"],"MANUAL_SESSION")
        obs=data["observations"]
        need(type(obs) is dict and set(obs)<=MANUAL_ALLOWED[r["profile"]] and all(v in ("OK","KO","NT") for v in obs.values()),"MANUAL_ENUM")
        return {"schema":1,"profile":r["profile"],"session_id":r["session_id"],"observations":dict(obs)}
    except (KeyError,TypeError,AttributeError):raise Refused("MANUAL_INPUT") from None
def render_manual(data,receipt):
    """No caller text; feedback remains declared, never native qualification."""
    raw=(json.dumps(data,ensure_ascii=True,separators=(",",":"))+"\n").encode("ascii")
    m=load_manual(raw,receipt)
    return "Retour manuel déclaré (non vérifié) : "+", ".join(MANUAL_LABELS[k]+" "+v for k,v in sorted(m["observations"].items())) if m["observations"] else "Retour manuel : NT"

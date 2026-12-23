"""Pure receipt shape checks for existing visual reference routes.
No game, GPU measurement, user telemetry or perceptual validation is performed.
Accepting a receipt means valid form only; visual OK/KO are user observations.
"""
import json,re
from pathlib import Path
from collections.abc import Mapping
REF=Path(__file__).with_name("visual-lab-reference.json")
HEX=re.compile(r"[a-f0-9]{64}")
class Refused(ValueError):pass
def need(test,reason):
    if not test:raise Refused(reason)
def load_reference(raw):
    d=json.loads(raw);need(type(d) is dict and d.get("schema")==1 and d.get("ticket")==361,"REF")
    rows=d.get("scenarios");need(type(rows) is list and 1<=len(rows)<=16,"ROWS")
    result={};ports=set()
    for r in rows:
        ident=r["id"];need(type(ident) is str and re.fullmatch(r"[a-z0-9-]+",ident) and ident not in result,"ID")
        need(type(r["port"]) is int and 1024<=r["port"]<=65535 and r["port"] not in ports,"PORT")
        need(HEX.fullmatch(r["archive_sha256"]) and HEX.fullmatch(r["mrpack_sha256"]),"PIN")
        seen=r["visible"];need(type(seen) is list and seen and len(set(seen))==len(seen),"CHECKS")
        pre=r["prerequisites"];need(type(pre) is dict and set(pre)<=set(seen) and set(pre.values())<={"native_movement_observed","dry_cabin_observed"},"PREREQUISITES")
        result[ident]=r;ports.add(r["port"])
    return result
def validate(receipt,reference):
    """Validate form, never qualify rendered content or actual hardware."""
    try:
        need(type(receipt) is dict and set(receipt)=={"scenario","archive_sha256","mrpack_sha256","gpu","resolution","shaders","conditions","checks","fps_instant","capture_count"},"FIELDS")
        r=reference[receipt["scenario"]]
        need(receipt["archive_sha256"]==r["archive_sha256"] and receipt["mrpack_sha256"]==r["mrpack_sha256"],"PIN")
        need(receipt["gpu"] in ("gtx1660ti","rtx4060","other","unknown"),"GPU")
        a=receipt["resolution"];need(a is None or (type(a) is list and len(a)==2 and all(type(x) is int and 320<=x<=8192 for x in a)),"RESOLUTION")
        need(receipt["shaders"] in ("off","on","unknown"),"SHADERS")
        cond=receipt["conditions"];need(type(cond) is dict and set(cond)==set(r["prerequisites"].values()) and all(type(v) is bool for v in cond.values()),"CONDITIONS")
        checks=receipt["checks"];need(type(checks) is dict and set(checks)==set(r["visible"]) and all(v in ("OK","KO","NT") for v in checks.values()),"CHECKS")
        need(all(cond[p] or checks[k]=="NT" for k,p in r["prerequisites"].items()),"UNOBSERVED")
        fps=receipt["fps_instant"];need(fps is None or (type(fps) is int and 0<=fps<=10000),"FPS")
        count=receipt["capture_count"];need(type(count) is int and 0<=count<=3,"CAPTURES")
        return {"form":"VALID_ONLY","observations":dict(checks),"fps_instant":fps,"captures_reported":count}
    except (KeyError,TypeError,AttributeError):raise Refused("INPUT") from None

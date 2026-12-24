"""New 64 RPM common-world seed/cold candidate, never selects old schema6.
Derive a distinct runner from exact reviewed bytes. Only offline, closed
synthetic proof; no historical runner import or monkeypatch and no export.
"""
from pathlib import Path
import hashlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
PARENT_SHA="5c25b9773fc4524c44bb8d28936877bd7d03e2bef2b7905f854b818e0136891f"
OVERLAY_SHA="3e0a3a0145972e9e51bc5ff97af5818ef6a004a48566827fb90cd0af79e25017"
PLAN_SHA="141aa5285c42e5ef26e13f11c71517a05bf14ea2e9a82b112d1733e720dc5b55"
WITNESS_SHA="f36a751a178fcb7de554157b978f866596292af1fea3e08839f43d45eb7999e5"

def need(ok):
    if not ok: raise ValueError("ground64 common variant refused")

def digest(raw):return hashlib.sha256(raw).hexdigest()

def exact(p,h):
    need(p.is_file() and p.resolve()==p and not p.is_symlink() and 0<p.stat().st_size<=262144)
    raw=p.read_bytes();need(digest(raw)==h);return raw

def once(raw,old,new):
    need(raw.count(old)==1)
    return raw.replace(old,new,1)

def derive(root=ROOT):
    raw=exact(root/'lab/playable/unified/native/crew_airship/run_joint_local.py',PARENT_SHA)
    overlay=exact(root/'lab/playable/unified/native/player/ground64/ground64_overlay.py',OVERLAY_SHA)
    scope={};exec(compile(overlay,'<ground64 exact overlay>','exec'),scope)
    selected=scope['locked_sources'](root)
    need({k:digest(v) for k,v in selected.items()}=={'GroundPlan.java':PLAN_SHA,'GroundWitness.java':WITNESS_SHA})
    # embed only already verified source bytes; historical source roster remains checked
    old=b"""    for n,h in vals['GROUND_SOURCES'].items():
        raw=pinned(ROOT/'tests/ground-player-mode/src/main/java'/n,h);need(raw.count(b'package fr.tlc.playlab;')==1);p=src/n;p.write_bytes(raw.replace(b'package fr.tlc.playlab;',b'package fr.tlc.unified;'));files.append(p)
"""
    new=b"""    ground_sources="""+repr(selected).encode()+b"""
    need(set(ground_sources)==set(vals['GROUND_SOURCES']))
    for n,h in vals['GROUND_SOURCES'].items():
        pinned(ROOT/'tests/ground-player-mode/src/main/java'/n,h)
        p=src/n;p.write_bytes(ground_sources[n]);files.append(p)
"""
    raw=once(raw,old,new)
    raw=once(raw,b"prefix='tlc-crew-joint407-'",b"prefix='tlc-joint64-407-'")
    raw=once(raw,b"tlc-unified-crew-airship-proof.jar",b"tlc-unified-crew-airship-ground64-proof.jar")
    raw=once(raw,b"STAGE='seed';root,nonce=prepare",b"compiled_sha=sha(jar);STAGE='seed';root,nonce=prepare")
    raw=once(raw,b"run(root,nonce,'seed',jdk,common,cleanup,budget)",b"need(sha(jar)==compiled_sha and sha(root/'mods'/jar.name)==compiled_sha);run(root,nonce,'seed',jdk,common,cleanup,budget)")
    raw=once(raw,b"STAGE='cold';run(cold,bnonce,'cold',jdk,common,cleanup,budget)",b"need(sha(jar)==compiled_sha and sha(root/'mods'/jar.name)==compiled_sha and sha(cold/'mods'/jar.name)==compiled_sha);STAGE='cold';run(cold,bnonce,'cold',jdk,common,cleanup,budget)")
    raw=once(raw,b"STAGE='final';need(inventory",b"STAGE='final';need(sha(jar)==compiled_sha and sha(root/'mods'/jar.name)==compiled_sha and sha(cold/'mods'/jar.name)==compiled_sha);need(inventory")
    raw=once(raw,b"proof={'schema':1,'release':False",b"proof={'schema':2,'variant':'joint_crew_airship_ground64_v1','archive_schema':None,'ground_target_rpm':64,'ground_plan_sha256':'"+PLAN_SHA.encode()+b"','compiled_jar_prelaunch_sha256':compiled_sha,'release':False")
    raw=once(raw,b"'runner_sha256':sha(HERE/'run_joint_local.py')",b"'runner_sha256':sha(HERE/'run_joint_ground64.py'),'parent_runner_sha256':sha(HERE/'run_joint_local.py'),'derived_runner_sha256':DERIVED_SHA")
    raw=once(raw,b"TLC_CREW_JOINT_LOCAL_PROOF_PASS stock_fixtures=12",b"TLC_CREW_JOINT_GROUND64_LOCAL_PROOF_PASS geometry_only=1 target_rpm=64 stock_fixtures=12")
    return raw

def main():
    raw=derive()
    globals_for_runner={'__name__':'__main__','__file__':str(Path(__file__).resolve()),'DERIVED_SHA':digest(raw)}
    exec(compile(raw,'<exact joint ground64 derived runner>','exec'),globals_for_runner)

if __name__=='__main__':main()

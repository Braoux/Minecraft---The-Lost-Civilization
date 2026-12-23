#!/usr/bin/env python3
"""Offline synthetic transport-smoke handoff/guard regression; no Docker, network or native proof."""
import copy
import hashlib
import io
import json
import stat
import types
import zipfile
import rail_docker_smoke as smoke
launcher=smoke.load(smoke.LAUNCHER,smoke.LAUNCHER_SHA,"launcher_test")
gate=smoke.load(smoke.GATE,smoke.GATE_SHA,"gate_test")
cases=0
def check(v):
    global cases
    assert v
    cases+=1
def refuse(fn):
    global cases
    try:fn()
    except (ValueError,TypeError,KeyError,smoke.Refused,launcher.Refused,gate.Refused,zipfile.BadZipFile):pass
    else:raise AssertionError("synthetic negative accepted")
    cases+=1

# Fixture host JAR has dummy classfile headers, NOT executable/qualified Java.
# The static gate checks header+metadata shape; this test asserts only handoff structure.
host_toml=gate.secure_read(smoke.REPO/"tests/rail-player-host/neoforge.mods.toml")
dummy_class=bytes.fromhex("cafebabe000000410001")
def zip_bytes(entries,bad_mode=None,reverse=False):
    bio=io.BytesIO()
    with zipfile.ZipFile(bio,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name in sorted(entries,reverse=reverse):
            info=zipfile.ZipInfo(name)
            info.external_attr=((stat.S_IFLNK|0o777) if name==bad_mode else (stat.S_IFREG|0o644))<<16
            z.writestr(info,entries[name])
    return bio.getvalue()
host=zip_bytes({"META-INF/neoforge.mods.toml":host_toml,
                "fr/tlc/playlab/RailStationPlayerHost.class":dummy_class,
                "fr/tlc/playlab/ResetWindow.class":dummy_class})
nonce="b"*32; ident="11111111-1111-1111-1111-111111111111"; run_id="123"
files={launcher.WORLD+"/level.dat":b"synthetic NOT Minecraft NBT",
       ".tlc-rail-station-290-proof":("TLC_RAIL_STATION_290_V1\n"+nonce+"\n").encode(),
       ".attempt-consumed":b"ONE EXACT RAIL INSTALL ATTEMPT\n",launcher.HOST:host}
def provenance(payload):
    records={k:{"bytes":len(v),"sha256":smoke.sha(v)} for k,v in payload.items()}
    return {"schema":1,"kind":"rail290-prequalification-candidate","source_run":run_id,
            "historical_native_proof":"51307288555","proof_runner_sha256":gate.PROOF_RUNNER,"proof_java_sha256":gate.PROOF_JAVA,
            "host_source_sha256":smoke.HOST_SOURCE_SHA,"host_jar_sha256":smoke.sha(payload[launcher.HOST]),
            "nonce":nonce,"cart_uuid":ident,"source_payload":{k:v for k,v in records.items() if k!=launcher.HOST},
            "members":records,"smoke":"closed_no_player_clone_pass","player_qualification":"unverified","runtime_modrinth_reference_only":True,
            "runtime":{"minecraft":"1.21.1","neoforge":"21.1.268","java":21,"installer_url":launcher.INSTALLER[0],
                       "installer_sha256":launcher.INSTALLER[1],"client_core_mrpack_sha256":launcher.CORE_PACK,
                       "libraries_sha256":{"net/neoforged/neoforge/21.1.268/unix_args.txt":"a"*64},
                       "core_artifacts":{k:{"bytes":v[0],"sha1":v[1],"sha512":v[2],"sha256":v[3]} for k,v in gate.CORE.items()}}}
def make(payload,manifest=None,**kw):
    return zip_bytes({**payload,"RAIL-PROVENANCE.json":json.dumps(manifest if manifest is not None else provenance(payload)).encode()},**kw)
def parse(blob,sha=None,size=None,source=run_id):
    return smoke.parse_archive(blob,sha or smoke.sha(blob),len(blob) if size is None else size,source,launcher,gate)
blob=make(files);m,found=parse(blob);check(m["cart_uuid"]==ident and found[launcher.HOST]==host)
refuse(lambda:parse(blob,sha="a"*64));refuse(lambda:parse(blob,size=len(blob)+1));refuse(lambda:parse(blob,source="999"))
refuse(lambda:parse(make(files,reverse=True)))
refuse(lambda:parse(make(files,bad_mode=launcher.WORLD+"/level.dat")))
for key,val in (("schema",True),("source_payload",{}),("host_source_sha256","a"*64),
                ("proof_runner_sha256","a"*64),("cart_uuid","00000000-0000-0000-0000-000000000000")):
    bad=provenance(files);bad[key]=val
    refuse(lambda bad=bad:parse(make(files,bad)))
bad={**files,launcher.WORLD+"/playerdata/p.json":b"forbidden"};refuse(lambda:parse(make(bad)))
bad={**files,launcher.WORLD+"/unreviewed.bin":b"forbidden"};refuse(lambda:parse(make(bad)))
bad={**files,launcher.HOST:b"fake"};refuse(lambda:parse(make(bad)))
bad={**files,".attempt-consumed":b"wrong"};refuse(lambda:parse(make(bad)))
# Synthetic positive path/length only. Exact official notice was independently checked
# from pinned NeoForge 21.1.268 universal class and upstream ServerLifecycleHooks text
# block, SHA256 b1022ab932f8f0ea0cf78d9f312e95b85a4f96f59ca430e63f9a435e512d1186.
# Do not redistribute the upstream generated notice prose in this test file.
from unittest.mock import patch
synthetic_notice=b"Y"*469
notice_archive={**files,launcher.WORLD+"/serverconfig/readme.txt":synthetic_notice}
real_sha=gate.sha
with patch.object(gate,"sha",lambda raw:gate.SERVERCONFIG_NOTICE_SHA if raw==synthetic_notice else real_sha(raw)):
    notice_manifest,notice_members=parse(make(notice_archive))
    check(notice_members[launcher.WORLD+"/serverconfig/readme.txt"]==synthetic_notice)
# Even a fully rehashed manifest cannot admit an altered NeoForge generated notice.
# This is a deliberately invalid 469-byte candidate, not the actual official notice.
bad={**files,launcher.WORLD+"/serverconfig/readme.txt":b"x"*469}
refuse(lambda:parse(make(bad)))
bad={**files,launcher.WORLD+"/serverconfig/other.txt":b"x"*469}
refuse(lambda:parse(make(bad)))
bad={**files,launcher.WORLD+"/serverconfig/synthetic.toml":b'password = nonempty\n'}
refuse(lambda:parse(make(bad)))
bad={**files,launcher.WORLD+"/serverconfig/synthetic.toml":b'api_key = "nonempty"\n'}
refuse(lambda:parse(make(bad)))
bad={**files,launcher.WORLD+"/serverconfig/synthetic.toml":b'token="foo"\n'}
refuse(lambda:parse(make(bad)))
bad={**files,launcher.WORLD+"/serverconfig/synthetic.toml":b'debug = false\n'}
refuse(lambda:parse(make(bad)))
bad={**files,launcher.WORLD+"/serverconfig/synthetic.toml":b''}
refuse(lambda:parse(make(bad)))
bad={**files,launcher.WORLD+"/DIM-1/serverconfig/synthetic.toml":b'normal = true\n'}
refuse(lambda:parse(make(bad)))
check("server-ip=127.0.0.1" in smoke.props(launcher.WORLD).decode()
      and "server-port=0" in smoke.props(launcher.WORLD).decode() and "max-players=1" in smoke.props(launcher.WORLD).decode())
check(smoke.java_args(launcher,nonce)==launcher.java_args(nonce)[:-2]+["-Dtlc.playerlab.rail290.smoke=true"]+launcher.java_args(nonce)[-2:])
# Only synthetic marker parser tests, no runtime result.
raw=(gate.SMOKE_NS+"\n"+f"{gate.SMOKE_READY} uuid={ident} safety=739 hub=1 players=0\n"+
     f"{gate.SMOKE_PASS} uuid={ident} idle_samples=21 game_span=20 entity_tick_span=20 entity_post_span=20 clean_saved=1 players=0 player_dispatch=0\nStopping server\n").encode()
check(gate.parse_smoke(raw,0,ident))
for bad in (raw.replace(b"Stopping server",b"missing"),raw.replace(b"players=0",b"players=1"),raw+b"joined the game\n",
            raw.replace(b"idle_samples=21",b"idle_samples=20"),raw+b"TLC_RAIL_PLAYER_HOST_READY\n"):
    refuse(lambda bad=bad:gate.parse_smoke(bad,0,ident))
refuse(lambda:gate.parse_smoke(raw,1,ident))
# Generated before/after verifier shells: fail closed on find/grep errors,
# no && list can suppress a failed absence/regular-file test.
import subprocess
verify_bodies=[]
def verify_helper(image,volume,root,body,**kw):
    verify_bodies.append((body,kw))
    return types.SimpleNamespace(stdout="TLC_ACCESS_START\n[]\n[]\nTLC_ACCESS_END\n")
smoke.helper=verify_helper
for before in (True,False):
    smoke.verify_root("synthetic-volume",launcher.root_path(nonce),m,launcher,before)
    body,kw=verify_bodies[-1]
    check(body.startswith("set -euo pipefail\n") and "&& test" not in body and kw["readonly"] is True)
    check(all(x in body for x in ("mods_count=$(find","mods_bad=$(find","mods_jars=$(find","lib_links=$(find","lib_bad=$(find","lib_files=$(find","value_count=$(grep","key_count=$(grep")))
    check("test -f .tlc-rail-station-290-proof\ntest ! -L .tlc-rail-station-290-proof" in body
          and "test -f .attempt-consumed\ntest ! -L .attempt-consumed" in body)
    check(subprocess.run(["bash","-n"],input=body,text=True).returncode==0)
    if before:check("world_links=$(find" in body and "world_bad=$(find" in body and "world_files=$(find" in body)
    else:check("player_files=$(find" in body and "test -f .smoke-complete\ntest ! -L .smoke-complete" in body)
smoke.helper=lambda *a,**kw:types.SimpleNamespace(stdout="TLC_ACCESS_START\n[]\n[] trailing\nTLC_ACCESS_END\n")
refuse(lambda:smoke.verify_root("synthetic-volume",launcher.root_path(nonce),m,launcher,False))
# Mock Docker inspect only, no subprocess.
cid="c"*64;name="synthetic";volume="synthetic-data";root=launcher.root_path(nonce)
cfg={"Labels":{"com.tlc.smoke.run":run_id,"com.tlc.smoke.nonce":nonce},"Image":launcher.IMAGE,"WorkingDir":root,
     "User":"1000:1000","Entrypoint":["java"],"Cmd":smoke.java_args(launcher,nonce),"OpenStdin":True,"Tty":False,"Healthcheck":{"Test":["NONE"]}}
host_cfg={"NetworkMode":"none","RestartPolicy":{"Name":"no","MaximumRetryCount":0},"Privileged":False,
          "CapAdd":None,"CapDrop":["ALL"],"SecurityOpt":["no-new-privileges"],"PidMode":"","PortBindings":{},
          "LogConfig":{"Type":"json-file","Config":{"max-size":"8m","max-file":"1"}}}
obj={"Id":cid,"Name":"/"+name,"Config":cfg,"HostConfig":host_cfg,
     "Mounts":[{"Destination":"/data","Type":"volume","Name":volume,"RW":True}],"State":{"Running":False,"ExitCode":0}}
smoke.run=lambda *args,**kwargs:types.SimpleNamespace(stdout=json.dumps([obj]))
check(smoke.inspect_container(cid,name,run_id,nonce,volume,root,launcher)["Id"]==cid)
for section,key,val in (("Config","Entrypoint",["bash"]),("Config","Cmd",[]),("Config","User","0:0"),("Config","Healthcheck",{"Test":["CMD","bad"]}),
                        ("HostConfig","NetworkMode","bridge"),("HostConfig","CapDrop",[]),("HostConfig","SecurityOpt",[]),
                        ("HostConfig","Privileged",True),("HostConfig","PidMode","host"),("HostConfig","PortBindings",{"25565/tcp":[]}),
                        ("HostConfig","LogConfig",{"Type":"json-file","Config":{}})):
    bad=copy.deepcopy(obj);bad[section][key]=val
    smoke.run=lambda *args,bad=bad,**kwargs:types.SimpleNamespace(stdout=json.dumps([bad]))
    refuse(lambda:smoke.inspect_container(cid,name,run_id,nonce,volume,root,launcher))
print(f"Rail Docker smoke synthetic parser/guard cases: {cases}; no Docker, native, network or qualification")

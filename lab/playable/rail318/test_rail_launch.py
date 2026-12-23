#!/usr/bin/env python3
"""Offline synthetic regression suite for the intentionally blocked rail launcher v4.1."""
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import stat
import subprocess
import types
import zipfile

SOURCE=Path(__file__).resolve().with_name("rail-launch.py")
PIN="6df5e64a4e82cb406dd00a5315cc82bed65d64580d18e75a35617a4d27709f3f"
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==PIN,"unexpected launcher bytes"
spec=importlib.util.spec_from_file_location("rail_launcher_candidate",SOURCE)
assert spec is not None and spec.loader is not None
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert m.ARCHIVE_SHA256=="UNSEALED" and m.DOCKER_PATH_QUALIFIED is False
cases=0

def check(value):
    global cases
    assert value
    cases+=1

def refuses(fn):
    global cases
    try:
        fn()
    except (m.Refused,TypeError,ValueError,KeyError):
        pass
    else:
        raise AssertionError("unexpected synthetic acceptance")
    cases+=1

# Pure identity, archive paths and release guards. No lookup/network.
check(m.names("Jonathan_59,Sara_12")==["Jonathan_59","Sara_12"])
check(str(m.safe_member("tlc-rail-station-290/region/r.0.0.mca"))=="tlc-rail-station-290/region/r.0.0.mca")
for raw in ("x","a/b","User_1,user_1","Name,Name2,Name3,Name4,Name5"):
    refuses(lambda raw=raw:m.names(raw))
for raw in ("../world","/world","world/../other","world//a","world/CON.txt","world/a:stream","world/a.","world\\a"):
    refuses(lambda raw=raw:m.safe_member(raw))
refuses(lambda:m.extract_stage(None))
refuses(lambda:m.create({"nonce":"b"*32},False))
check(m.NoRedirect().redirect_request(None,None,302,"",{},"https://elsewhere.invalid/") is None)

# Exact library index and manifest types/pins, all records synthetic, no artifacts.
path="net/neoforged/neoforge/21.1.268/unix_args.txt";digest="a"*64
check(m.library_checks({"libraries_sha256":{path:digest}})==(digest+"  libraries/"+path+"\n").encode())
for bad in ({},{"../x":digest,path:digest},{path:"raw-secret"},{path:digest,path.upper():digest}):
    refuses(lambda bad=bad:m.library_checks({"libraries_sha256":bad}))
records={n:{"bytes":1,"sha256":digest} for n in [
    m.WORLD+"/level.dat",m.HOST,".tlc-rail-station-290-proof",".attempt-consumed"]}
manifest={
    "schema":1,"kind":"rail290-prequalification-candidate","nonce":"b"*32,
    "cart_uuid":"abcdef12-1111-1111-1111-111111111111","host_source_sha256":m.HOST_SOURCE,
    "host_jar_sha256":digest,"source_payload":{k:v for k,v in records.items() if k!=m.HOST},
    "members":records,"source_run":"123","historical_native_proof":"51307288555",
    "proof_runner_sha256":m.PROOF_RUNNER,"proof_java_sha256":m.PROOF_JAVA,
    "smoke":"closed_no_player_clone_pass","player_qualification":"unverified","runtime_modrinth_reference_only":True,
    "runtime":{"minecraft":"1.21.1","neoforge":"21.1.268","java":21,"installer_url":m.INSTALLER[0],
        "installer_sha256":m.INSTALLER[1],"client_core_mrpack_sha256":m.CORE_PACK,"libraries_sha256":{path:digest},
        "core_artifacts":{k:{"bytes":1,"sha1":"a"*40,"sha512":"a"*128,"sha256":v[1]} for k,v in m.CORE.items()}}}
check(m.validate_manifest(manifest)==records)
for key,val in (
    ("schema",True),("schema",1.0),("source_run",True),("source_run",123.0),("source_run",123),("source_run","0"),
    ("historical_native_proof",51307288555),("host_source_sha256",digest),
    ("proof_runner_sha256",digest),("proof_java_sha256",digest),("source_payload",{}),("host_jar_sha256","b"*64),
    ("cart_uuid","00000000-0000-0000-0000-000000000000"),("cart_uuid","ABCDEF12-1111-1111-1111-111111111111"),
    ("cart_uuid","abcdef12111111111111111111111111"),("cart_uuid",123),("source_payload",[]),("members",[])):
    bad=copy.deepcopy(manifest);bad[key]=val
    refuses(lambda bad=bad:m.validate_manifest(bad))
for val in (21.0,True):
    bad=copy.deepcopy(manifest);bad["runtime"]["java"]=val
    refuses(lambda bad=bad:m.validate_manifest(bad))
for val in (True,1.0):
    bad=copy.deepcopy(manifest);bad["runtime"]["core_artifacts"][next(iter(m.CORE))]["bytes"]=val
    refuses(lambda bad=bad:m.validate_manifest(bad))
    bad=copy.deepcopy(manifest);bad["members"][m.WORLD+"/level.dat"]["bytes"]=val
    bad["source_payload"][m.WORLD+"/level.dat"]["bytes"]=val
    refuses(lambda bad=bad:m.validate_manifest(bad))
bad=copy.deepcopy(manifest);bad["members"][m.WORLD+"/playerdata/secret.dat"]={"bytes":1,"sha256":digest}
bad["source_payload"][m.WORLD+"/playerdata/secret.dat"]={"bytes":1,"sha256":digest}
refuses(lambda:m.validate_manifest(bad))
bad=copy.deepcopy(manifest);bad["members"][m.WORLD+"/level.dat"]["bytes"]=-1
refuses(lambda:m.validate_manifest(bad))
for mode,expected in ((stat.S_IFREG|0o644,True),(stat.S_IFLNK|0o777,False),
                      (stat.S_IFIFO|0o644,False),(stat.S_IFCHR|0o644,False),(0o644,True)):
    info=zipfile.ZipInfo("x");info.external_attr=mode<<16
    check(m.zip_regular(info)==expected)

# Exact Docker inspect/argv guards with only synthetic dicts. The module is patched
# before toggling inert release guards; no real Docker or profile operation can run.
cid="c"*64;nonce="b"*32
cfg={"Labels":{"com.tlc.project":m.PROJECT,"com.tlc.nonce":nonce},"Image":m.IMAGE,"WorkingDir":m.root_path(nonce),
     "User":"1000:1000","Entrypoint":["java"],"Cmd":m.java_args(nonce),"OpenStdin":True,"Tty":False}
host={"NetworkMode":"none","RestartPolicy":{"Name":"no","MaximumRetryCount":0},"Privileged":False,
      "CapAdd":None,"CapDrop":["ALL"],"SecurityOpt":["no-new-privileges"],"PidMode":"","PortBindings":{}}
obj={"Id":cid,"Name":"/"+m.NAME,"Config":cfg,"HostConfig":host,
     "Mounts":[{"Destination":"/rail","Type":"volume","Name":m.VOLUME,"RW":True}],
     "State":{"Running":False,"ExitCode":0}}
m.volume=lambda *args:True
m.run=lambda *args,**kw:types.SimpleNamespace(stdout=json.dumps([obj]))
check(m.inspect_owned(cid,nonce)["Id"]==cid)
for section,key,val in (
    ("Config","Entrypoint",["bash"]),("Config","Cmd",[]),("Config","User","0:0"),
    ("HostConfig","NetworkMode","host"),("HostConfig","CapDrop",[]),("HostConfig","SecurityOpt",[]),
    ("HostConfig","Privileged",True),("HostConfig","PidMode","host"),("HostConfig","PortBindings",{"25565/tcp":[]})):
    bad=copy.deepcopy(obj);bad[section][key]=val
    m.run=lambda *args,bad=bad,**kw:types.SimpleNamespace(stdout=json.dumps([bad]))
    refuses(lambda:m.inspect_owned(cid,nonce))

m.attached=lambda *args:None
calls=[]
m.run=lambda args,**kw:(calls.append(args) or types.SimpleNamespace(stdout=cid+"\n"))
m.inspect_owned=lambda id,expected_nonce=None:copy.deepcopy(obj) if not calls or "--publish" not in calls[-1] else {
    **obj,"HostConfig":{**host,"NetworkMode":"bridge","PortBindings":{"25565/tcp":[{"HostIp":"127.0.0.1","HostPort":"25577"}]}}}
m.DOCKER_PATH_QUALIFIED=True;m.ARCHIVE_SHA256=digest
check(m.create({"nonce":nonce},False)==cid and calls[-1][calls[-1].index("--network")+1]=="none"
      and "--publish" not in calls[-1] and "-Dtlc.playerlab.rail290.armed=true" in calls[-1])
check(m.create({"nonce":nonce},True)==cid and calls[-1][calls[-1].index("--network")+1]=="bridge"
      and calls[-1][calls[-1].index("--publish")+1]=="127.0.0.1:25577:25565")

# Asynchronous console mock: no real subprocess, no output buffering; exact exit 0.
class FakeInput(io.StringIO):
    def close(self):
        self.saved=self.getvalue();super().close()

class FakeAttach:
    def __init__(self):
        self.stdin=FakeInput();self.rc=None;self.terminated=False
    def poll(self):
        return self.rc
    def wait(self,timeout):
        self.rc=0;return 0
    def terminate(self):
        self.terminated=True;self.rc=-15
    def kill(self):
        self.rc=-9

apps=[]
def popen(args,**kw):
    assert args==["docker","attach","--sig-proxy=false",cid]
    assert kw["stdout"]==subprocess.DEVNULL and kw["stderr"]==subprocess.DEVNULL and kw["stdin"]==subprocess.PIPE
    attach=FakeAttach();apps.append(attach);return attach

m.subprocess=types.SimpleNamespace(Popen=popen,PIPE=subprocess.PIPE,DEVNULL=subprocess.DEVNULL,
                                   TimeoutExpired=subprocess.TimeoutExpired)
m.inspect_owned=lambda id:{"Id":cid,"State":{"Running":False,"ExitCode":0}}
m.clean_stop(cid)
check(apps[-1].stdin.saved=="stop\n" and apps[-1].rc==0)
m.inspect_owned=lambda id:{"Id":cid,"State":{"Running":False,"ExitCode":143}}
refuses(lambda:m.clean_stop(cid))
check(apps[-1].terminated)

print(f"Rail launcher v4.1 offline synthetic checks passed: {cases}; no Docker, network or native proof")

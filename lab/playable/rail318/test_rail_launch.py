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
PIN="46903d3a30537b48efdb583c49f90d9d4248d7529a211f8c1b18ed0f2c075753"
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

# Pinned image declares only /data, never an anonymous volume.
digest_image=m.IMAGE.split("@",1)[1]
good=[{"RepoDigests":["itzg/minecraft-server@"+digest_image],"Config":{"Volumes":{"/data":{}}}}]
check(m.validate_image_config(good))
for bad in ([{"RepoDigests":["itzg/minecraft-server@"+digest_image],"Config":{"Volumes":{"/data":{},"/rail":{}}}}],
            [{"RepoDigests":["itzg/minecraft-server@"+digest_image],"Config":{"Volumes":{}}}],
            [{"RepoDigests":["itzg/minecraft-server@sha256:"+"a"*64],"Config":{"Volumes":{"/data":{}}}}]):
    refuses(lambda bad=bad:m.validate_image_config(bad))
# Generated verifier shell: each potentially failing find/grep assignment stands alone,
# with pipefail and no &&-list errexit suppression. Mock helper output, no Docker.
verify_calls=[]
entries=[{"name":"Example_1","uuid":"11111111-1111-1111-1111-111111111111"}]
def verify_helper(nonce,body,**kw):
    verify_calls.append((body,kw))
    return types.SimpleNamespace(stdout=(json.dumps(entries)+"\n[]") if body.startswith("set -euo pipefail;") else "")
m.helper=verify_helper
m.verify_root(manifest,entries)
body,kw=verify_calls[0]
check(body.startswith("set -euo pipefail\n") and "&& test" not in body and kw["readonly"] is True)
check(all(x in body for x in ("mods_count=$(find","mods_bad=$(find","mods_jars=$(find","lib_links=$(find","lib_bad=$(find","lib_files=$(find","value_count=$(grep","key_count=$(grep")))
check("test -f .tlc-rail-station-290-proof\ntest ! -L .tlc-rail-station-290-proof" in body
      and "test -f .attempt-consumed\ntest ! -L .attempt-consumed" in body)
check(subprocess.run(["bash","-n"],input=body,text=True).returncode==0)
m.helper=lambda nonce,body,**kw:types.SimpleNamespace(stdout=(json.dumps(entries)+"\n[] trailing") if body.startswith("set -euo pipefail;") else "")
refuses(lambda:m.verify_root(manifest,entries))
# Exact Docker inspect/argv guards with only synthetic dicts. The module is patched
# before toggling inert release guards; no real Docker or profile operation can run.
cid="c"*64;nonce="b"*32
cfg={"Labels":{"com.tlc.project":m.PROJECT,"com.tlc.nonce":nonce},"Image":m.IMAGE,"WorkingDir":m.root_path(nonce),
     "User":"1000:1000","Entrypoint":["java"],"Cmd":m.java_args(nonce),"OpenStdin":True,"Tty":False,"Healthcheck":{"Test":["NONE"]}}
host={"NetworkMode":"none","RestartPolicy":{"Name":"no","MaximumRetryCount":0},"Privileged":False,
      "CapAdd":None,"CapDrop":["ALL"],"SecurityOpt":["no-new-privileges"],"PidMode":"","PortBindings":{},"LogConfig":{"Type":"json-file","Config":{"max-size":"8m","max-file":"1"}}}
obj={"Id":cid,"Name":"/"+m.NAME,"Config":cfg,"HostConfig":host,
     "Mounts":[{"Destination":"/data","Type":"volume","Name":m.VOLUME,"RW":True}],
     "State":{"Running":False,"ExitCode":0}}
m.volume=lambda *args:True
m.run=lambda *args,**kw:types.SimpleNamespace(stdout=json.dumps([obj]))
check(m.inspect_owned(cid,nonce)["Id"]==cid)
for section,key,val in (
    ("Config","Entrypoint",["bash"]),("Config","Cmd",[]),("Config","User","0:0"),("Config","Healthcheck",{"Test":["CMD","bad"]}),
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
m.DOCKER_PATH_QUALIFIED=True;m.ARCHIVE_SHA256=digest;m.IMAGE_VALIDATED=True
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

# Captured helper CID: start/wait timeout must stop and remove only that actual helper.
# No real filesystem/process: mock exclusive cidfile read and temporary directory.
class FakeTemp:
    def __init__(self,*args,**kw):pass
    def __enter__(self):return "/synthetic/helper-id"
    def __exit__(self,*args):pass
m.tempfile=types.SimpleNamespace(TemporaryDirectory=FakeTemp)
m.regular=lambda *args:cid.encode()
m.secrets=types.SimpleNamespace(token_hex=lambda n:"d"*16)
helper_calls=[];active=[False];created=[None]
def helper_run(args,**kw):
    helper_calls.append(args)
    if args[:2]==["docker","create"]:
        created[0]=args
        return types.SimpleNamespace(stdout=cid+"\n")
    if args[:2]==["docker","inspect"]:
        assert args[2]==cid
        aa=created[0];token=aa[aa.index("--label")+1].split("=",1)[1]
        helper_obj={"Id":cid,"Name":"/"+aa[aa.index("--name")+1],
        "Config":{"Labels":{"com.tlc.helper":token},"Image":m.IMAGE,"User":"1000:1000","WorkingDir":m.root_path(nonce),
                  "Entrypoint":["/bin/bash"],"Cmd":["-c","true"],"Healthcheck":{"Test":["NONE"]}},
        "HostConfig":{"NetworkMode":"bridge","PortBindings":{},"Privileged":False,"CapDrop":["ALL"],"CapAdd":None,
                      "SecurityOpt":["no-new-privileges"],"PidMode":"","RestartPolicy":{"Name":"no","MaximumRetryCount":0},
                      "LogConfig":{"Type":"json-file","Config":{"max-size":"8m","max-file":"1"}},"ReadonlyRootfs":False},
        "Mounts":[{"Destination":"/data","Type":"volume","Name":m.VOLUME,"RW":True}],
        "State":{"Running":active[0],"ExitCode":0}}
        return types.SimpleNamespace(stdout=json.dumps([helper_obj]))
    if args[:2]==["docker","start"]:
        assert args[2]==cid;active[0]=True
        return types.SimpleNamespace(stdout=cid)
    if args[:2]==["docker","wait"]:
        raise subprocess.TimeoutExpired(args,1)
    if args[:2]==["docker","stop"]:
        assert args[-1]==cid;active[0]=False
        return types.SimpleNamespace(stdout=cid)
    if args[:2]==["docker","rm"]:
        assert args==["docker","rm","-v",cid]
        return types.SimpleNamespace(stdout=cid)
    raise AssertionError(args)
m.run=helper_run
try:
    m.owned_helper(m.VOLUME,m.root_path(nonce),"true",m.PROJECT,network="bridge",timeout=1)
    raise AssertionError("timed-out helper accepted")
except subprocess.TimeoutExpired:pass
check(["docker","stop","-t","10",cid] in helper_calls and ["docker","rm","-v",cid] in helper_calls
      and "--no-healthcheck" in created[0] and "target=/data,volume-nocopy" in created[0][created[0].index("--mount")+1])
print(f"Rail launcher v5.1 offline synthetic checks passed: {cases}; no Docker, network or native proof")

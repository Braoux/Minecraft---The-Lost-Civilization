#!/usr/bin/env python3
"""Closed Docker transport smoke for a sealed Stage A/B rail archive. No native run by import."""
import hashlib,importlib.util,io,json,os,re,stat,subprocess,sys,tempfile,time,urllib.error,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=HERE.parent.parent
LAUNCHER=REPO/"lab/playable/rail318/rail-launch.py"
GATE=HERE/"rail_release_gate.py"
LAUNCHER_SHA="46903d3a30537b48efdb583c49f90d9d4248d7529a211f8c1b18ed0f2c075753"
GATE_SHA="5b619e9e9bf59199952fea2ad56b0afac42c06dc33f9ae0ac69589c55afd43f7"
HOST_SOURCE=REPO/"tests/rail-player-host/RailStationPlayerHost.java"
HOST_SOURCE_SHA="5ab4ed74cb7fbc18579ffc4b6010518c317eb276e2947b8670d12ea2c22101a3"
BRANCH="refs/heads/ci/318-rail-docker-smoke-prefetch-once"
WORKFLOW=".github/workflows/rail-docker-smoke-prefetch-once.yml"
MAX_LOG=8<<20
HEX=re.compile(r"[a-f0-9]{64}")
RUN=re.compile(r"[1-9]\d{0,13}")
STAGE="guard"
OWNED_VOLUME=None
OWNED_CID=None
LAUNCHER_MODULE=None
class Refused(Exception):pass
def need(v,reason):
    if not v:raise Refused(reason)
def stage(s):
    global STAGE
    STAGE=s
    print("TLC_RAIL_DOCKER_STAGE "+s,flush=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(path,digest,name):
    need(path.resolve()==path and not path.is_symlink() and path.is_file() and sha(path.read_bytes())==digest,"SOURCE_PIN")
    spec=importlib.util.spec_from_file_location(name,path);need(spec is not None and spec.loader is not None,"SOURCE_IMPORT")
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def run(args,timeout=60,ok=True,text=True):
    p=subprocess.run(args,cwd=REPO,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,text=text)
    if ok:need(p.returncode==0,"COMMAND_FAILED")
    return p
def arm():
    env=os.environ
    need(env.get("GITHUB_ACTIONS")=="true" and env.get("RUNNER_ENVIRONMENT")=="github-hosted" and env.get("RUNNER_OS")=="Linux","HOSTED_ONLY")
    need(env.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization" and env.get("GITHUB_ACTOR")=="Braoux"
         and env.get("GITHUB_EVENT_NAME")=="push" and env.get("GITHUB_REF")==BRANCH and env.get("GITHUB_RUN_ATTEMPT")=="1"
         and env.get("TLC_RAIL_DOCKER_SMOKE_ARMED")=="yes","UNARMED")
    source=env.get("TLC_RAIL_DOCKER_SOURCE","");archive=env.get("TLC_RAIL_DOCKER_ARCHIVE_SHA256","")
    source_run=env.get("TLC_RAIL_DOCKER_ARCHIVE_RUN","");run_id=env.get("GITHUB_RUN_ID","")
    n=env.get("TLC_RAIL_DOCKER_ARCHIVE_BYTES","")
    need(re.fullmatch(r"[a-f0-9]{40}",source) and HEX.fullmatch(archive) and RUN.fullmatch(source_run)
         and RUN.fullmatch(run_id) and re.fullmatch(r"[1-9]\d{0,8}",n),"ARM_PINS")
    need(run(["git","rev-parse","HEAD^"]).stdout.strip()==source and
         run(["git","diff","--name-only",source,"HEAD"]).stdout.splitlines()==[WORKFLOW],"ARM_PARENT")
    temp=Path(env["RUNNER_TEMP"]).resolve()
    need(temp.is_absolute() and temp.is_dir() and not temp.is_symlink(),"RUNNER_TEMP")
    return temp,archive,int(n),source_run,run_id
def parse_archive(blob,expected_hash,expected_bytes,source_run,launcher,gate):
    need(type(blob) is bytes and HEX.fullmatch(expected_hash) and type(expected_bytes) is int
         and 0<expected_bytes<=launcher.MAX_ARCHIVE and len(blob)==expected_bytes and sha(blob)==expected_hash,"ARCHIVE_PIN")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        infos=z.infolist();names=[i.filename for i in infos]
        need(1<=len(infos)<=launcher.MAX_FILES+1 and names==sorted(names) and len(set(names))==len(names)
             and len({n.casefold() for n in names})==len(names),"ZIP_MEMBER_SET")
        info=z.getinfo("RAIL-PROVENANCE.json");need(launcher.zip_regular(info) and info.file_size<=1<<20,"MANIFEST_ENTRY")
        manifest=json.loads(z.read(info));records=launcher.validate_manifest(manifest)
        need(manifest["source_run"]==source_run and set(records)==set(names)-{"RAIL-PROVENANCE.json"},"ARCHIVE_HANDOFF")
        files={};total=0
        for i in infos:
            n=i.filename;launcher.safe_member(n);gate.safe_name(n)
            need(launcher.zip_regular(i) and i.file_size<=64<<20,"ZIP_ENTRY")
            if n.startswith(launcher.WORLD+"/"):
                rel=n[len(launcher.WORLD)+1:]
                need(rel!="session.lock" and gate.world_allowed(rel),"WORLD_MEMBER")
            total+=i.file_size;need(total<=launcher.MAX_EXPANDED,"ZIP_BUDGET")
            with z.open(i) as f:data=f.read(i.file_size+1)
            need(len(data)==i.file_size,"ZIP_LENGTH")
            if n!="RAIL-PROVENANCE.json":
                need(records[n]=={"bytes":len(data),"sha256":sha(data)},"MEMBER_PIN")
                if n.startswith(launcher.WORLD+"/"):
                    gate.verify_world_member(n[len(launcher.WORLD)+1:],data)
            files[n]=data
    need(manifest["host_source_sha256"]==HOST_SOURCE_SHA and
         gate.validate_host_jar(files[launcher.HOST])==manifest["host_jar_sha256"],"HOST_JAR")
    need(files[".tlc-rail-station-290-proof"]==("TLC_RAIL_STATION_290_V1\n"+manifest["nonce"]+"\n").encode()
         and files[".attempt-consumed"]==b"ONE EXACT RAIL INSTALL ATTEMPT\n","SOURCE_MARKERS")
    return manifest,files
def write_exact(root,name,data):
    p=root.joinpath(*name.split("/"));p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("xb") as f:f.write(data)
def props(world):
    return ("server-ip=127.0.0.1\nserver-port=0\nonline-mode=true\nwhite-list=true\nenforce-whitelist=true\n"
      "enable-rcon=false\nenable-query=false\nenable-status=false\nenable-jmx-monitoring=false\nmax-players=1\n"
      "level-name="+world+"\nlevel-type=minecraft:flat\ngenerate-structures=false\ngamemode=adventure\nforce-gamemode=true\n"
      "difficulty=peaceful\nspawn-protection=0\nview-distance=8\nsimulation-distance=6\n").encode()
def engine(launcher):
    stage("PREFETCH_ENGINE_CONTEXT")
    need(not os.environ.get("DOCKER_HOST"),"REMOTE_ENGINE")
    endpoint=json.loads(run(["docker","context","inspect","--format","{{json .Endpoints.docker.Host}}"]).stdout)
    need(isinstance(endpoint,str) and endpoint.startswith("unix://"),"REMOTE_ENGINE")
    stage("PREFETCH_ENGINE_VERSION")
    v=run(["docker","version","--format","{{.Server.Version}}"]).stdout.strip();m=re.match(r"^(\d+)\.(\d+)\.(\d+)",v)
    need(m and tuple(map(int,m.groups()))>=(28,0,0) and run(["docker","info","--format","{{.OSType}}"]).stdout.strip()=="linux","DOCKER_ENGINE")
    launcher.IMAGE_VALIDATED=False
    stage("PREFETCH_IMAGE_PULL")
    launcher.run(["docker","pull",launcher.IMAGE],timeout=600)
    stage("PREFETCH_IMAGE_INSPECT")
    image=json.loads(launcher.run(["docker","image","inspect",launcher.IMAGE]).stdout)
    stage("PREFETCH_IMAGE_METADATA")
    launcher.validate_image_config(image)
    launcher.IMAGE_VALIDATED=True
def inspect_volume(name,run_id,nonce):
    rows=json.loads(run(["docker","volume","inspect",name]).stdout)
    need(len(rows)==1,"VOLUME_IDENTITY");v=rows[0];labels=v.get("Labels") or {}
    need(v.get("Name")==name and v.get("Driver")=="local" and not v.get("Options")
         and labels.get("com.tlc.smoke.run")==run_id and labels.get("com.tlc.smoke.nonce")==nonce,"VOLUME_IDENTITY")
def attached(name,expected=None):
    ids=run(["docker","ps","-a","--no-trunc","--filter","volume="+name,"--format","{{.ID}}"]).stdout.split()
    need(ids==([expected] if expected else []),"VOLUME_SHARED")
def helper(image,volume,root,body,staging=None,network="none",timeout=120,readonly=False):
    need(LAUNCHER_MODULE is not None and image==LAUNCHER_MODULE.IMAGE,"HELPER_SOURCE")
    # Same captured-CID helper lifecycle as local launcher; only this unique run-owned volume.
    return LAUNCHER_MODULE.owned_helper(volume,root,body,volume,staging,network,timeout,readonly)
def stage_fixture(staging,manifest,files,launcher):
    stage("PREFETCH_FIXTURE_COPY")
    for name,data in files.items():write_exact(staging,name,data)
    (staging/"mods").mkdir()
    labels={"create-1.21.1-6.0.10.jar":"CREATE","sable-neoforge-1.21.1-2.0.6.jar":"SABLE",
            "create-aeronautics-bundled-1.21.1-1.3.3.jar":"AERO"}
    need(set(launcher.CORE)==set(labels),"CORE_ARTIFACT")
    for name,(url,digest) in launcher.CORE.items():
        stage("PREFETCH_FETCH_"+labels[name])
        p=staging/"mods"/name;launcher.fetch(url,digest,p)
        stage("PREFETCH_VERIFY_"+labels[name])
        b=launcher.regular(p,64<<20);rec=manifest["runtime"]["core_artifacts"][name]
        need(len(b)==rec["bytes"] and hashlib.sha1(b).hexdigest()==rec["sha1"] and hashlib.sha512(b).hexdigest()==rec["sha512"],"CORE_ARTIFACT")
    stage("PREFETCH_FETCH_INSTALLER")
    launcher.fetch(*launcher.INSTALLER,staging/"installer.jar")
    stage("PREFETCH_FIXTURE_SEAL")
    write_exact(staging,"mods/"+launcher.HOST,files[launcher.HOST])
    write_exact(staging,"whitelist.json",b"[]");write_exact(staging,"ops.json",b"[]")
    write_exact(staging,"eula.txt",b"eula=true\n");write_exact(staging,"server.properties",props(launcher.WORLD))
    write_exact(staging,".rail-player-host-smoke-seal",("TLC_RAIL_PLAYER_HOST_SMOKE_V1\n"+manifest["nonce"]+"\n"+manifest["cart_uuid"]+"\n").encode())
    write_exact(staging,".tlc-libraries.sha256",launcher.library_checks(manifest["runtime"]))
    checks="\n".join(f"{r['sha256']}  {p}" for p,r in sorted(manifest["members"].items()))
    checks+="\n"+"\n".join(f"{h}  mods/{n}" for n,(_,h) in sorted(launcher.CORE.items()))+"\n"+manifest["host_jar_sha256"]+"  mods/"+launcher.HOST+"\n"+launcher.INSTALLER[1]+"  installer.jar\n"
    checks=checks.encode();write_exact(staging,".tlc-source-checks",checks)
    payload_checks=("\n".join(f"{r['sha256']}  {name}" for name,r in sorted(manifest["source_payload"].items()))+"\n").encode()
    write_exact(staging,".tlc-source-payload-checks",payload_checks)
    return sha(checks)
def verify_root(volume,root,manifest,launcher,before):
    image=launcher.IMAGE
    checks="\n".join(f"{h}  mods/{n}" for n,(_,h) in sorted(launcher.CORE.items()))+"\n"+manifest["host_jar_sha256"]+"  mods/"+launcher.HOST+"\n"
    lib=sha(launcher.library_checks(manifest["runtime"]));count=len(manifest["runtime"]["libraries_sha256"])
    nonce=manifest["nonce"];ident=manifest["cart_uuid"]
    seals={".rail-player-host-smoke-seal":("TLC_RAIL_PLAYER_HOST_SMOKE_V1\n"+nonce+"\n"+ident+"\n").encode(),
           ".tlc-rail-station-290-proof":("TLC_RAIL_STATION_290_V1\n"+nonce+"\n").encode(),
           ".attempt-consumed":b"ONE EXACT RAIL INSTALL ATTEMPT\n"}
    nofiles=[".rail-player-host-seal",".host-disabled",".hub-pending",".safety-pending",".reset-pending"]
    if before:nofiles+=[".smoke-complete",".hub-ready",".safety-ready"]
    else:seals.update({".hub-ready":b"HUB V1\n",".safety-ready":b"SAFETY V1\n",".smoke-complete":f"SMOKE {ident}\n".encode()})
    checks+="".join(f"{sha(v)}  {k}\n" for k,v in sorted(seals.items()))+f"{lib}  .tlc-libraries.sha256\n"
    body=f"""set -euo pipefail
test -d {root}
test ! -L {root}
cd {root}
test -d {launcher.WORLD}
test ! -L {launcher.WORLD}
test -f {launcher.WORLD}/level.dat
test ! -L {launcher.WORLD}/level.dat
test -d libraries
test ! -L libraries
test -f server.properties
test ! -L server.properties
test -f whitelist.json
test ! -L whitelist.json
test -f ops.json
test ! -L ops.json
test -f .tlc-libraries.sha256
test ! -L .tlc-libraries.sha256
test -d mods
test ! -L mods
mods_count=$(find mods -mindepth 1 -maxdepth 1 -printf '.\\n' | wc -l)
test "$mods_count" = 4
mods_bad=$(find mods -mindepth 1 -maxdepth 1 ! -type f -print -quit)
test -z "$mods_bad"
mods_jars=$(find mods -mindepth 1 -maxdepth 1 -type f -name '*.jar' -printf '.\\n' | wc -l)
test "$mods_jars" = 4
lib_links=$(find libraries -type l -print -quit)
test -z "$lib_links"
lib_bad=$(find libraries ! -type d ! -type f -print -quit)
test -z "$lib_bad"
lib_files=$(find libraries -type f -printf '.\\n' | wc -l)
test "$lib_files" = {count}
sha256sum -c .tlc-libraries.sha256
"""
    # Test each expected file before hashing; separate tests avoid errexit's && list exception.
    body+="\n".join(f"test -f {n}\ntest ! -L {n}" for n in seals)+"\n"
    body+="sha256sum -c - <<'CHECKS'\n"+checks+"CHECKS\n"
    body+="\n".join(f"test ! -e {n}\ntest ! -L {n}" for n in nofiles)+"\n"
    required={"server-ip":"127.0.0.1","server-port":"0","online-mode":"true","white-list":"true",
              "enforce-whitelist":"true","enable-rcon":"false","enable-query":"false","enable-status":"false",
              "enable-jmx-monitoring":"false","max-players":"1","level-name":launcher.WORLD}
    body+="\n".join(
        "value_count=$(grep -Fxc -- '"+key+"="+value+"' server.properties)\n"
        "key_count=$(grep -c '^"+key+"=' server.properties)\n"
        'test "$value_count" = 1\ntest "$key_count" = 1'
        for key,value in required.items())+"\n"
    if before:
        # Source world (not just layout booleans) rechecked on-volume, exactly from sealed archive.
        source=manifest["source_payload"]
        payload_checks=("\n".join(f"{r['sha256']}  {name}" for name,r in sorted(source.items()))+"\n").encode()
        body+="test -f .tlc-source-payload-checks\ntest ! -L .tlc-source-payload-checks\n"
        body+=f"payload_hash=$(sha256sum .tlc-source-payload-checks | cut -d ' ' -f1)\ntest \"$payload_hash\" = {sha(payload_checks)}\nsha256sum -c .tlc-source-payload-checks\n"
        body+=f"world_links=$(find {launcher.WORLD} -type l -print -quit)\ntest -z \"$world_links\"\n"
        body+=f"world_bad=$(find {launcher.WORLD} ! -type d ! -type f -print -quit)\ntest -z \"$world_bad\"\n"
        body+=f"world_files=$(find {launcher.WORLD} -type f -printf '.\\n' | wc -l)\ntest \"$world_files\" = "+str(sum(n.startswith(launcher.WORLD+"/") for n in source))+"\n"
    else:
        body+=f"test ! -L {launcher.WORLD}/playerdata\nif test -e {launcher.WORLD}/playerdata; then\n test -d {launcher.WORLD}/playerdata\n player_files=$(find {launcher.WORLD}/playerdata -mindepth 1 -print -quit)\n test -z \"$player_files\"\nfi\n"
    body+="printf '\\nTLC_ACCESS_START\\n'; cat whitelist.json; printf '\\n'; cat ops.json; printf '\\nTLC_ACCESS_END\\n'"
    result=helper(image,volume,root,body,readonly=True)
    start=result.stdout.split("TLC_ACCESS_START\n")
    need(len(start)==2 and "TLC_ACCESS_END" in start[1],"ACCESS_READ")
    raw=start[1].split("TLC_ACCESS_END",1)[0].strip();d=json.JSONDecoder();wl,i=d.raw_decode(raw);tail=raw[i:].lstrip();ops,j=d.raw_decode(tail)
    need(wl==[] and ops==[] and not tail[j:].strip(),"ACCESS_EMPTY")
def java_args(launcher,nonce):
    args=launcher.java_args(nonce);i=args.index("@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt")
    return [*args[:i],"-Dtlc.playerlab.rail290.smoke=true",*args[i:]]
def inspect_container(cid,name,run_id,nonce,volume,root,launcher):
    rows=json.loads(run(["docker","inspect",cid]).stdout)
    need(len(rows)==1,"CONTAINER_IDENTITY");x=rows[0];c=x["Config"];h=x["HostConfig"];labels=c.get("Labels") or {}
    need(x["Id"]==cid and x["Name"]=="/"+name and labels.get("com.tlc.smoke.run")==run_id and labels.get("com.tlc.smoke.nonce")==nonce
         and c["Image"]==launcher.IMAGE and c["WorkingDir"]==root and c["User"]=="1000:1000"
         and c.get("Entrypoint")==["java"] and c.get("Cmd")==java_args(launcher,nonce)
         and c.get("OpenStdin") is True and not c.get("Tty") and (c.get("Healthcheck") or {}).get("Test")==["NONE"],"CONTAINER_IDENTITY")
    need(h.get("NetworkMode")=="none" and not h.get("PortBindings") and not h.get("Privileged")
         and not h.get("CapAdd") and set(h.get("CapDrop") or [])=={"ALL"}
         and set(h.get("SecurityOpt") or []) in ({"no-new-privileges"},{"no-new-privileges:true"})
         and h.get("PidMode") in ("",None) and h.get("RestartPolicy",{}).get("Name")=="no"
         and h.get("RestartPolicy",{}).get("MaximumRetryCount")==0,"CONTAINER_ISOLATION")
    need(h.get("LogConfig",{}).get("Type")=="json-file" and h["LogConfig"].get("Config")=={"max-size":"8m","max-file":"1"},"LOG_BOUND")
    mounts=x["Mounts"];need(len(mounts)==1 and mounts[0]["Destination"]=="/data"
         and mounts[0]["Type"]=="volume" and mounts[0]["Name"]==volume and mounts[0].get("RW") is True,"CONTAINER_MOUNT")
    return x
def main():
    global OWNED_VOLUME,OWNED_CID,LAUNCHER_MODULE
    temp,archive_pin,archive_bytes,source_run,run_id=arm()
    launcher=load(LAUNCHER,LAUNCHER_SHA,"rail_launcher")
    LAUNCHER_MODULE=launcher
    gate=load(GATE,GATE_SHA,"rail_gate")
    need(launcher.ARCHIVE_SHA256=="UNSEALED" and launcher.DOCKER_PATH_QUALIFIED is False,"LAUNCHER_STATE")
    need(sha(gate.secure_read(HOST_SOURCE))==HOST_SOURCE_SHA,"HOST_SOURCE_PIN")
    artifact=temp/"rail318-stageab";need(artifact.resolve()==artifact and artifact.is_dir() and not artifact.is_symlink(),"ARTIFACT_ROOT")
    archive=artifact/"rail290-source-host.zip"
    blob=gate.secure_read(archive,launcher.MAX_ARCHIVE)
    manifest,files=parse_archive(blob,archive_pin,archive_bytes,source_run,launcher,gate)
    need(sha(gate.secure_read(artifact/"tlc-lab-core.mrpack",2<<20))==launcher.CORE_PACK,"CLIENT_REFERENCE_PIN")
    nonce=manifest["nonce"];root=launcher.root_path(nonce);identity=manifest["cart_uuid"]
    name=f"tlc-rail318-docker-smoke-{run_id}";volume=name+"-data"
    stage("ARCHIVE_PIN_OK")
    with tempfile.TemporaryDirectory(prefix="tlc-rail318-docker-",dir=temp) as td:
        staging=Path(td).resolve();stage("PREFETCH")
        engine(launcher);check_pin=stage_fixture(staging,manifest,files,launcher)
        need(run(["docker","volume","inspect",volume],ok=False).returncode!=0,"VOLUME_EXISTS")
        out=run(["docker","volume","create","--label","com.tlc.smoke.run="+run_id,"--label","com.tlc.smoke.nonce="+nonce,volume]).stdout.strip()
        need(out==volume,"VOLUME_CREATE");inspect_volume(volume,run_id,nonce);OWNED_VOLUME=(volume,run_id,nonce)
        attached(volume)
        stage("PRESEED")
        members=[launcher.WORLD,".tlc-rail-station-290-proof",".attempt-consumed","RAIL-PROVENANCE.json","mods","installer.jar","whitelist.json","ops.json","eula.txt","server.properties",".rail-player-host-smoke-seal",".tlc-libraries.sha256",".tlc-source-payload-checks"]
        body=f"""set -euo pipefail
test -z "$(ls -A /data)"
cd /fixture
test "$(sha256sum .tlc-source-checks | cut -d ' ' -f1)" = '{check_pin}'
sha256sum -c .tlc-source-checks
mkdir {root}
cp -R {' '.join(members)} {root}/
chown -R 1000:1000 {root}
"""
        helper(launcher.IMAGE,volume,root,body,staging=staging,timeout=180);attached(volume)
        stage("INSTALLER_PREFETCH")
        helper(launcher.IMAGE,volume,root,"set -eu\njava -jar installer.jar --installServer\n",network="bridge",timeout=900)
        attached(volume);verify_root(volume,root,manifest,launcher,before=True)
        stage("CLOSED_CREATE")
        cid=run(["docker","create","--name",name,"--label","com.tlc.smoke.run="+run_id,"--label","com.tlc.smoke.nonce="+nonce,
                 "--network","none","--restart","no","--no-healthcheck","--interactive","--user","1000:1000","--cap-drop","ALL","--security-opt","no-new-privileges",
                 "--log-driver","json-file","--log-opt","max-size=8m","--log-opt","max-file=1",
                 "--mount",f"type=volume,source={volume},target=/data,volume-nocopy","--workdir",root,
                 "--entrypoint","java",launcher.IMAGE,*java_args(launcher,nonce)],timeout=120).stdout.strip()
        need(HEX.fullmatch(cid),"CONTAINER_CREATE")
        x=inspect_container(cid,name,run_id,nonce,volume,root,launcher);need(not x["State"]["Running"],"CONTAINER_CREATE")
        attached(volume,cid);OWNED_CID=(cid,name,run_id,nonce,volume,root,launcher)
        stage("CLOSED_START");run(["docker","start",cid])
        x=inspect_container(cid,name,run_id,nonce,volume,root,launcher);need(x["State"]["Running"],"CONTAINER_START")
        # Actual kernel namespace witness in the running container; no simulated isolation assertion.
        run(["docker","exec",cid,"/bin/bash","-c","set -euo pipefail; test \"$(ls -A /sys/class/net)\" = lo; test \"$(wc -l < /proc/net/route)\" = 1"])
        mark=gate.SMOKE_NS.encode()+b"\n"
        stage("ISOLATION_PASS")
        ec=run(["docker","wait",cid],timeout=300).stdout.strip();need(ec=="0","GAME_EXIT")
        x=inspect_container(cid,name,run_id,nonce,volume,root,launcher);need(not x["State"]["Running"] and x["State"]["ExitCode"]==0,"GAME_EXIT")
        logs=run(["docker","logs","--tail","20000",cid],timeout=20,text=False)
        # Docker stdout/stderr are separate in non-TTY; Minecraft host markers and stopping log must
        # retain their order. Require them all on stdout, and reject any player/host marker in stderr.
        need(len(logs.stdout)+len(logs.stderr)+len(mark)<=MAX_LOG and b"TLC_RAIL_PLAYER_HOST_" not in logs.stderr
             and not re.search(rb"joined the game|logged in with entity id",logs.stderr,re.I),"LOG_SCOPE")
        need(gate.parse_smoke(mark+logs.stdout,0,identity,False),"SMOKE_PROOF")
        stage("READY_SAVE_EXIT_UUID_PASS")
        # Stop container is still identified but remove only our actual returned id before inspection helper.
        run(["docker","rm","-v",cid]);OWNED_CID=None;attached(volume)
        verify_root(volume,root,manifest,launcher,before=False)
        need(sha(gate.secure_read(archive,launcher.MAX_ARCHIVE))==archive_pin,"SOURCE_ARCHIVE_CHANGED")
        stage("JOURNAL_ACCESS_ARCHIVE_PASS")
        print("TLC_RAIL_DOCKER_SMOKE_PASS actual_ready=1 saved=1 clean_exit=1 same_uuid=1 players=0 published_ports=0 interactive=0",flush=True)
def cleanup():
    global OWNED_VOLUME,OWNED_CID
    if OWNED_CID is not None:
        cid,name,run_id,nonce,volume,root,launcher=OWNED_CID
        try:
            x=inspect_container(cid,name,run_id,nonce,volume,root,launcher)
            if x["State"]["Running"]:run(["docker","stop","-t","30",cid],timeout=60,ok=False)
            x=inspect_container(cid,name,run_id,nonce,volume,root,launcher)
            if not x["State"]["Running"]:run(["docker","rm","-v",cid])
        except Exception:return
    if OWNED_VOLUME is not None:
        volume,run_id,nonce=OWNED_VOLUME
        try:inspect_volume(volume,run_id,nonce);attached(volume);run(["docker","volume","rm",volume])
        except Exception:pass
def failure_category(exc):
    if isinstance(exc,urllib.error.HTTPError):
        return ("redirect_refused" if 300<=exc.code<=399 else "http_4xx" if 400<=exc.code<=499
                else "http_5xx" if 500<=exc.code<=599 else "http_other")
    if isinstance(exc,urllib.error.URLError):return "timeout" if isinstance(exc.reason,TimeoutError) else "url_transport"
    if isinstance(exc,(TimeoutError,subprocess.TimeoutExpired)):return "timeout"
    if type(exc) is Refused:
        if exc.args==("CORE_ARTIFACT",):return "core_integrity"
        if exc.args==("DOCKER_ENGINE",):return "engine_version_or_platform"
        if exc.args==("REMOTE_ENGINE",):return "engine_context"
        return "guard"
    if LAUNCHER_MODULE is not None and type(exc) is LAUNCHER_MODULE.Refused:
        if exc.args==("artefact officiel divergent",):return "artifact_integrity"
        if exc.args==("digest image divergent",):return "image_digest"
        if exc.args==("volumes déclarés image divergents",):return "image_volume_metadata"
        if exc.args==("commande Docker refusée",):return "docker_command"
        return "guard"
    if isinstance(exc,PermissionError):return "permission"
    if isinstance(exc,FileNotFoundError):return "tool_or_file_missing"
    if isinstance(exc,OSError):return "io"
    if isinstance(exc,(ValueError,TypeError,KeyError)):return "format"
    return "unclassified"
if __name__=="__main__":
    try:main()
    except Exception as exc:
        print("TLC_RAIL_DOCKER_SMOKE_REFUSED stage="+STAGE,flush=True)
        if STAGE=="PREFETCH" or STAGE.startswith("PREFETCH_"):
            print("TLC_RAIL_DOCKER_PREFETCH_REASON category="+failure_category(exc),flush=True)
        raise SystemExit(2) from None
    finally:cleanup()

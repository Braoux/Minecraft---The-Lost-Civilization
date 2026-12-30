#!/usr/bin/env python3
"""One-use synthetic neutral discovery native seed/cold. No actors or player release."""
import hashlib,importlib.util,json,os,re,resource,secrets,shutil,signal,subprocess,sys,time
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from parse_neutral import parse,progress,diagnostic,Refused,MAX_LOG
B=Path(__file__).resolve().parent
REPO=B.parent.parent
WEATHER=B.parent/"weather-lab"
# Only the separately reviewed owned installer helper is reused; never its game/host entry point.
HELPER_PINS={
  "native_weather.py": "aff463937812a25fd7e7dbd86882a3d081d3832b9c2c19546184739ba0a11ec1",
  "parse_weather.py": "b120d3a5113d0921da4648c2f1a56f0d92160d51df5dd28bea742792b2437d17",
  "weather_archive.py": "b36cddd9650d0bde6528ecc21d05c3ec98defd4a8586f5b0b7c33667f88ab487"
}
SOURCE_PINS={
  "runtime/expedition-core/src/main/java/fr/tlc/expedition/core/TrialClock.java": "4d6be3c786f547082cafce034858db7c15a21c6eca04eb0822404959e6a86d59",
  "runtime/expedition-core/src/main/java/fr/tlc/expedition/core/SharedPhaseNotes.java": "1ca6dc24244d471d58f226c2fca06997a7e3feb502917be4fd6a9fca704e678a",
  "runtime/expedition-core/src/main/java/fr/tlc/expedition/core/PhaseObservationCoordinator.java": "2dd2e4de18ce2fcf9ff41b3ce38362afacfab1dd892d8251750258e45062adb5",
  "runtime/expedition-core/src/main/java/fr/tlc/expedition/core/AudienceRevisionFence.java": "59b387746d4c508bbc9d68b021569de6f106bbcd497331295b57cfa451bcd08e",
  "runtime/expedition-core/src/main/java/fr/tlc/expedition/core/ExpeditionAudienceRoster.java": "ac4919c03f4ea0386e8a2adbeea69192a1e9dfb052145058b09b2349d489dd9f",
  "runtime/expedition-core/src/minecraft/java/fr/tlc/expedition/core/PhaseObservationNativeAdapter.java": "83eb0562b6fa42b73b96a48281c082d5ccca45879561f6d04cd6053d52973e2f",
  "runtime/expedition-core/src/minecraft/java/fr/tlc/expedition/core/AuthoredPhaseObservationProvider.java": "0496ea506bd00077168b9e3226381ae6ae0c9ee645f2e320c67c893d08e52d04",
  "runtime/expedition-core/src/minecraft/java/fr/tlc/expedition/core/AuthoredPhaseTrialHost.java": "2580444155689869881b729c7527c985d036cff7198bd5c2934e876280570bca",
  "runtime/expedition-core/src/minecraft/java/fr/tlc/expedition/core/AuthoredTrialConsentCommands.java": "fdad0da4e42d594b05e2505769b7dc2bfaed77be5ac623c24ccf3122f2edea82",
  "runtime/expedition-core/src/minecraft/java/fr/tlc/expedition/core/AuthoredTrialLabLifecycle.java": "e312466df12140209a6e1110550b21d52e8b6cb661dcb4df579e0b574e1e001c",
  "tests/neutral-discovery-lab/src/main/java/fr/tlc/discovery/lab/NeutralDiscoveryLab.java": "1811093c1a7030d5e35a43b6ad6b202f717d5ff1b7ff9a4088f788bf42fc191d",
  "tests/neutral-discovery-lab/src/main/java/fr/tlc/discovery/lab/NeutralDiscoveryFixture.java": "f2a10a744f7576652c8145cf48f24b84c205ec78d8aed2a2761c53b0f4dde4bd",
  "tests/neutral-discovery-lab/src/main/java/fr/tlc/discovery/lab/NeutralDiscoveryLabMod.java": "702d39bd2c233e64b9f1b3ccd976a84b38c1a06b89a536eaca0ec987b9cb98d9",
  "tests/neutral-discovery-lab/src/main/resources/META-INF/neoforge.mods.toml": "3b354e41aac1e74a610d480f38bfcd7778b9dcd8497b24c5fb6beb9db720844e"
}
CLASS_SET=set([
  "fr/tlc/discovery/lab/NeutralDiscoveryFixture.class",
  "fr/tlc/discovery/lab/NeutralDiscoveryLab$Bound.class",
  "fr/tlc/discovery/lab/NeutralDiscoveryLab$Cells.class",
  "fr/tlc/discovery/lab/NeutralDiscoveryLab$Proposal.class",
  "fr/tlc/discovery/lab/NeutralDiscoveryLab$PublicOffer.class",
  "fr/tlc/discovery/lab/NeutralDiscoveryLab.class",
  "fr/tlc/discovery/lab/NeutralDiscoveryLabMod.class",
  "fr/tlc/expedition/core/AudienceRevisionFence.class",
  "fr/tlc/expedition/core/AuthoredPhaseObservationProvider$1.class",
  "fr/tlc/expedition/core/AuthoredPhaseObservationProvider$Loaded.class",
  "fr/tlc/expedition/core/AuthoredPhaseObservationProvider$Reference.class",
  "fr/tlc/expedition/core/AuthoredPhaseObservationProvider$Spec.class",
  "fr/tlc/expedition/core/AuthoredPhaseObservationProvider.class",
  "fr/tlc/expedition/core/AuthoredPhaseTrialHost$Bound.class",
  "fr/tlc/expedition/core/AuthoredPhaseTrialHost$ConsentKey.class",
  "fr/tlc/expedition/core/AuthoredPhaseTrialHost$LocalAttempt.class",
  "fr/tlc/expedition/core/AuthoredPhaseTrialHost$Pending.class",
  "fr/tlc/expedition/core/AuthoredPhaseTrialHost$Session.class",
  "fr/tlc/expedition/core/AuthoredPhaseTrialHost$Site.class",
  "fr/tlc/expedition/core/AuthoredPhaseTrialHost.class",
  "fr/tlc/expedition/core/AuthoredTrialConsentCommands$1.class",
  "fr/tlc/expedition/core/AuthoredTrialConsentCommands$Attachment.class",
  "fr/tlc/expedition/core/AuthoredTrialConsentCommands$Live.class",
  "fr/tlc/expedition/core/AuthoredTrialConsentCommands$Prompt.class",
  "fr/tlc/expedition/core/AuthoredTrialConsentCommands.class",
  "fr/tlc/expedition/core/AuthoredTrialLabLifecycle$Active.class",
  "fr/tlc/expedition/core/AuthoredTrialLabLifecycle$Agreement.class",
  "fr/tlc/expedition/core/AuthoredTrialLabLifecycle$ModeratedAdmission.class",
  "fr/tlc/expedition/core/AuthoredTrialLabLifecycle.class",
  "fr/tlc/expedition/core/ExpeditionAudienceRoster$Member.class",
  "fr/tlc/expedition/core/ExpeditionAudienceRoster$State.class",
  "fr/tlc/expedition/core/ExpeditionAudienceRoster.class",
  "fr/tlc/expedition/core/PhaseObservationCoordinator$Capture.class",
  "fr/tlc/expedition/core/PhaseObservationCoordinator$Connection.class",
  "fr/tlc/expedition/core/PhaseObservationCoordinator$Status.class",
  "fr/tlc/expedition/core/PhaseObservationCoordinator.class",
  "fr/tlc/expedition/core/PhaseObservationNativeAdapter$AttachResult.class",
  "fr/tlc/expedition/core/PhaseObservationNativeAdapter$AttachmentHandle.class",
  "fr/tlc/expedition/core/PhaseObservationNativeAdapter$AudienceAuthority.class",
  "fr/tlc/expedition/core/PhaseObservationNativeAdapter$Bound.class",
  "fr/tlc/expedition/core/PhaseObservationNativeAdapter$Provider.class",
  "fr/tlc/expedition/core/PhaseObservationNativeAdapter.class",
  "fr/tlc/expedition/core/SharedPhaseNotes$AudienceStamp.class",
  "fr/tlc/expedition/core/SharedPhaseNotes$Change.class",
  "fr/tlc/expedition/core/SharedPhaseNotes$Comparison.class",
  "fr/tlc/expedition/core/SharedPhaseNotes$Connection.class",
  "fr/tlc/expedition/core/SharedPhaseNotes$Key.class",
  "fr/tlc/expedition/core/SharedPhaseNotes$Offer.class",
  "fr/tlc/expedition/core/SharedPhaseNotes$OwnPreview.class",
  "fr/tlc/expedition/core/SharedPhaseNotes$Preview.class",
  "fr/tlc/expedition/core/SharedPhaseNotes$View.class",
  "fr/tlc/expedition/core/SharedPhaseNotes.class",
  "fr/tlc/expedition/core/TrialClock$Frame.class",
  "fr/tlc/expedition/core/TrialClock$Post.class",
  "fr/tlc/expedition/core/TrialClock$ReferenceContinuity.class",
  "fr/tlc/expedition/core/TrialClock$Token.class",
  "fr/tlc/expedition/core/TrialClock$Value.class",
  "fr/tlc/expedition/core/TrialClock.class"
])
BOOTSTRAP="tests/neutral-discovery-lab/src/main/java/fr/tlc/discovery/lab/NeutralDiscoveryLabMod.java"
ACTIVATED="ce6c03908289f5aed63d02350c4863046b71119d4e86655c485f52d49de19422"
WORLD_PREFIX="tlc-neutral-discovery-"
BRANCH="refs/heads/ci/282-neutral-discovery-archive-recheck-once-20261223"
WORKFLOW=".github/workflows/neutral-discovery-archive-recheck-once.yml"
PHASES={"gate","pins","prefetch","compile","seed","source_inventory","cold","source_recheck","archive"}
stage="gate"
COMPILE_GATES={"pins","source_copy","classpath","javac","class_roster","jar_write","jar_verify","final_pins"}
compile_gate="pins"
roster_counts=None
def cg(name):
    global compile_gate
    need(name in COMPILE_GATES);compile_gate=name
def class_counts(actual):
    actual=set(actual)
    missing=len(CLASS_SET-actual);unexpected=len(actual-CLASS_SET)
    return missing,unexpected
def need(ok):
    if not ok:raise Refused("guard")
def sha(p):
    need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1)
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def mark(name):
    global stage
    need(name in PHASES);stage=name
def verify_pins():
    for n,h in HELPER_PINS.items():need(sha(WEATHER/n)==h)
    for n,h in SOURCE_PINS.items():need(sha(REPO/n)==h)
def git(*args):
    return subprocess.run(["git",*args],cwd=REPO,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
      text=True,check=True,timeout=10).stdout.rstrip("\n")
def host_gate(lab):
    e=os.environ
    expected={"TLC_NEUTRAL_DISCOVERY_ARMED":"yes","GITHUB_ACTIONS":"true","RUNNER_ENVIRONMENT":"github-hosted","RUNNER_OS":"Linux",
      "GITHUB_REPOSITORY":"Braoux/Minecraft---The-Lost-Civilization","GITHUB_ACTOR":"Braoux","GITHUB_TRIGGERING_ACTOR":"Braoux",
      "GITHUB_RUN_ATTEMPT":"1","GITHUB_EVENT_NAME":"push","GITHUB_REF":BRANCH}
    need(all(e.get(k)==v for k,v in expected.items()) and os.getuid()!=0)
    pin=e.get("TLC_NEUTRAL_DISCOVERY_SOURCE","");head=e.get("GITHUB_SHA","")
    need(re.fullmatch(r"[a-f0-9]{40}",pin) and re.fullmatch(r"[a-f0-9]{40}",head) and pin!=head)
    need(git("rev-parse","HEAD")==head and git("rev-list","--parents","-n1","HEAD")==head+" "+pin
      and git("diff-tree","--no-commit-id","--name-status","--no-renames","-r","HEAD")=="A\t"+WORKFLOW and not git("status","--porcelain"))
    temp=Path(e["RUNNER_TEMP"]).resolve()
    need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and re.fullmatch(r"tlc-neutral-discovery\.[a-zA-Z0-9]{8}",lab.name)
      and lab.is_dir() and not list(lab.iterdir()))
def activate(raw):
    need(hashlib.sha256(raw).hexdigest()==SOURCE_PINS[BOOTSTRAP] and raw.count(b"ACTIVATION=false")==1)
    out=raw.replace(b"ACTIVATION=false",b"ACTIVATION=true")
    need(hashlib.sha256(out).hexdigest()==ACTIVATED);return out
def load_helper():
    verify_pins()
    sys.path.insert(0,str(WEATHER))
    spec=importlib.util.spec_from_file_location("reviewed_owned_weather_helper",WEATHER/"native_weather.py")
    w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
    return w
def exclusive(p,data):
    with p.open("xb") as f:f.write(data)
def run_compile(w,argv,cwd,log,env):
    # No compiler descendant or hidden output left after return.
    def limits():
        resource.setrlimit(resource.RLIMIT_FSIZE,(16<<20,16<<20))
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    began=time.monotonic();failed=False
    with log.open("xb") as f:
        proc=subprocess.Popen(argv,cwd=cwd,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,env=env,
          close_fds=True,start_new_session=True,preexec_fn=limits)
        try:
            while proc.poll() is None:
                if time.monotonic()-began>120 or log.stat().st_size>MAX_LOG:failed=True;break
                w.live_world_budget(cwd/"classes",8<<20,4<<20,512)
                time.sleep(.25)
        finally:
            if proc.poll() is None or w.group_exists(proc.pid):
                failed=True;w.stop_group(proc)
            need(proc.poll() is not None and not w.group_exists(proc.pid))
    need(not failed and proc.returncode==0 and log.stat().st_size<=MAX_LOG)
def build(w,lab,java,d):
    global roster_counts
    cg("pins");verify_pins();cg("source_copy")
    src=lab/"activated-source";src.mkdir();out=lab/"classes";out.mkdir()
    paths=[];meta=None
    for name in SOURCE_PINS:
        p=REPO/name
        if p.suffix==".toml":meta=p;continue
        need(p.suffix==".java")
        dst=src/p.name;exclusive(dst,activate(p.read_bytes()) if name==BOOTSTRAP else p.read_bytes());paths.append(dst)
    need(meta is not None and len(paths)==13)
    cg("classpath")
    lines=(d/w.r.ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith("-p "))
    legacy=next(l.split("=",1)[1] for l in lines if l.startswith("-DlegacyClassPath="))
    fixed=["libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar",
      "libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar",
      "libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar"]
    refs=[d/x for x in fixed+(module+":"+legacy).split(":")]
    need(all(p.is_file() and p.resolve()==p and p.is_relative_to(d/"libraries") for p in refs))
    cg("javac")
    run_compile(w,[str(java/"bin/javac"),"-proc:none","--release","21","-classpath",":".join(map(str,refs)),"-d",str(out),*map(str,paths)],
      lab,lab/"compile-private.log",{"HOME":str(lab/"home"),"JAVA_HOME":str(java),"PATH":str(java/"bin")+":/usr/bin:/bin","LANG":"C.UTF-8"})
    cg("class_roster");cs=w.r.files(out,8<<20);roster_counts=class_counts(cs)
    need(roster_counts==(0,0));need(len(CLASS_SET)==58)
    cg("jar_write");jar=lab/"tlc-neutral-discovery-lab.jar"
    with ZipFile(jar,"x",compression=ZIP_DEFLATED) as z:
        for n,p in sorted(cs.items()):
            raw=p.read_bytes();need(raw[:4]==b"\xca\xfe\xba\xbe")
            z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),raw,compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo("META-INF/neoforge.mods.toml",(1980,1,1,0,0,0)),meta.read_bytes(),compress_type=ZIP_DEFLATED)
    cg("jar_verify")
    with ZipFile(jar) as z:need(z.testzip() is None and set(z.namelist())==CLASS_SET|{"META-INF/neoforge.mods.toml"} and len(z.namelist())==len(CLASS_SET)+1)
    cg("final_pins");verify_pins()
    print("TLC_NEUTRAL_DISCOVERY_ACTIVATED_COMPILE ready=1 classes=58 minecraft=0 actors=0",flush=True)
    return jar
def props(nonce):
    return {"level-name":WORLD_PREFIX+nonce,"level-seed":"5052026","level-type":"minecraft:flat","generate-structures":"false",
      "generator-settings":json.dumps({"biome":"minecraft:plains","layers":[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:dirt","height":2},
      {"block":"minecraft:grass_block","height":1}],"structure_overrides":[]},separators=(",",":")),
      "server-ip":"127.0.0.1","server-port":"0","online-mode":"true","enforce-secure-profile":"true","white-list":"true","enforce-whitelist":"true",
      "enable-rcon":"false","enable-query":"false","enable-status":"false","enable-jmx-monitoring":"false","difficulty":"peaceful",
      "spawn-monsters":"false","spawn-animals":"false","spawn-npcs":"false","view-distance":"4","simulation-distance":"4","max-players":"1",
      "gamemode":"adventure","force-gamemode":"true","spawn-protection":"0"}
def runtime_roster(w,root,host,lib):
    need(w.r.index(root/"libraries",900<<20)==lib)
    modroot=root/"mods";need(modroot.is_dir() and modroot.resolve()==modroot)
    need({p.name for p in modroot.iterdir()}=={name for name,_ in w.r.CORE.values()}|{host.name})
    need(sha(modroot/host.name)==sha(host))
    for name,pin in w.r.CORE.values():need(sha(modroot/name)==pin)
def make_root(w,parent,nonce,d,mods,host,lib):
    root=parent/(WORLD_PREFIX+nonce);root.mkdir(mode=0o700)
    shutil.copytree(d/"libraries",root/"libraries");(root/"mods").mkdir();(root/"home").mkdir()
    for name,pin in w.r.CORE.values():
        need(sha(mods/name)==pin);shutil.copyfile(mods/name,root/"mods"/name)
    shutil.copyfile(host,root/"mods"/host.name);runtime_roster(w,root,host,lib)
    for n,raw in {"server.properties":"".join(f"{k}={v}\n" for k,v in props(nonce).items()),"ops.json":"[]\n","whitelist.json":"[]\n",
                  "eula.txt":"eula=true\n",".tlc-neutral-discovery-seal":f"TLC_NEUTRAL_DISCOVERY smoke {nonce}\n"}.items():
        exclusive(root/n,raw.encode("ascii"))
    need(not (root/root.name).exists());return root
NS=r'''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_NEUTRAL_DISCOVERY_NAMESPACE_LOOPBACK_ONLY
ulimit -f 65536
ulimit -c 0
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs \
 --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
 env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
 "$4/bin/java" -Xms1G -Xmx3G -Dtlc.neutral.discovery.mode=smoke \
 -Dtlc.neutral.discovery.root="$5" -Dtlc.neutral.discovery.nonce="$6" \
 @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''
def bounded_log(log,partial):
    need(log.is_file() and log.resolve()==log and log.stat().st_nlink==1 and log.stat().st_size<=MAX_LOG)
    with log.open("rb") as f:raw=f.read(MAX_LOG+1)
    need(len(raw)<=MAX_LOG)
    if partial and not raw.endswith(b"\n"):raw=raw[:raw.rfind(b"\n")+1]
    return raw
def run(w,root,nonce,java):
    cmd=["timeout","--kill-after=15s","240s","sudo","-n","unshare","--net","--pid","--fork","--kill-child","--mount-proc",
       "/bin/bash","-c",NS,"isolated-neutral282",str(os.getuid()),str(os.getgid()),str(root/"home"),str(java),str(root),nonce]
    log=root/"native-private.log";began=time.monotonic();abort=None;seen_world=False;sent=0
    def limits():
        resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20))
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with log.open("xb") as out:
        proc=subprocess.Popen(cmd,cwd=root,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.PIPE,close_fds=True,
          start_new_session=True,preexec_fn=limits,env={"HOME":str(root/"home"),"JAVA_HOME":str(java),"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"})
        try:
            while proc.poll() is None:
                if time.monotonic()-began>260:raise Refused("deadline")
                world=root/root.name
                if world.exists() or world.is_symlink():seen_world=True;w.live_world_budget(world)
                elif seen_world:raise Refused("world_missing")
                current=progress(bounded_log(log,True))
                if current>sent+1:raise Refused("unexpected_console")
                if current==sent+1 and sent<3:
                    # Three ordinary dedicated console commands, never actor emulation.
                    proc.stdin.write((("list","save-all flush","stop")[sent]+"\n").encode("ascii"));proc.stdin.flush();sent+=1
                time.sleep(.25)
        except Exception as exc:abort=str(exc) if isinstance(exc,Refused) else "runtime_or_io"
        finally:
            try:proc.stdin.close()
            except (OSError,BrokenPipeError):pass
            if proc.poll() is None or w.group_exists(proc.pid):
                if abort is None:abort="group_survivor"
                w.stop_group(proc)
            need(proc.poll() is not None and not w.group_exists(proc.pid))
    try:
        if abort is not None:raise Refused(abort)
        need(sent==3);parse(bounded_log(log,False),proc.returncode)
    except Exception:
        try:
            reason=diagnostic(bounded_log(log,False))
            if reason is not None:print("TLC_NEUTRAL_DISCOVERY_HOST_DIAGNOSTIC gate="+reason,file=sys.stderr)
        except Exception:pass
        raise
def marker(root,name,text):
    p=root/name;need(p.stat().st_size<=128);need(sha(p)==hashlib.sha256(text).hexdigest() and p.read_bytes()==text)
    return text
def source_inventory(w,root):
    # Exact stopped, owned, zero-actor source, after clean native proof.
    # A bounded helper reason/family only describes an already-refused path.
    try:return w.archive.inventory(root)
    except w.archive.ArchiveRefusal as f:
        print("TLC_NEUTRAL_DISCOVERY_ARCHIVE_DIAG reason="+w.archive_reason(f)+" family="+w.rejected_archive_path_family(root,f.reason),file=sys.stderr,flush=True)
        raise

def main(lab):
    mark("gate");host_gate(lab);os.umask(0o077)
    mark("pins");w=load_helper();a=w.archive
    java=Path(os.environ["JAVA_HOME_21_X64"]).resolve()
    need((java/"bin/java").is_file() and (java/"bin/javac").is_file())
    mark("prefetch");(lab/"home").mkdir();d,mods=w.prefetch(lab,java)
    mark("compile");host=build(w,lab,java,d);host_hash=sha(host);lib=w.r.index(d/"libraries",900<<20)
    # No fetching below this line. Both game processes in separate net+PID namespaces.
    mark("seed");nonce=secrets.token_hex(16);source=make_root(w,lab,nonce,d,mods,host,lib)
    need(not (source/".neutral-discovery-installed").exists() and not (source/".neutral-discovery-installing").exists())
    run(w,source,nonce,java);runtime_roster(w,source,host,lib)
    attempt=marker(source,".neutral-discovery-installing",f"TLC_NEUTRAL_DISCOVERY_INSTALL smoke {nonce}\n".encode())
    ready=marker(source,".neutral-discovery-installed",f"TLC_NEUTRAL_DISCOVERY_READY smoke {nonce}\n".encode())
    seal=marker(source,".tlc-neutral-discovery-seal",f"TLC_NEUTRAL_DISCOVERY smoke {nonce}\n".encode())
    mark("source_inventory");original=source_inventory(w,source/source.name);need("level.dat" in original and "session.lock" in original)
    # Strict reused world allowlist refuses command_storage payload of any kind.
    # No public recap fact can be asserted by this server-only test.
    clean=lab/"clean-export";wanted=a.stage_world(source/source.name,clean)
    candidate=lab/"candidate-world.tar.gz";need(a.archive(clean,candidate)==wanted)
    digest=sha(candidate);need(0<candidate.stat().st_size<=256<<20)
    print("TLC_NEUTRAL_DISCOVERY_SEED_CHECKED fixture=8 clean_stop=1 players=0 consent=0 publication=0 configured_secure_profile=1 effective_tested=0",flush=True)
    mark("cold");parent=lab/"cold";parent.mkdir();cold=make_root(w,parent,nonce,d,mods,host,lib)
    a.extract_verified(candidate,cold/cold.name,wanted)
    exclusive(cold/".neutral-discovery-installing",attempt);exclusive(cold/".neutral-discovery-installed",ready)
    run(w,cold,nonce,java);runtime_roster(w,cold,host,lib)
    marker(cold,".neutral-discovery-installing",attempt);marker(cold,".neutral-discovery-installed",ready)
    marker(cold,".tlc-neutral-discovery-seal",seal)
    after=a.inventory(cold/cold.name);need("session.lock" in after);a.sable_pages(cold/cold.name,after)
    print("TLC_NEUTRAL_DISCOVERY_COLD_CHECKED fixture=8 clean_stop=1 players=0 consent=0 publication=0",flush=True)
    mark("source_recheck");runtime_roster(w,source,host,lib);need(sha(host)==host_hash and a.inventory(source/source.name)==original
      and a.inventory(clean)==wanted and sha(candidate)==digest)
    marker(source,".neutral-discovery-installing",attempt);marker(source,".neutral-discovery-installed",ready);marker(source,".tlc-neutral-discovery-seal",seal)
    verify_pins()
    mark("archive")
    receipt={"schema":1,"kind":"synthetic neutral discovery fixture, NOT player release","archive_sha256":digest,"archive_bytes":candidate.stat().st_size,
      "files":len(wanted),"fixture_blocks":8,"players":0,"configured_secure_profile":True,"effective_secure_profile_tested":False,
      "consent_lifecycle_enabled":False,"consent":False,"publication":False,"recap_persistence_proof":False,
      "private_persistence_proof":False,"clean_saved":True,"cold_verified_fixture":True,"source_unchanged":True,
      "archive_host_absent":True,"cold_host_present":True,"player_release":False}
    exclusive(lab/"cold-qualified.json",(json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
    print(f"TLC_NEUTRAL_DISCOVERY_COLD_ARCHIVE_PASS fixture=8 files={len(wanted)} players=0 consent=0 publication=0 effective_tested=0 release=0",flush=True)
if __name__=="__main__":
    try:need(len(sys.argv)==2);main(Path(sys.argv[1]))
    except Exception:
        if stage=="compile" and compile_gate in COMPILE_GATES:
            print("TLC_NEUTRAL_DISCOVERY_COMPILE_REFUSED gate="+compile_gate,file=sys.stderr)
            if compile_gate=="class_roster" and roster_counts is not None:
                missing,unexpected=roster_counts
                if 0<=missing<=55 and 0<=unexpected<=512:
                    print(f"TLC_NEUTRAL_DISCOVERY_CLASS_COUNTS expected=55 missing={missing} unexpected={unexpected}",file=sys.stderr)
        # Private log, path, nonce, actor/account data and arbitrary errors never leave runner.
        print("TLC_NEUTRAL_DISCOVERY_NATIVE_REFUSED stage="+stage,file=sys.stderr);raise SystemExit(2)

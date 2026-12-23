#!/usr/bin/env python3
"""Candidate hosted orchestration for #318. No actions on import.
Invoke only from independently reviewed exact-parent one-shot wrapper.
"""
import io,os,re,resource,signal,subprocess,time,shutil,hashlib,zipfile
from pathlib import Path
import rail_release_gate as gate
# Pins for host Java sources must be provided by the independently reviewed
# immutable source wrapper, NOT by user input or arbitrary log contents.
HOST_PINS={"RailStationPlayerHost.java":"5ab4ed74cb7fbc18579ffc4b6010518c317eb276e2947b8670d12ea2c22101a3","ResetWindow.java":"4de607e57c90e368d8e83f53a436af3f19238a4f4a05421b66f3139a9a99e6aa","ResetWindowTest.java":"fac80ac93a0f095357d85c54292df3449431a315b3eb606f5ec50bb1a2c2661f","neoforge.mods.toml":"41a7fe45e5cb9a70e65833c30d6890696bbf64a5be23491d6b527c654e7eb16b"}
HOST_FILES=set(HOST_PINS)
HOST_JAR_MEMBERS=frozenset({
 "META-INF/neoforge.mods.toml",
 "fr/tlc/playlab/RailStationPlayerHost.class",
 "fr/tlc/playlab/ResetWindow.class",
 "fr/tlc/playlab/ResetWindow$Result.class",
})
ARGS=Path("libraries/net/neoforged/neoforge/21.1.268/unix_args.txt")
NS="""set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_RAIL_PLAYER_HOST_SMOKE_NAMESPACE_LOOPBACK_ONLY
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs \
 --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
 env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
 "$4/bin/java" -Xms1G -Xmx3G -Dtlc.playerlab.rail290.armed=true \
 -Dtlc.playerlab.rail290.smoke=true -Dtlc.playerlab.rail290.root="$5" \
 -Dtlc.playerlab.rail290.nonce="$6" \
 @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
"""
def index(root,cap=900<<20):
 gate.need(root.resolve()==root and root.is_dir() and not root.is_symlink(),"LIBRARY_SCOPE")
 result={};total=0
 for p in sorted(root.rglob("*")):
  gate.need(not p.is_symlink() and p.resolve()==p,"LIBRARY_LINK")
  if p.is_file():
   raw=gate.secure_read(p);total+=len(raw);gate.need(total<=cap and len(result)<4096,"LIBRARY_SIZE")
   result[p.relative_to(root).as_posix()]=gate.sha(raw)
  else:gate.need(p.is_dir(),"LIBRARY_TYPE")
 return result
def clean_env(lab,java):
 return {"HOME":str(lab/"home"),"JAVA_HOME":str(java),"PATH":str(java/"bin")+":/usr/bin:/bin","LANG":"C.UTF-8"}
def archive_host_jar(files):
 # The generic seed/world archive intentionally refuses the dollar character.
 # Only exact source-pinned Java compiler output may contain the one nested name.
 gate.need(set(files)==HOST_JAR_MEMBERS,"HOST_JAR_CLASSES")
 gate.need(all(type(raw) is bytes and 0<len(raw)<=1<<20 for raw in files.values()),"HOST_JAR_FORMAT")
 out=io.BytesIO()
 with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for name in sorted(HOST_JAR_MEMBERS):
   member=zipfile.ZipInfo(name);member.create_system=3;member.external_attr=0o600<<16
   z.writestr(member,files[name],compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
 jar=out.getvalue();gate.validate_host_jar(jar)
 return jar
def build_host(stage,host_dir,lab,java):
 host_pins=HOST_PINS
 gate.need(host_dir.resolve()==host_dir and host_dir.is_dir() and not host_dir.is_symlink() and set(host_pins)==HOST_FILES,"HOST_SOURCE_SCOPE")
 for name in HOST_FILES:
  gate.need(re.fullmatch(r"[a-f0-9]{64}",host_pins[name]) is not None and gate.sha(gate.secure_read(host_dir/name,128<<10))==host_pins[name],"HOST_SOURCE_PIN")
 d=stage["installed"];gate.need(index(d/"libraries")==stage["library_index"],"HOST_LIBRARIES")
 lines=(d/ARGS).read_text().splitlines();module=[l[3:] for l in lines if l.startswith("-p ")];legacy=[l.split("=",1)[1] for l in lines if l.startswith("-DlegacyClassPath=")]
 gate.need(len(module)==len(legacy)==1,"CLASSPATH_SHAPE")
 fixed=["libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar",
 "libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar",
 "libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar"]
 refs=[d/x for x in fixed+(module[0]+":"+legacy[0]).split(":")]
 gate.need(all(p.is_file() and p.resolve()==p and p.is_relative_to(d) for p in refs),"CLASSPATH_FILES")
 classes=lab/"host-classes";classes.mkdir();pure=lab/"host-pure-test";pure.mkdir()
 env=clean_env(lab,java)
 # Pure unit tests and project source only, no Minecraft launch here.
 with (lab/"host-compile-private.log").open("xb") as f:
  q=subprocess.run([str(java/"bin/javac"),"-proc:none","--release","21","-classpath",":".join(map(str,refs)),"-d",str(classes),str(host_dir/"RailStationPlayerHost.java"),str(host_dir/"ResetWindow.java")],stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=120,env=env)
  gate.need(q.returncode==0,"HOST_COMPILE")
 with (lab/"host-pure-private.log").open("xb") as f:
  q=subprocess.run([str(java/"bin/javac"),"-proc:none","--release","21","-d",str(pure),str(host_dir/"ResetWindow.java"),str(host_dir/"ResetWindowTest.java")],stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=60,env=env)
  gate.need(q.returncode==0,"HOST_PURE_COMPILE")
  q=subprocess.run([str(java/"bin/java"),"-classpath",str(pure),"fr.tlc.playlab.ResetWindowTest"],stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=30,env=env)
  gate.need(q.returncode==0,"HOST_PURE_TEST")
 out={p.relative_to(classes).as_posix():gate.secure_read(p,2<<20) for p in classes.rglob("*.class")}
 out["META-INF/neoforge.mods.toml"]=gate.secure_read(host_dir/"neoforge.mods.toml",16<<10)
 jar=archive_host_jar(out)
 gate.need(index(d/"libraries")==stage["library_index"],"HOST_LIBRARIES_CHANGED")
 return jar
def stage_smoke(stage,lab,host_jar):
 parent=lab/"smoke-clone";parent.mkdir(mode=0o700)
 root=gate.clone_to_new(stage["payload"],parent,stage["nonce"])
 gate.smoke_seal(root,stage["nonce"],stage["identity"])
 d=stage["installed"];gate.need(index(d/"libraries")==stage["library_index"],"SMOKE_LIBRARIES")
 shutil.copytree(d/"libraries",root/"libraries");gate.need(index(root/"libraries")==stage["library_index"],"SMOKE_COPY")
 gate.verify_core(stage["core"]);mods=root/"mods";mods.mkdir()
 for p in sorted(stage["core"].iterdir()):
  gate.exclusive(mods/p.name,gate.secure_read(p))
 gate.verify_core(mods);gate.exclusive(mods/"tlc-rail-player-host.jar",host_jar)
 gate.need(gate.validate_host_jar(gate.secure_read(mods/"tlc-rail-player-host.jar"))==gate.sha(host_jar),"SMOKE_HOST_JAR")
 (root/"home").mkdir()
 # Identical generator/seed and pack from #317; explicit closed smoke mode.
 # No auth identities, no fake player, no normal player seal, no port publication.
 props={"level-name":gate.WORLD,"level-seed":"2902026","level-type":"minecraft:flat","generate-structures":"false",
 "server-ip":"127.0.0.1","server-port":"0","online-mode":"true","white-list":"true","enforce-whitelist":"true",
 "enable-rcon":"false","enable-query":"false","enable-status":"false","enable-jmx-monitoring":"false",
 "difficulty":"peaceful","spawn-monsters":"false","spawn-animals":"false","spawn-npcs":"false",
 "view-distance":"3","simulation-distance":"3","max-players":"1","gamemode":"adventure","force-gamemode":"true"}
 import json
 props["generator-settings"]=json.dumps({"biome":"minecraft:plains","layers":[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:dirt","height":1},{"block":"minecraft:grass_block","height":1}],"structure_overrides":[]},separators=(",",":"))
 for n,v in {"server.properties":"".join(f"{k}={v}\n" for k,v in props.items()),"ops.json":"[]\n","whitelist.json":"[]\n","eula.txt":"eula=true\n"}.items():gate.exclusive(root/n,v.encode())
 return root
def run_smoke(root,nonce,identity,java):
 cmd=["timeout","--kill-after=10s","180s","sudo","-n","unshare","--net","--pid","--fork","--kill-child","--mount-proc","/bin/bash","-c",NS,"tlc-rail318-smoke",str(os.getuid()),str(os.getgid()),str(root/"home"),str(java),str(root),nonce]
 log=root/"smoke-private.log";began=time.monotonic();abort=False
 def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(16<<20,16<<20))
 gate.world_budget(root/gate.WORLD)
 with log.open("xb") as out:
  proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True,start_new_session=True,preexec_fn=limit)
  try:
   while proc.poll() is None:
    if log.stat().st_size>8<<20 or time.monotonic()-began>195:abort=True;break
    gate.world_budget(root/gate.WORLD)
    time.sleep(.5)
  finally:
   if proc.poll() is None:
    try:os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:proc.wait(timeout=12)
    except subprocess.TimeoutExpired:
     try:os.killpg(proc.pid,signal.SIGKILL)
     except ProcessLookupError:pass
     proc.wait(timeout=10)
 gate.world_budget(root/gate.WORLD)
 raw=gate.secure_read(log,8<<20)
 gate.need(gate.parse_smoke(raw,proc.returncode,identity,abort),"CLOSED_SMOKE")
 # No world export from smoke. Recheck immutable proof source in final gate.
 gate.collect_world(root/gate.WORLD)
 return raw,proc.returncode
def _orchestrate(source_dir,lab,java,output,run_id):
 # No free-form CLI. Exact hosted wrapper must establish parent/events and
 # pins for host sources, call this function with approved constants.
 gate.phase("OUTPUT_GUARD")
 gate.need(run_id==os.environ.get('GITHUB_RUN_ID') and output.is_absolute() and output.parent.resolve()==output.parent and not output.exists() and not output.is_symlink(),"OUTPUT_SCOPE")
 stage=gate.stage_a_from_pinned_runner(source_dir,lab,java)
 gate.phase("B_HOST_BUILD");jar=build_host(stage,source_dir/'tests/rail-player-host',lab,java)
 gate.phase("B_CLONE_SETUP");root=stage_smoke(stage,lab,jar)
 gate.phase("B_NATIVE");raw,rc=run_smoke(root,stage["nonce"],stage["identity"],java)
 gate.phase("B_POST_PINS");gate.need(index(root/"libraries")==stage["library_index"] and index(stage['source']/"libraries")==stage["library_index"],"SMOKE_LIBRARIES_CHANGED")
 gate.need({p.name for p in (root/'mods').iterdir()}==set(gate.CORE)|{'tlc-rail-player-host.jar'},'SMOKE_MOD_SET')
 for name,(size,h1,h512,h256) in gate.CORE.items():
  raw_mod=gate.secure_read(root/'mods'/name);gate.need(len(raw_mod)==size and hashlib.sha1(raw_mod).hexdigest()==h1 and hashlib.sha512(raw_mod).hexdigest()==h512 and gate.sha(raw_mod)==h256,'SMOKE_MOD_CHANGED')
 gate.need(gate.sha(gate.secure_read(root/'mods'/'tlc-rail-player-host.jar'))==gate.sha(jar),'SMOKE_HOST_CHANGED')
 gate.verify_source_mod_set(stage)
 gate.phase("B_RELEASE_GATE");blob,manifest=gate.release_payload(stage,root,raw,rc,jar,run_id,HOST_PINS["RailStationPlayerHost.java"])
 gate.phase("B_ARCHIVE");gate.exclusive(output,blob)
 gate.need(gate.secure_read(output,gate.CAP+(8<<20))==blob,"ARCHIVE_REREAD")
 print("TLC_RAIL318_SEED_ARCHIVE_PASS sha256="+gate.sha(blob)+" bytes="+str(len(blob))+" stage_a_source_unchanged=1 closed_smoke=1 players=0")
 return manifest

DIAG_REASONS=frozenset(["ARCHIVE_REREAD","CART_ID","CLASSPATH_FILES","CLASSPATH_SHAPE","CLONE_DIGEST","CLONE_PARENT","CLONE_PATH","CLOSED_SMOKE","CORE_HASH","CORE_SET","FILE_LINK","FILE_RACE","FILE_TYPE_SIZE","GUARD_REFUSED","HOSTED_GUARD","HOST_CLASS_FORMAT","HOST_COMPILE","HOST_JAR_CLASSES","HOST_JAR_CRC","HOST_JAR_FORMAT","HOST_JAR_ID","HOST_JAR_MEMBER","HOST_JAR_SIZE","HOST_LIBRARIES","HOST_LIBRARIES_CHANGED","HOST_PURE_COMPILE","HOST_PURE_TEST","HOST_SOURCE_PIN","HOST_SOURCE_SCOPE","HOST_TOML_PIN","LAB_SCOPE","LIBRARY_CHANGED","LIBRARY_COPY","LIBRARY_LINK","LIBRARY_SCOPE","LIBRARY_SIZE","LIBRARY_TYPE","OUTPUT_SCOPE","PLAYER_OR_LOG_PATH","PROOF_IDENTITY","PROOF_ISOLATION","PROOF_MARKER","PROOF_MARKERS","PROOF_PROCESS","PROOF_TRAVEL","RELEASE_PROVENANCE","SMOKE_COPY","SMOKE_HOST_CHANGED","SMOKE_HOST_JAR","SMOKE_ISOLATION","SMOKE_JOURNAL","SMOKE_LIBRARIES","SMOKE_LIBRARIES_CHANGED","SMOKE_MARKERS","SMOKE_MOD_CHANGED","SMOKE_MOD_SET","SMOKE_PENDING","SMOKE_PROCESS","SMOKE_SCOPE","SMOKE_SEAL","SMOKE_SHUTDOWN","SOURCE_ALREADY_HOSTED","SOURCE_CHANGED","SOURCE_MOD_CHANGED","SOURCE_MOD_SET","SOURCE_PIN","SOURCE_SCOPE","UNSAFE_PATH","WORLD_CASE_COLLISION","WORLD_COUNT","WORLD_DATAPACKS","WORLD_FILE_SIZE","WORLD_LINK","WORLD_PACK","WORLD_PATH","WORLD_README_PIN","WORLD_SIZE","WORLD_TRAVERSAL","WORLD_UNKNOWN_DATA","WORLD_UNKNOWN_DATAPACK","WORLD_UNKNOWN_DIMENSION","WORLD_UNKNOWN_END","WORLD_UNKNOWN_ENTITY","WORLD_UNKNOWN_NETHER","WORLD_UNKNOWN_OTHER","WORLD_UNKNOWN_POI","WORLD_UNKNOWN_REGION","WORLD_UNKNOWN_SERVERCONFIG","WORLD_UNKNOWN_SUBLEVELS","ZIP_CONTENT","ZIP_CRC","ZIP_ENTRY","ZIP_MEMBERS"])
def fixed_failure(exc):
 stage=gate.DIAG_STAGE if gate.DIAG_STAGE in gate.DIAG_STAGES else "entry"
 reason=exc.args[0] if type(exc) is gate.Refused and len(exc.args)==1 and type(exc.args[0]) is str and exc.args[0] in DIAG_REASONS else "UNCLASSIFIED_REFUSAL"
 return "TLC_RAIL318_NOT_PROVEN reason="+reason+" stage="+stage

def orchestrate(source_dir,lab,java,output,run_id):
 # Fixed external failure label only; no raw traceback, paths or logs.
 os.umask(0o077)
 try:return _orchestrate(source_dir,lab,java,output,run_id)
 except Exception as exc:
  print(fixed_failure(exc),file=__import__('sys').stderr,flush=True)
  raise SystemExit(2) from None

#!/usr/bin/env python3
"""Crew120 native seed + cold + sacrificial witness. Reviewed one-shot hosted only; no upload."""
import gzip,hashlib,io,json,os,re,resource,shutil,signal,subprocess,sys,tarfile,time,uuid
from pathlib import Path
from urllib.parse import urlparse
import urllib.request
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import importlib.util
B=Path(__file__).resolve().parent
GATE_SOURCE=B.parent/"train290-seed"/"train_world_gate.py"
GATE_SHA="f2ac9172f08ac030f6c611fb6941de02bfd33d24adcd9c15bf23a414236f9fa2"
# Pin the shared pure stopped-world validator before loading it.
if GATE_SOURCE.resolve()!=GATE_SOURCE or hashlib.sha256(GATE_SOURCE.read_bytes()).hexdigest()!=GATE_SHA:
 print("TLC_CREW120_NOT_PROVEN reason=GATE_SOURCE_PIN",file=sys.stderr);raise SystemExit(2)
spec=importlib.util.spec_from_file_location("train_world_gate",GATE_SOURCE)
w=importlib.util.module_from_spec(spec);sys.modules[spec.name]=w;spec.loader.exec_module(w)
TRAIN="tlc-crew120-train-"
ARGS="libraries/net/neoforged/neoforge/21.1.268/unix_args.txt"
INSTALLER="https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar"
INSTALLER_HASH="6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff"
CORE={
 "create-1.21.1-6.0.10.jar":("https://cdn.modrinth.com/data/LNytGWDc/versions/UjX6dr61/create-1.21.1-6.0.10.jar","ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a",19123767),
 "sable-neoforge-1.21.1-2.0.6.jar":("https://cdn.modrinth.com/data/T9PomCSv/versions/fg9dTRz9/sable-neoforge-1.21.1-2.0.6.jar","9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2",12986135),
 "create-aeronautics-bundled-1.21.1-1.3.3.jar":("https://cdn.modrinth.com/data/oWaK0Q19/versions/demX2roU/create-aeronautics-bundled-1.21.1-1.3.3.jar","f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f",33133981)}
JARJAR={
 "Registrate-MC1.21-1.3.0+67.jar":(181448,"510f4041c41739f1d8ea8850ab8364d3e3a5fada8529beed5d9f479e2523db52"),
 "flywheel-neoforge-1.21.1-1.0.6.jar":(873570,"31dda15c205eb596d3b3449ef03f6af7363a6cd35b3da4bfe916b304f9e5337e"),
 "ponder-neoforge-1.0.82+mc1.21.1.jar":(820109,"0cf4611ad853042b689ac386184c5bbe02950efcffddb49e5f604e82baddb0dc")}
PINS={
 "src/main/java/fr/tlc/crew120/TrainCrew120Seed.java":"5124121e4733e62fd28b6c30ba68b6707346d9ba19807bf4b8157037696d34fc",
 "src/main/resources/META-INF/neoforge.mods.toml":"4e5934339fc92870923d7c5339ee05d468b5304fe0040acd62cab9283f1caa50"}
LOG=16<<20; LIBCAP=2<<30; FILECAP=512<<20
STAGES=("HOST","CONSUME","FRESH_WORLD","REGISTRY","TICKET_ADD","PREFLIGHT","PREFLIGHT_CHUNKS","PREFLIGHT_FLOOR","PREFLIGHT_AIR","PREFLIGHT_ENTITY","TRACK","PLATFORM","SIGNS","GRAPH","STATION_PLACEMENT","STATION_GRAPH","STATION_NAME","CARRIAGE","GLUE","ASSEMBLY_MODE","NATIVE_ASSEMBLY","ASSEMBLY_EXIT","NATIVE_IDLE","STOCK","NATIVE_PROBE","SAVE")
PHASES=("INERT","LOAD","GRAPH","STATIONS","ASSEMBLY","VERIFY_IDLE","DONE","REFUSED")
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_CREW120_NAMESPACE_LOOPBACK_ONLY
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
 env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
 "$4/bin/java" -Xms1G -Xmx3G -Dtlc.qa.crew120.root="$5" -Dtlc.qa.crew120.nonce="$6" \
 -Dtlc.qa.crew120.mode="$7" -Dtlc.qa.crew120.expected="$8" \
 @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''
class Refused(ValueError):pass
def need(v,reason):
 if not v:raise Refused(reason)
def sha(p):
 need(p.is_file() and p.resolve()==p and not p.is_symlink(),"FILE_REFUSED")
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def exclusive(p,data):
 with p.open("xb") as f:f.write(data)
def gate(lab):
 e=os.environ
 expect={"GITHUB_ACTIONS":"true","GITHUB_EVENT_NAME":"push","GITHUB_REPOSITORY":"Braoux/Minecraft---The-Lost-Civilization","GITHUB_ACTOR":"Braoux","GITHUB_TRIGGERING_ACTOR":"Braoux","GITHUB_REF":"refs/heads/ci/120-train-crew-seed-export-once-20261223","RUNNER_ENVIRONMENT":"github-hosted","RUNNER_OS":"Linux","GITHUB_RUN_ATTEMPT":"1","TLC_CREW120_EXPORT_ARMED":"yes"}
 need(all(e.get(k)==v for k,v in expect.items()) and os.getuid()!=0,"HOST_REFUSED")
 parent=e.get("TLC_CREW120_EXPORT_SOURCE","");head=e.get("GITHUB_SHA","")
 need(re.fullmatch(r"[a-f0-9]{40}",parent) and re.fullmatch(r"[a-f0-9]{40}",head) and head!=parent,"REF_REFUSED")
 def git(*args):return subprocess.run(["git",*args],cwd=B.parent.parent,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,check=True,timeout=10).stdout.rstrip("\n")
 need(git("rev-parse","HEAD")==head and git("rev-list","--parents","-n1","HEAD")==head+" "+parent and git("diff-tree","--no-commit-id","--name-status","--no-renames","-r","HEAD")=="A\t.github/workflows/crew120-train-seed-export-once.yml" and not git("status","--porcelain"),"TREE_REFUSED")
 need(lab.is_absolute() and lab.resolve()==lab and lab.parent==Path(e["RUNNER_TEMP"]).resolve()
      and re.fullmatch(r"tlc-crew120\.[A-Za-z0-9]{8}",lab.name) and lab.is_dir() and not list(lab.iterdir()),"LAB_REFUSED")
 for name,h in PINS.items():need(sha(B/name)==h,"SOURCE_PIN")
 java=Path(e["JAVA_HOME_21_X64"]).resolve()
 need((java/"bin/java").is_file() and (java/"bin/javac").is_file(),"JDK_REFUSED")
 return java
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*_a,**_k):raise Refused("FETCH_REDIRECT")
def fetch(url,host,cap):
 p=urlparse(url);need(p.scheme=="https" and p.netloc==host and not p.query and not p.fragment,"FETCH_URL")
 with urllib.request.build_opener(NoRedirect).open(urllib.request.Request(url,headers={"User-Agent":"TLC reviewed synthetic fixture/1.0"}),timeout=30) as f:
  b=f.read(cap+1);need(len(b)<=cap,"FETCH_SIZE");return b
def group_exists(pid):
 try:os.killpg(pid,0);return True
 except ProcessLookupError:return False
 except PermissionError:return True
def cleanup(q):
 if group_exists(q.pid):
  try:os.killpg(q.pid,signal.SIGKILL)
  except (ProcessLookupError,PermissionError):pass
 if q.poll() is None:q.wait(timeout=10)
 until=time.monotonic()+3
 while group_exists(q.pid) and time.monotonic()<until:time.sleep(.05)
 need(not group_exists(q.pid),"GROUP_SURVIVES")
def inventory(root,totalcap=LIBCAP):
 need(root.is_dir() and root.resolve()==root,"TREE_ROOT")
 out={};fold=set();size=count=0
 for parent,dirs,files,fd in os.fwalk(root,follow_symlinks=False,onerror=lambda _:(_ for _ in ()).throw(Refused("TREE_TRAVERSAL"))):
  here=Path(parent);need(here.resolve()==here,"TREE_LINK")
  for n in dirs+files:
   p=here/n;rel=p.relative_to(root).as_posix()
   count+=1;need(count<=10000 and len(rel)<=300 and re.fullmatch(r"[A-Za-z0-9_./+!\-]+",rel) and rel.casefold() not in fold,"TREE_PATH")
   fold.add(rel.casefold());st=os.stat(n,dir_fd=fd,follow_symlinks=False)
   if n in dirs:need(p.is_dir() and p.resolve()==p and not p.is_symlink(),"TREE_DIR");continue
   import stat
   need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=FILECAP and p.resolve()==p,"TREE_FILE")
   size+=st.st_size;need(size<=totalcap,"TREE_CAP")
   out[rel]=(st.st_size,sha(p))
 return dict(sorted(out.items()))
def watch_tree(root,totalcap):
 # Live monitoring only bounds aggregate storage; it never certifies bytes
 # while the installer/server is active. The stopped inventory is separate.
 import stat
 size=count=0
 for parent,dirs,files,fd in os.fwalk(root,follow_symlinks=False,onerror=lambda e:None if isinstance(e,FileNotFoundError) else (_ for _ in ()).throw(Refused("TREE_TRAVERSAL"))):
  for n in dirs+files:
   count+=1;need(count<=10000,"TREE_COUNT")
   try:st=os.stat(n,dir_fd=fd,follow_symlinks=False)
   except FileNotFoundError:continue
   need(stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=FILECAP,"TREE_FILE")
   if stat.S_ISREG(st.st_mode):size+=st.st_size;need(size<=totalcap,"TREE_CAP")
def owned_run(argv,cwd,log,env,seconds,cap,watch=None):
 def limits():
  resource.setrlimit(resource.RLIMIT_FSIZE,(cap,cap));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 expires=time.monotonic()+seconds
 with log.open("xb") as f:
  q=subprocess.Popen(argv,cwd=cwd,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,env=env,close_fds=True,start_new_session=True,preexec_fn=limits)
  try:
   while q.poll() is None:
    need(time.monotonic()<expires and log.stat().st_size<=LOG,"PROCESS_BOUND")
    if watch is not None:watch()
    time.sleep(.25)
   # A survivor is always refusal, even if subsequently terminated.
   need(not group_exists(q.pid),"PROCESS_SURVIVOR")
   need(q.returncode==0 and log.stat().st_size<=LOG,"PROCESS_EXIT")
  finally:cleanup(q)
def prefetch(lab,java):
 home=lab/"home";home.mkdir()
 env={"HOME":str(home),"JAVA_HOME":str(java),"PATH":str(java/"bin")+":/usr/bin:/bin","LANG":"C.UTF-8"}
 installed=lab/"installed";installed.mkdir();installer=installed/"installer.jar"
 exclusive(installer,fetch(INSTALLER,"maven.neoforged.net",32<<20));need(sha(installer)==INSTALLER_HASH,"INSTALLER_PIN")
 owned_run([str(java/"bin/java"),"-jar",str(installer),"--installServer"],installed,lab/"installer-private.log",env,420,FILECAP,
  lambda:watch_tree(installed,LIBCAP))
 need(sha(installer)==INSTALLER_HASH and (installed/ARGS).is_file(),"INSTALLER_RESULT")
 mods=lab/"core";mods.mkdir()
 for name,(url,h,n) in CORE.items():
  b=fetch(url,"cdn.modrinth.com",n);need(len(b)==n and hashlib.sha256(b).hexdigest()==h,"CORE_PIN")
  exclusive(mods/name,b)
 return installed,mods,env
def compile_host(lab,java,installed,mods,env):
 lines=(installed/ARGS).read_text().splitlines()
 module=next(l[3:] for l in lines if l.startswith("-p "))
 legacy=next(l.split("=",1)[1] for l in lines if l.startswith("-DlegacyClassPath="))
 fixed=["libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar","libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar","libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar"]
 refs=[installed/x for x in fixed+(module+":"+legacy).split(":")]
 need(all(p.is_file() and p.resolve()==p and p.is_relative_to(installed/"libraries") for p in refs),"COMPILE_LIB")
 nested=lab/"compile-deps";nested.mkdir();create=mods/"create-1.21.1-6.0.10.jar";refs.append(create)
 with ZipFile(create) as z:
  for name,(n,h) in JARJAR.items():
   member="META-INF/jarjar/"+name
   need(z.namelist().count(member)==1 and z.getinfo(member).file_size==n,"NESTED_MEMBER")
   b=z.read(member);need(len(b)==n and hashlib.sha256(b).hexdigest()==h,"NESTED_PIN")
   p=nested/name;exclusive(p,b);refs.append(p)
 classes=lab/"classes";classes.mkdir();source=B/next(iter(PINS))
 owned_run([str(java/"bin/javac"),"-proc:none","--release","21","-classpath",":".join(map(str,refs)),"-d",str(classes),str(source)],
  lab,lab/"compile-private.log",env,120,LOG)
 expected="fr/tlc/crew120/TrainCrew120Seed.class"
 entries=inventory(classes,8<<20);need(set(entries)=={expected},"COMPILE_CLASS")
 host=lab/"tlc-crew120-seed.jar"
 with ZipFile(host,"x",compression=ZIP_DEFLATED) as z:
  for name,p in ((expected,classes/expected),("META-INF/neoforge.mods.toml",B/"src/main/resources/META-INF/neoforge.mods.toml")):
   i=ZipInfo(name,(1980,1,1,0,0,0));z.writestr(i,p.read_bytes())
 return host
def props(nonce):
 return {"level-name":TRAIN+nonce,"level-seed":"2902026","level-type":"minecraft:flat","generate-structures":"false",
  "generator-settings":json.dumps({"biome":"minecraft:plains","layers":[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:dirt","height":2},{"block":"minecraft:grass_block","height":1}],"structure_overrides":[]},separators=(",",":")),
  "server-ip":"127.0.0.1","server-port":"0","online-mode":"true","white-list":"true","enforce-whitelist":"true","enable-rcon":"false","enable-query":"false","enable-status":"false","enable-jmx-monitoring":"false","spawn-animals":"false","spawn-monsters":"false","spawn-npcs":"false","max-players":"1","difficulty":"peaceful","gamemode":"survival","force-gamemode":"true","spawn-protection":"0"}
def runtime_roster(root,host,lib):
 need(inventory(root/"libraries")==lib,"STAGE_LIB")
 modroot=root/"mods";need(modroot.is_dir() and modroot.resolve()==modroot and not modroot.is_symlink(),"STAGE_ROSTER")
 entries=list(modroot.iterdir());need({p.name for p in entries}==set(CORE)|{host.name} and len(entries)==4,"STAGE_ROSTER")
 for p in entries:need(p.is_file() and p.resolve()==p and p.lstat().st_nlink==1,"STAGE_ROSTER")
 for name,(_,h,n) in CORE.items():
  p=modroot/name;need(p.stat().st_size==n and sha(p)==h,"STAGE_MOD")
 need(sha(modroot/host.name)==sha(host),"STAGE_HOST")
def stage(lab,nonce,installed,mods,host,lib):
 lab.mkdir(mode=0o700);(lab/"home").mkdir();(lab/"mods").mkdir()
 shutil.copytree(installed/"libraries",lab/"libraries")
 need(inventory(lab/"libraries")==lib,"STAGE_LIB")
 for name,(_,h,n) in CORE.items():
  shutil.copyfile(mods/name,lab/"mods"/name);need(sha(lab/"mods"/name)==h and (lab/"mods"/name).stat().st_size==n,"STAGE_MOD")
 shutil.copyfile(host,lab/"mods"/host.name);need(sha(lab/"mods"/host.name)==sha(host),"STAGE_HOST")
 runtime_roster(lab,host,lib)
 for name,raw in {"server.properties":"".join(f"{k}={v}\n" for k,v in props(nonce).items()),"ops.json":"[]\n","whitelist.json":"[]\n","eula.txt":"eula=true\n"}.items():exclusive(lab/name,raw.encode())
 need(not (lab/(TRAIN+nonce)).exists(),"STAGE_WORLD")
def mark_lines(raw):
 need(len(raw)<=LOG,"MARK_LIMIT")
 lines=raw.decode("utf8","strict").splitlines()
 pat=re.compile(r"^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_CREW120_[A-Za-z0-9_=,. -]+)$")
 marks=[]
 for i,line in enumerate(lines):
  if line.startswith("TLC_CREW120_"):marks.append((i,line))
  elif m:=pat.fullmatch(line):marks.append((i,m[1]))
  elif "TLC_CREW120_" in line:raise Refused("MARK_FORMAT")
 return lines,marks
def parse(raw,mode):
 lines,marks=mark_lines(raw);mode=mode.upper()
 phases=["LOAD","GRAPH","STATIONS","ASSEMBLY","VERIFY_IDLE"] if mode=="BUILD" else ["LOAD","VERIFY_IDLE"]
 need(mode in ("BUILD","VERIFY","PROBE"),"MODE")
 expected=["TLC_CREW120_NAMESPACE_LOOPBACK_ONLY"]+["TLC_CREW120_STAGE "+p for p in phases]
 if mode=="PROBE":
  probe=[v for _,v in marks if re.fullmatch(r"TLC_CREW120_PROBE_NATIVE fuel_consumed=1 cargo_transferred=1 powered_speed_bonus=[01] actors=0 movement=0",v)]
  need(len(probe)==1,"PROBE_MARKER");expected+=probe
 expected+=["TLC_CREW120_"+mode+"_PASS players=0 parked=1 track=128 carriage_blocks=25 seats=4 controls=2 stations=3 mounted_barrels=2 tickets=0"]
 need([m for _,m in marks]==expected,"MARK_SEQUENCE")
 need(not any(re.search(r"joined the game|logged in with entity id",l,re.I) for l in lines),"PLAYER")
 tail=lines[marks[-1][0]+1:]
 # SaveEverything may have emitted earlier saves; after the terminal proof
 # require precisely one actual stop and one final all-dimensions save in order.
 prefix=r"(?:\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: )?"
 stop=re.compile(prefix+r"Stopping server")
 save=re.compile(prefix+r"(?:ThreadedAnvilChunkStorage: )?All dimensions are saved")
 a=[i for i,l in enumerate(tail) if stop.fullmatch(l)]
 b=[i for i,l in enumerate(tail) if save.fullmatch(l)]
 need(len(a)==1 and len(b)==1 and a[0]<b[0],"CLEAN_STOP")
 return True
def failure(raw):
 try:
  _,marks=mark_lines(raw)
  if not marks or marks[0][1]!="TLC_CREW120_NAMESPACE_LOOPBACK_ONLY":return
  valid=[re.fullmatch(r"TLC_CREW120_REFUSED stage=([A-Z_]+) gate=([A-Z_]+)",m) for _,m in marks]
  hits=[x for x in valid if x is not None]
  if len(hits)==1 and hits[0][1] in PHASES and hits[0][2] in STAGES:
   print("TLC_CREW120_DIAGNOSTIC stage="+hits[0][1]+" gate="+hits[0][2])
 except Exception:pass
def native(root,nonce,java,mode,ident=""):
 log=root/"native-private.log";world=root/(TRAIN+nonce)
 exclusive(root/".tlc-crew120-seal",f"TLC_CREW120_{mode.upper()} {nonce}\n".encode())
 cmd=["timeout","--kill-after=15s","6m","sudo","-n","unshare","--net","--pid","--fork","--kill-child","--mount-proc","--","/bin/bash","-c",NS,"crew120",str(os.getuid()),str(os.getgid()),str(root/"home"),str(java),str(root),nonce,mode,ident]
 env={"HOME":str(root/"home"),"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"}
 try:
  owned_run(cmd,root,log,env,390,64<<20,lambda:watch_tree(world,256<<20) if world.exists() else None)
  parse(log.read_bytes(),mode)
 except Exception:
  if log.exists() and log.stat().st_size<=LOG:failure(log.read_bytes())
  raise
 need((root/".attempt-consumed").resolve()==root/".attempt-consumed" and (root/".attempt-consumed").stat().st_nlink==1 and (root/".attempt-consumed").stat().st_size==26 and (root/".attempt-consumed").read_bytes()==b"ONE EXACT CREW120 ATTEMPT\n","CONSUMED")
 receipt=root/("."+mode+"-result");need(receipt.resolve()==receipt and receipt.is_file() and receipt.stat().st_nlink==1 and receipt.stat().st_size<=128,"RECEIPT_SCOPE");raw=receipt.read_text(encoding="ascii")
 m=re.fullmatch(r"TLC_CREW120_"+mode.upper()+r" "+nonce+r" ([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\n",raw)
 need(m is not None and uuid.UUID(m[1]).int!=0 and str(uuid.UUID(m[1]))==m[1],"IDENTITY")
 if ident:need(m[1]==ident,"COLD_UUID")
 return m[1]
def archive_candidate(world,path,expected):
 # A closed synthetic seed only. Never include a QA JAR, any player file,
 # root lock, directories, or native logs. No archive from the cold-mutated copy.
 idx=w.export_index(expected);need(w.snapshot(world,True)==expected,"ARCHIVE_SOURCE_CHANGED")
 with path.open("xb") as out,gzip.GzipFile(filename="",mode="wb",fileobj=out,mtime=0) as compressed,tarfile.open(fileobj=compressed,mode="w|",format=tarfile.PAX_FORMAT) as tar:
  for name,meta in sorted(idx.items()):
   p=world/name;data=w.secure_read(p)
   need(len(data)==meta["bytes"] and w.sha(data)==meta["sha256"],"ARCHIVE_SOURCE_CHANGED")
   info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o600
   tar.addfile(info,io.BytesIO(data))
 seen={}
 with tarfile.open(path,"r:gz") as tar:
  for m in tar:
   need(m.isreg() and m.name in idx and m.name not in seen and m.size==idx[m.name]["bytes"],"ARCHIVE_MEMBER")
   with tar.extractfile(m) as f:data=f.read(w.MAX_FILE+1)
   need(len(data)==m.size,"ARCHIVE_MEMBER")
   seen[m.name]={"bytes":len(data),"sha256":w.sha(data)}
 need(seen==idx and w.snapshot(world,True)==expected,"ARCHIVE_MISMATCH")
 return sha(path)
def main(lab):
 java=gate(lab);os.umask(0o077)
 installed,mods,env=prefetch(lab,java);host=compile_host(lab,java,installed,mods,env)
 libs=inventory(installed/"libraries");host_hash=sha(host)
 # Three distinct stages, allocated only after bounded prefetch and compile.
 lib_bytes=sum(n for n,_ in libs.values())
 need(shutil.disk_usage(lab).free>=3*(lib_bytes+sum(v[2] for v in CORE.values())+(512<<20))+(1<<30),"DISK_BOUND")
 nonce=uuid.uuid4().hex;source=lab/"seed";stage(source,nonce,installed,mods,host,libs)
 ident=native(source,nonce,java,"build");world=source/(TRAIN+nonce)
 print("TLC_CREW120_BUILD_CHECKED parked=1 players=0 clean_stop=1 tickets=0",flush=True)
 before=w.snapshot(world,True);source_seals={n:sha(source/n) for n in (".attempt-consumed",".tlc-crew120-seal",".build-result")}
 runtime_roster(source,host,libs);need(sha(host)==host_hash,"SOURCE_RUNTIME_CHANGED")
 nonce2=uuid.uuid4().hex;clone=lab/"cold";stage(clone,nonce2,installed,mods,host,libs)
 coldworld=clone/(TRAIN+nonce2)
 w.clone_without_lock(world,coldworld,before)
 need(native(clone,nonce2,java,"verify",ident)==ident,"COLD_IDENTITY")
 after=w.snapshot(coldworld,True)
 print("TLC_CREW120_COLD_CHECKED same_uuid=1 parked=1 players=0 clean_stop=1 tickets=0",flush=True)
 need(w.snapshot(world,True)==before and all(sha(source/n)==h for n,h in source_seals.items()),"SOURCE_CHANGED")
 cold_seals={n:sha(clone/n) for n in (".attempt-consumed",".tlc-crew120-seal",".verify-result")}
 # Third sacrificial copy comes ONLY from the untouched seed, never cold or live.
 nonce3=uuid.uuid4().hex;probe=lab/"sacrificial";stage(probe,nonce3,installed,mods,host,libs)
 probeworld=probe/(TRAIN+nonce3)
 w.clone_without_lock(world,probeworld,before)
 need(native(probe,nonce3,java,"probe",ident)==ident,"PROBE_IDENTITY")
 changed=w.snapshot(probeworld,True)
 need(changed["files"]["data/create_tracks.dat"]!=before["files"]["data/create_tracks.dat"],"PROBE_TRAIN_FILE_UNCHANGED")
 need(w.snapshot(world,True)==before and all(sha(source/n)==h for n,h in source_seals.items()) and w.snapshot(coldworld,True)==after and all(sha(clone/n)==h for n,h in cold_seals.items()) and sha(host)==host_hash,"SOURCE_CHANGED")
 for root in (source,clone,probe):runtime_roster(root,host,libs)
 # No archive, no release, no native actor or movement claim.
 print("TLC_CREW120_PROBE_CHECKED same_uuid=1 fuel_consumed=1 cargo_transferred=1 train_file_changed=1 players=0 clean_stop=1 tickets=0",flush=True)
 print("TLC_CREW120_THREE_CLONES_PASS source_unchanged=1 cold_unchanged=1 players=0 release=0 native_driving=0 artifact=0",flush=True)
 # Fresh seed from this exact successful run only; the two modified clones never exported.
 candidate=lab/"crew120-candidate-world-not-playable.tar.gz";digest=archive_candidate(world,candidate,before)
 need(w.snapshot(world,True)==before and w.snapshot(coldworld,True)==after and w.snapshot(probeworld,True)==changed,"EXPORT_SOURCE_CHANGED")
 rec={"schema":1,"kind":"checked crew120 synthetic seed, not playable","archive_sha256":digest,"world_files":len(w.export_index(before)),"same_uuid":True,"native_parked":True,"probe_consumed_fuel":True,"probe_cargo_transferred":True,"source_unchanged":True,"cold_unchanged":True,"players":0,"player_files":0,"qa_jars":0,"native_driving":False,"four_actor_proof":False,"core_without_qa_smoke":False,"playable":False}
 exclusive(lab/"aggregate-receipt.json",(json.dumps(rec,sort_keys=True)+"\n").encode())
 checkpoint={"schema":1,"kind":"private crew120 proof, nonplayable","nonces":[nonce,nonce2,nonce3],"native_uuid":ident,"original_snapshot":before,"cold_snapshot":after,"probe_snapshot":changed,"world_file_index":w.export_index(before),"candidate_archive_sha256":digest,"host_jar_sha256":host_hash}
 exclusive(lab/"crew120-private-checkpoint.json",(json.dumps(checkpoint,sort_keys=True)+"\n").encode())
 print("TLC_CREW120_EXPORT_CHECKED source_unchanged=1 clones_not_exported=1 player_release=0",flush=True)
if __name__=="__main__":
 try:
  need(len(sys.argv)==2,"ARGS");main(Path(sys.argv[1]))
 except (Refused,w.Refused) as exc:
  # Only controlled fixed failure codes, never an exception path or raw log.
  reason=str(exc)
  print("TLC_CREW120_NOT_PROVEN reason="+(reason if re.fullmatch(r"[A-Z_]{1,60}",reason) else "OTHER"),file=sys.stderr)
  details=getattr(exc,"mca_length",None)
  if type(details) is tuple and len(details)==4:
   kind,size,digest,name_hash=details
   if kind in ("region","entities","poi") and type(size) is int and 0<=size<=w.MAX_FILE and all(type(h) is str and re.fullmatch(r"[a-f0-9]{64}",h) for h in (digest,name_hash)):
    print(f"TLC_CREW120_MCA_LENGTH kind={kind} bytes={size} sha256={digest} name_sha256={name_hash}",file=sys.stderr)
  raise SystemExit(2)
 except Exception:
  print("TLC_CREW120_NOT_PROVEN reason=OTHER",file=sys.stderr);raise SystemExit(2)

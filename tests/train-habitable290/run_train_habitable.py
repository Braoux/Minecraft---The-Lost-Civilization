#!/usr/bin/env python3
"""Habitable Create train native seed/cold/cruise witness. Reviewed one-shot hosted only; no upload."""
import gzip,hashlib,io,json,os,re,resource,shutil,signal,subprocess,sys,tarfile,time,uuid
from pathlib import Path
from urllib.parse import urlparse
import urllib.request
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
ARMED=False
B=(Path(os.environ['GITHUB_WORKSPACE']).resolve()/'tests/train-habitable290' if ARMED and __name__=='__main__' else Path(__file__).resolve().parent)
REPO=B.parents[1]
sys.path.insert(0,str(REPO/'tests/train290-seed'))
import train_world_gate as w
TRAIN="tlc-create-trainhabitable290-"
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
PINS={'src/main/java/fr/tlc/trainhabitable/TrainHabitablePlan.java': '9d7a306a8c22b1a6f9bef469f88e56cab7c56a0a1ccc296b35f923312b22adca', 'src/main/java/fr/tlc/trainhabitable/TrainHabitableSchedule.java': '65b69a72513fab68562614a5605f9020a33c68a47c419f03b3bdd34e4cb35c15', 'src/main/java/fr/tlc/trainhabitable/TrainHabitableSeed.java': '63cf86e110f935f2ae59b4c6d2f0374d7ea09d443c6cdc47ac6b0a07f664d08a', 'src/main/resources/META-INF/neoforge.mods.toml': 'a4859ef325c54d194c1a2bf63e3341a7e5f64d1aa595013190bbe152526d780b', '../train290-seed/train_world_gate.py': 'f2ac9172f08ac030f6c611fb6941de02bfd33d24adcd9c15bf23a414236f9fa2'}
LOG=16<<20; LIBCAP=2<<30; FILECAP=512<<20
STAGES=("HOST","CONSUME","FRESH_WORLD","REGISTRY","TICKET_ADD","PREFLIGHT","PREFLIGHT_CHUNKS","PREFLIGHT_FLOOR","PREFLIGHT_AIR","PREFLIGHT_ENTITY","TRACK","PLATFORM","SIGNS","GRAPH","STATION_PLACEMENT","STATION_GRAPH","STATION_NAME","CARRIAGE","GLUE","ASSEMBLY_MODE","NATIVE_ASSEMBLY","ASSEMBLY_EXIT","NATIVE_IDLE","STOCK","CRUISE_START","CRUISE_NATIVE","CRUISE_SAVE","SAVE")
PHASES=("INERT","LOAD","GRAPH","STATIONS","ASSEMBLY","VERIFY_IDLE","CRUISE","DONE","REFUSED")
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_TRAINHABITABLE290_NAMESPACE_LOOPBACK_ONLY
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
 env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
 "$4/bin/java" -Xms1G -Xmx3G -Dtlc.qa.trainhabitable290.root="$5" -Dtlc.qa.trainhabitable290.nonce="$6" \
 -Dtlc.qa.trainhabitable290.mode="$7" -Dtlc.qa.trainhabitable290.expected="$8" \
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
 expect={"GITHUB_ACTIONS":"true","GITHUB_EVENT_NAME":"push","GITHUB_REPOSITORY":"Braoux/Minecraft---The-Lost-Civilization","GITHUB_ACTOR":"Braoux","GITHUB_TRIGGERING_ACTOR":"Braoux","GITHUB_REF":"refs/heads/ci/290-habitable-train-cruise-class-roster-once-20261224","RUNNER_ENVIRONMENT":"github-hosted","RUNNER_OS":"Linux","GITHUB_RUN_ATTEMPT":"1","TLC_TRAINHABITABLE290_ARMED":"yes"}
 need(ARMED and all(e.get(k)==v for k,v in expect.items()) and os.getuid()!=0,"HOST_REFUSED")
 pin=e.get("TLC_TRAINHABITABLE290_SOURCE","");head=e.get("GITHUB_SHA","")
 need(re.fullmatch(r"[a-f0-9]{40}",pin) and re.fullmatch(r"[a-f0-9]{40}",head) and head!=pin,"SOURCE_REFUSED")
 def git(*args):return subprocess.check_output(["git",*args],cwd=REPO,stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10).decode().strip()
 need(REPO==Path(e["GITHUB_WORKSPACE"]).resolve() and git("rev-parse","HEAD")==head
   and git("rev-list","--parents","-n1","HEAD")==head+" "+pin
   and git("diff-tree","--no-commit-id","--name-status","--no-renames","-r","HEAD")=="A\t.github/workflows/train290-habitable-cruise-class-roster-once.yml"
   and not git("status","--porcelain"),"SOURCE_REFUSED")
 need(lab.is_absolute() and lab.resolve()==lab and lab.parent==Path(e["RUNNER_TEMP"]).resolve()
      and re.fullmatch(r"tlc-trainhabitable290\.[A-Za-z0-9]{8}",lab.name) and lab.is_dir() and not list(lab.iterdir()),"LAB_REFUSED")
 for name,h in PINS.items():need(sha((B/name).resolve())==h,"SOURCE_PIN")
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
# Java nested record classes have a literal $ in their *exact* compiler
# filenames. The generic library/world inventory must never be relaxed.
CLASS_ROSTER=frozenset("fr/tlc/trainhabitable/"+n+".class" for n in
 ("TrainHabitableSeed","TrainHabitableSchedule","TrainHabitablePlan","TrainHabitablePlan$Point","TrainHabitablePlan$Cell"))
CLASS_DIRS=frozenset(("fr","fr/tlc","fr/tlc/trainhabitable"))
def compiled_class_inventory(root):
 import stat
 need(root.is_dir() and root.resolve()==root and not root.is_symlink(),"COMPILE_ROOT")
 out={};seen=set();total=0
 for parent,dirs,files,fd in os.fwalk(root,follow_symlinks=False,onerror=lambda _:(_ for _ in ()).throw(Refused("COMPILE_TRAVERSAL"))):
  here=Path(parent);need(here.resolve()==here and here.is_relative_to(root),"COMPILE_LINK")
  for n in dirs+files:
   p=here/n;rel=p.relative_to(root).as_posix()
   st=os.stat(n,dir_fd=fd,follow_symlinks=False)
   need(p.resolve()==p and not p.is_symlink(),"COMPILE_LINK")
   if n in dirs:
    need(rel in CLASS_DIRS and rel not in seen and stat.S_ISDIR(st.st_mode),"COMPILE_DIR")
    seen.add(rel);continue
   need(rel in CLASS_ROSTER and rel not in out and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 8<=st.st_size<=8<<20,"COMPILE_CLASS")
   total+=st.st_size;need(total<=8<<20,"COMPILE_CAP")
   with p.open("rb") as f:header=f.read(8)
   # Java 21 --release 21; never accept arbitrary bytes under a class name.
   need(header[:4]==bytes.fromhex("cafebabe") and header[4:]==bytes.fromhex("00000041"),"COMPILE_HEADER")
   out[rel]=(st.st_size,sha(p))
 need(set(out)==CLASS_ROSTER and seen==CLASS_DIRS,"COMPILE_ROSTER")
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
 classes=lab/"classes";classes.mkdir();private=lab/"source-private";private.mkdir()
 names=[n for n in PINS if n.endswith(".java")];need(len(names)==3,"SOURCE_ROSTER")
 sources=[]
 for n in names:
  source=B/n;raw=source.read_bytes()
  lock=b"private static final boolean ACTIVATION=false;" if source.name=="TrainHabitableSeed.java" else b"private static final boolean CLOSED_PROBE_ACTIVE=false;" if source.name=="TrainHabitableSchedule.java" else None
  if lock is not None:
   need(raw.count(lock)==1,"SOURCE_ACTIVATION");raw=raw.replace(lock,lock.replace(b"false",b"true"),1)
  dest=private/source.name;exclusive(dest,raw);sources.append(dest)
 owned_run([str(java/"bin/javac"),"-proc:none","--release","21","-classpath",":".join(map(str,refs)),"-d",str(classes),*map(str,sources)],
  lab,lab/"compile-private.log",env,120,LOG)
 expected=CLASS_ROSTER
 entries=compiled_class_inventory(classes);need(set(entries)==expected,"COMPILE_CLASS")
 host=lab/"tlc-trainhabitable290-seed.jar"
 with ZipFile(host,"x",compression=ZIP_DEFLATED) as z:
  for name,p in [*((n,classes/n) for n in sorted(expected)),("META-INF/neoforge.mods.toml",B/"src/main/resources/META-INF/neoforge.mods.toml")]:
   i=ZipInfo(name,(1980,1,1,0,0,0));z.writestr(i,p.read_bytes())
 with ZipFile(host) as z:need(z.testzip() is None and set(z.namelist())==expected|{"META-INF/neoforge.mods.toml"},"HOST_ROSTER")

 return host
def props(nonce):
 return {"level-name":TRAIN+nonce,"level-seed":"2902027","level-type":"minecraft:flat","generate-structures":"false",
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
 pat=re.compile(r"^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_TRAINHABITABLE290_[A-Za-z0-9_=,. -]+)$")
 marks=[]
 for i,line in enumerate(lines):
  if line.startswith("TLC_TRAINHABITABLE290_"):marks.append((i,line))
  elif m:=pat.fullmatch(line):marks.append((i,m[1]))
  elif "TLC_TRAINHABITABLE290_" in line:raise Refused("MARK_FORMAT")
 return lines,marks
def parse(raw,mode):
 lines,marks=mark_lines(raw);mode=mode.upper()
 phases=["LOAD","GRAPH","STATIONS","ASSEMBLY","VERIFY_IDLE"] if mode=="BUILD" else ["LOAD","VERIFY_IDLE","CRUISE"] if mode=="CRUISE" else ["LOAD","VERIFY_IDLE"]
 need(mode in ("BUILD","VERIFY","CRUISE"),"MODE")
 mark="TLC_TRAINHABITABLE290_CRUISE_PASS players=0 native_navigation=1 station_b=1 return_a=1 distance_ge600=1 carriage_preserved=1 schedule_item=1 parked=1 tickets=0" if mode=="CRUISE" else "TLC_TRAINHABITABLE290_"+mode+"_PASS players=0 parked=1 track=384 carriage_blocks=204 seats=4 controls=2 conductors=2 schedule_item=1 tickets=0"
 expected=["TLC_TRAINHABITABLE290_NAMESPACE_LOOPBACK_ONLY"]+["TLC_TRAINHABITABLE290_STAGE "+p for p in phases]+[mark]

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
  if not marks or marks[0][1]!="TLC_TRAINHABITABLE290_NAMESPACE_LOOPBACK_ONLY":return
  valid=[re.fullmatch(r"TLC_TRAINHABITABLE290_REFUSED stage=([A-Z_]+) gate=([A-Z_]+)",m) for _,m in marks]
  hits=[x for x in valid if x is not None]
  if len(hits)==1 and hits[0][1] in PHASES and hits[0][2] in STAGES:
   print("TLC_TRAINHABITABLE290_DIAGNOSTIC stage="+hits[0][1]+" gate="+hits[0][2])
 except Exception:pass
def native(root,nonce,java,mode,ident=""):
 log=root/"native-private.log";world=root/(TRAIN+nonce)
 exclusive(root/".tlc-trainhabitable290-seal",f"TLC_TRAINHABITABLE290_{mode.upper()} {nonce}\n".encode())
 cmd=["timeout","--kill-after=15s","8m","sudo","-n","unshare","--net","--pid","--fork","--kill-child","--mount-proc","--","/bin/bash","-c",NS,"trainhabitable290",str(os.getuid()),str(os.getgid()),str(root/"home"),str(java),str(root),nonce,mode,ident]
 env={"HOME":str(root/"home"),"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"}
 try:
  owned_run(cmd,root,log,env,510,64<<20,lambda:watch_tree(world,256<<20) if world.exists() else None)
  parse(log.read_bytes(),mode)
 except Exception:
  if log.exists() and log.stat().st_size<=LOG:failure(log.read_bytes())
  raise
 need((root/".attempt-consumed").read_bytes()==b"ONE EXACT TRAINHABITABLE290 ATTEMPT\n","CONSUMED")
 receipt=root/("."+mode+"-result");raw=receipt.read_text(encoding="ascii")
 m=re.fullmatch(r"TLC_TRAINHABITABLE290_"+mode.upper()+r" "+nonce+r" ([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\n",raw)
 need(m is not None and uuid.UUID(m[1]).int!=0 and str(uuid.UUID(m[1]))==m[1],"IDENTITY")
 if ident:need(m[1]==ident,"COLD_UUID")
 return m[1]
def main(lab):
 java=gate(lab);os.umask(0o077)
 installed,mods,env=prefetch(lab,java);host=compile_host(lab,java,installed,mods,env)
 libs=inventory(installed/"libraries");host_hash=sha(host)
 nonce=uuid.uuid4().hex;source=lab/"seed";stage(source,nonce,installed,mods,host,libs)
 ident=native(source,nonce,java,"build");world=source/(TRAIN+nonce)
 print("TLC_TRAINHABITABLE290_BUILD_CHECKED parked=1 players=0 clean_stop=1 tickets=0",flush=True)
 before=w.snapshot(world,True);source_seals={n:sha(source/n) for n in (".attempt-consumed",".tlc-trainhabitable290-seal",".build-result")}
 runtime_roster(source,host,libs);need(sha(host)==host_hash,"SOURCE_RUNTIME_CHANGED")
 nonce2=uuid.uuid4().hex;clone=lab/"cold";stage(clone,nonce2,installed,mods,host,libs)
 coldworld=clone/(TRAIN+nonce2)
 w.clone_without_lock(world,coldworld,before)
 need(native(clone,nonce2,java,"verify",ident)==ident,"COLD_IDENTITY")
 print("TLC_TRAINHABITABLE290_COLD_CHECKED same_uuid=1 parked=1 players=0 clean_stop=1 tickets=0",flush=True)
 after=w.snapshot(coldworld,True)
 need(w.snapshot(world,True)==before and all(sha(source/n)==h for n,h in source_seals.items()) and sha(host)==host_hash,"SOURCE_CHANGED")
 runtime_roster(source,host,libs);runtime_roster(clone,host,libs)
 # Independent real schedule cruise on third clone of immutable source.
 nonce3=uuid.uuid4().hex;cruise=lab/"cruise";stage(cruise,nonce3,installed,mods,host,libs)
 cruise_world=cruise/(TRAIN+nonce3);w.clone_without_lock(world,cruise_world,before)
 need(native(cruise,nonce3,java,"cruise",ident)==ident,"CRUISE_IDENTITY")
 cruise_after=w.snapshot(cruise_world,True);runtime_roster(cruise,host,libs)
 need(w.snapshot(world,True)==before and all(sha(source/n)==h for n,h in source_seals.items()) and sha(host)==host_hash,"SOURCE_CHANGED")
 need(w.snapshot(coldworld,True)==after,"COLD_CHANGED")
 print("TLC_TRAINHABITABLE290_SEED_COLD_CRUISE_PASS source_unchanged=1 cold_unchanged=1 players=0 native_schedule=1 station_b=1 return_a=1 walk_proven=0 interaction_proven=0 release=0",flush=True)

if __name__=="__main__":
 try:
  need(len(sys.argv)==2,"ARGS");main(Path(sys.argv[1]))
 except (Refused,w.Refused) as exc:
  # Only controlled fixed failure codes, never an exception path or raw log.
  reason=str(exc)
  print("TLC_TRAINHABITABLE290_NOT_PROVEN reason="+(reason if re.fullmatch(r"[A-Z_]{1,60}",reason) else "OTHER"),file=sys.stderr)
  details=getattr(exc,"mca_length",None)
  if type(details) is tuple and len(details)==4:
   kind,size,digest,name_hash=details
   if kind in ("region","entities","poi") and type(size) is int and 0<=size<=w.MAX_FILE and all(type(h) is str and re.fullmatch(r"[a-f0-9]{64}",h) for h in (digest,name_hash)):
    print(f"TLC_TRAINHABITABLE290_MCA_LENGTH kind={kind} bytes={size} sha256={digest} name_sha256={name_hash}",file=sys.stderr)
  raise SystemExit(2)
 except Exception:
  print("TLC_TRAINHABITABLE290_NOT_PROVEN reason=OTHER",file=sys.stderr);raise SystemExit(2)

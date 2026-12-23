#!/usr/bin/env python3
"""Train290 stock Core-only native cold smoke; no QA mod, no fake player, no release."""
import hashlib,os,re,resource,signal,shutil,subprocess,sys,time,uuid
from pathlib import Path
import run_train290_seed as common
import train_world_gate as w
import train_stock_identity as ident
B=Path(__file__).resolve().parent
BRANCH="refs/heads/ci/290-train-core-only-smoke-once-20261223"
WORKFLOW=".github/workflows/train290-stock-smoke-once.yml"
PINS={
 "run_train290_seed.py":"b3d203d6ff1a0b606ba945798a7fe5c0e5c20866d18288fc1692c1fb28f62f3b",
 "train_world_gate.py":"f2ac9172f08ac030f6c611fb6941de02bfd33d24adcd9c15bf23a414236f9fa2",
 "train_stock_identity.py":"b2e9c9a16885f91b29e39d4e1110f567f618fd9f1730338759924581addf5fa6"}
NS="""set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_TRAIN290_STOCK_NAMESPACE_LOOPBACK_ONLY
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 "$4/bin/java" -Xms1G -Xmx3G @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
"""
LOG=8<<20
PREFIX=re.compile(r"\[\d\d:\d\d:\d\d\] \[Server thread/INFO\] \[minecraft/MinecraftServer\]: (.*)")
PLAYER=re.compile(r"joined the game|logged in with entity id",re.I)
STAGE="guard"
def need(v,reason):
 if not v:raise common.Refused(reason)
def stage(s):
 global STAGE
 STAGE=s
def git(*args):
 return subprocess.run(["git",*args],cwd=B.parent.parent,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,check=True,timeout=10).stdout.rstrip("\n")
def gate(lab,archive,receipt):
 e=os.environ;expected={"GITHUB_ACTIONS":"true","GITHUB_EVENT_NAME":"push","GITHUB_REPOSITORY":"Braoux/Minecraft---The-Lost-Civilization","GITHUB_ACTOR":"Braoux","GITHUB_TRIGGERING_ACTOR":"Braoux","GITHUB_RUN_ATTEMPT":"1","RUNNER_ENVIRONMENT":"github-hosted","RUNNER_OS":"Linux","GITHUB_REF":BRANCH,"TLC_TRAIN290_STOCK_ARMED":"yes"}
 need(all(e.get(k)==v for k,v in expected.items()) and os.getuid()!=0,"STOCK_HOST")
 parent=e.get("TLC_TRAIN290_STOCK_SOURCE","");head=e.get("GITHUB_SHA","")
 need(re.fullmatch("[a-f0-9]{40}",parent) and re.fullmatch("[a-f0-9]{40}",head) and head!=parent,"STOCK_REF")
 need(git("rev-parse","HEAD")==head and git("rev-list","--parents","-n1","HEAD")==head+" "+parent
      and git("diff-tree","--no-commit-id","--name-status","--no-renames","-r","HEAD")=="A\t"+WORKFLOW and not git("status","--porcelain"),"STOCK_TREE")
 temp=Path(e["RUNNER_TEMP"]).resolve()
 need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and re.fullmatch(r"tlc-train-stock\.[A-Za-z0-9]{8}",lab.name)
      and lab.is_dir() and not list(lab.iterdir()),"STOCK_LAB")
 need(archive.parent==receipt.parent and archive.parent.parent==temp and archive.parent.resolve()==archive.parent
      and receipt.resolve()==receipt and receipt.is_file() and receipt.stat().st_nlink==1 and receipt.stat().st_size<=512,"STOCK_INPUT_PATH")
 for n,h in PINS.items():need(common.sha(B/n)==h,"STOCK_SOURCE_PIN")
 java=Path(e["JAVA_HOME_21_X64"]).resolve();need((java/"bin/java").is_file(),"STOCK_JDK")
 return java
def parse_lines(raw):
 need(len(raw)<=LOG,"STOCK_LOG_LIMIT")
 lines=raw.decode("utf8","strict").splitlines()
 need(not any(PLAYER.search(l) for l in lines),"STOCK_PLAYER")
 return lines
def log_lines(path):
 need(path.is_file() and path.resolve()==path and path.stat().st_nlink==1 and path.stat().st_size<=LOG,"STOCK_LOG")
 with path.open("rb") as f:return parse_lines(f.read(LOG+1))
def exact_reply(line):
 if m:=PREFIX.fullmatch(line):return m[1]
 return None
def ticket_set(message):
 m=re.fullmatch(r"16 force loaded chunks were found in Overworld at: (.+)",message or "")
 if m is None:return False
 pairs=re.findall(r"\[(-?\d+), (-?\d+)\]",m[1])
 return len(pairs)==16 and set((int(x),int(z)) for x,z in pairs)=={(x,z) for x in range(-2,6) for z in (-1,0)} and re.fullmatch(r"\[-?\d+, -?\d+\](?:, \[-?\d+, -?\d+\]){15}",m[1]) is not None
class Console:
 def __init__(self,root,world,java):
  self.log=root/"stock-private.log";self.world=world;self.out=self.log.open("xb");self.proc=None
  self.end=time.monotonic()+300
  def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
  try:
   env={"HOME":str(root/"home"),"JAVA_HOME":str(java),"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"}
   self.proc=subprocess.Popen(["timeout","--kill-after=15s","275s","sudo","-n","unshare","--net","--pid","--fork","--kill-child","--mount-proc","--","/bin/bash","-c",NS,"train-stock",str(os.getuid()),str(os.getgid()),str(root/"home"),str(java),str(root)],
    cwd=root,env=env,stdin=subprocess.PIPE,stdout=self.out,stderr=subprocess.STDOUT,close_fds=True,start_new_session=True,preexec_fn=limit)
  except BaseException:self.out.close();raise
 def wait(self,predicate,seconds=15,start=0):
  until=min(self.end,time.monotonic()+seconds)
  while time.monotonic()<until:
   lines=log_lines(self.log)
   hit=[(i,l) for i,l in enumerate(lines) if i>=start and predicate(l)]
   if hit:need(len(hit)==1,"STOCK_DUPLICATE_REPLY");return hit[0]
   need(self.proc.poll() is None,"STOCK_PROCESS_EXIT")
   if self.world.exists():common.watch_tree(self.world,256<<20)
   time.sleep(.2)
  raise common.Refused("STOCK_REPLY_TIMEOUT")
 def send(self,cmd):
  need(self.proc.poll() is None and time.monotonic()<self.end and "\n" not in cmd and len(cmd)<=512,"STOCK_COMMAND")
  start=len(log_lines(self.log));self.proc.stdin.write((cmd+"\n").encode());self.proc.stdin.flush();return start
 def query(self,cmd,match,seconds=15):
  start=self.send(cmd);return self.wait(lambda l:match(exact_reply(l)),seconds,start)
 def say(self,conditions,marker):
  self.query("execute in minecraft:overworld "+conditions+" run say "+marker,lambda r:r in (marker,"[Not Secure] [Server] "+marker))
 def stop(self):
  self.query("save-all flush",lambda r:r=="Saved the game",45)
  start=self.send("stop")
  rc=self.proc.wait(timeout=45);need(rc==0 and not common.group_exists(self.proc.pid),"STOCK_EXIT")
  lines=log_lines(self.log)
  tail=lines[start:];stop=[i for i,l in enumerate(tail) if exact_reply(l)=="Stopping server"];save=[i for i,l in enumerate(tail) if exact_reply(l)=="ThreadedAnvilChunkStorage: All dimensions are saved"]
  need(len(stop)==len(save)==1 and stop[0]<save[0] and lines.count("TLC_TRAIN290_STOCK_NAMESPACE_LOOPBACK_ONLY")==1,"STOCK_CLEAN_STOP")
 def close(self):
  try:
   if self.proc is not None:
    try:common.cleanup(self.proc)
    finally:
     if self.proc.stdin:self.proc.stdin.close()
  finally:self.out.close()
def exercise(root,world,java):
 c=Console(root,world,java)
 try:
  c.wait(lambda l:bool(re.search(r'Done \([0-9.]+s\)! For help, type "help"$',l)),100)
  c.query("list",lambda r:r=="There are 0 of a max of 1 players online: ")
  c.query("forceload query",lambda r:r=="No force loaded chunks were found in Overworld")
  c.query("forceload add -32 -8 95 7",lambda r:r=="Marked 16 chunks in Overworld from [-2, -1] to [5, 0] to be force loaded")
  c.query("forceload query",ticket_set)
  # Stock actual entity presence query, not synthetic movement. A bounded
  # retry only if loaded world returns no entity yet. Count>1 is refusal.
  until=min(c.end,time.monotonic()+20)
  while time.monotonic()<until:
   _,line=c.query("execute in minecraft:overworld if entity @e[type=create:carriage_contraption]",lambda r:r is not None and (r=="Test failed" or re.fullmatch(r"Test (?:passed|failed), count: [0-9]+",r)))
   value=exact_reply(line)
   if value=="Test passed, count: 1":break
   need(value=="Test failed" or value=="Test failed, count: 0","STOCK_ENTITY_COUNT");time.sleep(.4)
  else:raise common.Refused("STOCK_ENTITY_ABSENT")
  # Actual single native entity at parking area, two stations and intact rail witnesses.
  c.query("execute in minecraft:overworld if entity @e[type=create:carriage_contraption,x=-4,y=-60,z=-3,dx=14,dy=7,dz=6]",lambda r:r=="Test passed, count: 1")
  c.say("if block 0 -60 4 create:track_station[assembling=false,waterlogged=false] if block 64 -60 4 create:track_station[assembling=false,waterlogged=false] if block 0 -60 0 create:track[shape=xo,turn=false,waterlogged=false] if block 64 -60 0 create:track[shape=xo,turn=false,waterlogged=false]","TLC_TRAIN290_STOCK_STATIONS")
  c.query("list",lambda r:r=="There are 0 of a max of 1 players online: ")
  c.query("forceload remove -32 -8 95 7",lambda r:r=="Unmarked 16 chunks in Overworld from [-2, -1] to [5, 0] for force loading")
  c.query("forceload query",lambda r:r=="No force loaded chunks were found in Overworld")
  c.stop()
 finally:c.close()
def verify_mods(root,lib):
 need({p.name for p in (root/"mods").iterdir()}==set(common.CORE) and common.inventory(root/"libraries")==lib,"STOCK_RUNTIME_ROSTER")
 for n,(_,h,nbytes) in common.CORE.items():
  p=root/"mods"/n;need(p.stat().st_size==nbytes and p.stat().st_nlink==1 and common.sha(p)==h,"STOCK_RUNTIME_PIN")
def main(lab,archive,receipt):
 stage("guard");java=gate(lab,archive,receipt);os.umask(0o077)
 stage("source");files,original=ident.archive_members(archive,receipt.read_bytes())
 stage("prefetch");installed,mods,env=common.prefetch(lab,java);lib=common.inventory(installed/"libraries")
 stage("stage");root=lab/"stock";root.mkdir();(root/"home").mkdir();(root/"mods").mkdir()
 shutil.copytree(installed/"libraries",root/"libraries")
 for n in common.CORE:shutil.copyfile(mods/n,root/"mods"/n)
 verify_mods(root,lib)
 nonce=uuid.uuid4().hex;world=root/(common.TRAIN+nonce);ident.restore(files,world)
 for n,data in {"server.properties":"".join(f"{k}={v}\n" for k,v in common.props(nonce).items()),"ops.json":"[]\n","whitelist.json":"[]\n","eula.txt":"eula=true\n"}.items():common.exclusive(root/n,data.encode())
 stage("native");exercise(root,world,java);verify_mods(root,lib)
 stage("cold_identity");post=w.snapshot(world,True)
 need(ident.inspect_level(w.secure_read(world/"level.dat",1<<20)),"STOCK_LEVEL")
 after=ident.inspect_train(w.secure_read(world/"data/create_tracks.dat",1<<20))
 need(after==original and ident.sha(archive.read_bytes())==ident.ARCHIVE_SHA and ident.sha(receipt.read_bytes())==ident.RECEIPT_SHA,"STOCK_IDENTITY_CHANGED")
 print("TLC_TRAIN290_STOCK_CORE_ONLY_PASS native_entity=1 same_train_uuid=1 same_graph=1 same_parked_station=1 same_geometry=1 stations=2 players=0 tickets=0 clean_stop=1 qa_jars=0 release=0 native_driving=0",flush=True)
if __name__=="__main__":
 try:need(len(sys.argv)==4,"ARGS");main(*map(Path,sys.argv[1:]))
 except Exception:print("TLC_TRAIN290_STOCK_NOT_PROVEN stage="+STAGE,flush=True);raise SystemExit(2)

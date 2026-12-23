#!/usr/bin/env python3
"""Exact one-shot dedicated stock Ad Astra seed + independent cold restart, no gameplay."""
from pathlib import Path
import hashlib,json,os,re,resource,secrets,shutil,signal,stat,subprocess,sys,time
import compile_only as c
import stock_world_gate as export_gate
import uuid
r=c.r
WORLD="tlc-adastra-stock-station"
BRANCH="refs/heads/ci/264-adastra-stock-export-once-20261223"
NS=r"""set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_ADASTRA_NAMESPACE_LOOPBACK_ONLY
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs \
 --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
 env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
 "$4/bin/java" -Xms1G -Xmx3G -Dtlc.playerlab.adastra.armed=true \
 -Dtlc.playerlab.adastra.root="$5" -Dtlc.playerlab.adastra.nonce="$6" -Dtlc.playerlab.adastra.mode="$7" \
 @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
"""
LOGGER=re.compile(r"^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_ADASTRA_[A-Za-z0-9_=,. -]+)$")
REFUSAL=re.compile(r"TLC_ADASTRA_STOCK_REFUSED stage=(host_guard|tick_guard|chunk_wait|seed_park|cold_read|idle|early_stop|cold_boards|cold_entity_wait|cold_park|seed_walk|walk_readback|seed_signs|sign_readback|seed_spawn|spawn_readback|idle_park) gate=(host_guard|scope|existing_rocket|registry_pad|floor_chunk|clearance|signal|pad_layout|pad_pose|registry_rocket|rocket_type|entity_add|park_initial|registry_fuel|tank_initial|tank_simulation|tank_fill|pad_readback|rocket_count|park_other_entity|rocket_identity|rocket_launch_or_passenger|rocket_position|rocket_motion|tank_shape|tank_amount|tank_resource|tank_snapshot)")
STAGES=set('host_gate prefetch compile library_index seed_create seed_library_pre seed_native seed_library_post seed_mods seed_world_index seed_world_snapshot seed_receipt seed_attempt cold_create cold_clone_index cold_copy cold_clone_verify cold_expected cold_library_pre cold_native cold_world_post cold_library_post source_world_recheck cold_receipt cold_attempt cold_mods source_mods stock_export complete native_launch native_poll native_world_budget native_group_check native_cleanup native_log native_parse'.split())
stage='host_gate'
run_mode='NONE'
def mark(value):
    global stage
    if value not in STAGES:raise RuntimeError('invalid stage')
    stage=value
def parse(raw,rc,mode):
    if len(raw)>8<<20:return False,"exit",[]
    try:lines=raw.decode("utf8","strict").splitlines()
    except UnicodeError:return False,"encoding",[]
    seen=[];indices=[]
    for i,line in enumerate(lines):
        if line.startswith("TLC_ADASTRA_"):mark=line
        elif m:=LOGGER.fullmatch(line):mark=m.group(1)
        elif "TLC_ADASTRA_" in line:return False,"marker",[]
        else:continue
        seen.append(mark);indices.append(i)
    for x in seen:
        if REFUSAL.fullmatch(x):return False,"host", [x]
    if rc!=0:return False,"exit",[]
    desired=["TLC_ADASTRA_NAMESPACE_LOOPBACK_ONLY",f"TLC_ADASTRA_{mode}_ARMED tickets=4 players=0",
      "TLC_ADASTRA_SEED_BODY_PASS pad=9 tank=1 signs=2" if mode=="SEED" else "TLC_ADASTRA_COLD_BODY_PASS pad=9 tank=1 signs=2 same_uuid=1",
      "TLC_ADASTRA_SEED_PASS samples=21 players=0 launch=0" if mode=="SEED" else "TLC_ADASTRA_COLD_PASS samples=21 same_uuid=1 players=0 launch=0"]
    if seen!=desired:return False,"sequence",[]
    if re.search(r"joined the game|logged in with entity id",raw.decode("utf8"),re.I):return False,"player",[]
    stops=[i for i in range(indices[-1]+1,len(lines)) if re.search(r"\bStopping server\b",lines[i])]
    if len(stops)!=1:return False,"stop",[]
    saves=[i for i in range(stops[0]+1,len(lines)) if re.search(r"\bAll dimensions are saved\b",lines[i])]
    if len(saves)!=1:return False,"save",[]
    return True,"pass",desired
BUDGET_REASONS={"world_root","world_link","world_race","world_entries","world_size","world_file_size","world_depth","world_io"}
class Refusal(Exception):
    def __init__(self,reason):self.reason=reason if reason in BUDGET_REASONS else "world_io"
def need_budget(yes,reason):
    if not yes:raise Refusal(reason)
def _live_scan(root,max_total=256<<20,max_file=64<<20,max_entries=4096,scandir=os.scandir,opener=os.open):
    # Mutable live metadata only; strict stopped snapshot later. Only disappearance
    # during a normal atomic save rename is reconsidered at next scan.
    need_budget(root.is_absolute() and root.resolve()==root,"world_root")
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
    count=total=missing=0
    def same(a,b):return (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino)
    def walk(fd,depth):
        nonlocal count,total,missing
        need_budget(depth<=128,"world_depth")
        with scandir(fd) as listing:
            for entry in listing:
                count+=1;need_budget(count<=max_entries,"world_entries")
                try:st=entry.stat(follow_symlinks=False)
                except FileNotFoundError:
                    missing+=1;need_budget(missing<=8,"world_race");continue
                if stat.S_ISDIR(st.st_mode):
                    try:child=opener(entry.name,flags,dir_fd=fd)
                    except FileNotFoundError:
                        missing+=1;need_budget(missing<=8,"world_race");continue
                    except OSError:raise Refusal("world_race")
                    try:
                        opened=os.fstat(child)
                        need_budget(stat.S_ISDIR(opened.st_mode) and same(st,opened),"world_race")
                        walk(child,depth+1)
                    finally:os.close(child)
                elif stat.S_ISREG(st.st_mode):
                    need_budget(st.st_nlink==1,"world_link")
                    need_budget(st.st_size<=max_file,"world_file_size")
                    total+=st.st_size;need_budget(total<=max_total,"world_size")
                else:raise Refusal("world_link")
    try:fd=opener(root,flags)
    except OSError:raise Refusal("world_root")
    try:
        initial=os.fstat(fd);need_budget(stat.S_ISDIR(initial.st_mode),"world_root")
        walk(fd,0)
        try:current=os.lstat(root)
        except OSError:raise Refusal("world_race")
        need_budget(stat.S_ISDIR(current.st_mode) and same(initial,current) and root.resolve()==root,"world_race")
    except Refusal:raise
    except OSError:raise Refusal("world_io")
    finally:os.close(fd)
    return total,count,missing,(initial.st_dev,initial.st_ino)
def live_world_budget(root,max_total=256<<20,max_file=64<<20,max_entries=4096,scandir=os.scandir,opener=os.open):
    # One full immediate rescan only if exact FileNotFoundError on a child.
    # No retry for size, name/type/link, permissions, root loss or other errors.
    first=_live_scan(root,max_total,max_file,max_entries,scandir,opener)
    if first[2]==0:return first[:2]
    second=_live_scan(root,max_total,max_file,max_entries,scandir,opener)
    need_budget(second[2]==0 and second[3]==first[3],"world_race")
    return second[:2]
def group_live(pid):
    live=False
    for node in Path("/proc").iterdir():
        if not node.name.isdecimal():continue
        try:raw=(node/"stat").read_text()
        except (FileNotFoundError,ProcessLookupError):continue
        f=raw.rsplit(")",1)[1].split()
        if int(f[2])==pid and int(f[3])==pid and f[0] not in ("Z","X","x"):live=True
    return live
def clear_group(p):
    for sig in (signal.SIGTERM,signal.SIGKILL):
        p.poll()
        if not group_live(p.pid):return True
        try:os.killpg(p.pid,sig)
        except ProcessLookupError:pass
        end=time.monotonic()+5
        while time.monotonic()<end:
            p.poll()
            if not group_live(p.pid):return True
            time.sleep(.05)
    return not group_live(p.pid)
def cap():resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def run(root,nonce,mode,java):
    global run_mode
    if mode not in ('SEED','COLD'):raise RuntimeError('invalid mode')
    run_mode=mode
    cmd=["timeout","--kill-after=10s","210s","sudo","-n","unshare","--net","--pid","--fork","--kill-child","--mount-proc",
       "/bin/bash","-c",NS,"isolated-stock",str(os.getuid()),str(os.getgid()),str(root/"home"),str(java),str(root),nonce,mode]
    log=root/"runtime-private.log";deadline=time.monotonic()+225;aborted=False;seen_world=False
    mark("native_launch")
    with log.open("xb") as out:
        p=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True,start_new_session=True,preexec_fn=cap)
        try:
            while p.poll() is None:
                mark("native_poll")
                if log.stat().st_size>8<<20 or time.monotonic()>=deadline:aborted=True;break
                # Bounded sampled live aggregate, not a filesystem hard quota.
                # Any traversal/race/error fails closed and clears the owned group.
                world=root/WORLD
                if world.exists() or world.is_symlink():
                    mark("native_world_budget");seen_world=True;live_world_budget(world)
                elif seen_world:raise Refusal("world_root")
                time.sleep(.5)
            mark("native_group_check")
            if not aborted:r.need(not group_live(p.pid))
        finally:
            prior=stage;mark("native_cleanup");r.need(clear_group(p));mark(prior)
    mark("native_log")
    with log.open("rb") as f:raw=f.read((8<<20)+1)
    mark("native_parse")
    ok,reason,marks=parse(raw,p.returncode,mode)
    if aborted:
        print(f"TLC_ADASTRA_RUN_REFUSED mode={mode} reason=abort",flush=True);raise RuntimeError("abort")
    for m in marks:print(m,flush=True)
    if not ok:print(f"TLC_ADASTRA_RUN_REFUSED mode={mode} reason={reason}",flush=True)
    r.need(ok)
def create(lab,d,mods,pins,host,mode,source=None,receipt=None):
    nonce=secrets.token_hex(16);root=lab/(WORLD+"-"+nonce);root.mkdir(mode=0o700)
    shutil.copytree(d/"libraries",root/"libraries");(root/"mods").mkdir();(root/"home").mkdir()
    for n,h in pins.items():shutil.copyfile(mods/n,root/"mods"/n)
    shutil.copyfile(host,root/"mods"/host.name);allpins={**pins,host.name:r.sha(host)}
    r.verified({root/"mods"/n:h for n,h in allpins.items()})
    gen=json.dumps({"biome":"minecraft:plains","layers":[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:dirt","height":127},{"block":"minecraft:stone","height":1}],"structure_overrides":[]},separators=(",",":"))
    props={"level-name":WORLD,"level-seed":"2642026","level-type":"minecraft:flat","generator-settings":gen,"generate-structures":"false","server-ip":"127.0.0.1",
     "server-port":"0","online-mode":"true","white-list":"true","enforce-whitelist":"true","enable-rcon":"false","enable-query":"false","enable-status":"false",
     "enable-jmx-monitoring":"false","difficulty":"peaceful","gamemode":"creative","force-gamemode":"true","spawn-animals":"false","spawn-monsters":"false","spawn-npcs":"false",
     "spawn-protection":"0","view-distance":"4","simulation-distance":"4","max-players":"1"}
    for n,b in {"server.properties":"".join(f"{k}={v}\n" for k,v in props.items()),"ops.json":"[]\n","whitelist.json":"[]\n","eula.txt":"eula=true\n",
       ".tlc-adastra-seal":f"TLC_ADASTRA_STOCK_V1\n{mode}\n{nonce}\n"}.items():r.exclusive(root/n,b.encode("ascii"))
    if mode=="COLD":
        r.need(source is not None and receipt is not None);world=source/WORLD
        mark("cold_clone_index");ix=world_index(world);dest=root/WORLD;dest.mkdir()
        mark("cold_copy")
        for n in ix:
            p=dest/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(world/n,p)
        mark("cold_clone_verify");r.need(world_index(dest)==ix);mark("cold_expected");r.exclusive(root/".tlc-adastra-expected",receipt)
    else:r.need(source is None and receipt is None and not (root/WORLD).exists())
    return root,nonce,allpins
def world_index(world):
    i=r.index(world,256<<20)
    r.need("level.dat" in i and any(n.startswith("entities/") and n.endswith(".mca") for n in i)
       and not any(set(n.split("/"))&{"playerdata","advancements","stats"} for n in i))
    i.pop("session.lock",None);return i
def main():
    mark("host_gate");e=os.environ;r.need(e.get("TLC_ADASTRA_STOCK_ARMED")=="yes" and e.get("GITHUB_ACTIONS")=="true" and e.get("RUNNER_ENVIRONMENT")=="github-hosted"
     and e.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization" and e.get("GITHUB_ACTOR")==e.get("GITHUB_TRIGGERING_ACTOR")=="Braoux"
     and e.get("GITHUB_RUN_ATTEMPT")=="1" and e.get("GITHUB_REF")==BRANCH and os.getuid()!=0 and len(sys.argv)==2)
    os.umask(0o077);lab=Path(sys.argv[1]);temp=Path(e["RUNNER_TEMP"]).resolve()
    r.need(lab.resolve()==lab and lab.parent==temp and re.fullmatch(r"tlc-adastra-stock\.[A-Za-z0-9]{8}",lab.name) and lab.is_dir() and not list(lab.iterdir()))
    java=Path(e["JAVA_HOME_21_X64"]).resolve()
    mark("prefetch");d,mods,pins=c.prepare(lab,java);mark("compile");host=c.build(lab,java,d,mods)
    mark("library_index");lib=r.index(d/"libraries",900<<20);print("TLC_ADASTRA_PREFETCH_COMPILE_PASS refs=4",flush=True)
    mark("seed_create");source,nonce,mp=create(lab,d,mods,pins,host,"SEED")
    mark("seed_library_pre");r.need(r.index(source/"libraries",900<<20)==lib)
    mark("seed_native");run(source,nonce,"SEED",java);mark("seed_library_post");r.need(r.index(source/"libraries",900<<20)==lib);mark("seed_mods");r.verified({source/"mods"/n:h for n,h in mp.items()})
    mark("seed_world_index");seed=world_index(source/WORLD);mark("seed_world_snapshot");full=r.index(source/WORLD,256<<20)
    mark("seed_receipt");receipt=(source/".tlc-adastra-identity").read_bytes()
    r.need(re.fullmatch(rb"TLC_ADASTRA_IDENTITY_V1\n[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\n",receipt)
      and b"00000000-0000-0000-0000-000000000000" not in receipt)
    mark("seed_attempt");r.need((source/".tlc-adastra-attempt").read_bytes()==f"TLC_ADASTRA_ATTEMPT_V1\n{nonce}\n".encode())
    mark("cold_create");cold,cn,cp=create(lab,d,mods,pins,host,"COLD",source,receipt);mark("cold_clone_verify");r.need(world_index(cold/WORLD)==seed)
    mark("cold_library_pre");r.need(r.index(cold/"libraries",900<<20)==lib);mark("cold_native");run(cold,cn,"COLD",java)
    mark("cold_world_post");r.need(world_index(cold/WORLD))
    mark("cold_library_post");r.need(r.index(cold/"libraries",900<<20)==lib)
    mark("source_world_recheck");r.need(r.index(source/WORLD,256<<20)==full)
    mark("cold_receipt");r.need((cold/".tlc-adastra-expected").read_bytes()==receipt and not (cold/".tlc-adastra-identity").exists())
    mark("cold_attempt");r.need((cold/".tlc-adastra-attempt").read_bytes()==f"TLC_ADASTRA_ATTEMPT_V1\n{cn}\n".encode())
    mark("cold_mods");r.verified({cold/"mods"/n:h for n,h in cp.items()});mark("source_mods");r.verified({source/"mods"/n:h for n,h in mp.items()})
    mark("stock_export");out=temp/"adastra-stock-verified";out.mkdir(mode=0o700)
    expected_uuid=uuid.UUID(receipt.decode("ascii").splitlines()[1])
    candidate=out/"adastra-stock-seed-not-playable.tar.gz"
    manifest=export_gate.export(source/WORLD,candidate,expected_uuid,e["GITHUB_RUN_ID"],e["PIN"],"12a4baa317f9cc9039dbf1ed2bb2bbceea14a3f63957d757cbcd2a5c055660f0")
    r.need(r.index(source/WORLD,256<<20)==full)
    aggregate={"schema":1,"kind":"checked stock synthetic seed, not player release","archive_sha256":r.sha(candidate),"archive_bytes":candidate.stat().st_size,"files":len(manifest["files"]),"seed_and_cold_native":True,"same_uuid":True,"source_unchanged":True,"players":0,"launch":False,"gameplay":False,"qa_host_absent":True,"player_release":False}
    r.exclusive(out/"aggregate-receipt.json",(json.dumps(aggregate,sort_keys=True,indent=2)+"\n").encode())
    print("TLC_ADASTRA_STOCK_EXPORT_PASS archive=1 players=0 launch=0 release=0",flush=True)
    mark("complete");print("TLC_ADASTRA_STOCK_CHECKED seed=1 cold=1 same_uuid=1 source_unchanged=1 players=0 launch=0 release=0",flush=True)
if __name__=="__main__":
    try:main()
    except export_gate.Refusal as f:
        reason=str(f) if re.fullmatch(r"[a-z_]{1,40}",str(f)) else "export_guard"
        print("TLC_ADASTRA_STOCK_NOT_PROVEN stage="+stage+" mode="+run_mode+" reason="+reason,file=sys.stderr);raise SystemExit(2)
    except Refusal as f:
        print("TLC_ADASTRA_STOCK_NOT_PROVEN stage="+stage+" mode="+run_mode+" reason="+f.reason,file=sys.stderr);raise SystemExit(2)
    except Exception:
        print("TLC_ADASTRA_STOCK_NOT_PROVEN stage="+stage+" mode="+run_mode,file=sys.stderr);raise SystemExit(2)

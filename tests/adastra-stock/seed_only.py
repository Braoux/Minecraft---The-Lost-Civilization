#!/usr/bin/env python3
"""Exact one-shot dedicated stock Ad Astra seed + independent cold restart, no gameplay."""
from pathlib import Path
import hashlib,json,os,re,resource,secrets,shutil,signal,subprocess,sys,time
import compile_only as c
r=c.r
WORLD="tlc-adastra-stock-station"
BRANCH="refs/heads/ci/264-adastra-stock-cold-wait-once-20261223"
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
REFUSAL=re.compile(r"TLC_ADASTRA_STOCK_REFUSED stage=(host_guard|tick_guard|chunk_wait|seed_park|cold_read|idle|early_stop|cold_boards|cold_entity_wait|cold_park|seed_walk|walk_readback|seed_signs|sign_readback|seed_spawn|spawn_readback|idle_park) gate=(host_guard|scope|existing_rocket|registry_pad|floor_chunk|clearance|signal|pad_layout|pad_pose|registry_rocket|rocket_type|entity_add|park_initial|registry_fuel|tank_initial|tank_simulation|tank_fill|pad_readback|rocket_count|park_other_entity|rocket_identity|rocket_launch_or_passenger|rocket_position|rocket_motion|tank_shape|tank_amount|tank_resource)")
def parse(raw,rc,mode):
    if len(raw)>8<<20 or rc!=0:return False,"exit",[]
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
    cmd=["timeout","--kill-after=10s","210s","sudo","-n","unshare","--net","--pid","--fork","--kill-child","--mount-proc",
       "/bin/bash","-c",NS,"isolated-stock",str(os.getuid()),str(os.getgid()),str(root/"home"),str(java),str(root),nonce,mode]
    log=root/"runtime-private.log";deadline=time.monotonic()+225;aborted=False
    with log.open("xb") as out:
        p=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True,start_new_session=True,preexec_fn=cap)
        try:
            while p.poll() is None:
                if log.stat().st_size>8<<20 or time.monotonic()>=deadline:aborted=True;break
                # Bounded sampled live aggregate, not a filesystem hard quota.
                # Any traversal/race/error fails closed and clears the owned group.
                world=root/WORLD
                if world.exists() or world.is_symlink():r.files(world,256<<20)
                time.sleep(.5)
            if not aborted:r.need(not group_live(p.pid))
        finally:r.need(clear_group(p))
    with log.open("rb") as f:raw=f.read((8<<20)+1)
    ok,reason,marks=parse(raw,p.returncode,mode);r.need(not aborted)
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
        ix=world_index(world);dest=root/WORLD;dest.mkdir()
        for n in ix:
            p=dest/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(world/n,p)
        r.need(world_index(dest)==ix);r.exclusive(root/".tlc-adastra-expected",receipt)
    else:r.need(source is None and receipt is None and not (root/WORLD).exists())
    return root,nonce,allpins
def world_index(world):
    i=r.index(world,256<<20)
    r.need("level.dat" in i and any(n.startswith("entities/") and n.endswith(".mca") for n in i)
       and not any(set(n.split("/"))&{"playerdata","advancements","stats"} for n in i))
    i.pop("session.lock",None);return i
def main():
    e=os.environ;r.need(e.get("TLC_ADASTRA_STOCK_ARMED")=="yes" and e.get("GITHUB_ACTIONS")=="true" and e.get("RUNNER_ENVIRONMENT")=="github-hosted"
     and e.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization" and e.get("GITHUB_ACTOR")==e.get("GITHUB_TRIGGERING_ACTOR")=="Braoux"
     and e.get("GITHUB_RUN_ATTEMPT")=="1" and e.get("GITHUB_REF")==BRANCH and os.getuid()!=0 and len(sys.argv)==2)
    os.umask(0o077);lab=Path(sys.argv[1]);temp=Path(e["RUNNER_TEMP"]).resolve()
    r.need(lab.resolve()==lab and lab.parent==temp and re.fullmatch(r"tlc-adastra-stock\.[A-Za-z0-9]{8}",lab.name) and lab.is_dir() and not list(lab.iterdir()))
    java=Path(e["JAVA_HOME_21_X64"]).resolve()
    d,mods,pins=c.prepare(lab,java);host=c.build(lab,java,d,mods)
    lib=r.index(d/"libraries",900<<20);print("TLC_ADASTRA_PREFETCH_COMPILE_PASS refs=4",flush=True)
    source,nonce,mp=create(lab,d,mods,pins,host,"SEED")
    r.need(r.index(source/"libraries",900<<20)==lib)
    run(source,nonce,"SEED",java);r.need(r.index(source/"libraries",900<<20)==lib);r.verified({source/"mods"/n:h for n,h in mp.items()})
    seed=world_index(source/WORLD);full=r.index(source/WORLD,256<<20)
    receipt=(source/".tlc-adastra-identity").read_bytes()
    r.need(re.fullmatch(rb"TLC_ADASTRA_IDENTITY_V1\n[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\n",receipt)
      and b"00000000-0000-0000-0000-000000000000" not in receipt)
    r.need((source/".tlc-adastra-attempt").read_bytes()==f"TLC_ADASTRA_ATTEMPT_V1\n{nonce}\n".encode())
    cold,cn,cp=create(lab,d,mods,pins,host,"COLD",source,receipt);r.need(world_index(cold/WORLD)==seed)
    r.need(r.index(cold/"libraries",900<<20)==lib);run(cold,cn,"COLD",java)
    r.need(world_index(cold/WORLD) and r.index(cold/"libraries",900<<20)==lib and r.index(source/WORLD,256<<20)==full)
    r.need((cold/".tlc-adastra-expected").read_bytes()==receipt and not (cold/".tlc-adastra-identity").exists())
    r.need((cold/".tlc-adastra-attempt").read_bytes()==f"TLC_ADASTRA_ATTEMPT_V1\n{cn}\n".encode())
    r.verified({cold/"mods"/n:h for n,h in cp.items()});r.verified({source/"mods"/n:h for n,h in mp.items()})
    print("TLC_ADASTRA_STOCK_CHECKED seed=1 cold=1 same_uuid=1 source_unchanged=1 players=0 launch=0 release=0",flush=True)
if __name__=="__main__":
    try:main()
    except Exception:
        print("TLC_ADASTRA_STOCK_NOT_PROVEN",file=sys.stderr);raise SystemExit(2)

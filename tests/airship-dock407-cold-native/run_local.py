"""Cold relock on a copy of the exact native airship fixture. No player data."""
import argparse, hashlib, json, os, re, shutil, signal, stat, subprocess, tempfile, time, types
from pathlib import Path
HERE=Path(__file__).resolve().parent
TESTS=HERE.parent
WORLD="tlc-crew-airship-dock-cold-407"
V2_SHA="c1ea598c0d123db954f668b5aa0d6f47f637f601dfd41bb82da9dd749cb5120c"
REFUSED=re.compile(rb"TLC_CREWAIR_REFUSED stage=([a-z0-9_]{1,60}) phase=(?:1[01]|[0-9])(?=\s|$)")

def need(ok):
    if not ok:raise ValueError("cold guard")
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def load_v2():
    p=TESTS/"airship-dock407-native/run_local.py"
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=262144)
    raw=p.read_bytes();need(len(raw)<=262144 and hashlib.sha256(raw).hexdigest()==V2_SHA)
    m=types.ModuleType("airdock_v2");m.__file__=str(p);exec(compile(raw,str(p),"exec"),m.__dict__)
    m.HERE=HERE;m.WORLD=WORLD
    return m

def inventory(world):
    need(world.is_dir() and not world.is_symlink() and world.resolve()==world)
    result={};total=0
    for base,dirs,names in os.walk(world,followlinks=False):
        for d in dirs:need(not (Path(base)/d).is_symlink())
        for n in names:
            p=Path(base)/n;rel=p.relative_to(world).as_posix()
            st=p.lstat();need(stat.S_ISREG(st.st_mode) and not p.is_symlink() and st.st_nlink==1)
            if rel=="session.lock":continue
            total+=st.st_size;need(total<=512*1024*1024 and len(result)<100000)
            result[rel]=(st.st_size,sha(p))
    need("level.dat" in result and result["level.dat"][0]>0);return result

def run(root,nonce,mode,jdk,common,cleanup,v2):
    namespace=common.namespace_id();common.namespace_guard(namespace);port=common.choose_port()
    props={"server-ip":"127.0.0.1","server-port":str(port),"level-name":WORLD,"level-seed":"4071202026",
        "level-type":"minecraft:flat","generate-structures":"false","online-mode":"true","white-list":"true",
        "enforce-whitelist":"true","enforce-secure-profile":"true","enable-rcon":"false","enable-query":"false",
        "enable-status":"false","max-players":"4","view-distance":"5","simulation-distance":"5",
        "spawn-protection":"0","allow-nether":"false","spawn-animals":"false","spawn-monsters":"false","spawn-npcs":"false"}
    (root/"server.properties").write_text("".join(f"{k}={v}\n" for k,v in props.items()),encoding="ascii")
    env,jvm=common.java_env(root,jdk);log=root/f"private-{mode}.log"
    final_marker=f"TLC_CREWAIR_PASS mode={mode}".encode()
    if mode=="seed":
        markers=(*v2.MARKERS[:4],b"TLC_AIRDOCK_COLD_SEED_PASS locked=1 body=1 safe_buoyancy=1 actors=0",
                 b"TLC_CREWAIR_FORCED_RELEASED remaining=0",final_marker)
    else:
        markers=(b"TLC_AIRDOCK_CONFIG_STOCK angle=20 distance=0.5 strength=1000",
                 b"TLC_AIRDOCK_COLD_HOLD_PASS ticks=40 same_body=1 handle_valid=1",
                 b"TLC_AIRDOCK_RELEASE_PASS handle_invalid=1 reciprocal=0",
                 b"TLC_AIRDOCK_COLD_PROOF_PASS same_body=1 relocked=1 safe_release=1 hover_after=1 cells=692 actors=0 pilot=0",
                 b"TLC_CREWAIR_FORCED_RELEASED remaining=0",final_marker)
    with log.open("xb") as out:
        p=subprocess.Popen([str(jdk/"bin/java"),*jvm,"-Djava.net.preferIPv4Stack=true","-Xms1G","-Xmx3G",
                            "-Dtlc.crewair.dock.cold.qa.armed=true",f"-Dtlc.crewair.dock.cold.qa.mode={mode}",
                            f"-Dtlc.crewair.dock.cold.qa.nonce={nonce}",f"-Dtlc.crewair.dock.cold.qa.root={root}",
                            "@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt","nogui"],
                           cwd=root,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,env=env)
        try:
            deadline=time.monotonic()+250
            while time.monotonic()<deadline and p.poll() is None:
                need(log.stat().st_size<=v2.MAX_LOG);raw=log.read_bytes()
                if b"TLC_CREWAIR_REFUSED" in raw:
                    m=REFUSED.search(raw)
                    if m:print(m.group().decode("ascii"),flush=True)
                    raise ValueError("native refused")
                if final_marker in raw:
                    need(all(raw.count(m)==1 for m in markers))
                    order=[raw.index(m) for m in markers]
                    if mode=="seed":
                        hover=list(v2.HOVER.finditer(raw));lock=list(v2.LOCK.finditer(raw));hold=list(v2.HOLD.finditer(raw))
                        need(len(hover)==len(lock)==len(hold)==1)
                        need(0<=float(hover[0][1])<=2 and float(hover[0][2])>=2
                             and 0<=float(lock[0][1])<=.5 and float(lock[0][2])>=2
                             and 0<=float(hold[0][1])<=.97 and 0<float(hold[0][2])<=.97
                             and 0<=float(hold[0][3])<=.20 and float(hold[0][4])>0)
                        order=order[:3]+[hover[0].start(),order[3],lock[0].start(),hold[0].start()]+order[4:]
                    else:
                        matches=list(re.finditer(rb"TLC_AIRDOCK_COLD_RELOCK_PASS same_body=1 reciprocal=1 handle_valid=1 saved_drift=([0-9]+\.[0-9]{6}) basis_delta=([0-9]+\.[0-9]{6})",raw))
                        need(len(matches)==1 and float(matches[0][1])<=.20 and float(matches[0][2])<=.08)
                        order=order[:1]+[matches[0].start()]+order[1:]
                        print("TLC_AIRDOCK_COLD_SAVED_DRIFT "+matches[0][1].decode("ascii")+" basis_delta="+matches[0][2].decode("ascii"),flush=True)
                    need(all(a<b for a,b in zip(order,order[1:])))
                    observed=common.listeners(p.pid);tcp=[x for x in observed if x[0].startswith("tcp")]
                    want4=("tcp",f"0100007F:{port:04X}");want6=("tcp6",f"0000000000000000FFFF00000100007F:{port:04X}")
                    common.namespace_guard(namespace);need(common.namespace_id(p.pid)==namespace and tcp in ([want4],[want6]))
                    p.stdin.write(b"list\n");p.stdin.flush();list_deadline=time.monotonic()+10
                    while time.monotonic()<list_deadline and p.poll() is None:
                        need(log.stat().st_size<=v2.MAX_LOG)
                        if b"There are 0 of a max of 4 players online" in log.read_bytes():break
                        time.sleep(.2)
                    else:raise ValueError("roster")
                    common.namespace_guard(namespace);need(common.namespace_id(p.pid)==namespace
                        and [x for x in common.listeners(p.pid) if x[0].startswith("tcp")]==tcp)
                    p.stdin.write(b"stop\n");p.stdin.flush();need(p.wait(timeout=60)==0)
                    final=log.read_bytes();need(len(final)<=v2.MAX_LOG and b"Stopping server" in final
                        and (b"All dimensions are saved" in final or b"All chunks are saved" in final)
                        and b"TLC_CREWAIR_REFUSED" not in final)
                    need(json.loads((root/"whitelist.json").read_text())==[] and json.loads((root/"ops.json").read_text())==[])
                    for part in ("playerdata","stats","advancements"):
                        d=root/WORLD/part;need(not d.exists() or not any(d.iterdir()))
                    need(cleanup.persisted_forced_empty(root/WORLD/"data/chunks.dat"))
                    common.namespace_guard(namespace)
                    for m in markers:print(m.decode("ascii"),flush=True)
                    print(f"TLC_AIRDOCK_COLD_LOCAL_STOP mode={mode} isolated_network=1 persisted_forced_empty=1 actors=0",flush=True);return
                time.sleep(.25)
            raise ValueError("timeout or exit")
        finally:
            if p.poll() is None:
                try:
                    if p.stdin:p.stdin.write(b"stop\n");p.stdin.flush()
                    p.wait(timeout=20)
                except (OSError,subprocess.TimeoutExpired):
                    if p.poll() is None:
                        os.killpg(p.pid,signal.SIGTERM)
                        try:p.wait(timeout=10)
                        except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
            if p.stdin:p.stdin.close()

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--runtime",required=True,type=Path)
    parser.add_argument("--java-home",required=True,type=Path);parser.add_argument("--accept-eula",action="store_true",required=True)
    args=parser.parse_args();need(os.name=="posix" and args.accept_eula);v2=load_v2()
    common=v2.exact_module(TESTS/"crew-checkpoint-native/run_local.py",v2.COMMON_SHA,"tlc_isolated_core")
    cleanup=v2.exact_module(TESTS/"ground-motion-e-native/parse_result.py",v2.CLEANUP_SHA,"tlc_forced_cleanup")
    common.enable_isolated_loopback()
    source=args.runtime.resolve();jdk=args.java_home.resolve();need((jdk/"bin/java").is_file() and (jdk/"bin/javac").is_file())
    manifest_path=TESTS/"crew-checkpoint-native/inputs.json";need(sha(manifest_path)==v2.INPUT_SHA)
    data=json.loads(manifest_path.read_text());manifest={e["path"]:e for e in data["files"]}
    need(data["schema"]==1 and len(manifest)==105 and len(data["files"])==105)
    actual=common.files(source);need(set(actual)==set(manifest) and all(p.stat().st_size==manifest[n]["bytes"] and sha(p)==manifest[n]["sha256"] for n,p in actual.items()))
    base=Path(tempfile.mkdtemp(prefix="tlc-airdock407-cold-")).resolve();success=False
    try:
        mod=v2.compile_proof(source,base,jdk,common)
        a,nonce=v2.prepare(base,source,manifest,mod,common);run(a,nonce,"seed",jdk,common,cleanup,v2)
        original=inventory(a/WORLD);marker=a/".body";need(marker.is_file() and not marker.is_symlink() and 0<marker.stat().st_size<512)
        mark=marker.read_bytes()
        b,bnonce=v2.prepare(base,source,manifest,mod,common)
        (b/".tlc-seal").write_text("TLC_CREW_AIRSHIP cold "+bnonce+"\n",encoding="ascii")
        (b/".body").write_bytes(mark)
        need(not (b/WORLD).exists());shutil.copytree(a/WORLD,b/WORLD,ignore=lambda d,n: ["session.lock"] if Path(d)==a/WORLD and "session.lock" in n else [])
        need(inventory(b/WORLD)==original and (b/".body").read_bytes()==mark)
        run(b,bnonce,"cold",jdk,common,cleanup,v2)
        need(inventory(a/WORLD)==original and marker.read_bytes()==mark
             and all(p.stat().st_size==manifest[n]["bytes"] and sha(p)==manifest[n]["sha256"] for n,p in actual.items()))
        success=True;print("TLC_AIRDOCK_COLD_LOCAL_PASS seed_copy_cold=1 original_unchanged=1 same_body=1 relock=1 release=1 actors=0")
    finally:
        if success:shutil.rmtree(base)
        else:print("TLC_AIRDOCK_COLD_LOCAL_DIAGNOSTIC retained=1",flush=True)

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,KeyError):print("TLC_AIRDOCK_COLD_LOCAL_REFUSED",flush=True);raise SystemExit(2)

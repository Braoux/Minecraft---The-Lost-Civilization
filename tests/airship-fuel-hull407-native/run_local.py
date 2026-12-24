"""Bounded native coal-driven habitable hull measurement, not game/player release."""
import argparse,hashlib,json,math,os,re,shutil,signal,subprocess,tempfile,time,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
TESTS=HERE.parent
WORLD="tlc-crew-airship-fuel-hull-407"
V2_SHA="c1ea598c0d123db954f668b5aa0d6f47f637f601dfd41bb82da9dd749cb5120c"
FIXED=(
 b"TLC_AIRFUEL_GEOMETRY phase=source hull=710 connected=1 cabin_ports=2 native_shape=1 actors=0 player=0",
 b"TLC_AIRPILOT_ASSEMBLED cells=710 parent=1 roof=5 pilot_delta=6 clear_center_aisle=1 actors=0",
 b"TLC_AIRFUEL_GEOMETRY phase=mapped hull=710 connected=1 cabin_ports=2 native_shape=1 actors=0 player=0",
 b"TLC_AIRFUEL_INSERT coal=2 mapped=1 native_handler=1 actors=0",
 b"TLC_AIRPILOT_LINKS_IDLE_PASS cabin_levers=2 receiver_zero=2 torch_lit=2 clutch_stop=2",
 b"TLC_AIRPILOT_HOVER_PASS ticks=100 actors=0",
 b"TLC_AIRPILOT_STOP_PASS stage=straight signals_zero=2 clutch_stop=2",
 b"TLC_AIRFUEL_STOPPED stable=40 same_body=1 actors=0 player=0",
 b"TLC_CREWAIR_FORCED_RELEASED remaining=0",b"TLC_CREWAIR_PASS mode=seed",
)
NUM=rb"(-?[0-9]{1,6}\.[0-9]{4})"
FIELDS=(b"step",b"cumulative",b"mean",b"native_speed",b"alignment",b"up",b"angular",b"altitude",b"airflow_left",b"airflow_right",b"scale_left",b"scale_right",b"thrust_left",b"thrust_right",b"rpm_left",b"rpm_right")
WINDOW=re.compile(rb"TLC_AIRFUEL_WINDOW ticks=(80|160)"+b"".join(b" "+n+b"="+NUM for n in FIELDS))
RESULT=re.compile(rb"TLC_AIRFUEL_MEASURED ticks=160 windows=2 forward="+NUM+rb" mean="+NUM+rb" late_a="+NUM+rb" late_b="+NUM+rb" native_speed="+NUM+rb" target=6.0 actors=0 player=0")
BURN=rb"([1-9][0-9]{0,3})"
WARM=re.compile(rb"TLC_AIRFUEL_WARM engines=2 rpm=-32 gear=256 capacity=2048 load=0 burn_left="+BURN+rb" burn_right="+BURN)
DRIVE=re.compile(rb"TLC_AIRFUEL_DRIVE engines=2 prop_rpm=256 capacity=2048 load=1024 burn_left="+BURN+rb" burn_right="+BURN)
STOP=re.compile(rb"TLC_AIRFUEL_STOP engines=2 prop_rpm=0 capacity=2048 load=0 burn_left="+BURN+rb" burn_right="+BURN+rb" coal_inserted=2 coal_remaining=0")
REFUSED=re.compile(rb"TLC_CREWAIR_REFUSED stage=([a-z0-9_]{1,60}) phase=(?:1[01]|[0-9])(?=\s|$)")

def need(ok):
    if not ok:raise ValueError("cruise proof guard")
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def load_v2():
    p=TESTS/"airship-dock407-native/run_local.py";need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=262144)
    raw=p.read_bytes();need(len(raw)<=262144 and hashlib.sha256(raw).hexdigest()==V2_SHA)
    m=types.ModuleType("airdock_v2");m.__file__=str(p);exec(compile(raw,str(p),"exec"),m.__dict__)
    m.HERE=HERE;m.WORLD=WORLD;return m

def parse(raw):
    need(type(raw) is bytes and len(raw)<=16<<20)
    lines=raw.splitlines()
    counts={b"TLC_AIRFUEL_WINDOW":2,b"TLC_AIRFUEL_MEASURED":1,b"TLC_AIRFUEL_STOPPED":1,
      b"TLC_AIRPILOT_ASSEMBLED":1,b"TLC_AIRPILOT_LINKS_IDLE_PASS":1,b"TLC_AIRPILOT_HOVER_PASS":1,
      b"TLC_AIRPILOT_STOP_PASS":1,b"TLC_CREWAIR_FORCED_RELEASED":1,b"TLC_CREWAIR_PASS":1,
      b"TLC_CREWAIR_REFUSED":0,b"TLC_AIRPILOT_FAILURE_DIAG":0,b"TLC_AIRPILOT_STRAIGHT_PASS":0,
      b"TLC_AIRPILOT_TURN_PASS":0,b"TLC_AIRPILOT_RESULT":0,b"TLC_AIRPILOT_PULSE_PASS":0,
      b"TLC_AIRPILOT_PRECISION_RESULT":0,b"TLC_AIRBOARD_":0,b"TLC_AIRREADY_":0}
    need(all(raw.count(k)==v for k,v in counts.items()))
    need(sum(line.startswith(b"TLC_AIRFUEL_") for line in lines)==10 and all(lines.count(m)==1 for m in FIXED))
    fuel=[]
    for pat in (WARM,DRIVE,STOP):
        match=[pat.fullmatch(line) for line in lines if pat.fullmatch(line)]
        need(len(match)==1);fuel.append(match[0])
    for a,b,c in zip(*(map(int,m.groups()) for m in fuel)):need(1<=c<b<a<=1600)
    rows=[WINDOW.fullmatch(line) for line in lines if line.startswith(b"TLC_AIRFUEL_WINDOW")]
    result=[RESULT.fullmatch(line) for line in lines if line.startswith(b"TLC_AIRFUEL_MEASURED")]
    need(len(rows)==2 and all(rows) and len(result)==1 and result[0] is not None)
    prev=0.;means=[];native=[]
    for i,r in enumerate(rows,1):
        step,total,mean,speed,alignment,up,angular,alt,airl,airr,sl,sr,tl,tr,rl,rr=map(float,r.groups()[1:])
        need(int(r[1])==80*i and all(map(math.isfinite,(step,total,mean,speed,alignment,up,angular,alt,airl,airr,sl,sr,tl,tr,rl,rr))))
        need(0<step<=48 and 0<total<=240 and 0<mean<=12 and 0<=speed<=12 and .90<=alignment<=1.0001 and .94<=up<=1.0001 and 0<=angular<=.3 and abs(alt)<=3)
        need(abs(total-prev-step)<=.0002 and abs(mean-step/4)<=.0001)
        need(25.59<=abs(airl)<=25.61 and 25.59<=abs(airr)<=25.61 and 0<=sl<=1 and 0<=sr<=1 and tl>.01 and tr>.01 and 255.99<=rl<=256.01 and 255.99<=rr<=256.01)
        prev=total;means.append(mean);native.append(speed)
    total,mean,late_a,late_b,speed=map(float,result[0].groups())
    need(abs(total-prev)<=.0001 and abs(mean-total/8)<=.0001 and [late_a,late_b]==means[-2:] and speed==native[-1])
    ordered=[*FIXED[:4],fuel[0].group(),*FIXED[4:6],*[r.group() for r in rows],result[0].group(),fuel[1].group(),fuel[2].group(),*FIXED[6:]]
    order=[lines.index(x) for x in ordered];need(all(a<b for a,b in zip(order,order[1:])))
    # Conservative finite-window classification, not true terminal velocity.
    # Margins avoid crediting the 4-decimal rounding interval below exact 6.
    sustained=late_a>=6.0001 and late_b>=6.0001 and speed>=6.0001
    plateau=abs(late_b-late_a)<=.2998 and abs(speed-late_b)<=.2998
    verdict=b"TLC_AIRFUEL_CLASSIFICATION short_translation=1 target6_qualified=0 actual_terminal_claim=0"
    return [*ordered,verdict]

def run(root,nonce,jdk,common,cleanup,v2):
    namespace=common.namespace_id();common.namespace_guard(namespace);port=common.choose_port()
    props={"server-ip":"127.0.0.1","server-port":str(port),"level-name":WORLD,"level-seed":"4071202026",
        "level-type":"minecraft:flat","generate-structures":"false","online-mode":"true","white-list":"true",
        "enforce-whitelist":"true","enforce-secure-profile":"true","enable-rcon":"false","enable-query":"false",
        "enable-status":"false","max-players":"4","view-distance":"5","simulation-distance":"5",
        "spawn-protection":"0","allow-nether":"false","spawn-animals":"false","spawn-monsters":"false","spawn-npcs":"false"}
    (root/"server.properties").write_text("".join(f"{k}={v}\n" for k,v in props.items()),encoding="ascii")
    env,jvm=common.java_env(root,jdk);log=root/"private-native.log";final_marker=FIXED[-1]
    with log.open("xb") as out:
        p=subprocess.Popen([str(jdk/"bin/java"),*jvm,"-Djava.net.preferIPv4Stack=true","-Xms1G","-Xmx3G",
                            "-Dtlc.crewair.fuelhull.qa.armed=true","-Dtlc.crewair.fuelhull.qa.mode=seed",
                            f"-Dtlc.crewair.fuelhull.qa.nonce={nonce}",f"-Dtlc.crewair.fuelhull.qa.root={root}",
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
                    metrics=parse(raw);observed=common.listeners(p.pid);tcp=[x for x in observed if x[0].startswith("tcp")]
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
                        and (b"All dimensions are saved" in final or b"All chunks are saved" in final) and b"TLC_CREWAIR_REFUSED" not in final)
                    need(metrics==(parse(final)))
                    need(json.loads((root/"whitelist.json").read_text())==[] and json.loads((root/"ops.json").read_text())==[])
                    for part in ("playerdata","stats","advancements"):
                        d=root/WORLD/part;need(not d.exists() or not any(d.iterdir()))
                    need(cleanup.persisted_forced_empty(root/WORLD/"data/chunks.dat"));common.namespace_guard(namespace)
                    for m in metrics:print(m.decode("ascii"),flush=True)
                    print("TLC_AIRFUEL_LOCAL_CLEAN_STOP isolated_network=1 persisted_forced_empty=1 actors=0",flush=True);return metrics
                time.sleep(.25)
            print("TLC_AIRFUEL_LOCAL_REFUSED stage=timeout_or_exit",flush=True);raise ValueError("timeout or exit")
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
    common.enable_isolated_loopback();source=args.runtime.resolve();jdk=args.java_home.resolve()
    need((jdk/"bin/java").is_file() and (jdk/"bin/javac").is_file())
    manifest_path=TESTS/"crew-checkpoint-native/inputs.json";need(sha(manifest_path)==v2.INPUT_SHA)
    data=json.loads(manifest_path.read_text());manifest={e["path"]:e for e in data["files"]}
    need(data["schema"]==1 and len(manifest)==105 and len(data["files"])==105)
    actual=common.files(source);need(set(actual)==set(manifest) and all(p.stat().st_size==manifest[n]["bytes"] and sha(p)==manifest[n]["sha256"] for n,p in actual.items()))
    base=Path(tempfile.mkdtemp(prefix="tlc-airfuel407-native-")).resolve();success=False
    try:
        mod=v2.compile_proof(source,base,jdk,common);root,nonce=v2.prepare(base,source,manifest,mod,common);run(root,nonce,jdk,common,cleanup,v2)
        need(all(p.stat().st_size==manifest[n]["bytes"] and sha(p)==manifest[n]["sha256"] for n,p in actual.items()))
        success=True;print("TLC_AIRFUEL_LOCAL_MEASUREMENT_PASS source_unchanged=1 same_hull=710 rpm=256 player_proof=0 touchdown=0",flush=True)
    finally:
        if success:shutil.rmtree(base)
        else:print("TLC_AIRFUEL_LOCAL_DIAGNOSTIC retained=1",flush=True)

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,KeyError):print("TLC_AIRFUEL_LOCAL_PROOF_REFUSED",flush=True);raise SystemExit(2)

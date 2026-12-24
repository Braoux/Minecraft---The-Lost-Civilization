"""Staged four-small-propulsion native measurement, no actor/release."""
import argparse,hashlib,json,math,os,re,shutil,signal,subprocess,tempfile,time,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
TESTS=HERE.parent
WORLD="tlc-crew-airship-boost-407"
V2_SHA="c1ea598c0d123db954f668b5aa0d6f47f637f601dfd41bb82da9dd749cb5120c"
FIXED=(
 b"TLC_AIRBOOST_GEOMETRY phase=source hull=724 clear_center=1 controls=5 workstations=4 rotors=4 actors=0 player=0",
 b"TLC_AIRBOOST_ASSEMBLED cells=724 parent=1 roof=5 controls=3 motors=4 actors=0",
 b"TLC_AIRBOOST_GEOMETRY phase=mapped hull=724 clear_center=1 controls=5 workstations=4 rotors=4 actors=0 player=0",
 b"TLC_AIRBOOST_LINKS_IDLE_PASS transmitters=3 receiver_zero=4 torch_lit=4 clutch_stop=4",
 b"TLC_AIRPILOT_HOVER_PASS ticks=100 actors=0",
 b"TLC_AIRBOOST_ENGAGE stable_inner=1 independent_channel=1 same_body=1 actors=0",
 b"TLC_AIRBOOST_CUT_PASS inner_active=2 outer_inactive=2 ticks=80 actors=0",
 b"TLC_AIRBOOST_STOPPED stable=40 same_body=1 rotors_inactive=4 signals_zero=3 actors=0 player=0",
 b"TLC_CREWAIR_FORCED_RELEASED remaining=0",b"TLC_CREWAIR_PASS mode=seed",
)
NUM=rb"-?[0-9]{1,6}\.[0-9]{4}"
FIELDS=(b"step",b"cumulative",b"mean",b"native_speed",b"alignment",b"up",b"angular",b"altitude")
VECTOR_FIELDS=(b"airflow",b"scale",b"thrust",b"rpm")
VECTOR=rb"("+NUM+rb"(?:,"+NUM+rb"){3})"
WINDOW=re.compile(rb"TLC_AIRBOOST_WINDOW band=(inner|boost) ticks=(80|160|240|320|400|480)"+b"".join(b" "+n+b"=("+NUM+b")" for n in FIELDS)+b"".join(b" "+n+b"="+VECTOR for n in VECTOR_FIELDS))
RESULT=re.compile(rb"TLC_AIRBOOST_MEASURED ticks=480 windows=6 forward=("+NUM+rb") base_forward=("+NUM+rb") boost_forward=("+NUM+rb") inner_late_a=("+NUM+rb") inner_late_b=("+NUM+rb") boost_late_a=("+NUM+rb") boost_late_b=("+NUM+rb") native_speed=("+NUM+rb") target=6.0 actors=0 player=0")
STOP_OBS=re.compile(rb"TLC_AIRBOOST_STOP_OBS ticks=([0-9]{2,3}) horizontal_speed=("+NUM+rb") vertical_speed=("+NUM+rb") angular=("+NUM+rb") up=("+NUM+rb") rpm="+VECTOR+rb" raw="+VECTOR+rb" force="+VECTOR+rb" stable=([0-9]{1,3})")
REFUSED=re.compile(rb"TLC_CREWAIR_REFUSED stage=([a-z0-9_]{1,60}) phase=(?:1[012]|[0-9])(?=\s|$)")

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
    counts={b"TLC_AIRBOOST_WINDOW":6,b"TLC_AIRBOOST_MEASURED":1,b"TLC_AIRBOOST_STOPPED":1,b"TLC_AIRBOOST_GEOMETRY":2,
      b"TLC_AIRBOOST_ASSEMBLED":1,b"TLC_AIRBOOST_LINKS_IDLE_PASS":1,b"TLC_AIRBOOST_ENGAGE":1,b"TLC_AIRBOOST_CUT_PASS":1,
      b"TLC_AIRPILOT_HOVER_PASS":1,b"TLC_CREWAIR_FORCED_RELEASED":1,b"TLC_CREWAIR_PASS":1,
      b"TLC_CREWAIR_REFUSED":0,b"TLC_AIRPILOT_FAILURE_DIAG":0,b"TLC_AIRPILOT_STRAIGHT_PASS":0,
      b"TLC_AIRPILOT_TURN_PASS":0,b"TLC_AIRPILOT_RESULT":0,b"TLC_AIRPILOT_PULSE_PASS":0,b"TLC_AIRPILOT_STOP_PASS":0,
      b"TLC_AIRPILOT_PRECISION_RESULT":0,b"TLC_AIRBOARD_":0,b"TLC_AIRREADY_":0,b"TLC_AIRCRUISE_":0,
      b"TLC_AIRBOOST_LINK_DIAG":0,b"TLC_AIRBOOST_DECAY_DIAG":0}
    need(all(raw.count(k)==v for k,v in counts.items()))
    need(all(lines.count(m)==1 for m in FIXED))
    # All markers from this experiment must match one accepted family.
    allowed=tuple(k+b" " for k in counts if k.startswith(b"TLC_AIRBOOST_") and counts[k]>0)+(b"TLC_AIRBOOST_STOP_OBS ",)
    need(all(line.startswith(allowed) for line in lines if line.startswith(b"TLC_AIRBOOST_")))
    rows=[WINDOW.fullmatch(line) for line in lines if line.startswith(b"TLC_AIRBOOST_WINDOW")]
    result=[RESULT.fullmatch(line) for line in lines if line.startswith(b"TLC_AIRBOOST_MEASURED")]
    need(len(rows)==6 and all(rows) and len(result)==1 and result[0] is not None)
    prev=0.;means=[];native=[];cumulative=[]
    for i,r in enumerate(rows,1):
        step,total,mean,speed,alignment,up,angular,alt=map(float,r.groups()[2:10]);vec=[tuple(map(float,x.split(b","))) for x in r.groups()[10:]]
        airflow,scale,thrust,rpm=vec;active=2 if i<=3 else 4
        need(r[1]==(b"inner" if i<=3 else b"boost") and int(r[2])==80*i and all(map(math.isfinite,(step,total,mean,speed,alignment,up,angular,alt,*airflow,*scale,*thrust,*rpm))))
        need(0<step<=48 and 0<total<=240 and 0<mean<=12 and 0<=speed<=12 and .90<=alignment<=1.0001 and .94<=up<=1.0001 and 0<=angular<=.3 and abs(alt)<=3)
        need(abs(total-prev-step)<=.0002 and abs(mean-step/4)<=.0001)
        for k in range(4):
            need(0<=scale[k]<=1)
            if k<active:need(25.59<=abs(airflow[k])<=25.61 and thrust[k]>.01 and 255.99<=abs(rpm[k])<=256.01)
            else:need(abs(airflow[k])<.01 and abs(thrust[k])<.05 and abs(rpm[k])<.01)
        prev=total;means.append(mean);native.append(speed);cumulative.append(total)
    total,base,boost,ia,ib,ba,bb,speed=map(float,result[0].groups())
    need(abs(total-prev)<=.0001 and abs(base-cumulative[2])<=.0001 and abs(boost-(total-base))<=.0002 and [ia,ib]==means[1:3] and [ba,bb]==means[-2:] and speed==native[-1])
    need(abs(ib-ia)<=.3002 and abs(native[2]-ib)<=.3002)
    stop=[STOP_OBS.fullmatch(line) for line in lines if line.startswith(b"TLC_AIRBOOST_STOP_OBS")]
    need(5<=len(stop)<=12 and all(stop) and raw.count(b"TLC_AIRBOOST_STOP_OBS")==len(stop))
    for i,r in enumerate(stop,1):
        tick=int(r[1]);horizontal,vertical,angular,up=map(float,r.groups()[1:5]);rpm,raw_rotor,force=[tuple(map(float,x.split(b","))) for x in r.groups()[5:8]];stable=int(r[9])
        need(tick==20*i and 0<=horizontal<=12 and 0<=angular<=.3 and .94<=up<=1.0001 and stable<=40)
        need(all(abs(v)<.01 for v in rpm) and all(abs(v)<.05 for v in force))
        if tick>=80:need(all(abs(v)<.05 for v in raw_rotor))
        if i==len(stop):need(tick>=100 and horizontal<=.2 and abs(vertical)<=.2 and angular<=.05 and stable>=19)
    need(lines.index(FIXED[6])<lines.index(stop[0].group())<lines.index(stop[-1].group())<lines.index(FIXED[7]))
    ordered=[*FIXED[:5],*[r.group() for r in rows[:3]],FIXED[5],*[r.group() for r in rows[3:]],result[0].group(),FIXED[6],stop[-1].group(),*FIXED[7:]]
    order=[lines.index(x) for x in ordered];need(all(a<b for a,b in zip(order,order[1:])))
    # Late sustained target only, separate from plateau and relative improvement.
    sustained=ba>=6.0001 and bb>=6.0001 and speed>=6.0001
    plateau=abs(bb-ba)<=.2998 and abs(speed-bb)<=.2998
    improved=min(ba,bb)>max(ia,ib)+.1
    verdict=f"TLC_AIRBOOST_CLASSIFICATION target6_late={int(sustained)} plateau_candidate={int(plateau)} late_gain={int(improved)} actual_terminal_claim=0".encode()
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
                            "-Dtlc.crewair.boost.qa.armed=true","-Dtlc.crewair.boost.qa.mode=seed",
                            f"-Dtlc.crewair.boost.qa.nonce={nonce}",f"-Dtlc.crewair.boost.qa.root={root}",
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
                    print("TLC_AIRBOOST_LOCAL_CLEAN_STOP isolated_network=1 persisted_forced_empty=1 actors=0",flush=True);return metrics
                time.sleep(.25)
            print("TLC_AIRBOOST_LOCAL_REFUSED stage=timeout_or_exit",flush=True);raise ValueError("timeout or exit")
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
    base=Path(tempfile.mkdtemp(prefix="tlc-airboost407-native-")).resolve();success=False
    try:
        mod=v2.compile_proof(source,base,jdk,common);root,nonce=v2.prepare(base,source,manifest,mod,common);run(root,nonce,jdk,common,cleanup,v2)
        need(all(p.stat().st_size==manifest[n]["bytes"] and sha(p)==manifest[n]["sha256"] for n,p in actual.items()))
        success=True;print("TLC_AIRBOOST_LOCAL_MEASUREMENT_PASS source_unchanged=1 same_hull=724 rpm=256 player_proof=0 touchdown=0",flush=True)
    finally:
        if success:shutil.rmtree(base)
        else:print("TLC_AIRBOOST_LOCAL_DIAGNOSTIC retained=1",flush=True)

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,KeyError):print("TLC_AIRBOOST_LOCAL_PROOF_REFUSED",flush=True);raise SystemExit(2)

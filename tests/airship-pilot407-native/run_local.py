"""Native stock cockpit differential-thrust test on disposable Core world."""
import argparse,hashlib,json,math,os,re,shutil,signal,stat,subprocess,tempfile,time,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
TESTS=HERE.parent
WORLD="tlc-crew-airship-pilot-407"
V2_SHA="c1ea598c0d123db954f668b5aa0d6f47f637f601dfd41bb82da9dd749cb5120c"
FIXED=(
 b"TLC_AIRPILOT_ASSEMBLED cells=698 parent=1 roof=5 pilot_delta=6 clear_center_aisle=1 actors=0",
 b"TLC_AIRPILOT_LINKS_IDLE_PASS cabin_levers=2 receiver_zero=2 torch_lit=2 clutch_stop=2",
 b"TLC_AIRPILOT_HOVER_PASS ticks=100 actors=0",
 b"TLC_AIRPILOT_STOP_PASS stage=straight signals_zero=2 clutch_stop=2",
 b"TLC_CREWAIR_FORCED_RELEASED remaining=0",
 b"TLC_CREWAIR_PASS mode=seed",
)
STRAIGHT=re.compile(rb"TLC_AIRPILOT_STRAIGHT_PASS forward=([0-9]+\.[0-9]{4}) mean=([0-9]+\.[0-9]{4}) alignment=([0-9]+\.[0-9]{4}) speed_requirement_open=6.0")
TURN=re.compile(rb"TLC_AIRPILOT_TURN_PASS drive=(left|right) yaw=(-?[0-9]+\.[0-9]{4}) active=1 inactive=1")
STOP=re.compile(rb"TLC_AIRPILOT_STOP_PASS stage=(left|right) yaw=(-?[0-9]+\.[0-9]{4}) signals_zero=2 clutch_stop=2")
RESULT=re.compile(rb"TLC_AIRPILOT_RESULT native_panel=1 left_yaw=(-?[0-9]+\.[0-9]{4}) right_yaw=(-?[0-9]+\.[0-9]{4}) stop_between=1 actors=0 pilot=0 speed_requirement_open=6.0")
REFUSED=re.compile(rb"TLC_CREWAIR_REFUSED stage=([a-z0-9_]{1,60}) phase=(?:1[01]|[0-9])(?=\s|$)")

def need(ok):
    if not ok:raise ValueError("pilot guard")
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def load_v2():
    p=TESTS/"airship-dock407-native/run_local.py";need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=262144)
    raw=p.read_bytes();need(len(raw)<=262144 and hashlib.sha256(raw).hexdigest()==V2_SHA)
    m=types.ModuleType("airdock_v2");m.__file__=str(p);exec(compile(raw,str(p),"exec"),m.__dict__)
    m.HERE=HERE;m.WORLD=WORLD;return m
def strict_families(raw,precision):
    # Only exact standalone native marker lines are accepted; malformed duplicates
    # and contradictory mode families are refused even if the valid subset passes.
    lines=raw.splitlines()
    counts={b"TLC_AIRPILOT_ASSEMBLED":1,b"TLC_AIRPILOT_LINKS_IDLE_PASS":1,b"TLC_AIRPILOT_HOVER_PASS":1,
            b"TLC_AIRPILOT_STRAIGHT_PASS":0 if precision else 1,b"TLC_AIRPILOT_TURN_PASS":0 if precision else 2,
            b"TLC_AIRPILOT_STOP_PASS":2 if precision else 3,b"TLC_AIRPILOT_RESULT":0 if precision else 1,
            b"TLC_AIRPILOT_PULSE_PASS":2 if precision else 0,b"TLC_AIRPILOT_PRECISION_RESULT":1 if precision else 0,
            b"TLC_CREWAIR_FORCED_RELEASED":1,b"TLC_CREWAIR_PASS":1,b"TLC_CREWAIR_REFUSED":0,b"TLC_AIRBOARD_GEOMETRY_PASS":0,b"TLC_AIRBOARD_ALIGNMENT":0,b"TLC_AIRBOARD_CLEARANCE_REFUSED":0,b"TLC_AIRBOARD_DEPARTURE_PASS":0,b"TLC_AIRREADY_PASS":0,b"TLC_AIRREADY_BOUND":0}
    need(all(raw.count(k)==v and sum(line.startswith(k+b" ") for line in lines)==v for k,v in counts.items()))
    need(all(lines.count(m)==1 for m in (FIXED if not precision else (FIXED[0],FIXED[1],FIXED[2],FIXED[4],FIXED[5]))))
    return lines

def parse(raw):
    lines=strict_families(raw,False)
    need(all(raw.count(m)==1 for m in FIXED))
    straight=list(STRAIGHT.finditer(raw));turn=list(TURN.finditer(raw));stop=list(STOP.finditer(raw));result=list(RESULT.finditer(raw))
    need(len(straight)==len(result)==1 and len(turn)==len(stop)==2)
    need(all(m.group() in lines for m in (*straight,*turn,*stop,*result)))
    s=straight[0];need(16<=float(s[1])<=32 and 2<=float(s[2])<=4 and .90<=float(s[3])<=1.0001)
    need(turn[0][1]==stop[0][1]==b"left" and turn[1][1]==stop[1][1]==b"right")
    need(-45<=float(turn[0][2])<=-10 and 10<=float(turn[1][2])<=45 and
         -60<=float(stop[0][2])<=-8 and 8<=float(stop[1][2])<=60)
    need(result[0][1]==stop[0][2] and result[0][2]==stop[1][2])
    order=[raw.index(FIXED[0]),raw.index(FIXED[1]),raw.index(FIXED[2]),s.start(),raw.index(FIXED[3]),
           turn[0].start(),stop[0].start(),turn[1].start(),stop[1].start(),result[0].start(),raw.index(FIXED[4]),raw.index(FIXED[5])]
    need(all(a<b for a,b in zip(order,order[1:])))
    return [s.group(),turn[0].group(),stop[0].group(),turn[1].group(),stop[1].group(),result[0].group()]

def parse_precision(raw):
    lines=strict_families(raw,True)
    fixed=(FIXED[0],FIXED[1],FIXED[2],FIXED[4],FIXED[5]);need(all(raw.count(m)==1 for m in fixed))
    pulse=list(re.finditer(rb"TLC_AIRPILOT_PULSE_PASS drive=(left|right) ticks=12 yaw=(-?[0-9]+\.[0-9]{4}) active=1 inactive=1",raw));stop=list(STOP.finditer(raw));result=list(re.finditer(rb"TLC_AIRPILOT_PRECISION_RESULT pulse_ticks=12 left_yaw=(-?[0-9]+\.[0-9]{4}) right_yaw=(-?[0-9]+\.[0-9]{4}) stop_between=1 actors=0 pilot=0",raw))
    need(len(pulse)==len(stop)==2 and len(result)==1 and FIXED[3] not in raw and not STRAIGHT.search(raw) and not TURN.search(raw));need(all(m.group() in lines for m in (*pulse,*stop,*result)))
    need(pulse[0][1]==stop[0][1]==b"left" and pulse[1][1]==stop[1][1]==b"right")
    need(-3<=float(pulse[0][2])<0<float(pulse[1][2])<=3 and -12<=float(stop[0][2])<=-3 and 3<=float(stop[1][2])<=12)
    need(result[0][1]==stop[0][2] and result[0][2]==stop[1][2]);order=[raw.index(m) for m in fixed[:3]]+[pulse[0].start(),stop[0].start(),pulse[1].start(),stop[1].start(),result[0].start(),raw.index(fixed[3]),raw.index(fixed[4])];need(all(a<b for a,b in zip(order,order[1:])))
    return [*fixed,*[m.group() for m in (pulse[0],stop[0],pulse[1],stop[1],result[0])]]

BOARD_GEOMETRY=re.compile(rb"TLC_AIRBOARD_GEOMETRY_PASS phase=(source|mapped|cold) hull=698 static=11 signs=2 controls=4 workstations=4 gap=1 actors=0 player=0")
BOARD_ALIGNMENT=re.compile(rb"TLC_AIRBOARD_ALIGNMENT max_corner_error=([0-9]+\.[0-9]{6})")
BOARD_DEPARTURE=re.compile(rb"TLC_AIRBOARD_DEPARTURE_PASS rise=([0-9]+\.[0-9]{4}) clearance_samples=([0-9]+) static=11 actors=0 player=0")
def parse_boarding(raw):
    lines=raw.splitlines();fixed=(FIXED[0],FIXED[1],FIXED[2],FIXED[4],FIXED[5]);need(all(lines.count(m)==1 for m in fixed))
    counts={b"TLC_AIRBOARD_GEOMETRY_PASS":2,b"TLC_AIRBOARD_ALIGNMENT":1,b"TLC_AIRBOARD_CLEARANCE_REFUSED":0,b"TLC_AIRBOARD_DEPARTURE_PASS":1,b"TLC_AIRPILOT_ASSEMBLED":1,b"TLC_AIRPILOT_LINKS_IDLE_PASS":1,b"TLC_AIRPILOT_HOVER_PASS":1,b"TLC_CREWAIR_FORCED_RELEASED":1,b"TLC_CREWAIR_PASS":1,b"TLC_CREWAIR_REFUSED":0,b"TLC_AIRPILOT_STRAIGHT_PASS":0,b"TLC_AIRPILOT_TURN_PASS":0,b"TLC_AIRPILOT_STOP_PASS":0,b"TLC_AIRPILOT_RESULT":0,b"TLC_AIRPILOT_PULSE_PASS":0,b"TLC_AIRPILOT_PRECISION_RESULT":0,b"TLC_AIRREADY_PASS":0,b"TLC_AIRREADY_BOUND":0}
    need(all(raw.count(k)==v and sum(line.startswith(k+b" ") for line in lines)==v for k,v in counts.items()))
    geometry=list(BOARD_GEOMETRY.finditer(raw));alignment=list(BOARD_ALIGNMENT.finditer(raw));departure=list(BOARD_DEPARTURE.finditer(raw));need(len(geometry)==2 and len(alignment)==len(departure)==1)
    need(all(m.group() in lines for m in (*geometry,*alignment,*departure)));need(0<=float(alignment[0][1])<=.005);need(geometry[0][1]==b"source" and geometry[1][1]==b"mapped")
    need(3<=float(departure[0][1])<=10 and 100<=int(departure[0][2])<=2400)
    order=[geometry[0].start(),raw.index(fixed[0]),alignment[0].start(),geometry[1].start(),raw.index(fixed[1]),raw.index(fixed[2]),departure[0].start(),raw.index(fixed[3]),raw.index(fixed[4])];need(all(a<b for a,b in zip(order,order[1:])))
    return [geometry[0].group(),fixed[0],alignment[0].group(),geometry[1].group(),fixed[1],fixed[2],departure[0].group(),fixed[3],fixed[4]]

READY_BOUND=b"TLC_AIRREADY_BOUND same_uuid=1 same_slot=1 no_reseed=1 actors=0"
READY_PASS=re.compile(rb"TLC_AIRREADY_PASS mode=(seed|cold) body=1 cells=698 quay=11 motors=256 knob=([1-9][0-9]{0,2}) heat_off=2 drives_off=2 roof_off=1 rotors_inactive=2 rules_retained=1 stable=40 actors=0 player=0")
def parse_ready(raw,mode):
    need(mode in ("seed","cold"));seed=mode=="seed";lines=raw.splitlines();final=f"TLC_CREWAIR_PASS mode={mode}".encode()
    counts={b"TLC_AIRBOARD_GEOMETRY_PASS":2 if seed else 1,b"TLC_AIRBOARD_ALIGNMENT":1,b"TLC_AIRBOARD_CLEARANCE_REFUSED":0,b"TLC_AIRBOARD_DEPARTURE_PASS":0,b"TLC_AIRPILOT_ASSEMBLED":1 if seed else 0,b"TLC_AIRPILOT_LINKS_IDLE_PASS":1 if seed else 0,b"TLC_AIRPILOT_HOVER_PASS":0,b"TLC_CREWAIR_FORCED_RELEASED":1,b"TLC_CREWAIR_PASS":1,b"TLC_CREWAIR_REFUSED":0,b"TLC_AIRPILOT_STRAIGHT_PASS":0,b"TLC_AIRPILOT_TURN_PASS":0,b"TLC_AIRPILOT_STOP_PASS":0,b"TLC_AIRPILOT_RESULT":0,b"TLC_AIRPILOT_PULSE_PASS":0,b"TLC_AIRPILOT_PRECISION_RESULT":0,b"TLC_AIRREADY_PASS":1,b"TLC_AIRREADY_BOUND":0 if seed else 1}
    need(all(raw.count(k)==v and sum(line.startswith(k+b" ") for line in lines)==v for k,v in counts.items()))
    g=list(BOARD_GEOMETRY.finditer(raw));a=list(BOARD_ALIGNMENT.finditer(raw));p=list(READY_PASS.finditer(raw));need(len(g)==(2 if seed else 1) and len(a)==len(p)==1)
    need(all(m.group() in lines for m in (*g,*a,*p)));need(0<=float(a[0][1])<=.005 and p[0][1]==mode.encode() and 1<=int(p[0][2])<=500)
    need([m[1] for m in g]==([b"source",b"mapped"] if seed else [b"cold"]))
    metrics=[g[0].group(),FIXED[0],a[0].group(),g[1].group(),FIXED[1]] if seed else [READY_BOUND,a[0].group(),g[0].group()]
    metrics.extend((p[0].group(),FIXED[4],final));need(all(lines.count(m)==1 for m in metrics));order=[raw.index(m) for m in metrics];need(all(x<y for x,y in zip(order,order[1:])))
    return metrics

def receipt_knob(mark,metrics,mode):
    m=re.fullmatch(rb"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12} (0|[1-9][0-9]{0,6}) ([1-9][0-9]{0,2})\n",mark)
    need(m is not None and 0<=int(m[1])<1048576 and 1<=int(m[2])<=500)
    markers=[READY_PASS.fullmatch(line) for line in metrics if line.startswith(b"TLC_AIRREADY_PASS ")];need(len(markers)==1 and markers[0] is not None and markers[0][1]==mode.encode() and markers[0][2]==m[2]);return int(m[2])

def inventory(world):
    # Only a synthetic, closed world prepared by this runner. No symlinks/hardlinks;
    # ignore exclusively root session.lock, never another world or working save.
    need(world.is_dir() and not world.is_symlink() and world.resolve()==world)
    result={};total=0
    for base,dirs,names in os.walk(world,followlinks=False):
        for d in dirs:need(not (Path(base)/d).is_symlink())
        for n in names:
            p=Path(base)/n;rel=p.relative_to(world).as_posix();st=p.lstat();need(stat.S_ISREG(st.st_mode) and not p.is_symlink() and st.st_nlink==1)
            if rel=="session.lock":continue
            total+=st.st_size;need(total<=512*1024*1024 and len(result)<100000)
            result[rel]=(st.st_size,sha(p))
    need("level.dat" in result and result["level.dat"][0]>0);return result

def run(root,nonce,jdk,common,cleanup,v2,precision=False,boarding=False,ready=False,mode="seed"):
    namespace=common.namespace_id();common.namespace_guard(namespace);port=common.choose_port()
    props={"server-ip":"127.0.0.1","server-port":str(port),"level-name":WORLD,"level-seed":"4071202026",
        "level-type":"minecraft:flat","generate-structures":"false","online-mode":"true","white-list":"true",
        "enforce-whitelist":"true","enforce-secure-profile":"true","enable-rcon":"false","enable-query":"false",
        "enable-status":"false","max-players":"4","view-distance":"5","simulation-distance":"5",
        "spawn-protection":"0","allow-nether":"false","spawn-animals":"false","spawn-monsters":"false","spawn-npcs":"false"}
    (root/"server.properties").write_text("".join(f"{k}={v}\n" for k,v in props.items()),encoding="ascii")
    env,jvm=common.java_env(root,jdk);log=root/"private-native.log";final_marker=f"TLC_CREWAIR_PASS mode={mode}".encode()
    with log.open("xb") as out:
        p=subprocess.Popen([str(jdk/"bin/java"),*jvm,"-Djava.net.preferIPv4Stack=true","-Xms1G","-Xmx3G",
                            "-Dtlc.crewair.pilot.qa.armed=true",f"-Dtlc.crewair.pilot.qa.mode={mode}",f"-Dtlc.crewair.pilot.qa.precision={str(precision).lower()}",f"-Dtlc.crewair.pilot.qa.boarding={str(boarding).lower()}",f"-Dtlc.crewair.pilot.qa.ready={str(ready).lower()}",
                            f"-Dtlc.crewair.pilot.qa.nonce={nonce}",f"-Dtlc.crewair.pilot.qa.root={root}",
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
                    metrics=parse_ready(raw,mode) if ready else parse_boarding(raw) if boarding else parse_precision(raw) if precision else [*FIXED,*parse(raw)];observed=common.listeners(p.pid);tcp=[x for x in observed if x[0].startswith("tcp")]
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
                    need(metrics==(parse_ready(final,mode) if ready else parse_boarding(final) if boarding else parse_precision(final) if precision else [*FIXED,*parse(final)]))
                    need(json.loads((root/"whitelist.json").read_text())==[] and json.loads((root/"ops.json").read_text())==[])
                    for part in ("playerdata","stats","advancements"):
                        d=root/WORLD/part;need(not d.exists() or not any(d.iterdir()))
                    need(cleanup.persisted_forced_empty(root/WORLD/"data/chunks.dat"));common.namespace_guard(namespace)
                    for m in metrics:print(m.decode("ascii"),flush=True)
                    print("TLC_AIRPILOT_LOCAL_CLEAN_STOP isolated_network=1 persisted_forced_empty=1 actors=0",flush=True);return metrics
                time.sleep(.25)
            print("TLC_AIRPILOT_LOCAL_REFUSED stage=timeout_or_exit",flush=True);raise ValueError("timeout or exit")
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
    modes=parser.add_mutually_exclusive_group();modes.add_argument("--precision",action="store_true");modes.add_argument("--boarding",action="store_true");modes.add_argument("--ready",action="store_true");parser.add_argument("--java-home",required=True,type=Path);parser.add_argument("--accept-eula",action="store_true",required=True)
    args=parser.parse_args();need(os.name=="posix" and args.accept_eula);v2=load_v2()
    common=v2.exact_module(TESTS/"crew-checkpoint-native/run_local.py",v2.COMMON_SHA,"tlc_isolated_core")
    cleanup=v2.exact_module(TESTS/"ground-motion-e-native/parse_result.py",v2.CLEANUP_SHA,"tlc_forced_cleanup")
    common.enable_isolated_loopback();source=args.runtime.resolve();jdk=args.java_home.resolve()
    need((jdk/"bin/java").is_file() and (jdk/"bin/javac").is_file())
    manifest_path=TESTS/"crew-checkpoint-native/inputs.json";need(sha(manifest_path)==v2.INPUT_SHA)
    data=json.loads(manifest_path.read_text());manifest={e["path"]:e for e in data["files"]}
    need(data["schema"]==1 and len(manifest)==105 and len(data["files"])==105)
    actual=common.files(source);need(set(actual)==set(manifest) and all(p.stat().st_size==manifest[n]["bytes"] and sha(p)==manifest[n]["sha256"] for n,p in actual.items()))
    base=Path(tempfile.mkdtemp(prefix="tlc-airpilot407-native-")).resolve();success=False
    try:
        mod=v2.compile_proof(source,base,jdk,common);root,nonce=v2.prepare(base,source,manifest,mod,common);seed_metrics=run(root,nonce,jdk,common,cleanup,v2,args.precision,args.boarding,args.ready)
        if args.ready:
            original=inventory(root/WORLD);marker=root/".body";need(marker.is_file() and not marker.is_symlink() and 0<marker.stat().st_size<128);mark=marker.read_bytes();seed_knob=receipt_knob(mark,seed_metrics,"seed")
            clone,clone_nonce=v2.prepare(base,source,manifest,mod,common);(clone/".tlc-seal").write_text("TLC_CREW_AIRSHIP cold "+clone_nonce+"\n",encoding="ascii");(clone/".body").write_bytes(mark)
            need(not (clone/WORLD).exists());shutil.copytree(root/WORLD,clone/WORLD,ignore=lambda d,n:["session.lock"] if Path(d)==root/WORLD and "session.lock" in n else [])
            need(inventory(clone/WORLD)==original and (clone/".body").read_bytes()==mark)
            cold_metrics=run(clone,clone_nonce,jdk,common,cleanup,v2,ready=True,mode="cold");need(receipt_knob(mark,cold_metrics,"cold")==seed_knob)
            need(inventory(root/WORLD)==original and marker.read_bytes()==mark and (clone/".body").read_bytes()==mark)
        need(all(p.stat().st_size==manifest[n]["bytes"] and sha(p)==manifest[n]["sha256"] for n,p in actual.items()))
        success=True;print("TLC_AIRREADY_LOCAL_PROOF_PASS seed_copy_cold=1 original_unchanged=1 same_body=1 settings_retained=1 actor=0" if args.ready else "TLC_AIRBOARD_LOCAL_PROOF_PASS source_unchanged=1 geometry=1 player_proof=0" if args.boarding else "TLC_AIRPILOT_LOCAL_PRECISION_PASS source_unchanged=1 native_panel=1 player_proof=0" if args.precision else "TLC_AIRPILOT_LOCAL_PROOF_PASS source_unchanged=1 native_panel=1 player_proof=0 touchdown=0")
    finally:
        if success:shutil.rmtree(base)
        else:print("TLC_AIRPILOT_LOCAL_DIAGNOSTIC retained=1",flush=True)

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,KeyError):print("TLC_AIRPILOT_LOCAL_PROOF_REFUSED",flush=True);raise SystemExit(2)

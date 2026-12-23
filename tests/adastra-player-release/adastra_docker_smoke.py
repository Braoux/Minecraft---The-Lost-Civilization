#!/usr/bin/env python3
"""One-shot closed stock-only Docker smoke. No QA JAR, no players, no launch."""
import base64,hashlib,os,re,selectors,signal,stat,subprocess,sys,time,json
from pathlib import Path
B=Path(__file__).resolve().parent
REPO=B.parent.parent
SOURCE=REPO/"lab/playable/adastra-stock"
LAUNCH_SHA="079d4c6324dc58a991bf9e360d5cd855bfa7fa7c33f7a7cc25fb8de423536935"
INDEX_SHA="6e1eae4e5d486cb62b0a43260857d1a8d1acfa2e90c4fe2d95485f90c72b180d"
PACK_SHA="12a4baa317f9cc9039dbf1ed2bb2bbceea14a3f63957d757cbcd2a5c055660f0"
SEED_SHA="8d8158d51bde0309e7cde4fe872ab3cdf746a8302ceb48556b37abee4a179737"
GATE_SHA="2d7c55c341ed9766fd9b63331addb47ec201d000289eac83a274f45c0813e61d"
SUCCESS="TLC_ADASTRA_STOCK_DOCKER_CLOSED_PASS same_uuid=1 tank=1 pad=9 signs=2 players=0 published_ports=0 release=0 cleanup=1"
def need(v):
    if not v:raise RuntimeError("refused")
def sha(b):return hashlib.sha256(b).hexdigest()
def regular(path,cap,pin=None):
    need(path.resolve()==path and path.is_file() and not path.is_symlink())
    st=path.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<=st.st_size<=cap)
    with path.open("rb") as f:b=f.read(cap+1)
    post=path.lstat();need(len(b)==st.st_size and (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==(post.st_dev,post.st_ino,post.st_size,post.st_mtime_ns))
    if pin is not None:need(sha(b)==pin)
    return b
def exclusive(path,raw):
    with path.open("xb") as f:f.write(raw)
def activate_smoke(raw):
    need(sha(raw)==LAUNCH_SHA and raw.count(b"SOURCE_READY=False")==1 and raw.count(b"DOCKER_PATH_QUALIFIED=False")==1 and raw.count(b"QUALIFICATION_SHA256='UNSEALED'")==1)
    return raw.replace(b"SOURCE_READY=False",b"SOURCE_READY=True",1)
PHASES={"guard","sealed_artifacts","local_engine","image_guard","prefetch","prefetch_unpack","prefetch_mods","prefetch_installer","prefetch_stage_copy","prefetch_install","verified_root","create","boot","stock_console","closed_stop","stock_readback","stock_readback_inventory","stock_readback_region_read","stock_readback_decode","stock_readback_typed_witness","closed_stop_fifo","closed_stop_inspect","closed_stop_java_exit","closed_stop_deadline","closed_state_inspect","closed_state_running","closed_state_oom","closed_state_pid","closed_state_exit","closed_log_read","closed_log_stop","closed_log_save","closed_attachment","closed_root_verify","closed_root_files","closed_root_access","closed_player_log"}
def capture(path,env,seconds=1100):
    p=subprocess.Popen([sys.executable,"-I","-B",str(path),"smoke"],cwd=path.parent,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,close_fds=True)
    data=bytearray();deadline=time.monotonic()+seconds;timed=False
    try:
        with p.stdout as f,selectors.DefaultSelector() as sel:
            fd=f.fileno();os.set_blocking(fd,False);sel.register(fd,selectors.EVENT_READ)
            while True:
                remain=deadline-time.monotonic()
                if remain<=0 or not sel.select(remain):
                    need(not timed);timed=True
                    if p.poll() is None:p.terminate()
                    deadline=time.monotonic()+120
                    continue
                try:b=os.read(fd,4096)
                except BlockingIOError:continue
                if not b:break
                need(len(data)+len(b)<=32768);data+=b
        rc=p.wait(timeout=max(.01,deadline-time.monotonic()))
    finally:
        if p.poll() is None:p.terminate()
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
    lines=bytes(data).decode("utf8","strict").splitlines()
    if rc!=0 or timed:
        matches=[]
        for l in lines:
            m=re.fullmatch(r"TLC_ADASTRA_STOCK_SMOKE_FAILURE phase=([a-z_]+) cleanup=(verified_owned_only|unconfirmed)",l)
            if m and m[1] in PHASES:matches.append((m[1],m[2]))
        phase,cleanup=matches[0] if len(matches)==1 else ("unconfirmed","unconfirmed")
        w=[l for l in lines if re.fullmatch(r"TLC_ADASTRA_STOCK_STOP_WITNESS stop=[0-9]{1,4} saves=[0-9]{1,4} after=[0-9]{1,4}",l)]
        if len(w)==1 and all(0<=int(x)<=1201 for x in re.findall(r"=([0-9]+)",w[0])):
            print(w[0],flush=True)
        print("TLC_ADASTRA_DOCKER_REFUSED phase="+phase+" cleanup="+cleanup+" exit="+("2" if rc==2 else "other")+" timeout="+str(int(timed)),flush=True)
    need(not timed and rc==0 and lines==[SUCCESS])
def main():
    e=os.environ;need(e.get("GITHUB_ACTIONS")=="true" and e.get("RUNNER_ENVIRONMENT")=="github-hosted" and e.get("RUNNER_OS")=="Linux" and e.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization" and e.get("GITHUB_ACTOR")=="Braoux" and e.get("GITHUB_TRIGGERING_ACTOR")=="Braoux" and e.get("GITHUB_RUN_ATTEMPT")=="1" and e.get("TLC_ADASTRA_PLAYER_SMOKE_ARMED")=="yes" and os.getuid()!=0 and len(sys.argv)==3)
    temp=Path(e["RUNNER_TEMP"]).resolve();lab=Path(sys.argv[1]);seed=Path(sys.argv[2])
    need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and re.fullmatch(r"tlc-adastra-player-smoke\.[A-Za-z0-9]{8}",lab.name) and lab.is_dir() and not list(lab.iterdir()))
    need(seed.is_absolute() and seed.resolve()==seed and seed.is_relative_to(temp) and not seed.is_relative_to(lab))
    os.umask(0o077)
    active=activate_smoke(regular(SOURCE/"adastra-launch.py",128<<10,LAUNCH_SHA))
    inputs=regular(SOURCE/"ADASTRA-INPUTS.json",2<<20,INDEX_SHA)
    pack=base64.b64decode(regular(SOURCE/"tlc-ad-astra-stock.mrpack.base64",16<<10).strip(),validate=True);need(sha(pack)==PACK_SHA)
    archive=regular(seed,128<<20,SEED_SHA);gate=regular(SOURCE/"stock_world_gate.py",65536,GATE_SHA)
    smoke=lab/"smoke";smoke.mkdir()
    entries={"adastra-launch.py":active,"ADASTRA-INPUTS.json":inputs,"tlc-ad-astra-stock.mrpack":pack,"adastra-stock-seed-not-playable.tar.gz":archive,"stock_world_gate.py":gate}
    for name,b in entries.items():exclusive(smoke/name,b)
    env={k:e[k] for k in ("GITHUB_ACTIONS","RUNNER_ENVIRONMENT","GITHUB_REPOSITORY","GITHUB_RUN_ATTEMPT")}
    home=lab/"home";home.mkdir();env.update(TLC_ADASTRA_STOCK_SMOKE_ARMED="yes",HOME=str(home),PATH="/usr/bin:/bin",LANG="C.UTF-8")
    capture(smoke/"adastra-launch.py",env)
    for name,b in entries.items():need(regular(smoke/name,128<<20)==b)
    # Independently require no owned runtime/helper/container/volume survivors.
    for a in (["ps","-aq","--filter","label=com.tlc.project=tlc-playlab-adastra-stock-v1"],["ps","-aq","--filter","name=^/tlc-playlab-adastra-stock-v1-helper-"],["volume","ls","-q","--filter","label=com.tlc.project=tlc-playlab-adastra-stock-v1"]):
        q=subprocess.run(["docker","--host","unix:///var/run/docker.sock",*a],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=20);need(q.returncode==0 and not q.stdout.strip())
    receipt=(f"schema=1\narchive_sha256={SEED_SHA}\npack_sha256={PACK_SHA}\nsmoke=1\nsame_path_docker=1\n").encode("ascii")
    out=lab/"checked";out.mkdir(mode=0o700)
    exclusive(out/"adastra-launch-smoke.py",active);exclusive(out/"player-qualification.txt",receipt)
    aggregate={"schema":1,"kind":"stock-only closed Ad Astra Docker smoke, client unverified","seed_sha256":SEED_SHA,"pack_sha256":PACK_SHA,"gate_sha256":GATE_SHA,"smoke_launcher_sha256":sha(active),"qualification_sha256":sha(receipt),"same_path_docker":True,"native_same_uuid":True,"tank":True,"pad":9,"sign_blocks":2,"players":0,"public_ports":0,"gameplay":False,"player_release":False,"qa_host_absent":True}
    exclusive(out/"smoke-aggregate.json",(json.dumps(aggregate,sort_keys=True)+"\n").encode("ascii"))
    print("TLC_ADASTRA_PLAYER_CANDIDATE_CHECKED same_path_docker=1 players=0 gameplay=0 qa_host_absent=1",flush=True)
if __name__=="__main__":
    try:main()
    except Exception:
        print("TLC_ADASTRA_PLAYER_CANDIDATE_NOT_PROVEN",file=sys.stderr);raise SystemExit(2)

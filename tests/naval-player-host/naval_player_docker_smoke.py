#!/usr/bin/env python3
"""Build a checked naval player candidate only after same-path Docker COLD.
Exact hosted wrapper provides immutable source and existing approved seed.
No player port, account, gameplay, or third-party artifact upload."""
import base64,hashlib,io,json,os,re,selectors,signal,stat,subprocess,sys,time,zipfile
from pathlib import Path
B=Path(__file__).resolve().parent
REPO=B.parent.parent
SOURCE=REPO/"lab/playable/naval294"
LAUNCH_SHA="bb342325a5f9c0be1dd619d013919a8d5394dd7151dc1632690f4e3cfaa083a7"
INDEX_SHA="923d3bf81ab227f1bb41955e0746b17f5350540526c7091ee91136321311c2f6"
PACK_SHA="adb9d53938bed3c10d082704b958e490312c1f638bb6378abc2335879a97fb12"
SEED_SHA="30c8834d90844548cffbf5cb4757099cb84f4f7054ed7f4419b55b8ff8e8c43a"
HOST_SHA="8ef4d649b5010b7fe33f6d84a58ba4134d5c77db38aabc2565e6dde3e6c4cadd"
SUCCESS="TLC_NAVAL294_DOCKER_CLOSED_PASS same_uuid=1 players=0 published_ports=0 release=0 cleanup=1"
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
    need(sha(raw)==LAUNCH_SHA and raw.count(b"SOURCE_READY=False")==1
         and raw.count(b"DOCKER_PATH_QUALIFIED=False")==1 and raw.count(b"QUALIFICATION_SHA256='UNSEALED'")==1)
    return raw.replace(b"SOURCE_READY=False",b"SOURCE_READY=True",1)
def capture(path,env,seconds=1250):
    p=subprocess.Popen([sys.executable,"-I","-B",str(path),"smoke"],cwd=path.parent,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,close_fds=True)
    data=bytearray();deadline=time.monotonic()+seconds
    try:
        with p.stdout as f,selectors.DefaultSelector() as sel:
            fd=f.fileno();os.set_blocking(fd,False);sel.register(fd,selectors.EVENT_READ)
            while True:
                remain=deadline-time.monotonic();need(remain>0 and bool(sel.select(remain)))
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
    if rc!=0:
        known={"guard","sealed_artifacts","local_engine","image_guard","prefetch","verified_root","create","boot","closed_stop"}
        for l in lines:
            m=re.fullmatch(r"Lancement naval non confirmé, étape ([a-z_]+)\. Volume conservé\.",l)
            if m and m[1] in known:print("TLC_NAVAL294_SMOKE_REFUSED phase="+m[1],flush=True)
    need(rc==0 and lines==[SUCCESS])
def main():
    e=os.environ;need(e.get("GITHUB_ACTIONS")=="true" and e.get("RUNNER_ENVIRONMENT")=="github-hosted" and e.get("RUNNER_OS")=="Linux" and e.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization" and e.get("GITHUB_ACTOR")=="Braoux" and e.get("GITHUB_TRIGGERING_ACTOR")=="Braoux" and e.get("GITHUB_RUN_ATTEMPT")=="1" and e.get("TLC_NAVAL294_PLAYER_SMOKE_ARMED")=="yes" and os.getuid()!=0 and len(sys.argv)==3)
    temp=Path(e["RUNNER_TEMP"]).resolve();lab=Path(sys.argv[1]);seed=Path(sys.argv[2])
    need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and re.fullmatch(r"tlc-naval-player-smoke\.[A-Za-z0-9]{8}",lab.name) and lab.is_dir() and not list(lab.iterdir()))
    need(seed.is_absolute() and seed.resolve()==seed and seed.is_relative_to(temp) and not seed.is_relative_to(lab))
    os.umask(0o077)
    raw=regular(SOURCE/"naval294-launch.py",128<<10,LAUNCH_SHA);active=activate_smoke(raw)
    inputs=regular(SOURCE/"NAVAL294-INPUTS.json",2<<20,INDEX_SHA)
    pack=base64.b64decode(regular(SOURCE/"tlc-naval294.mrpack.base64",16<<10).strip(),validate=True);need(sha(pack)==PACK_SHA)
    archive=regular(seed,128<<20,SEED_SHA)
    smoke=lab/"smoke";smoke.mkdir()
    entries={"naval294-launch.py":active,"NAVAL294-INPUTS.json":inputs,"tlc-naval294.mrpack":pack,"naval294-checked-seed-not-playable.zip":archive}
    for name,b in entries.items():exclusive(smoke/name,b)
    env={k:e[k] for k in ("GITHUB_ACTIONS","RUNNER_ENVIRONMENT","GITHUB_REPOSITORY","GITHUB_RUN_ATTEMPT")}
    home=lab/"home";home.mkdir()
    env.update(TLC_NAVAL294_SMOKE_ARMED="yes",HOME=str(home),PATH="/usr/bin:/bin",LANG="C.UTF-8")
    capture(smoke/"naval294-launch.py",env)
    for name,b in entries.items():need(regular(smoke/name,128<<20)==b)
    receipt=(f"schema=1\narchive_sha256={SEED_SHA}\nhost_jar_sha256={HOST_SHA}\nsmoke=1\nsame_path_docker=1\n").encode("ascii")
    # Keep only exact first-party host bytes and same-path qualification;
    # the already approved seed stays separate and no full user package is
    # published until independent review of these concrete results.
    with zipfile.ZipFile(io.BytesIO(archive)) as z:host=z.read("host/tlc-naval294-seed-host.jar")
    need(len(host)==27827 and sha(host)==HOST_SHA)
    out=lab/"checked";out.mkdir(mode=0o700)
    exclusive(out/"naval294-launch-smoke.py",active)
    exclusive(out/"tlc-naval294-seed-host.jar",host)
    exclusive(out/"player-qualification.txt",receipt)
    aggregate={"schema":1,"kind":"same-path closed naval Docker smoke, client unverified","seed_sha256":SEED_SHA,"host_jar_sha256":HOST_SHA,
      "smoke_launcher_sha256":sha(active),"qualification_sha256":sha(receipt),"same_path_docker":True,"native_same_uuid":True,"players":0,"public_ports":0,"gameplay":False,"player_release":False}
    exclusive(out/"smoke-aggregate.json",(json.dumps(aggregate,sort_keys=True)+"\n").encode("ascii"))
    print("TLC_NAVAL294_PLAYER_CANDIDATE_CHECKED same_path_docker=1 players=0 gameplay=0",flush=True)
if __name__=="__main__":
    try:main()
    except Exception:
        print("TLC_NAVAL294_PLAYER_CANDIDATE_NOT_PROVEN",file=sys.stderr);raise SystemExit(2)

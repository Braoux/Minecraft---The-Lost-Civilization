#!/usr/bin/env python3
"""Read-only pre-Playit gate for exact private TLC alpha 0.3.5.
No installation, tunnel, listener, public address, Docker mutation or report of identity.
Run beside the original extracted alpha-launch.py while a real local client is connected.
"""
import argparse,contextlib,hashlib,io,json,os,re,stat,subprocess,sys,threading,time,types
from pathlib import Path
LAUNCH_SHA="8b4b267364fda6bf1e4cf27017227fa8f9a54d565b2c52ffb14ee3d7456dbb09"
CHECK_SCRIPT_SHA="800d7636527fb9a73cb9302fdfb669825b2a3a3d97434033fe9665fa988f948a"
PROJECT="tlc-campaign-alpha-035-v1"
VOLUME=PROJECT+"-data"
IMAGE="docker.io/itzg/minecraft-server:2026.12.0-java21@sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456"
PORTS={"25565/tcp":[{"HostIp":"127.0.0.1","HostPort":"25578"}]}
MAX_OUT=1<<20
HEX=re.compile(r"[a-f0-9]{64}")
STAGE="host"
class Refused(ValueError):pass
def need(v):
    if not v:raise Refused("guard")
def mark(v):
    global STAGE
    need(v in {"host","package","local_config","docker","container","world","properties","local_player","recheck"})
    STAGE=v
def sha(data):return hashlib.sha256(data).hexdigest()
def safe(path,directory=False):
    p=Path(path);need(p.is_absolute() and p.resolve()==p)
    for x in (p,*p.parents):
        st=x.lstat();need(not x.is_symlink() and not getattr(st,"st_file_attributes",0)&0x400)
        need(stat.S_ISDIR(st.st_mode) if x!=p or directory else stat.S_ISREG(st.st_mode) and st.st_nlink==1)
    return p
def read(path,maximum):
    p=safe(path);st=p.lstat();need(0<=st.st_size<=maximum)
    with p.open("rb") as f:b=f.read(maximum+1)
    after=p.lstat();need(len(b)==st.st_size and identity(st)==identity(after));return b
def identity(st):return st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns
def load_launcher(path):
    raw=read(path,1<<20);need(sha(raw)==LAUNCH_SHA)
    m=types.ModuleType("tlc_exact_alpha");m.__file__=str(path)
    exec(compile(raw,str(path),"exec"),m.__dict__)
    need(m.PROJECT==PROJECT and m.VOLUME==VOLUME and m.PORT==25578 and m.IMAGE==IMAGE)
    return m,raw
@contextlib.contextmanager
def existing_lock(path):
    import msvcrt
    p=safe(path)
    # Exact same interprocess lock byte as delivered launcher, but never create
    # a directory, lock file or local identity on the read-only sidecar.
    fd=os.open(p,os.O_RDWR|os.O_BINARY);locked=False
    try:
        a=os.fstat(fd);b=p.lstat()
        need(stat.S_ISREG(a.st_mode) and stat.S_ISREG(b.st_mode) and os.path.samestat(a,b))
        os.lseek(fd,0,os.SEEK_SET);msvcrt.locking(fd,msvcrt.LK_NBLCK,1);locked=True
        need(os.path.samestat(os.fstat(fd),safe(p).lstat()));yield
    finally:
        try:
            if locked:os.lseek(fd,0,os.SEEK_SET);msvcrt.locking(fd,msvcrt.LK_UNLCK,1)
        finally:os.close(fd)
class ReadOnly:
    def __init__(self,cwd,clock=time.monotonic):
        self.cwd=cwd;self.clock=clock;self.deadline=clock()+90;self.endpoint=None;self.cid=None
    def allowed(self,a):
        need(type(a) is list and a and a[0]=="docker" and all(type(x) is str for x in a))
        if a==["docker","context","inspect","--format","{{json .Endpoints.docker.Host}}"]:return "context"
        need(self.endpoint is not None)
        fixed=(["docker","version","--format","{{.Server.Version}}"],["docker","info","--format","{{.OSType}}"],
          ["docker","image","inspect",IMAGE],["docker","volume","inspect",VOLUME],
          ["docker","ps","-a","--no-trunc","--filter","label=com.tlc.project="+PROJECT,"--format","{{.ID}}"],
          ["docker","ps","-a","--no-trunc","--filter","volume="+VOLUME,"--format","{{.ID}}"])
        if a in fixed:return "read"
        if len(a)==3 and a[1]=="inspect" and HEX.fullmatch(a[2]):
            if self.cid is None:self.cid=a[2]
            need(a[2]==self.cid);return "read"
        if len(a)>=5 and a[:2]==["docker","exec"] and a[2]==self.cid and HEX.fullmatch(a[2]):
            if a[3:]==["rcon-cli","list"]:return "read"
            if len(a)==5 and a[3]=="cat" and a[4] in ("/data/whitelist.json","/data/ops.json","/data/server.properties"):return "read"
            if len(a)==6 and a[3:5]==["/bin/bash","-c"] and sha(a[5].encode("utf-8"))==CHECK_SCRIPT_SHA:return "read"
        raise Refused("command")
    def capture(self,argv,timeout):
        # Output stays in bounded memory, never logs or raw transcripts.
        need(timeout>0);q=subprocess.Popen(argv,cwd=self.cwd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True)
        data=[bytearray(),bytearray()];bad=threading.Event()
        def drain(stream,idx):
            try:
                while True:
                    b=stream.read(4096)
                    if not b:break
                    if len(data[idx])+len(b)>MAX_OUT:bad.set();return
                    data[idx].extend(b)
            except Exception:bad.set()
        threads=[threading.Thread(target=drain,args=(q.stdout,0),daemon=True),threading.Thread(target=drain,args=(q.stderr,1),daemon=True)]
        for t in threads:t.start()
        deadline=min(self.deadline,self.clock()+timeout)
        try:
            while q.poll() is None:
                if bad.is_set() or self.clock()>=deadline:raise Refused("command bound")
                time.sleep(.025)
            for t in threads:t.join(timeout=max(0,min(1,deadline-self.clock())))
            need(not bad.is_set() and not any(t.is_alive() for t in threads) and self.clock()<deadline)
            return subprocess.CompletedProcess(argv,q.returncode,data[0].decode("utf-8","strict"),data[1].decode("utf-8","strict"))
        finally:
            if q.poll() is None:
                q.kill();q.wait(timeout=3)
            for t in threads:t.join(timeout=.25)
            need(not any(t.is_alive() for t in threads))
            q.stdout.close();q.stderr.close()
    def __call__(self,args,timeout=60,ok=True,text=True):
        need(text is True and not os.environ.get("DOCKER_HOST"))
        category=self.allowed(args)
        argv=args if category=="context" else ["docker","--host",self.endpoint,*args[1:]]
        p=self.capture(argv,min(timeout,20,self.deadline-self.clock()))
        if ok:need(p.returncode==0)
        if category=="context":
            need(p.returncode==0)
            endpoint=json.loads(p.stdout)
            need(type(endpoint) is str and re.fullmatch(r"npipe:////\./pipe/[A-Za-z0-9_.-]+",endpoint) is not None)
            if self.endpoint is None:self.endpoint=endpoint
            else:need(endpoint==self.endpoint)
        return p
def actual_properties(raw):
    need(type(raw) is str and len(raw)<=32768)
    props={}
    for line in raw.splitlines():
        if not line or line.startswith("#") or line.startswith("!"):continue
        # The launcher-generated Java properties are canonical key=value.
        # Fail closed on continuation, escaped key, alternate syntax or duplicates.
        m=re.fullmatch(r"([A-Za-z0-9_.-]+)=(.*)",line);need(m is not None)
        k,v=m.groups();need(k not in props and (len(v)-len(v.rstrip("\\")))%2==0);props[k]=v
    need(all(props.get(k)=="true" for k in ("online-mode","white-list","enforce-whitelist","enforce-secure-profile","enable-rcon")))
    need(props.get("level-name")=="world" and props.get("server-port")=="25565" and props.get("rcon.port")=="25575")
def list_witness(raw,roster):
    need(type(raw) is str and len(raw)<=1024)
    # Pinned rcon-cli 1.10.0 colorize adds ESC[0m after LF; Fprintln
    # adds final LF. Actual #346 closed smoke observed this exact frame.
    # Accept only one terminal frame (or one ordinary final newline).
    # CRLF is normalized explicitly; arbitrary prefix/control/text stays refused.
    raw=raw.replace("\r\n","\n")
    frame="\n\x1b[0m\n"
    if raw.endswith(frame):raw=raw[:-len(frame)]
    elif raw.endswith("\n"):raw=raw[:-1]
    m=re.fullmatch(r"There are ([0-4]) of a max of 4 players online:[ ]*([A-Za-z0-9_, ]*)",raw)
    need(m is not None)
    count=int(m[1]);names=[] if not m[2] else [x.strip(" ") for x in m[2].split(",")]
    need(count==len(names) and 1<=count<=4 and len({n.lower() for n in names})==count)
    need(all(re.fullmatch(r"[A-Za-z0-9_]{3,16}",n) and n.lower() in {r.lower() for r in roster} for n in names));return count
def live_epoch(x):
    st=x["State"];host=x["HostConfig"]
    need(st["Running"] is True and host.get("PortBindings")==PORTS and host.get("PublishAllPorts") is False)
    actual={k:v for k,v in (x["NetworkSettings"].get("Ports") or {}).items() if v}
    need(actual==PORTS and st.get("StartedAt") and not st["StartedAt"].startswith("0001-01-01"))
    return x["Id"],st["StartedAt"],x["RestartCount"]
def verify_live(L,run,data):
    L.run=run
    mark("docker");L.engine(False)
    mark("container");x=L.current(data);need(x is not None);before=live_epoch(x);cid=x["Id"];L.attached(cid)
    mark("world");L.check_world(cid,data)
    mark("properties");actual_properties(run(["docker","exec",cid,"cat","/data/server.properties"]).stdout)
    mark("local_player");p=L.rcon(cid,"list");count=list_witness(p.stdout,data["names"])
    mark("recheck");need(live_epoch(L.inspect_owned(cid,data))==before);L.attached(cid)
    L.check_world(cid,data)
    actual_properties(run(["docker","exec",cid,"cat","/data/server.properties"]).stdout)
    count=list_witness(L.rcon(cid,"list").stdout,data["names"])
    run(["docker","context","inspect","--format","{{json .Endpoints.docker.Host}}"])
    return count
def main():
    mark("host");need(os.name=="nt" and not os.environ.get("DOCKER_HOST"))
    here=Path(__file__).resolve().parent;source=here/"alpha-launch.py"
    mark("package");L,raw=load_launcher(source);L.release()
    mark("local_config")
    base=safe(Path(os.environ["LOCALAPPDATA"]).resolve()/"TLC-Campaign-Alpha",True)
    identities=safe(base/"identities.json");lock=safe(base/"operation.lock")
    with existing_lock(lock):
        before=read(identities,2048);cfg_id=identity(identities.lstat())
        L.local_home=lambda:base
        def no_input(*_):raise Refused("existing identities required")
        L.input=no_input
        with contextlib.redirect_stdout(io.StringIO()):_,data=L.local_config()
        need(read(identities,2048)==before and identity(identities.lstat())==cfg_id)
        count=verify_live(L,ReadOnly(here),data)
        mark("recheck")
        need(read(identities,2048)==before and identity(identities.lstat())==cfg_id and read(source,1<<20)==raw)
    print("TLC_PLAYIT_PREFLIGHT_PASS alpha=0.3.5 loopback=1 whitelist=1 online=1 secure_profile_configured=1 ops=0 rcon_published=0 listed_players="+str(count)+" tunnel_change=0 remote_test=0",flush=True)
    print("Préflight local confirmé. Validation Playit et connexion distante restent distinctes.")
if __name__=="__main__":
    try:need(len(sys.argv)==1);main()
    except Exception:
        print("TLC_PLAYIT_PREFLIGHT_REFUSED stage="+STAGE+" tunnel_change=0 remote_test=0",file=sys.stderr,flush=True)
        print("Conservez le monde et la configuration. Aucune activation Playit effectuée.",file=sys.stderr,flush=True)
        raise SystemExit(2)

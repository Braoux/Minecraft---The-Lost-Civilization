#!/usr/bin/env python3
"""Exact build-only activated host candidate; no Minecraft or Core launch.
Requires separately reviewed official hosted wrapper. Builds once; the
same resulting jar bytes must be used for closed smoke and actual package.
"""
import difflib,hashlib,json,os,re,resource,selectors,signal,subprocess,sys,time
from pathlib import Path
from urllib.parse import urlparse
import urllib.request
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
B=Path(__file__).resolve().parent
ORIGINAL="dc22b88e43a0abfebace2cb5bb8f98d5b487649dee6981244701f2b056476d24"
ACTIVATED="3b57732d64aa6a1d7b6371bc7233d0e9cac4c2fdca9ed58ad99c8da1cbf84c77"
PATCH="6e1889be204dc3f2be2fedc516b4b9ece48c1451b5ac72706c66aad311998167"
INSTALLER="https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar"
INSTALLER_SHA="6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff"
ARGS="libraries/net/neoforged/neoforge/21.1.268/unix_args.txt"
PINS={'Submarine415PlayerHost.java': 'dc22b88e43a0abfebace2cb5bb8f98d5b487649dee6981244701f2b056476d24', 'neoforge.mods.toml': '9721c359c456b2787818b3e4a214cac456f913f6c10218fd966dfef807264715', 'test_submarine415_player_host.py': '38f6893ecc6e2e14e5d8511bacbd4447ac04abda8f6725ff7e80bf6dcea1857c', 'compile_only.py': 'debb4e0f49de3244092ebcb4caf8132451b1e12504cc4a8de5a0fb8cc064afba', 'submarine-player-mode-compile.yml': 'c591f1a5874419ce46797a04d03aed51831da74b9eab075387a91273c9342bc0'}
def need(v):
    if not v:raise ValueError("build refused")
def sha(p):
    need(p.is_file() and p.resolve()==p and not p.is_symlink())
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()
def gate():
    e=os.environ
    need(e.get("GITHUB_ACTIONS")=="true" and e.get("RUNNER_ENVIRONMENT")=="github-hosted" and e.get("RUNNER_OS")=="Linux"
         and e.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization" and e.get("GITHUB_RUN_ATTEMPT")=="1"
         and e.get("TLC_SUB415_ACTIVATED_BUILD_ARMED")=="yes" and os.getuid()!=0 and len(sys.argv)==2)
    root=Path(e["RUNNER_TEMP"]).resolve()
    work=Path(sys.argv[1]);need(work.is_absolute() and work.resolve()==work and work.parent==root and not work.exists() and not work.is_symlink())
    java=Path(e["JAVA_HOME_21_X64"]).resolve()
    need((java/"bin/java").is_file() and (java/"bin/javac").is_file())
    for name,pin in PINS.items():
        p=(B.parent.parent/".github/workflows"/name) if name.endswith(".yml") else B/name
        need(sha(p)==pin)
    return work,java
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*_a,**_k):raise ValueError("unexpected redirect")
def fetch_installer():
    parsed=urlparse(INSTALLER);need(parsed.scheme=="https" and parsed.netloc=="maven.neoforged.net" and not parsed.query and not parsed.fragment)
    with urllib.request.build_opener(NoRedirect).open(urllib.request.Request(INSTALLER,headers={"User-Agent":"TLC reviewed synthetic fixture/1.0"}),timeout=30) as f:
        b=f.read((32<<20)+1);need(len(b)<=32<<20 and digest(b)==INSTALLER_SHA);return b
def bounded():
    resource.setrlimit(resource.RLIMIT_FSIZE,(512<<20,512<<20))
def run(argv,cwd,log,env,seconds):
    deadline=time.monotonic()+seconds;size=0
    with log.open("xb") as f,selectors.DefaultSelector() as selector:
        q=subprocess.Popen(argv,cwd=cwd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
          env=env,preexec_fn=bounded,start_new_session=True)
        try:
            selector.register(q.stdout,selectors.EVENT_READ)
            while selector.get_map():
                remain=deadline-time.monotonic();need(remain>0)
                for k,_ in selector.select(min(1,remain)):
                    chunk=os.read(k.fd,65536)
                    if not chunk:selector.unregister(k.fileobj);break
                    size+=len(chunk);need(size<=16<<20);f.write(chunk)
            need(q.wait(timeout=max(.01,deadline-time.monotonic()))==0)
            try:os.killpg(q.pid,0)
            except ProcessLookupError:pass
            else:raise ValueError("surviving process group")
        finally:
            try:os.killpg(q.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            if q.poll() is None:q.wait(timeout=10)
            q.stdout.close()
def activate(source):
    raw=source.read_bytes()
    need(digest(raw)==ORIGINAL and raw.count(b"ACTIVATION_REVIEWED=false")==1 and raw.count(b'SEED_SHA256="UNSEALED"')==1)
    activated=raw.replace(b"ACTIVATION_REVIEWED=false",b"ACTIVATION_REVIEWED=true").replace(b'SEED_SHA256="UNSEALED"',b'SEED_SHA256="5d0c58a9173349f8f1bc39fbe118b19d3327e51ff7027af80716a80ac381d0a6"')
    n="tests/submarine-player-mode/Submarine415PlayerHost.java"
    patch="".join(difflib.unified_diff(raw.decode().splitlines(True),activated.decode().splitlines(True),fromfile="a/"+n,tofile="b/"+n)).encode()
    need(digest(activated)==ACTIVATED and digest(patch)==PATCH)
    return activated
def exact_names(classes):
    want={"fr/tlc/playlab/"+n+".class" for n in ("Submarine415PlayerHost","Submarine415PlayerHost$Box","Submarine415PlayerHost$Cell","Submarine415PlayerHost$Board")}
    need({p.relative_to(classes).as_posix() for p in classes.rglob("*.class")}==want)
    return sorted(want)
def main():
    work,java=gate();work.mkdir(mode=0o700)
    home=work/"home";home.mkdir();installed=work/"installed";installed.mkdir();tmp=work/"activated";tmp.mkdir();classes=work/"classes";classes.mkdir()
    env={"HOME":str(home),"JAVA_HOME":str(java),"PATH":f"{java}/bin:/usr/bin:/bin","LANG":"C.UTF-8"}
    installer=installed/"installer.jar"
    with installer.open("xb") as f:f.write(fetch_installer())
    run([str(java/"bin/java"),"-jar",str(installer),"--installServer"],installed,work/"install.private.log",env,420)
    need(sha(installer)==INSTALLER_SHA and (installed/ARGS).is_file())
    source=B/"Submarine415PlayerHost.java"
    with (tmp/source.name).open("xb") as f:f.write(activate(source))
    lines=(installed/ARGS).read_text().splitlines()
    module=next(l[3:] for l in lines if l.startswith("-p "))
    legacy=next(l.split("=",1)[1] for l in lines if l.startswith("-DlegacyClassPath="))
    fixed=["libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar","libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar",
      "libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar"]
    refs=[installed/x for x in fixed+(module+":"+legacy).split(":")]
    need(all(p.is_file() and p.resolve()==p and p.is_relative_to(installed/"libraries") for p in refs))
    run([str(java/"bin/javac"),"-proc:none","--release","21","-classpath",":".join(map(str,refs)),"-d",str(classes),*map(str,sorted(tmp.glob("*.java")))],work,work/"compile.private.log",env,120)
    jar=work/"tlc-sub415-player-host.jar"
    with ZipFile(jar,"x",compression=ZIP_DEFLATED) as z:
        for n in exact_names(classes):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),(classes/n).read_bytes())
        z.writestr(ZipInfo("META-INF/neoforge.mods.toml",(1980,1,1,0,0,0)),(B/"neoforge.mods.toml").read_bytes())
    # All public source bytes unchanged throughout compile.
    for name,pin in PINS.items():
        file=(B.parent.parent/".github/workflows"/name) if name.endswith(".yml") else B/name
        need(sha(file)==pin)
    receipt={"source_sha256":ORIGINAL,"activated_source_sha256":ACTIVATED,"host_jar_sha256":sha(jar),
      "minecraft":"1.21.1","neoforge":"21.1.268","classes":4}
    with (work/"activated-host.json").open("x") as f:f.write(json.dumps(receipt,sort_keys=True)+"\n")
    print("TLC_SUB415_ACTIVATED_HOST_BUILD ready=1 classes=4 minecraft=0")
if __name__=="__main__":
    try:main()
    except Exception:
        print("TLC_SUB415_ACTIVATED_HOST_BUILD refused ready=0")
        raise SystemExit(2)

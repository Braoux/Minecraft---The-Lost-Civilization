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
BASE="77dfab3be6e250719c6c67defa82e8d94fa53681"
ORIGINAL="0377f698ef08a7154a1b11548adb4fad5be9681bbedc7cba78f9d99edc66f792"
ACTIVATED="a5c1d0e58ad964a9852bf939a5cb2c3e708b5df34e956888f7ec1a849311fcf0"
PATCH="dcd0f453f5f6c5c620b6e374dccc286ab302ff6f8f2b2b9bef4b88abc336ff07"
INSTALLER="https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar"
INSTALLER_SHA="6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff"
ARGS="libraries/net/neoforged/neoforge/21.1.268/unix_args.txt"
PINS={'README.md': 'f321e2e5cb26872d08c39d257a95e5c2b7738b75d6d86991bf9a34285f2bd169', 'build.gradle': '88c3e9d78c2c45445ddee5511a078db37f2eeb2b32dc6d3ad77118bb415ac13f', 'ground-player-mode-compile.yml': '8f987750507bec5e1c4bf51adbf86ea9ac1e7af91a53694e4c014842edcc35d0', 'reset_contract.py': '46b097ddc2bc95f5d62b46648eac1432e12b420ea89dca7c6007f8e4cdcb1dc2', 'settings.gradle': '6f34473351b8b7f479cc980911083c716993ad5288132dc0effd87417793b955', 'src/main/java/GroundIdle.java': '2942d66874109758cfb8739b15f1f6c3b72a713a6a5e9ab501bfaccf9c47b25e', 'src/main/java/GroundPlan.java': 'd916ed3aa08e3cb6b50e25ea6f2d159072ef45110afac0d350ffe5fa6e889f0f', 'src/main/java/GroundPlayerHost.java': '0377f698ef08a7154a1b11548adb4fad5be9681bbedc7cba78f9d99edc66f792', 'src/main/java/GroundWitness.java': '45d33a85fa752548a154715618ad9c46f0027fe6f94a6e307cd87b5079f2ae01', 'src/main/resources/META-INF/neoforge.mods.toml': 'bacf33886944ee9ac72cd1e38879b077bae85d97689a79d63a04550b2723426c', 'src/test/java/GroundIdleTest.java': 'd0ad5be699e3894d6b9db17d63469b46d1b2403ff468f2e8927790de20c2c921', 'test_reset_contract.py': '9882a15394ee07cc65b4dc6064ec445949990b6660aadd39e704c99a8da4dc44'}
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
         and e.get("TLC_GROUND_ACTIVATED_BUILD_ARMED")=="yes" and os.getuid()!=0 and len(sys.argv)==2)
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
    need(digest(raw)==ORIGINAL and raw.count(b"ACTIVATION_REVIEWED=false")==1)
    activated=raw.replace(b"ACTIVATION_REVIEWED=false",b"ACTIVATION_REVIEWED=true")
    n="tests/ground-player-mode/src/main/java/GroundPlayerHost.java"
    patch="".join(difflib.unified_diff(raw.decode().splitlines(True),activated.decode().splitlines(True),fromfile="a/"+n,tofile="b/"+n)).encode()
    need(digest(activated)==ACTIVATED and digest(patch)==PATCH)
    return activated
def exact_names(classes):
    want={"fr/tlc/playlab/"+n+".class" for n in ("GroundPlayerHost","GroundIdle","GroundPlan","GroundPlan$Cell","GroundWitness","GroundWitness$Container")}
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
    source=B/"src/main/java/GroundPlayerHost.java"
    for n in sorted((B/"src/main/java").glob("*.java")):
        raw=activate(n) if n==source else n.read_bytes()
        with (tmp/n.name).open("xb") as f:f.write(raw)
    need(len(list(tmp.glob("*.java")))==4)
    lines=(installed/ARGS).read_text().splitlines()
    module=next(l[3:] for l in lines if l.startswith("-p "))
    legacy=next(l.split("=",1)[1] for l in lines if l.startswith("-DlegacyClassPath="))
    fixed=["libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar","libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar",
      "libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar"]
    refs=[installed/x for x in fixed+(module+":"+legacy).split(":")]
    need(all(p.is_file() and p.resolve()==p and p.is_relative_to(installed/"libraries") for p in refs))
    run([str(java/"bin/javac"),"-proc:none","--release","21","-classpath",":".join(map(str,refs)),"-d",str(classes),*map(str,sorted(tmp.glob("*.java")))],work,work/"compile.private.log",env,120)
    jar=work/"tlc-ground-player-host.jar"
    with ZipFile(jar,"x",compression=ZIP_DEFLATED) as z:
        for n in exact_names(classes):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),(classes/n).read_bytes())
        z.writestr(ZipInfo("META-INF/neoforge.mods.toml",(1980,1,1,0,0,0)),(B/"src/main/resources/META-INF/neoforge.mods.toml").read_bytes())
    # All public source bytes unchanged throughout compile.
    for name,pin in PINS.items():
        file=(B.parent.parent/".github/workflows"/name) if name.endswith(".yml") else B/name
        need(sha(file)==pin)
    receipt={"source_sha256":ORIGINAL,"activated_source_sha256":ACTIVATED,"host_jar_sha256":sha(jar),
      "minecraft":"1.21.1","neoforge":"21.1.268","classes":6}
    with (work/"activated-host.json").open("x") as f:f.write(json.dumps(receipt,sort_keys=True)+"\n")
    print("TLC_GROUND_ACTIVATED_HOST_BUILD ready=1 classes=6 minecraft=0")
if __name__=="__main__":
    try:main()
    except Exception:
        print("TLC_GROUND_ACTIVATED_HOST_BUILD refused ready=0")
        raise SystemExit(2)

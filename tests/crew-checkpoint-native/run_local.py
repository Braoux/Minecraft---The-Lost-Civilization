"""Reproduce the native crew checkpoint proof on a disposable Linux directory.
Uses a preverified local Core runtime; no downloads, no Docker, no game accounts.
The caller explicitly accepts the Minecraft EULA for this test only.
"""
import argparse
import gzip
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import socket
import stat
import subprocess
import struct
import tempfile
import time
import zipfile

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
WORLD="tlc-crew-proof-world"
CHECKPOINT="tlc_crew_00000000-0000-0055-0000-000000000033.dat"
MAX_LOG=16*1024*1024

def need(ok):
    if not ok: raise ValueError("proof guard")

def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def files(root):
    result={}
    for d in ("libraries","mods"):
        folder=root/d
        need(folder.is_dir() and not folder.is_symlink())
        for base,dirs,names in os.walk(folder,followlinks=False):
            for name in dirs:need(not (Path(base)/name).is_symlink())
            for name in names:
                p=Path(base)/name
                need(stat.S_ISREG(p.lstat().st_mode) and not p.is_symlink())
                result[p.relative_to(root).as_posix()]=p
    return result

def copy_runtime(root,source,manifest):
    actual=files(source)
    need(set(actual)==set(manifest))
    for name,p in actual.items():
        spec=manifest[name];need(p.stat().st_size==spec["bytes"] and sha(p)==spec["sha256"])
        target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,target)
        need(target.stat().st_size==spec["bytes"] and sha(target)==spec["sha256"])

def prepare(base,source,manifest,mod):
    nonce=secrets.token_hex(16);root=base/("tlc-crew-proof-"+nonce)
    root.mkdir(mode=0o700)
    copy_runtime(root,source,manifest)
    shutil.copyfile(mod,root/"mods"/mod.name)
    (root/".tlc-crew-proof").write_text("TLC_CREW_PROOF_V1\n"+nonce+"\n",encoding="ascii")
    (root/"eula.txt").write_text("eula=true\n",encoding="ascii")
    for name in ("whitelist.json","ops.json"):(root/name).write_text("[]\n",encoding="ascii")
    (root/WORLD/"data").mkdir(parents=True)
    return root,nonce

def java_env(root,jdk):
    # No inherited Java agents, credentials, classpath, Docker context or home.
    home=root/"private-home";tmp=root/"private-tmp"
    home.mkdir(exist_ok=True,mode=0o700);tmp.mkdir(exist_ok=True,mode=0o700)
    env={"PATH":str(jdk/"bin")+":/usr/bin:/bin","JAVA_HOME":str(jdk),
         "HOME":str(home),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8"}
    return env,["-Duser.home="+str(home),"-Djava.io.tmpdir="+str(tmp)]

def compile_proof(source,work,jdk):
    libs=source/"libraries"
    # Patched NeoForge classes must win over the vanilla/SRG inputs. Use only
    # the exact server SRG dependency behind the patched jar; never compile
    # against the slim, unpacked or original bundled server by sort accident.
    patched=libs/"net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar"
    srg=libs/"net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar"
    others=[p for p in sorted(libs.rglob("*.jar")) if p!=patched and not p.is_relative_to(libs/"net/minecraft/server")]
    need(patched.is_file() and srg.is_file())
    cp=os.pathsep.join(map(str,[patched,srg,*others]))
    core=REPO/"runtime/expedition-core"
    code=[core/"src/main/java/fr/tlc/expedition/core"/(n+".java") for n in ("CrewVoyageRoles","CrewVoyageCheckpointCodec")]
    code += [core/"src/minecraft/java/fr/tlc/expedition/core/CrewVoyageSavedData.java",
             HERE/"src/CrewCheckpointProof.java"]
    classes=work/"classes";classes.mkdir()
    env,jvm=java_env(work,jdk)
    proc=subprocess.run([str(jdk/"bin/javac"),"-version"],capture_output=True,check=True,timeout=10,env=env)
    need(re.match(rb"javac 21(?:[.\s]|$)",proc.stdout+proc.stderr) is not None)
    # Java compilation outside the game, only the four exact source files.
    proc=subprocess.run([str(jdk/"bin/javac"),"-proc:none","-cp",cp,"-d",str(classes),*map(str,code)],
                        capture_output=True,timeout=90,env=env)
    need(proc.returncode==0)
    mod=work/"tlc-crew-checkpoint-proof.jar"
    with zipfile.ZipFile(mod,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(classes.rglob("*.class")):
            z.write(p,p.relative_to(classes).as_posix())
        z.write(HERE/"resources/META-INF/neoforge.mods.toml","META-INF/neoforge.mods.toml")
    with zipfile.ZipFile(mod) as z:
        need(z.testzip() is None and all(n.startswith(("fr/tlc/crewproof/","fr/tlc/expedition/core/","META-INF/")) for n in z.namelist()))
    return mod

def namespace_id(pid="self"):
    return os.readlink(f"/proc/{pid}/ns/net")

def namespace_guard(expected=None):
    if expected is not None:need(namespace_id()==expected)
    interfaces={line.split(":",1)[0].strip() for line in Path("/proc/net/dev").read_text().splitlines()[2:]}
    need(interfaces=={"lo"})
    for line in Path("/proc/net/route").read_text().splitlines()[1:]:
        p=line.split();need(p[0]=="lo" and p[1]!="00000000")
    for line in Path("/proc/net/ipv6_route").read_text().splitlines():
        # Kernel may list an unreachable IPv6 default on lo. It is not an
        # external route; no non-loopback interface is permitted.
        need(line.split()[-1]=="lo")

def enable_isolated_loopback():
    # Record the current kernel namespace identities in this very process.
    # No externally supplied parent string, fd, hidden mode or fallback.
    uid,gid=os.getuid(),os.getgid()
    need(uid!=0 and hasattr(os,"unshare") and hasattr(os,"CLONE_NEWUSER") and hasattr(os,"CLONE_NEWNET"))
    old_net=namespace_id();old_user=os.readlink("/proc/self/ns/user")
    os.unshare(os.CLONE_NEWUSER|os.CLONE_NEWNET)
    need(namespace_id()!=old_net and os.readlink("/proc/self/ns/user")!=old_user)
    # Map only our existing unprivileged user/group inside this new namespace;
    # all writes are to /proc/self of the brand-new user namespace.
    Path("/proc/self/setgroups").write_text("deny\n",encoding="ascii")
    Path("/proc/self/uid_map").write_text(f"0 {uid} 1\n",encoding="ascii")
    Path("/proc/self/gid_map").write_text(f"0 {gid} 1\n",encoding="ascii")
    need(os.getuid()==0 and os.getgid()==0)
    namespace_guard()
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        raw=fcntl.ioctl(sock,0x8913,struct.pack("16sH14x",b"lo",0)) # SIOCGIFFLAGS
        flags=struct.unpack("16sH14x",raw)[1]
        fcntl.ioctl(sock,0x8914,struct.pack("16sH14x",b"lo",flags|1)) # SIOCSIFFLAGS, own namespace only
        actual=struct.unpack("16sH14x",fcntl.ioctl(sock,0x8913,struct.pack("16sH14x",b"lo",0)))[1]
        need(actual&1 and actual&8) # IFF_UP and IFF_LOOPBACK
    namespace_guard()
    print("TLC_CREW_NATIVE_NETWORK_ISOLATED only_loopback=1 external_routes=0",flush=True)

def choose_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0));return s.getsockname()[1]

def listeners(pid):
    sockets=set()
    for fd in Path(f"/proc/{pid}/fd").iterdir():
        try:link=os.readlink(fd)
        except FileNotFoundError:continue
        m=re.fullmatch(r"socket:\[([0-9]+)\]",link)
        if m:sockets.add(m.group(1))
    found=[]
    for table in ("tcp","tcp6","udp","udp6"):
        for line in Path(f"/proc/{pid}/net/{table}").read_text().splitlines()[1:]:
            p=line.split()
            if len(p)<10 or p[9] not in sockets:continue
            if table.startswith("tcp") and p[3]=="0A":
                found.append((table,p[1]))
            if table.startswith("udp") and p[3]=="07":
                found.append((table,p[1]))
    return found

def run(root,nonce,mode,jdk):
    namespace=namespace_id();namespace_guard(namespace)
    port=choose_port()
    props={"server-ip":"127.0.0.1","server-port":str(port),"level-name":WORLD,"level-seed":"424244",
           "level-type":"minecraft:flat","generate-structures":"false","online-mode":"true",
           "white-list":"true","enforce-whitelist":"true","enforce-secure-profile":"true",
           "enable-rcon":"false","enable-query":"false","max-players":"4","view-distance":"5",
           "simulation-distance":"5","spawn-protection":"0","allow-nether":"false"}
    (root/"server.properties").write_text("".join(f"{k}={v}\n" for k,v in props.items()),encoding="ascii")
    log=root/("private-"+mode+".log")
    deadline=time.monotonic()+180
    env,jvm=java_env(root,jdk)
    with log.open("xb") as out:
        p=subprocess.Popen([str(jdk/"bin/java"),*jvm,"-Djava.net.preferIPv4Stack=true","-Xms1G","-Xmx3G",
                            f"-Dtlc.qa.crew.mode={mode}",f"-Dtlc.qa.crew.nonce={nonce}",f"-Dtlc.qa.crew.root={root}",
                            "@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt","nogui"],
                           cwd=root,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,env=env)
        try:
            expected=f"TLC_CREW_NATIVE_{mode.upper()}_PASS synthetic_model=1 players=0".encode()
            while time.monotonic()<deadline and p.poll() is None:
                need(log.stat().st_size<=MAX_LOG)
                raw=log.read_bytes()
                if b"TLC_CREW_NATIVE_REFUSED" in raw:
                    print(f"TLC_CREW_NATIVE_LOCAL_REFUSED mode={mode} stage=java_guard",flush=True)
                    raise ValueError("native guard refused")
                if expected in raw:
                    # Exact listener and no other bound/listening socket owned by this process.
                    want4=("tcp",f"0100007F:{port:04X}")
                    want6=("tcp6",f"0000000000000000FFFF00000100007F:{port:04X}")
                    observed=listeners(p.pid)
                    tcp=[x for x in observed if x[0].startswith("tcp")]
                    # UDP sockets (including wildcard ephemeral sockets) were
                    # actually observed in the JVM. No acceptance on an ordinary
                    # host. Here the verified fresh net namespace has only lo,
                    # so none of these sockets can receive external traffic.
                    # Still require exactly the single IPv4/mapped game listener.
                    namespace_guard(namespace);need(namespace_id(p.pid)==namespace)
                    if tcp not in ([want4],[want6]) or raw.count(expected)!=1:
                        print(f"TLC_CREW_NATIVE_LOCAL_REFUSED mode={mode} stage=listener_or_marker "
                              f"tcp4_exact={observed.count(want4)} mapped_exact={observed.count(want6)} "
                              f"other_tcp={sum(x not in (want4,want6) and x[0].startswith('tcp') for x in observed)} "
                              f"udp={sum(x[0].startswith('udp') for x in observed)} markers={raw.count(expected)}",flush=True)
                        for table,addr in observed:
                            if not table.startswith("udp"):continue
                            ip,porthex=addr.split(":")
                            scope=("loopback" if ip in ("0100007F","0000000000000000FFFF00000100007F","00000000000000000000000001000000")
                                   else "wildcard" if not ip.strip("0") else "other")
                            portnum=int(porthex,16)
                            print(f"TLC_CREW_NATIVE_UDP_DIAG family={table} scope={scope} port_band="+
                                  ("ephemeral_common" if 32768<=portnum<=60999 else "other"),flush=True)
                        raise ValueError("listener guard")
                    assert p.stdin is not None
                    p.stdin.write(b"list\n");p.stdin.flush()
                    deadline_list=time.monotonic()+10
                    while time.monotonic()<deadline_list and p.poll() is None:
                        need(log.stat().st_size<=MAX_LOG)
                        if b"There are 0 of a max of 4 players online" in log.read_bytes():break
                        time.sleep(.2)
                    else:raise ValueError("zero roster not observed")
                    namespace_guard(namespace);need(namespace_id(p.pid)==namespace)
                    need([x for x in listeners(p.pid) if x[0].startswith("tcp")]==tcp)
                    p.stdin.write(b"stop\n");p.stdin.flush()
                    need(p.wait(timeout=60)==0)
                    need(log.stat().st_size<=MAX_LOG)
                    final=log.read_bytes()
                    need(b"Stopping server" in final and (b"All dimensions are saved" in final or b"All chunks are saved" in final))
                    need(json.loads((root/"whitelist.json").read_text())==[] and json.loads((root/"ops.json").read_text())==[])
                    for part in ("playerdata","stats","advancements"):
                        d=root/WORLD/part;need(not d.exists() or not any(d.iterdir()))
                    namespace_guard(namespace)
                    print(f"TLC_CREW_NATIVE_LOCAL_{mode.upper()}_PASS listener=loopback isolated_network=1 "
                          f"udp_inside_namespace={sum(x[0].startswith('udp') for x in observed)} clean_stop=1 players=0",flush=True)
                    return
                time.sleep(.25)
            print(f"TLC_CREW_NATIVE_LOCAL_REFUSED mode={mode} stage=timeout_or_exit",flush=True)
            raise ValueError("native proof timeout or early exit")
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
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime",required=True,type=Path,help="trusted local exact NeoForge/Core installation")
    parser.add_argument("--java-home",required=True,type=Path)
    parser.add_argument("--accept-eula",action="store_true",required=True)
    args=parser.parse_args()
    need(os.name=="posix" and Path("/proc/self/fd").is_dir() and args.accept_eula)
    enable_isolated_loopback()
    source=args.runtime.resolve();jdk=args.java_home.resolve()
    need((jdk/"bin/java").is_file() and (jdk/"bin/javac").is_file())
    data=json.loads((HERE/"inputs.json").read_text())
    need(data["schema"]==1 and data["minecraft"]=="1.21.1" and data["neoforge"]=="21.1.268")
    manifest={e["path"]:e for e in data["files"]}
    need(len(manifest)==len(data["files"]) and all(n.startswith(("libraries/","mods/")) and ".." not in Path(n).parts for n in manifest))
    # Verify inputs before compilation, do not place a mod in the source installation.
    actual=files(source);need(set(actual)==set(manifest))
    need(all(p.stat().st_size==manifest[n]["bytes"] and sha(p)==manifest[n]["sha256"] for n,p in actual.items()))
    base=Path(tempfile.mkdtemp(prefix="tlc-crew-native-")).resolve()
    success=False
    try:
        mod=compile_proof(source,base,jdk)
        a,nonce=prepare(base,source,manifest,mod)
        path=a/WORLD/"data"/CHECKPOINT
        need(not path.exists())
        run(a,nonce,"write",jdk)
        need(path.is_file() and path.stat().st_size<=131072)
        digest=sha(path)
        run(a,nonce,"read",jdk)
        need(sha(path)==digest)
        b,bnonce=prepare(base,source,manifest,mod)
        # Copy only the disposable stopped fixture's world, never the input runtime's world.
        shutil.copytree(a/WORLD,b/WORLD,dirs_exist_ok=True,ignore=lambda d,n: ["session.lock"] if Path(d)==a/WORLD and "session.lock" in n else [])
        corrupted=b/WORLD/"data"/CHECKPOINT
        need(sha(corrupted)==digest)
        with gzip.open(corrupted,"rb") as f:nbt=f.read(4_194_305)
        need(len(nbt)<=4_194_304 and nbt.count(b"TLCCREW1")==1)
        offset=nbt.index(b"TLCCREW1")+20
        altered=bytearray(nbt);altered[offset]^=1
        corrupted.write_bytes(gzip.compress(altered,mtime=0))
        changed=sha(corrupted);need(changed!=digest)
        run(b,bnonce,"corrupt",jdk)
        need(sha(corrupted)==changed and sha(path)==digest)
        need(all(p.stat().st_size==manifest[n]["bytes"] and sha(p)==manifest[n]["sha256"] for n,p in actual.items()))
        success=True
        print("TLC_CREW_NATIVE_STORAGE_PASS processes=3 recovered=1 corrupt_refused=1 checkpoint_unchanged=1 source_unchanged=1 synthetic_model=1 player_proof=0")
    finally:
        if success:shutil.rmtree(base)
        else:print("TLC_CREW_NATIVE_LOCAL_DIAGNOSTIC retained=1")

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,KeyError,zipfile.BadZipFile):
        print("TLC_CREW_NATIVE_STORAGE_REFUSED")
        raise SystemExit(2)

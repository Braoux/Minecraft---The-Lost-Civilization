"""Full-size slow airship vertical docking fixture, isolated Linux network.
Requires exact local Core libraries/mods and Java 21. No downloads or player release.
"""
import argparse
import hashlib
import types
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import subprocess
import tempfile
import time
import zipfile

HERE=Path(__file__).resolve().parent
TESTS=HERE.parent
REPO=TESTS.parent
FIXTURE=REPO/"experiments/crew-airship/balanced/crew-airship-balanced-fixture.json"
TRIM=REPO/"experiments/crew-airship/native/HeatTrim.java"
FIXTURE_SHA="127bf13f533179e39631dc0d0176e6d3c33c7412f451eb8cca34654a52982182"
TRIM_SHA="0ba3fd39ae8dd55e3f69e6087c93a09faa25c3f484fe5839a1223837ed26e302"
WORLD="tlc-crew-airship-dock-407"
COMMON_SHA="7194546da704b50d308c17262868283eec268fb036ec382810a263708aad5776"
INPUT_SHA="b36f21de0c6422703795b9bc8e67938f355a51c52688ae45d70b21f16e78dee1"
CLEANUP_SHA="c35afdffdd93085071cb3bb8854f8d2df8a64f921d654dbed27ed5897d9d9b0e"
SIMULATED_SHA="6a7d67e29029836ee366bd5d7d8a67e2581923975ad00e8fa478cad9dcb624c8"
MAX_LOG=16*1024*1024
MARKERS=(
    b"TLC_AIRDOCK_QUAY_PREBUILT fixed=1 powered=0 height_variant=2",
    b"TLC_AIRDOCK_CONFIG_STOCK angle=20 distance=0.5 strength=1000",
    b"TLC_AIRDOCK_HULL_ASSEMBLED cells=692 original=687 roof_delta=5 actors=0",
    b"TLC_AIRDOCK_SINGLE_POWER_PASS pair=0",
    b"TLC_AIRDOCK_RELEASE_PASS handle_invalid=1 reciprocal=0",
    b"TLC_AIRDOCK_VERTICAL_PROOF_PASS loaded_hold=1 safe_release=1 hover_after=1 cells=692 actors=0 pilot=0 touchdown=0 speed_requirement_open=6.0",
    b"TLC_CREWAIR_FORCED_RELEASED remaining=0",
    b"TLC_CREWAIR_PASS mode=seed",
)
HOVER=re.compile(rb"TLC_AIRDOCK_VERTICAL_HOVER_PASS gap=([0-9]+\.[0-9]{4}) delta_y=([0-9]+\.[0-9]{4}) ticks=100")
LOCK=re.compile(rb"TLC_AIRDOCK_LOCK_PASS gap=([0-9]+\.[0-9]{5}) delta_y=([0-9]+\.[0-9]{4}) reciprocal=1 handle_valid=1 virtual=0")
HOLD=re.compile(rb"TLC_AIRDOCK_LOADED_HOLD_PASS ticks=40 fill_ratio_min=([0-9]+\.[0-9]{4}) lift_ratio_min=([0-9]+\.[0-9]{4}) drift=([0-9]+\.[0-9]{6}) impulse=([0-9]+\.[0-9]{6})")
REFUSED=re.compile(rb"TLC_CREWAIR_REFUSED stage=([a-z0-9_]{1,60}) phase=[0-9]")

def need(ok):
    if not ok:raise ValueError("dock proof guard")

def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def exact_module(path,expected,name):
    need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=262144)
    raw=path.read_bytes();need(len(raw)<=262144 and hashlib.sha256(raw).hexdigest()==expected)
    # Execute the pinned bytes, never resolve a stale/poisoned timestamp-valid .pyc.
    module=types.ModuleType(name);module.__file__=str(path)
    exec(compile(raw,str(path),"exec"),module.__dict__);return module

def compile_proof(source,work,jdk,common):
    libs=source/"libraries";mods=source/"mods"
    patched=libs/"net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar"
    srg=libs/"net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar"
    need(patched.is_file() and srg.is_file())
    others=[p for p in sorted(libs.rglob("*.jar")) if p!=patched and not p.is_relative_to(libs/"net/minecraft/server")]
    nested=work/"compile-only-nested";nested.mkdir()
    extracted=[]
    for parent in sorted(mods.glob("*.jar")):
        with zipfile.ZipFile(parent) as z:
            for info in z.infolist():
                if not info.filename.startswith("META-INF/jarjar/") or not info.filename.endswith(".jar"):continue
                need(0<info.file_size<=128*1024*1024)
                p=nested/Path(info.filename).name
                with p.open("xb") as f:f.write(z.read(info))
                need(p.stat().st_size==info.file_size)
                if "simulated-neoforge" in p.name:need(sha(p)==SIMULATED_SHA)
                extracted.append(p)
    need(len(extracted)==9 and sum("simulated-neoforge" in p.name for p in extracted)==1)
    cp=os.pathsep.join(map(str,[patched,srg,*others,*sorted(mods.glob("*.jar")),*extracted]))
    classes=work/"classes";classes.mkdir()
    env,_=common.java_env(work,jdk)
    version=subprocess.run([str(jdk/"bin/javac"),"-version"],capture_output=True,check=True,timeout=10,env=env)
    need(re.match(rb"javac 21(?:[.\s]|$)",version.stdout+version.stderr) is not None)
    code=HERE/"src/fr/tlc/crewair/CrewAirshipDockNative.java"
    need(sha(TRIM)==TRIM_SHA and sha(FIXTURE)==FIXTURE_SHA)
    p=subprocess.run([str(jdk/"bin/javac"),"-proc:none","-cp",cp,"-d",str(classes),str(code),str(TRIM)],
                     capture_output=True,timeout=90,env=env)
    if p.returncode!=0:
        (work/"private-compile.log").write_bytes(p.stdout+p.stderr)
        print("TLC_AIRDOCK_LOCAL_REFUSED stage=compile",flush=True);raise ValueError("compile")
    jar=work/"tlc-crew-airship-dock-proof.jar"
    entries=sorted(classes.rglob("*.class"))
    need(entries and all(p.relative_to(classes).as_posix().startswith("fr/tlc/crewair/") for p in entries))
    with zipfile.ZipFile(jar,"x",compression=zipfile.ZIP_DEFLATED) as z:
        for p in entries:z.write(p,p.relative_to(classes).as_posix())
        z.write(HERE/"resources/META-INF/neoforge.mods.toml","META-INF/neoforge.mods.toml")
    with zipfile.ZipFile(jar) as z:need(z.testzip() is None and len(z.namelist())==len(entries)+1)
    print(f"TLC_AIRDOCK_COMPILE_PASS classes={len(entries)} third_party_bundled=0",flush=True)
    return jar

def prepare(base,source,manifest,mod,common):
    nonce=secrets.token_hex(16);root=base/(WORLD+"-"+nonce);root.mkdir(mode=0o700)
    common.copy_runtime(root,source,manifest)
    shutil.copyfile(mod,root/"mods"/mod.name)
    (root/".tlc-seal").write_text("TLC_CREW_AIRSHIP seed "+nonce+"\n",encoding="ascii")
    need(sha(FIXTURE)==FIXTURE_SHA);shutil.copyfile(FIXTURE,root/"crew-airship-balanced-fixture.json")
    (root/"eula.txt").write_text("eula=true\n",encoding="ascii")
    for n in ("whitelist.json","ops.json"):(root/n).write_text("[]\n",encoding="ascii")
    return root,nonce

def run(root,nonce,jdk,common,cleanup):
    namespace=common.namespace_id();common.namespace_guard(namespace);port=common.choose_port()
    props={"server-ip":"127.0.0.1","server-port":str(port),"level-name":WORLD,"level-seed":"4071202026",
        "level-type":"minecraft:flat","generate-structures":"false","online-mode":"true","white-list":"true",
        "enforce-whitelist":"true","enforce-secure-profile":"true","enable-rcon":"false","enable-query":"false",
        "enable-status":"false","max-players":"4","view-distance":"5","simulation-distance":"5",
        "spawn-protection":"0","allow-nether":"false","spawn-animals":"false","spawn-monsters":"false",
        "spawn-npcs":"false"}
    (root/"server.properties").write_text("".join(f"{k}={v}\n" for k,v in props.items()),encoding="ascii")
    env,jvm=common.java_env(root,jdk);log=root/"private-native.log"
    with log.open("xb") as out:
        p=subprocess.Popen([str(jdk/"bin/java"),*jvm,"-Djava.net.preferIPv4Stack=true","-Xms1G","-Xmx3G",
                            "-Dtlc.crewair.dock.qa.armed=true","-Dtlc.crewair.dock.qa.mode=seed",f"-Dtlc.crewair.dock.qa.nonce={nonce}",f"-Dtlc.crewair.dock.qa.root={root}",
                            "@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt","nogui"],
                           cwd=root,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,start_new_session=True,env=env)
        try:
            deadline=time.monotonic()+250
            while time.monotonic()<deadline and p.poll() is None:
                need(log.stat().st_size<=MAX_LOG);raw=log.read_bytes()
                if b"TLC_CREWAIR_REFUSED" in raw:
                    m=REFUSED.search(raw)
                    if m:print(m.group().decode("ascii"),flush=True)
                    raise ValueError("native refused")
                if MARKERS[-1] in raw:
                    need(all(raw.count(m)==1 for m in MARKERS))
                    hover=HOVER.findall(raw);lock=LOCK.findall(raw);held=HOLD.findall(raw)
                    need(len(hover)==len(lock)==len(held)==1)
                    ordered=[raw.index(MARKERS[0]),raw.index(MARKERS[1]),raw.index(MARKERS[2]),
                             HOVER.search(raw).start(),raw.index(MARKERS[3]),LOCK.search(raw).start(),
                             HOLD.search(raw).start(),raw.index(MARKERS[4]),raw.index(MARKERS[5]),
                             raw.index(MARKERS[6]),raw.index(MARKERS[7])]
                    need(all(a<b for a,b in zip(ordered,ordered[1:])))
                    need(0<=float(hover[0][0])<=2 and float(hover[0][1])>=2
                         and 0<=float(lock[0][0])<=.5 and float(lock[0][1])>=2
                         and 0<=float(held[0][0])<=.97 and 0<float(held[0][1])<=.97 and 0<=float(held[0][2])<=.20 and float(held[0][3])>0)
                    observed=common.listeners(p.pid)
                    tcp=[x for x in observed if x[0].startswith("tcp")]
                    want4=("tcp",f"0100007F:{port:04X}");want6=("tcp6",f"0000000000000000FFFF00000100007F:{port:04X}")
                    common.namespace_guard(namespace);need(common.namespace_id(p.pid)==namespace and tcp in ([want4],[want6]))
                    p.stdin.write(b"list\n");p.stdin.flush();list_deadline=time.monotonic()+10
                    while time.monotonic()<list_deadline and p.poll() is None:
                        need(log.stat().st_size<=MAX_LOG)
                        if b"There are 0 of a max of 4 players online" in log.read_bytes():break
                        time.sleep(.2)
                    else:raise ValueError("zero roster not observed")
                    common.namespace_guard(namespace);need(common.namespace_id(p.pid)==namespace
                        and [x for x in common.listeners(p.pid) if x[0].startswith("tcp")]==tcp)
                    p.stdin.write(b"stop\n");p.stdin.flush();need(p.wait(timeout=60)==0)
                    final=log.read_bytes();need(len(final)<=MAX_LOG and b"Stopping server" in final
                        and (b"All dimensions are saved" in final or b"All chunks are saved" in final)
                        and b"TLC_CREWAIR_REFUSED" not in final)
                    need(json.loads((root/"whitelist.json").read_text())==[] and json.loads((root/"ops.json").read_text())==[])
                    for part in ("playerdata","stats","advancements"):
                        d=root/WORLD/part;need(not d.exists() or not any(d.iterdir()))
                    need(cleanup.persisted_forced_empty(root/WORLD/"data/chunks.dat"))
                    common.namespace_guard(namespace)
                    for marker in MARKERS:print(marker.decode("ascii"),flush=True)
                    print("TLC_AIRDOCK_LOADED_METRICS fill_ratio="+held[0][0].decode("ascii")+" lift_ratio="+held[0][1].decode("ascii")+" drift="+held[0][2].decode("ascii")+" impulse="+held[0][3].decode("ascii"),flush=True)
                    print("TLC_AIRDOCK_LOCAL_CLEAN_STOP loopback=1 isolated_network=1 persisted_forced_empty=1 "
                          f"udp_inside_namespace={sum(x[0].startswith('udp') for x in observed)} actors=0",flush=True)
                    return
                time.sleep(.25)
            print("TLC_AIRDOCK_LOCAL_REFUSED stage=timeout_or_exit",flush=True);raise ValueError("timeout or exit")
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
    parser.add_argument("--runtime",required=True,type=Path)
    parser.add_argument("--java-home",required=True,type=Path)
    parser.add_argument("--accept-eula",action="store_true",required=True)
    args=parser.parse_args();need(os.name=="posix" and args.accept_eula)
    common=exact_module(TESTS/"crew-checkpoint-native/run_local.py",COMMON_SHA,"tlc_isolated_core")
    cleanup=exact_module(TESTS/"ground-motion-e-native/parse_result.py",CLEANUP_SHA,"tlc_forced_cleanup")
    common.enable_isolated_loopback()
    source=args.runtime.resolve();jdk=args.java_home.resolve()
    need((jdk/"bin/java").is_file() and (jdk/"bin/javac").is_file())
    manifest_path=TESTS/"crew-checkpoint-native/inputs.json";need(sha(manifest_path)==INPUT_SHA)
    data=json.loads(manifest_path.read_text());manifest={e["path"]:e for e in data["files"]}
    need(data["schema"]==1 and len(manifest)==105 and len(data["files"])==105)
    need(all(n.startswith(("libraries/","mods/")) and ".." not in Path(n).parts for n in manifest))
    actual=common.files(source);need(set(actual)==set(manifest) and all(
        p.stat().st_size==manifest[n]["bytes"] and sha(p)==manifest[n]["sha256"] for n,p in actual.items()))
    base=Path(tempfile.mkdtemp(prefix="tlc-airdock407-native-")).resolve();success=False
    try:
        mod=compile_proof(source,base,jdk,common);root,nonce=prepare(base,source,manifest,mod,common)
        run(root,nonce,jdk,common,cleanup)
        need(all(p.stat().st_size==manifest[n]["bytes"] and sha(p)==manifest[n]["sha256"] for n,p in actual.items()))
        success=True
        print("TLC_AIRDOCK_LOCAL_PROOF_PASS source_unchanged=1 vertical_approach=1 player_proof=0 touchdown=0",flush=True)
    finally:
        if success:shutil.rmtree(base)
        else:print("TLC_AIRDOCK_LOCAL_DIAGNOSTIC retained=1",flush=True)

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,KeyError,zipfile.BadZipFile):
        print("TLC_AIRDOCK_LOCAL_PROOF_REFUSED",flush=True);raise SystemExit(2)

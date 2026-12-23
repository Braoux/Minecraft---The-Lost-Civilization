#!/usr/bin/env python3
"""Air407 exact owned native invocation and group gate, no raw log export."""
import os,resource,signal,subprocess,sys,time
from pathlib import Path
MAX_LOG=16<<20
NS=r'''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
echo TLC_AIR407_NETPID_LOOPBACK_ONLY
ulimit -f 32768
ulimit -c 0
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
 env -i HOME="$3" GRADLE_USER_HOME="$4" JAVA_HOME="$5" PATH="$5/bin:/usr/bin:/bin" TMPDIR="$6" LANG=C.UTF-8 \
 "$7" -I "$8" -p "$9" -PtlcAir407Probe=true -PtlcAir407NearOrigin=true --offline --no-daemon runAir407NearOrigin
'''
class Refused(Exception):pass
def need(v):
    if not v:raise Refused()
def group_exists(pid):
    try:os.killpg(pid,0);return True
    except ProcessLookupError:return False
    except PermissionError:return True
def stop_group(proc):
    for sig,wait in ((signal.SIGTERM,5),(signal.SIGKILL,3)):
        if not group_exists(proc.pid):break
        try:os.killpg(proc.pid,sig)
        except ProcessLookupError:break
        try:proc.wait(timeout=wait)
        except subprocess.TimeoutExpired:pass
    try:proc.wait(timeout=2)
    except subprocess.TimeoutExpired:raise Refused()
    until=time.monotonic()+3
    while group_exists(proc.pid) and time.monotonic()<until:time.sleep(.05)
    need(not group_exists(proc.pid))
def file_limits():
    resource.setrlimit(resource.RLIMIT_FSIZE,(32<<20,32<<20))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def command(root,java):
    gradle=root/"gradle-9.2.1/bin/gradle";module=root/"tests/gametest-harness"
    return ["timeout","--kill-after=15s","6m","sudo","-n","unshare","--net","--pid","--fork","--kill-child","--mount-proc","/bin/bash","-c",NS,
      "tlc-air407",str(os.getuid()),str(os.getgid()),str(root/"home"),str(root/"gradle-home"),str(java),
      str(root/"tmp"),str(gradle),str(root/"prefetch.gradle"),str(module)]
def scope(root):
    e=os.environ
    need(e.get("GITHUB_ACTIONS")=="true" and e.get("RUNNER_ENVIRONMENT")=="github-hosted" and e.get("RUNNER_OS")=="Linux"
      and e.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization" and e.get("TLC_AIR407_ARMED")=="yes"
      and e.get("GITHUB_RUN_ATTEMPT")=="1" and e.get("GITHUB_REF")=="refs/heads/ci/407-air-native-elevated-levitite-once-20261223"
      and e.get("GITHUB_ACTOR")=="Braoux" and e.get("GITHUB_TRIGGERING_ACTOR")=="Braoux" and os.getuid()!=0)
    need(root.is_absolute() and root.resolve()==root and root.is_dir()
         and root.parent==Path(e["RUNNER_TEMP"]).resolve() and root.name.startswith("tlc-air407."))
    java=Path(e["JAVA_HOME"]).resolve()
    for p in (root/"home",root/"tmp",root/"gradle-home",root/"tests/gametest-harness"):
        need(p.resolve()==p and p.is_dir())
    for p in (root/"gradle-9.2.1/bin/gradle",root/"prefetch.gradle",root/"tests/gametest-harness/parse_air407_result.py"):
        need(p.resolve()==p and p.is_file())
    need((java/"bin/java").is_file())
    return java
def execute(root,java):
    log=root/"game.log";began=time.monotonic();abort=False
    env={"HOME":str(root/"home"),"JAVA_HOME":str(java),"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"}
    with log.open("xb") as out:
        proc=subprocess.Popen(command(root,java),stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
            close_fds=True,start_new_session=True,preexec_fn=file_limits,env=env)
        try:
            while proc.poll() is None:
                if log.stat().st_size>MAX_LOG or time.monotonic()-began>390:
                    abort=True;break
                time.sleep(.25)
        finally:
            if proc.poll() is None or group_exists(proc.pid):
                abort=True
                stop_group(proc)
        need(not abort and not group_exists(proc.pid))
    need(log.stat().st_size<=MAX_LOG)
    print("TLC_AIR407_OWNED_GROUP_ABSENT",flush=True)
    parser=root/"tests/gametest-harness/parse_air407_result.py"
    return subprocess.run([sys.executable,"-B",str(parser),str(log),str(proc.returncode)],
        stdin=subprocess.DEVNULL,timeout=30,env=env).returncode
def interrupted(_sig,_frame):raise Refused()
def main():
    signal.signal(signal.SIGTERM,interrupted)
    signal.signal(signal.SIGINT,interrupted)
    try:
        need(len(sys.argv)==2)
        root=Path(sys.argv[1]);return execute(root,scope(root))
    except Exception:
        print("TLC_AIR407_OWNED_NATIVE_REFUSED cleanup_or_scope=1",flush=True)
        return 2
if __name__=="__main__":raise SystemExit(main())

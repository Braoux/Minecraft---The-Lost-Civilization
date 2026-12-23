#!/usr/bin/env python3
"""Bounded output drain for exactly two reviewed Gradle preparation invocations.

No Minecraft execution. Never print raw Gradle output, paths, command arguments,
environment or exception text. The one-shot parent still owns final net/PID gate.
"""
import os
import resource
import selectors
import shutil
import signal
import stat
import subprocess
import sys
import time
from pathlib import Path

MAX_LOG=2<<20
MAX_FILE=512<<20       # dependency/cache artifacts may exceed 32 MiB; bounded nonetheless
MAX_TREE=6<<30
MAX_ENTRIES=160_000
MIN_FREE=1<<30
CHECK_EVERY=2.0
PHASES={"online":480,"offline":180}
CATEGORIES={
 "file_size_limit":(b"file too large",b"sigxfsz",b"file size limit"),
 "disk_space":(b"no space left on device",b"disk quota exceeded"),
 "dependency_resolution":(b"could not resolve",b"could not find",b"missing runtime classpath materialization"),
 "offline_cache":(b"no cached version",b"available for offline mode",b"offline cache"),
 "network_transport":(b"connection reset",b"read timed out",b"connect timed out",b"unknownhostexception",b"connection refused"),
 "http_server":(b"status code 500",b"status code 502",b"status code 503",b"status code 504"),
 "http_rate_limit":(b"status code 429",),
 "tls":(b"pkix path building failed",b"sslhandshakeexception",b"unable to find valid certification path"),
 "java_toolchain":(b"no matching toolchains",b"cannot find a java installation",b"unsupported class file major version"),
 "gradle_configuration":(b"a problem occurred configuring project",b"unknown property",b"plugin was not found",b"could not compile build file"),
 "java_compile":(b"compilation failed",b"cannot find symbol",b"compilejava failed",b"task ':compilejava' failed"),
 "fixture":(b"task ':generatefixture' failed",b"generatefixture failed"),
 "permissions":(b"permission denied",b"accessdeniedexception"),
 "daemon_memory":(b"outofmemoryerror",b"gradle build daemon disappeared",b"daemon disappeared unexpectedly"),
}
class Refused(Exception):
    def __init__(self,category):self.category=category

class Drain:
    def __init__(self,limit=MAX_LOG):
        self.limit=limit;self.total=0;self.tail=b"";self.categories=set()
    def feed(self,data):
        self.total+=len(data)
        # Preserve only a tiny suffix to detect fixed phrases crossing pipe chunks.
        # Neither raw chunks nor suffix are persisted or printed.
        merged=self.tail+data.lower()
        for cat,needles in CATEGORIES.items():
            if any(n in merged for n in needles):self.categories.add(cat)
        self.tail=merged[-256:]
        if self.total>self.limit:raise Refused("log_limit")

def need(condition,category="guard"):
    if not condition:raise Refused(category)

def tree_budget(root,max_tree=MAX_TREE,max_entries=MAX_ENTRIES,max_file=MAX_FILE):
    # Traverse directories by open no-follow descriptors, never queued paths.
    # Gradle may remove entries concurrently; absent entries are reconsidered
    # next scan. A replaced directory/symlink/non-directory is refused.
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
    total=count=0
    def same(a,b):return (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino)
    def walk(fd,depth):
        nonlocal total,count
        need(depth<=128,"tree_depth")
        with os.scandir(fd) as listing:
            for entry in listing:
                count+=1;need(count<=max_entries,"tree_entries")
                try:st=entry.stat(follow_symlinks=False)
                except FileNotFoundError:continue
                if stat.S_ISDIR(st.st_mode):
                    try:child=os.open(entry.name,flags,dir_fd=fd)
                    except FileNotFoundError:continue
                    except OSError:raise Refused("tree_race")
                    try:
                        opened=os.fstat(child)
                        need(stat.S_ISDIR(opened.st_mode) and same(st,opened),"tree_race")
                        walk(child,depth+1)
                    finally:os.close(child)
                elif stat.S_ISREG(st.st_mode):
                    total+=st.st_size
                    need(st.st_size<=max_file,"file_size_budget")
                    need(total<=max_tree,"tree_size")
                # Observed symlinks are counted but never followed.
    try:fd=os.open(root,flags)
    except OSError:raise Refused("tree_race")
    try:
        initial=os.fstat(fd)
        need(stat.S_ISDIR(initial.st_mode),"tree_race")
        walk(fd,0)
        try:current=os.lstat(root)
        except OSError:raise Refused("tree_race")
        need(stat.S_ISDIR(current.st_mode) and same(initial,current),"tree_race")
    finally:os.close(fd)
    return total,count

def budget(root):
    tree_budget(root)
    need(shutil.disk_usage(root).free>=MIN_FREE,"disk_reserve")

def scoped_inputs(root):
    need(root.is_absolute() and root.resolve()==root and root.is_dir()
         and root.parent==Path(os.environ["RUNNER_TEMP"]).resolve()
         and root.name.startswith("tlc-ground289-balanced."))
    java=Path(os.environ["JAVA_HOME"]).resolve()
    gradle=root/"gradle-9.2.1/bin/gradle"; init=root/"prefetch.gradle";module=root/"tests/gametest-harness"
    home=root/"home";cache=root/"gradle-home";tmp=root/"tmp"
    need(all(p.resolve()==p and p.is_dir() for p in (home,tmp,module))
         and gradle.resolve()==gradle and gradle.is_file() and init.resolve()==init and init.is_file()
         and (java/"bin/java").is_file())
    need(not cache.is_symlink() and (not cache.exists() or cache.is_dir()))
    return gradle,init,module,java,home,cache,tmp

def command(phase,inputs):
    gradle,init,module,java,home,cache,tmp=inputs
    env={"HOME":str(home),"GRADLE_USER_HOME":str(cache),"JAVA_HOME":str(java),
         "PATH":f"{java}/bin:/usr/bin:/bin","TMPDIR":str(tmp),"LANG":"C.UTF-8"}
    args=[str(gradle),"-I",str(init),"-p",str(module),"-PtlcGround289BalancedProbe=true","-PtlcGround289NearOrigin=true"]
    if phase=="offline":args+=["--offline"]
    args+=["--no-daemon"]
    if phase=="online":args+=["clean","jar"]
    args+=["prepareGround289NearOriginRun","tlcPrefetchRuntimeClasspath"]
    return args,env

def file_limits():
    resource.setrlimit(resource.RLIMIT_FSIZE,(MAX_FILE,MAX_FILE))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))

def group_absent(pid):
    try:os.killpg(pid,0)
    except ProcessLookupError:return True
    except PermissionError:return False
    return False

def stop(proc):
    # Only the fresh child process group; never kill by name or global PID list.
    for sig,wait in ((signal.SIGTERM,5),(signal.SIGKILL,3)):
        if group_absent(proc.pid):break
        try:os.killpg(proc.pid,sig)
        except ProcessLookupError:break
        try:proc.wait(timeout=wait)
        except subprocess.TimeoutExpired:continue
        # The launcher may exit before another process in its group closes the
        # pipe. Still check/terminate this same group, not another host process.
    try:proc.wait(timeout=1)
    except subprocess.TimeoutExpired:raise Refused("cleanup")
    until=time.monotonic()+3
    while not group_absent(proc.pid):
        if time.monotonic()>=until:raise Refused("cleanup")
        time.sleep(.05)

def execute(phase,root,inputs):
    args,env=command(phase,inputs)
    drain=Drain(); reason=None; rc=None; proc=None
    started=time.monotonic(); deadline=started+PHASES[phase]; next_budget=started
    try:
        budget(root)
        proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
             env=env,cwd=inputs[2],close_fds=True,start_new_session=True,preexec_fn=file_limits)
        with selectors.DefaultSelector() as selector:
            selector.register(proc.stdout,selectors.EVENT_READ)
            eof=False
            while not eof or proc.poll() is None:
                now=time.monotonic();need(now<deadline,"timeout")
                if now>=next_budget:
                    budget(root);next_budget=now+CHECK_EVERY
                for event,_ in selector.select(.2):
                    data=os.read(event.fd,65536)
                    if data:drain.feed(data)
                    else:selector.unregister(event.fileobj);eof=True
            rc=proc.wait(timeout=1)
        # EOF and launcher exit are not proof that all descendants stopped.
        # A same-group process can close stdout before launcher exit.
        if not group_absent(proc.pid):
            drain.categories.add("process_group_remaining")
            raise Refused("process_group_remaining")
        budget(root)
        need(rc==0,"gradle_exit")
    except Refused as failure:reason=failure.category
    except Exception:reason="execution_error"
    finally:
        if proc is not None:
            if reason is not None:
                try:stop(proc)
                except (Refused,OSError,subprocess.SubprocessError):reason="cleanup"
            if proc.stdout is not None:proc.stdout.close()
            if rc is None:rc=proc.poll()
    if reason is None:return True
    # Fixed enums and numbers only. Never print stdout/stderr, paths or exceptions.
    categories=sorted(drain.categories) or ["unknown"]
    code=str(rc) if isinstance(rc,int) and -255<=rc<=255 else "unknown"
    print(f"TLC_GROUND289_BALANCED_PREFLIGHT_FAILURE phase={phase} reason={reason} categories={','.join(categories)} exit={code}",flush=True)
    return False

def interrupted(_sig,_frame):raise Refused("interrupted")

def main():
    signal.signal(signal.SIGTERM,interrupted)
    signal.signal(signal.SIGINT,interrupted)
    try:
        need(len(sys.argv)==3 and sys.argv[1] in PHASES)
        need(os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted"
             and os.environ.get("RUNNER_OS")=="Linux" and os.environ.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization"
             and os.environ.get("TLC_GROUND289_BALANCED_ARMED")=="yes" and os.environ.get("GITHUB_RUN_ATTEMPT")=="1" and os.getuid()!=0)
        phase=sys.argv[1];root=Path(sys.argv[2])
        return 0 if execute(phase,root,scoped_inputs(root)) else 2
    except Exception:
        print("TLC_GROUND289_BALANCED_PREFLIGHT_FAILURE phase=guard reason=guard categories=unknown exit=unknown",flush=True)
        return 2
if __name__=="__main__":raise SystemExit(main())

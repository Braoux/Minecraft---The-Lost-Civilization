#!/usr/bin/env python3
"""Fresh owned hosted ModDevGradle dev-menu smoke. Never connects, never uses an account.
Only public exact mod jars in private disposable project, no original saves."""
import hashlib,json,os,re,resource,shutil,stat,subprocess,sys,time
from pathlib import Path
from client_candidate import HERE,ROOT,prefetch,verify,pack_bytes
sys.path.insert(0,str(HERE.parent/'native'))
import run_closed as common
c=common.c;r=common.r
BRANCH='refs/heads/ci/546-unified-client-postcheck-once-20261224'
WORKFLOW='.github/workflows/unified546-client-postcheck-once.yml'
GRADLE_SHA='72f44c9f8ebcb1af43838f45ee5c4aa9c5444898b3468ab3f4af7b6076c5bc3f'
ONBOARDING=b'TLC_UNIFIED_CLIENT_ONBOARDING_PASS frames=20 native_close=1'
SAFETY=b'TLC_UNIFIED_CLIENT_SAFETY_PASS frames=20 checkbox_selected=1 native_close=1 qa_only=1'
PRESSURE=b'TLC_UNIFIED_CLIENT_PRESSURE_PASS frames=20 native_confirm=1 qa_only=1'
MARK=b'TLC_UNIFIED_CLIENT_MENU_PASS frames=40 mods=11 world=0 connection=0 account=0 gpu_qualified=0'
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
ulimit -f 65536
ulimit -c 0
echo TLC_UNIFIED_CLIENT_NAMESPACE_LOOPBACK_ONLY
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs \
  --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
  env -i HOME="$3" GRADLE_USER_HOME="$4" JAVA_HOME="$5" PATH="$5/bin:/usr/bin:/bin" LANG=C.UTF-8 LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=2 \
  /bin/bash -c '
set -euo pipefail
export DISPLAY=:97 XAUTHORITY="$HOME/.tlc-xauth"
test ! -e /tmp/.X11-unix/X97 && test ! -e /tmp/.X97-lock && test ! -e "$XAUTHORITY"
umask 077
touch "$XAUTHORITY"
cookie=$(python3 -c "import secrets; print(secrets.token_hex(16))")
timeout 10s xauth -f "$XAUTHORITY" add "$DISPLAY" MIT-MAGIC-COOKIE-1 "$cookie"
echo TLC_UNIFIED_CLIENT_XAUTH_READY
Xvfb "$DISPLAY" -screen 0 960x540x24 -nolisten tcp -auth "$XAUTHORITY" >"$HOME/xvfb-private.log" 2>&1 &
display_pid=$!
cleanup(){ kill "$display_pid" 2>/dev/null || true; wait "$display_pid" 2>/dev/null || true; rm -f "$XAUTHORITY"; }
trap cleanup EXIT
ready=0
for i in $(seq 1 30); do
  kill -0 "$display_pid" || exit 3
  if TLC_COOKIE="$cookie" timeout 1s python3 - >/dev/null 2>&1 <<PY
import os,socket,struct
name=b"MIT-MAGIC-COOKIE-1"
cookie=bytes.fromhex(os.environ["TLC_COOKIE"])
padded=lambda b:b+bytes((-len(b))%4)
with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as conn:
    conn.settimeout(0.5)
    conn.connect("/tmp/.X11-unix/X97")
    conn.sendall(struct.pack("<BBHHHHH",ord("l"),0,11,0,len(name),len(cookie),0)+padded(name)+padded(cookie))
    if conn.recv(1)!=bytes([1]):raise SystemExit(2)
PY
  then ready=1; break; fi
  sleep 1
done
test "$ready" -eq 1
echo TLC_UNIFIED_CLIENT_XVFB_READY
echo TLC_UNIFIED_CLIENT_GRADLE_START
"$1" -p "$2" --offline --no-daemon --max-workers=2 --console=plain --info -Dorg.gradle.jvmargs="-Xmx768m -XX:ActiveProcessorCount=2" runClient
echo TLC_UNIFIED_CLIENT_GRADLE_DONE
' tlc-dev-display "$6" "$7"
'''
stage='gate'
def need(v):
    if not v:raise RuntimeError('refused')
def gate(lab):
    e=os.environ
    need(e.get('TLC_UNIFIED_CLIENT_ARMED')=='yes' and e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted'
        and e.get('RUNNER_OS')=='Linux' and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization'
        and e.get('GITHUB_ACTOR')=='Braoux' and e.get('GITHUB_TRIGGERING_ACTOR')=='Braoux' and e.get('GITHUB_RUN_ATTEMPT')=='1'
        and e.get('GITHUB_EVENT_NAME')=='push' and e.get('GITHUB_REF')==BRANCH and os.getuid()!=0)
    pin=e.get('TLC_UNIFIED_CLIENT_SOURCE','');head=e.get('GITHUB_SHA','')
    need(re.fullmatch(r'[0-9a-f]{40}',pin) and re.fullmatch(r'[0-9a-f]{40}',head) and pin!=head)
    need(c.git('rev-parse','HEAD')==head and c.git('rev-list','--parents','-n1','HEAD')==head+' '+pin
         and c.git('diff-tree','--no-commit-id','--name-status','--no-renames','-r','HEAD')=='A\t'+WORKFLOW
         and not c.git('status','--porcelain'))
    temp=Path(e['RUNNER_TEMP']).resolve()
    need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and lab.name.startswith('tlc-unified-client.') and lab.is_dir() and not list(lab.iterdir()))
def bounded(cmd,cwd,env,log,seconds,limit=16<<20):
    began=time.monotonic();abort=None
    def caps():
        resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_FSIZE,(256<<20,256<<20))
    with log.open('xb') as f:
        proc=subprocess.Popen(cmd,cwd=cwd,env=env,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,close_fds=True,start_new_session=True,preexec_fn=caps)
        try:
            while proc.poll() is None:
                if log.stat().st_size>limit:abort='log_limit';break
                if time.monotonic()-began>seconds:abort='deadline';break
                time.sleep(.5)
        finally:
            if proc.poll() is None or c.group_exists(proc.pid):
                if abort is None:abort='group_remaining'
                c.stop_group(proc)
            need(not c.group_exists(proc.pid) and proc.poll() is not None)
    with log.open('rb') as f:raw=f.read(limit+1)
    return proc.returncode,abort,raw
def memory_events():
    # cgroup v2 counts only: no process environment, account or filesystem output.
    path=Path('/sys/fs/cgroup/memory.events')
    try:
        vals=dict(line.split() for line in path.read_text().splitlines())
        return {key:int(vals[key]) for key in ('oom','oom_kill') if key in vals}
    except (OSError,ValueError):return {}
# Avoid materializing splitlines() for a 24 MiB flood containing millions of
# short rows. Match spans in the captured prefix; copy only a bounded nonempty
# row. Rows shorter than three bytes have no diagnostic content.
# Long rows stay private.
def diagnostic_lines(raw,limit=2048):
    for match in re.finditer(rb'[^\r\n]{3,}',raw):
        if match.end()-match.start()<=limit:
            yield match.group()

def exception_kind(error):
    # Fixed allowlist only; never export exception text or arbitrary class.
    for cls in (MemoryError,UnicodeError,OverflowError,IndexError,KeyError,TypeError,ValueError,OSError,re.error,RuntimeError,AssertionError,NameError):
        if isinstance(error,cls):return cls.__name__
    return 'OtherException'

def diagnostic_guard(part,operation):
    try:return operation()
    except Exception as error:
        print(f'TLC_UNIFIED_CLIENT_DIAGNOSTIC_REFUSED part={part} kind={exception_kind(error)}',flush=True)
        return None

# Runtime logs may contain paths, arguments, or unrelated warning text. Emit
# only bounded error types, severity, and Java symbols in known public namespaces.
_FAILURE = re.compile(rb'\b(NoSuchMethodError|NoSuchFieldError|NoClassDefFoundError|ClassNotFoundException|AbstractMethodError|IncompatibleClassChangeError|VerifyError|UnsatisfiedLinkError|ExceptionInInitializerError|BootstrapMethodError|MixinApplyError|MixinTransformerError|InvalidMixinException|InjectionError|ModLoadingException|ModLoadingIssue|OutOfMemoryError)\b')
_PUBLIC_SYMBOL = re.compile(rb'(?<![A-Za-z0-9_$.\/])(?:net[./]minecraft|net[./]neoforged|net[./]caffeinemc|com[./]mojang|dev[./]ryanhcode|com[./]sun[./]jna|org[./]lwjgl|org[./]spongepowered|com[./]simibubi|com[./]maxenonyme[./]createsubmarine|foundry[./]veil|earth[./]terrarium|com[./]teamresourceful|fr[./]tlc[./]unified)(?:[./][A-Za-z_$][A-Za-z0-9_$]{0,63}){1,12}(?![A-Za-z0-9_$.\/])')
_LEVEL = re.compile(rb'\[(?:[^\]\r\n]{0,100}/)?(FATAL|ERROR|WARN|INFO|DEBUG|TRACE)\]')
_GRAPHICS = (
    ('glfw_error',rb'\bGLFW error\b'),('missing_context',rb'Failed to create (?:window|OpenGL context)'),
    ('unsupported_graphics',rb'Unsupported graphics|GLXBad'),('shader_compile',rb'Failed to compile shader|Shader compilation failed'),
    ('shader_link',rb'Failed to link (?:shader|program)|Program link failed'),
    ('gl_error',rb'\bGL_(?:INVALID_ENUM|INVALID_VALUE|INVALID_OPERATION|OUT_OF_MEMORY|INVALID_FRAMEBUFFER_OPERATION)\b'))
def failure_fingerprints(raw):
    # Priority is fatal/error before unknown and warning/info. Dedup independently
    # of message text; suppress arbitrary strings, paths, URLs and stack payloads.
    hits={}
    counts={}
    def add(level,kind,symbol=b'-'):
        row=(level,kind,symbol.decode('ascii').replace('/','.'))
        if row not in hits and counts.get(level,0)<48:
            hits[row]=None;counts[level]=counts.get(level,0)+1
    context=None
    for line in diagnostic_lines(raw):
        # Keep the whole diagnostic bounded; ignore very long/unstructured lines.
        if len(line)>2048:context=None;continue
        level_match=_LEVEL.search(line)
        level=level_match.group(1).decode('ascii') if level_match else 'UNKNOWN'
        match=_FAILURE.search(line)
        if match:
            kind=match.group(1).decode('ascii')
            context=(level,kind,0)
            symbols=[m.group() for m in _PUBLIC_SYMBOL.finditer(line[match.end():]) if len(m.group())<=160][:3]
            for symbol in symbols or [b'-']:add(level,kind,symbol)
        elif context and re.match(rb'\s*at\s+',line) and context[2]<4:
            level,kind,n=context;context=(level,kind,n+1)
            for m in _PUBLIC_SYMBOL.finditer(line):
                if len(m.group())<=160:add(level,kind,m.group());break
        else:context=None
        for kind,pattern in _GRAPHICS:
            if re.search(pattern,line,re.I):add(level,kind)
    priority={'FATAL':0,'ERROR':1,'UNKNOWN':2,'WARN':3,'INFO':4,'DEBUG':5,'TRACE':6}
    return sorted(hits,key=lambda row:priority[row[0]])[:24]
def private_diagnostic_log(path,limit=4<<20):
    # Only the fresh synthetic project may be inspected; refuse symlinks,
    # non-regular files and oversized diagnostics instead of copying them.
    try:
        if path.resolve()!=path or not stat.S_ISREG(path.lstat().st_mode) or path.stat().st_size>limit:return b''
        with path.open('rb') as f:raw=f.read(limit+1)
        return raw if len(raw)<=limit else b''
    except OSError:return b''
# Deliberately fixed public library families and error signatures. The failed
# run emitted UnsatisfiedLinkError without a Java symbol; never print its free
# text (native loader messages often include absolute cache paths).
_NATIVE_EVIDENCE = (
    ('lwjgl',rb'\blib(?:lwjgl|lwjgl_opengl|lwjgl_glfw|lwjgl_openal|lwjgl_stb|lwjgl_jemalloc)\.so(?:\.\d+)*\b'),
    ('glfw',rb'\blibglfw\.so(?:\.\d+)*\b'),('opengl',rb'\blib(?:GL|GLX|GLdispatch|OpenGL|EGL)\.so(?:\.\d+)*\b'),
    ('x11',rb'\blib(?:X11|Xext|Xrandr|Xcursor|Xinerama|Xi|Xxf86vm|xcb)\.so(?:\.\d+)*\b'),
    ('openal',rb'\blibopenal\.so(?:\.\d+)*\b'),
    ('speech',rb'\b(?:lib)?(?:flite(?:_[A-Za-z0-9_]+)?|speechd|espeak(?:-ng)?)\.so(?:\.\d+)*\b'),
    ('sound_system',rb'\blib(?:asound|pulse(?:-simple)?|jack|pipewire-0\.3)\.so(?:\.\d+)*\b'),
    ('desktop_system',rb'\blib(?:xkbcommon(?:-x11)?|dbus-1)\.so(?:\.\d+)*\b'),('wayland',rb'\blibwayland(?:-client|-cursor|-egl)?\.so(?:\.\d+)*\b'),
    ('udev',rb'\blibudev\.so(?:\.\d+)*\b'),('cxx_runtime',rb'\blib(?:stdc\+\+|gcc_s)\.so(?:\.\d+)*\b'),
    ('libc',rb'\blib(?:c|m|dl|pthread)\.so(?:\.\d+)*\b'),('vulkan',rb'\blibvulkan\.so(?:\.\d+)*\b'),
    ('sable_rapier',rb'\b(?:lib)?(?:sable[_-]?native|rapier[_-]?(?:jni|java|native)?|rapier)\b'))
_NATIVE_REASONS = (
    ('missing_library_path',rb'java\.library\.path|Failed to locate library'),
    ('missing_shared_object',rb'cannot open shared object file|No such file or directory'),
    ('undefined_symbol',rb'undefined symbol|symbol lookup error'),
    ('abi_version',rb'GLIBCXX_[0-9.]+|GLIBC_[0-9.]+|wrong ELF class|ELFCLASS(?:32|64)'),
    ('permission',rb'Permission denied|Operation not permitted|failed to map segment'),
    ('classloader',rb'already loaded in another classloader|already loaded in another class loader'),
    ('native_method',rb'Native method not found|Native Library .*not found'))
def linker_fingerprints(raw):
    # Only exact relevant exception lines, including a nested caused-by line. A fixed
    # context label is evidence of log proximity, not a causal thread match.
    found=set();thread='unknown';level='UNKNOWN'
    for line in diagnostic_lines(raw):
        if len(line)>2048:continue
        header=re.search(rb'\[([^\]/\r\n]{1,100})/(FATAL|ERROR|WARN|INFO|DEBUG|TRACE)\]',line)
        if header:
            level=header.group(2).decode('ascii')
            name=header.group(1).lower()
            thread='render' if name==b'render thread' else 'main' if name==b'main' else 'modload' if name.startswith(b'modloading-worker') else 'other'
        if not re.search(rb'\bUnsatisfiedLinkError\b',line):continue
        names=[name for name,pattern in _NATIVE_EVIDENCE if re.search(pattern,line,re.I)]
        reasons=[name for name,pattern in _NATIVE_REASONS if re.search(pattern,line,re.I)]
        names=names or ['unknown'];reasons=reasons or ['unknown']
        for library in names:
            for reason in reasons:
                if len(found)<48:found.add((thread,level,library,reason))
    return sorted(found)[:24]

# Two-pass bounded heavy hitters: public logger/exception/stack symbols only.
# Counts are exact for shortlisted signatures in the captured prefix, not totals
# for a stopped process or a guarantee of causality. No raw fields or hashes.
def repeat_fingerprints(raw):
    def signatures():
        context=('unknown','UNKNOWN')
        for line in diagnostic_lines(raw):
            if len(line)>2048:continue
            level_match=None
            header=re.search(rb'\[([^\]/\r\n]{1,100})/(FATAL|ERROR|WARN|INFO|DEBUG|TRACE)\]',line)
            if header:
                name=header.group(1).lower()
                thread='render' if name==b'render thread' else 'main' if name==b'main' else 'modload' if name.startswith(b'modloading-worker') else 'other'
                context=(thread,header.group(2).decode('ascii'))
            elif (level_match:=_LEVEL.search(line)):
                context=('unknown',level_match.group(1).decode('ascii'))
            match=_FAILURE.search(line)
            stack=re.match(rb'\s*at\s+',line)
            if match:
                kind=match.group(1).decode('ascii')
            elif stack:
                kind='stack'
            elif (graphic:=next((name for name,pattern in _GRAPHICS if re.search(pattern,line,re.I)),None)):
                kind=graphic
            elif (header or level_match) and context[1] in ('ERROR','FATAL','WARN'):
                kind='logger'
            else:continue
            start=match.end() if match else 0
            symbol=next((m.group().decode('ascii').replace('/','.') for m in _PUBLIC_SYMBOL.finditer(line[start:]) if len(m.group())<=160),'-')
            yield (*context,kind,symbol)
    candidates={}
    for row in signatures():
        if row in candidates:candidates[row]+=1
        elif len(candidates)<64:candidates[row]=1
        else:
            for key in list(candidates):
                candidates[key]-=1
                if not candidates[key]:del candidates[key]
    exact=dict.fromkeys(candidates,0)
    for row in signatures():
        if row in exact:exact[row]+=1
    return sorted(((row,count) for row,count in exact.items() if count>=2),key=lambda x:(-x[1],x[0]))[:12]
def report_fingerprints(raw,source):
    def failures():
        for level,kind,symbol in failure_fingerprints(raw):
            print(f'TLC_UNIFIED_CLIENT_FINGERPRINT source={source} level={level} kind={kind} symbol={symbol}',flush=True)
    def linker():
        for thread,level,library,reason in linker_fingerprints(raw):
            print(f'TLC_UNIFIED_CLIENT_LINKER source={source} context_thread={thread} context_level={level} family={library} reason={reason}',flush=True)
    def repeats():
        for (thread,level,kind,symbol),count in repeat_fingerprints(raw):
            print(f'TLC_UNIFIED_CLIENT_REPEAT source={source} context_thread={thread} context_level={level} kind={kind} symbol={symbol} count={count}',flush=True)
    diagnostic_guard('failure_'+source,failures)
    diagnostic_guard('linker_'+source,linker)
    diagnostic_guard('repeat_'+source,repeats)
_WATCH_PATTERN=re.compile(rb'TLC_CLIENT_WATCH sample=(?:[1-9]|1[012]) state=(?:ABSENT|NEW|RUNNABLE|BLOCKED|WAITING|TIMED_WAITING|TERMINATED) family=(?:none|speech_or_jna|graphics|network_or_auth|veil|sodium|sable_or_aeronautics|resource_reload|screen|mod_loader|concurrency|other) screen=(?:none|other|onboarding|safety|pressure|title)')
def watch_fingerprints(raw):
    # The Java probe emits fixed labels. Refuse duplicates/excess and
    # non-exact rows; do not echo arbitrary JVM or library content.
    result=[]
    for line in diagnostic_lines(raw):
        if _WATCH_PATTERN.fullmatch(line):
            if line not in result and len(result)<12:result.append(line)
    return result
_SCREEN_CLASS=rb'[A-Za-z_$][A-Za-z0-9_$]*(?:\.[A-Za-z_$][A-Za-z0-9_$]*)*'
_SCREEN_KEY=rb'(?:none|other|(?:menu|gui|title|options|accessibility|multiplayer|connect|disconnect|resourcePack|neoforge|fml|forge|create|create_submarine|sodium|veil|sable)\.[A-Za-z0-9_.-]{1,90})'
_SCREEN_PATTERN=re.compile(rb'TLC_CLIENT_SCREEN event='+_SCREEN_CLASS+rb' actual='+_SCREEN_CLASS+rb' overlay='+_SCREEN_CLASS+rb' key='+_SCREEN_KEY)
def screen_fingerprints(raw):
    result=[]
    for line in diagnostic_lines(raw):
        if len(line)<=650 and _SCREEN_PATTERN.fullmatch(line) and line not in result and len(result)<8:
            if all(len(x.split(b'=',1)[1])<=160 for x in line.split()[1:]):result.append(line)
    return result
_PHASE_PATTERN=re.compile(rb'TLC_CLIENT_PHASE stage=(?:first_render|safety_observed|safety_callback_enter|safety_callback_return|pressure_observed|pressure_widget_verified|pressure_callback_enter|pressure_callback_return) screen=(?:none|other|onboarding|safety|pressure|title)')
def phase_fingerprints(raw):
    result=[]
    stages=set()
    for line in diagnostic_lines(raw):
        if _PHASE_PATTERN.fullmatch(line):
            stage=line.split()[1]
            if stage not in stages:
                result.append(line);stages.add(stage)
    return result
def observation(raw):
    patterns={'mixin':rb'MixinApplyError|MixinTransformerError|InvalidMixinException|InjectionError',
        'linkage':rb'NoSuchMethodError|NoClassDefFoundError|ClassNotFoundException|NoSuchFieldError',
        'dependency':rb'Missing or unsupported mandatory dependencies|ModLoadingException|ModLoadingIssue',
        'graphics':rb'OpenGL|GLFW error|Unsupported graphics|GLXBad|Failed to create window',
        'gradle_resolution':rb'Could not resolve|Could not download|No cached version',
        'compile':rb'ClientMenuProof\.java:\d+: error:','memory':rb'OutOfMemoryError','xvfb':rb'xvfb-run: error'}
    codes=[key for key,pattern in patterns.items() if re.search(pattern,raw,re.I)]
    stages={'namespace':rb'TLC_UNIFIED_CLIENT_NAMESPACE_LOOPBACK_ONLY','xauth':rb'TLC_UNIFIED_CLIENT_XAUTH_READY','display':rb'TLC_UNIFIED_CLIENT_XVFB_READY','gradle_start':rb'TLC_UNIFIED_CLIENT_GRADLE_START','gradle':rb'Gradle [0-9]|Gradle Daemon|Starting process',
        'run_task':rb'Task :runClient','minecraft':rb'ModLauncher running|Minecraft launch target|Launch target',
        'render_thread':rb'Render thread','title':rb'TLC_UNIFIED_CLIENT_MENU_PASS'}
    print('TLC_UNIFIED_CLIENT_OBSERVATION bytes='+str(len(raw))+' '+','.join(k+'='+str(int(bool(re.search(v,raw,re.I)))) for k,v in stages.items()),flush=True)
    print('TLC_UNIFIED_CLIENT_DIAGNOSTIC categories='+','.join(codes or ['unknown']),flush=True)
def report_screen_phases(raw):
    for mark in phase_fingerprints(raw)+screen_fingerprints(raw)+watch_fingerprints(raw):print(mark.decode('ascii'),flush=True)

def report_markers(raw):
    emitted=set()
    for line in diagnostic_lines(raw):
        # Report only synthetic diagnostic marker / bounded Java class symbol.
        if line.strip() in (b'TLC_UNIFIED_CLIENT_REFUSED stage=versions',b'TLC_UNIFIED_CLIENT_REFUSED stage=unexpected_world',b'TLC_UNIFIED_CLIENT_REFUSED stage=stable_other_screen',b'TLC_UNIFIED_CLIENT_REFUSED stage=safety_widget',b'TLC_UNIFIED_CLIENT_REFUSED stage=pressure_widget',ONBOARDING,SAFETY,PRESSURE):
            if line.strip() not in emitted:
                emitted.add(line.strip());print(line.strip().decode('ascii'),flush=True)
        if re.fullmatch(rb'\s*symbol:\s+(?:method|variable|class) [A-Za-z0-9_$.(), <>\[\]?]+',line):
            row=line.strip().decode('ascii')[:180]
            if row not in emitted and len(emitted)<32:
                emitted.add(row);print('TLC_UNIFIED_CLIENT_COMPILE_SYMBOL '+row,flush=True)

def diagnostics(raw):
    # Print bounded receipt before reading any diagnostic content. Each
    # diagnostic section can fail independently without hiding the outcome.
    print(f'TLC_UNIFIED_CLIENT_DIAGNOSTIC_START bytes={len(raw)}',flush=True)
    diagnostic_guard('observation',lambda:observation(raw))
    diagnostic_guard('screens',lambda:report_screen_phases(raw))
    diagnostic_guard('markers',lambda:report_markers(raw))
    diagnostic_guard('fingerprints',lambda:report_fingerprints(raw,'console'))

def render_markers(raw):
    # Only the six exact routes may pass; do not allocate a row list for
    # every line, or unbounded marker suffixes. A tenth marker can never pass.
    marks=[];prefix=b'TLC_UNIFIED_CLIENT_';start=0
    while (at:=raw.find(prefix,start))>=0:
        if len(marks)>=9:return None
        ends=[pos for separator in (b'\n',b'\r') if (pos:=raw.find(separator,at))>=0]
        end=min(ends,default=len(raw))
        if end-at>2048:return None
        marks.append(raw[at:end].strip());start=end+1
    expected=[b'TLC_UNIFIED_CLIENT_NAMESPACE_LOOPBACK_ONLY',b'TLC_UNIFIED_CLIENT_XAUTH_READY',b'TLC_UNIFIED_CLIENT_XVFB_READY',b'TLC_UNIFIED_CLIENT_GRADLE_START',MARK,b'TLC_UNIFIED_CLIENT_GRADLE_DONE']
    if marks==expected:return 'direct'
    if marks==expected[:4]+[ONBOARDING]+expected[4:]:return 'onboarding_closed'
    if marks==expected[:4]+[SAFETY]+expected[4:]:return 'deep_seas_safety_closed'
    if marks==expected[:4]+[ONBOARDING,SAFETY]+expected[4:]:return 'onboarding_and_safety_closed'
    if marks==expected[:4]+[SAFETY,PRESSURE]+expected[4:]:return 'deep_seas_safety_pressure_closed'
    if marks==expected[:4]+[ONBOARDING,SAFETY,PRESSURE]+expected[4:]:return 'onboarding_safety_pressure_closed'
    return None
def render_outcome(q,abort,raw):
    print(f'TLC_UNIFIED_CLIENT_RENDER_OUTCOME bytes={len(raw)} reason={abort or "none"} exit={q}',flush=True)
    route=None if q!=0 or abort else diagnostic_guard('route',lambda:render_markers(raw))
    routes={'direct','onboarding_closed','deep_seas_safety_closed','onboarding_and_safety_closed','deep_seas_safety_pressure_closed','onboarding_safety_pressure_closed'}
    if not isinstance(route,str) or route not in routes:
        print(f'TLC_UNIFIED_CLIENT_NOT_PROVEN reason={abort or "exit_or_marker"} exit={q}',flush=True)
        return None
    # Native route observed, NOT yet qualified. Post-render mod and data
    # checks below must all pass before printing the final menu marker.
    print('TLC_UNIFIED_CLIENT_ROUTE_OBSERVED route='+route+' qualified=0',flush=True)
    return route

def pressure_config_ok(raw):
    return re.findall(rb'(?m)^\s*pressureModel\s*=\s*"([A-Z]+)"\s*$',raw)==[b'HYBRID']
# Official Mojang 1.21.1 client (SHA1 30c73b1c5da787909b2f73340419fdf13b9def88),
# mappings (SHA1 2244b6f072256667bcd9a73df124d6c58de77992):
# Minecraft constructor fgo offsets 1094(new LevelStorageSource),1099("saves"),
# 1102(Path.resolve),1124(LevelStorageSource.<init>); erf ctor offset 11 calls
# FileUtil.createDirectoriesSafe (v.c), offset 29 invokes Files.createDirectories.
# An empty ordinary saves directory is therefore a native startup side effect,
# not a saved world. Never admit even one descendant or alternate path.
ACCOUNT_PATHS=('launcher_accounts.json','launcher_profiles.json','launcher_profiles_microsoft_store.json',
               'launcher_msa_credentials.bin','usercache.json','usernamecache.json')
SERVER_PATHS=('servers.dat','servers.dat_old')
POST_GATES=frozenset(('run_root','mod_pins','server_paths','account_paths','saves','pressure_config','phase_evidence'))

def run_root(run):
    st=run.lstat();need(stat.S_ISDIR(st.st_mode) and run.resolve()==run and run.is_absolute())

def absent_paths(run,names):
    # lstat rejects dangling links as well as regular existing paths.
    for name in names:
        try:(run/name).lstat()
        except FileNotFoundError:pass
        else:need(False)
    forbidden={n.casefold() for n in names}
    with os.scandir(run) as entries:
        for i,item in enumerate(entries):
            need(i<8192 and item.name.casefold() not in forbidden)

def saves_state(run,*,allow_empty):
    # No alias name, links, save directories, hidden files or traversal
    # errors. Open directory without following links and compare identity
    # before/after a truly empty scan. Only the exact post-render path may
    # exist, because of the pinned native constructor behavior above.
    with os.scandir(run) as entries:
        for i,item in enumerate(entries):
            need(i<8192 and (item.name.casefold()!='saves' or item.name=='saves'))
    p=run/'saves'
    try:before=p.lstat()
    except FileNotFoundError:return 'absent'
    need(allow_empty and stat.S_ISDIR(before.st_mode) and p.resolve()==p)
    def stamp(st):return (st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        need(stamp(os.fstat(fd))==stamp(before))
        with os.scandir(fd) as entries:need(next(entries,None) is None)
        need(stamp(os.fstat(fd))==stamp(before) and stamp(p.lstat())==stamp(before))
    finally:os.close(fd)
    return 'empty'

def postcheck(gate,operation):
    global stage
    need(gate in POST_GATES);stage='post_render_'+gate
    try:result=operation()
    except Exception as error:
        print(f'TLC_UNIFIED_CLIENT_POSTCHECK_REFUSED gate={gate} kind={exception_kind(error)}',flush=True)
        print(f'TLC_UNIFIED_CLIENT_NOT_PROVEN reason=postcheck_{gate} exit=0',flush=True)
        raise
    print(f'TLC_UNIFIED_CLIENT_POSTCHECK gate={gate} status=pass',flush=True)
    return result

def post_render(run,index,route,raw):
    postcheck('run_root',lambda:run_root(run))
    postcheck('mod_pins',lambda:verify(run/'mods',index))
    postcheck('server_paths',lambda:absent_paths(run,SERVER_PATHS))
    postcheck('account_paths',lambda:absent_paths(run,ACCOUNT_PATHS))
    state=postcheck('saves',lambda:saves_state(run,allow_empty=True))
    print('TLC_UNIFIED_CLIENT_SAVE_SCOPE state='+state+' entries=0',flush=True)
    if route in {'deep_seas_safety_pressure_closed','onboarding_safety_pressure_closed'}:
        postcheck('pressure_config',lambda:need(pressure_config_ok(private_diagnostic_log(run/'config'/'create_submarine-server.toml',65536))))
        print('TLC_UNIFIED_CLIENT_PRESSURE_CONFIG model=HYBRID synthetic=1',flush=True)
    return postcheck('phase_evidence',lambda:phase_fingerprints(raw))

def main(lab):
    global stage
    gate(lab);os.umask(0o077)
    stage='tools';java=Path(os.environ['JAVA_HOME_21_X64']).resolve();need((java/'bin/javac').is_file())
    missing=[x for x in ('curl','unzip','Xvfb','xauth','python3','sudo','unshare') if not shutil.which(x)]
    if missing:print('TLC_UNIFIED_CLIENT_TOOLS_MISSING '+','.join(missing),flush=True)
    need(not missing)
    home=lab/'home';home.mkdir();gh=lab/'gradle-home';gh.mkdir()
    env={'HOME':str(home),'GRADLE_USER_HOME':str(gh),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'}
    stage='project';project=lab/'project';project.mkdir()
    for name in ('settings.gradle','build.gradle'):shutil.copyfile(HERE/name,project/name)
    shutil.copytree(HERE/'src',project/'src')
    run=project/'run';run.mkdir()
    index=prefetch(run/'mods',r.fetch);verify(run/'mods',index)
    candidate=pack_bytes(index);r.exclusive(lab/'candidate-index-only.mrpack',candidate)
    print('TLC_UNIFIED_CLIENT_INDEX sha256='+hashlib.sha256(candidate).hexdigest()+' jars=10 playable=0',flush=True)
    # No account data, saves, servers.dat or quick-play flags in the test instance.
    r.exclusive(run/'options.txt',b'fullscreen:false\nrenderDistance:4\nsimulationDistance:4\nmaxFps:60\nonboardAccessibility:true\n')
    stage='gradle_download';z=lab/'gradle.zip'
    q,abort,raw=bounded(['curl','-fsSL','--retry','2','--max-time','150','https://services.gradle.org/distributions/gradle-9.2.1-bin.zip','-o',str(z)],lab,env,lab/'gradle-download.log',180)
    need(q==0 and abort is None and r.sha(z)==GRADLE_SHA)
    q,abort,raw=bounded(['unzip','-q',str(z),'-d',str(lab)],lab,env,lab/'gradle-unzip.log',90)
    need(q==0 and abort is None);gradle=lab/'gradle-9.2.1/bin/gradle';need(gradle.is_file())
    stage='dev_prefetch'
    base=[str(gradle),'-p',str(project),'--no-daemon','--max-workers=2']
    q,abort,raw=bounded(base+['classes','prepareClientRun','tlcPrefetchRuntimeClasspath'],project,env,lab/'prefetch.log',900)
    if q!=0 or abort:diagnostics(raw);need(False)
    q,abort,raw=bounded(base+['--offline','classes','prepareClientRun','tlcPrefetchRuntimeClasspath'],project,env,lab/'offline.log',240)
    if q!=0 or abort:diagnostics(raw);need(False)
    verify(run/'mods',index)
    stage='pre_render_scope';run_root(run);absent_paths(run,SERVER_PATHS);absent_paths(run,ACCOUNT_PATHS);saves_state(run,allow_empty=False)
    stage='render'
    cmd=['timeout','--kill-after=15s','360s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc','/bin/bash','-c',NS,
         'tlc-dev-client',str(os.getuid()),str(os.getgid()),str(home),str(gh),str(java),str(gradle),str(project)]
    mem_before=memory_events();began=time.monotonic()
    q,abort,raw=bounded(cmd,project,env,lab/'render-private.log',390,24<<20)
    mem_after=memory_events()
    print('TLC_UNIFIED_CLIENT_RENDER_BUDGET seconds='+str(round(time.monotonic()-began))+' '+','.join(k+'_delta='+str(max(0,mem_after[k]-mem_before[k])) for k in sorted(mem_before.keys()&mem_after.keys())),flush=True)
    # Report the observed process outcome before any potentially failing parse.
    # An aborted process is never eligible for a marker route, even if it
    # printed a menu marker. Diagnostic exceptions cannot mask this refusal.
    route=render_outcome(q,abort,raw)
    if route is None:
        diagnostic_guard('console',lambda:diagnostics(raw))
        def supplemental():
            latest=private_diagnostic_log(run/'logs'/'latest.log')
            if latest:diagnostic_guard('latest',lambda:report_fingerprints(latest,'latest'))
            crash_dir=run/'crash-reports'
            if crash_dir.is_dir() and crash_dir.resolve()==crash_dir:
                for path in sorted(crash_dir.glob('crash-*.txt'))[-2:]:
                    crash=private_diagnostic_log(path)
                    if crash:diagnostic_guard('crash',lambda:report_fingerprints(crash,'crash'))
        diagnostic_guard('supplemental',supplemental);need(False)
    phases=post_render(run,index,route,raw)
    stage='post_render_complete'
    for mark in phases:print(mark.decode('ascii'),flush=True)
    if route in {'onboarding_closed','onboarding_and_safety_closed','onboarding_safety_pressure_closed'}:print(ONBOARDING.decode(),flush=True)
    if route in {'deep_seas_safety_closed','onboarding_and_safety_closed','deep_seas_safety_pressure_closed','onboarding_safety_pressure_closed'}:print(SAFETY.decode(),flush=True)
    if route in {'deep_seas_safety_pressure_closed','onboarding_safety_pressure_closed'}:print(PRESSURE.decode(),flush=True)
    print(MARK.decode(),flush=True)
    print('TLC_UNIFIED_CLIENT_MENU_ROUTE '+route,flush=True)
    print('TLC_UNIFIED_CLIENT_DEV_COMPLETE clean_exit=1 exact_mods=10 world=0 account=0 release=0',flush=True)
if __name__=='__main__':
    try:need(len(sys.argv)==2);main(Path(sys.argv[1]))
    except Exception as error:print(f'TLC_UNIFIED_CLIENT_NATIVE_REFUSED stage={stage} kind={exception_kind(error)}',file=sys.stderr,flush=True);raise SystemExit(2)

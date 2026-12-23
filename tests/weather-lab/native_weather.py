#!/usr/bin/env python3
"""Exact owned hosted weather smoke / cold candidate. No actors or release."""
import hashlib,importlib.util,json,os,re,resource,secrets,shutil,signal,stat,subprocess,sys,time
from pathlib import Path
from urllib.parse import urlparse
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from parse_weather import parse,MAX_LOG,MARKS
import weather_archive as archive
B=Path(__file__).resolve().parent
REPO=B.parent.parent
HELPER=B.parent/'rail-station-native/run.py'
if hashlib.sha256(HELPER.read_bytes()).hexdigest()!='679c163fc6586efa371f28ecb9de6d7ee1afac08e2c51081bf7099ff22c2f116':
    raise RuntimeError('exact reviewed helper refused')
spec=importlib.util.spec_from_file_location('rail_native_compile_helpers',HELPER)
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
WORLD='tlc-weather-lab'
BRANCH='refs/heads/ci/516-weather-native-archive-witness-once-20261223'
WORKFLOW='.github/workflows/weather516-native-archive-witness-once.yml'
SRC=B/'src/main/java/fr/tlc/weather/lab'
META=B/'src/main/resources/META-INF/neoforge.mods.toml'
PINS={SRC/'WeatherLab.java':'b47dc3af28f29f587a38613fc1dd75a567dd439d0aef05ed9cd0818b8fef769d',
      SRC/'WeatherLabMod.java':'e2d6f219415ee62f1988607d953ddbbab783ae0dc1c08b1d98e9d119847b63ed',
      META:'913f5a3ab83cdc2c0e488d1187f8d458dfbd4f7c88276d035674c463e24da507'}
STAGES={'host_gate','source_pins','prefetch','compile','seed_root','native_launch','native_poll','native_cleanup','native_log','native_parse','seed_inventory','clean_copy','cold_root','cold_extract','post_integrity','source_recheck','checkpoint'}
REASONS={'guard_or_io','native_launch','poll_error','log_limit','runtime_deadline','world_root','world_link','world_race','world_entries','world_size','world_file_size','world_depth','world_io','group_remaining','cleanup_permission','cleanup_refused','log_read','parser_refused','native_abort','prefetch_launch','prefetch_timeout','prefetch_log_limit','prefetch_scratch','prefetch_cleanup','prefetch_exit'}
# Archive helper reasons are internal fixed labels, not exception messages.
# Expose only this explicit finite set and a fixed, metadata-only path family
# witness after a stopped seed has already refused. Never turn diagnostics into
# archive admission and never print a filename, path, coordinate, or payload.
ARCHIVE_REASONS=frozenset({
    'archive_guard','root','private_payload','path_family','non_overworld_sublevel',
    'directory_family','file_depth','data_filename','region_filename','sublevel_filename',
    'non_overworld_sublevel_nonempty','non_overworld_sublevel_race','non_overworld_sublevel_io',
    'file_family','sable_unexpected_body','traversal_io','traversal_root','entry_bound_or_name',
    'case_alias','link','entry_type_or_link','lock_size','lock_bytes_or_race','serverconfig_readme',
    'byte_bound','file_race','copy_hash_mismatch','archive_source_drift','tar_member_mismatch',
    'tar_member_missing','extract_hash_mismatch',
})
ARCHIVE_PATH_REASONS=frozenset({
    'path_family','non_overworld_sublevel','directory_family','file_depth',
    'data_filename','region_filename','sublevel_filename','file_family',
})
ARCHIVE_PATH_FAMILIES=frozenset({'data','entities','region','poi','sublevels','serverconfig','datapacks','other'})
def archive_reason(f):
    reason=getattr(f,'reason',None)
    return ('archive_'+reason) if type(reason) is str and reason in ARCHIVE_REASONS and reason!='archive_guard' else 'archive_guard'
def archive_path_family(rel):
    # The fixed candidate is grounded in the already qualified Create train
    # archive and the pinned RailwaySavedData class, not in this failed run.
    # This is a label for presence of an actual rejected path, not admission.
    if rel=='data/create_tracks.dat':return 'known_create_railway_data'
    parts=rel.split('/')
    scope='vanilla_dimension' if parts[0] in ('DIM1','DIM-1') else 'overworld'
    if scope=='vanilla_dimension':parts=parts[1:]
    family=parts[0] if parts and parts[0] in ARCHIVE_PATH_FAMILIES else 'other'
    return scope+'_'+family
def rejected_archive_path_family(root,reason):
    # Run only on a stopped zero-actor seed after the original inventory
    # has rejected a path predicate. This never reads or hashes file contents.
    if type(reason) is not str or reason not in ARCHIVE_PATH_REASONS:return 'not_applicable'
    try:
        if not (root.is_absolute() and root.resolve()==root and root.is_dir()):return 'diagnostic_refused'
        saved=root.lstat();seen=set();families=set()
        for i,p in enumerate(archive.strict_paths(root),1):
            rel=p.relative_to(root).as_posix()
            if i>archive.COUNT or len(rel)>300 or re.fullmatch(r'[A-Za-z0-9_./+!\\-]+',rel) is None or rel.casefold() in seen:
                return 'diagnostic_refused'
            seen.add(rel.casefold())
            st=p.lstat()
            directory=stat.S_ISDIR(st.st_mode)
            if p.resolve()!=p or stat.S_ISLNK(st.st_mode) or getattr(st,'st_file_attributes',0)&0x400 or not (directory or stat.S_ISREG(st.st_mode) and st.st_nlink==1):
                return 'diagnostic_refused'
            try:archive.world_path(rel,directory)
            except archive.ArchiveRefusal as f:
                # Any private payload or other unexpected refusal makes this
                # advisory witness unavailable; never expose or inspect it.
                if f.reason!=reason:return 'diagnostic_refused'
                families.add(archive_path_family(rel))
        after=root.lstat()
        if root.resolve()!=root or (saved.st_dev,saved.st_ino,saved.st_mtime_ns,saved.st_ctime_ns)!=(after.st_dev,after.st_ino,after.st_mtime_ns,after.st_ctime_ns):
            return 'diagnostic_refused'
        return next(iter(families)) if len(families)==1 else 'multiple_families' if families else 'not_observed'
    except Exception:return 'diagnostic_refused'
stage='host_gate'
class Refusal(Exception):
    def __init__(self,reason):self.reason=reason if reason in REASONS else "guard_or_io"
def mark(value):
    global stage
    if value not in STAGES:raise Refusal("guard_or_io")
    stage=value
def need_budget(condition,reason):
    if not condition:raise Refusal(reason)
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_WEATHER_NAMESPACE_LOOPBACK_ONLY
ulimit -f 65536
ulimit -c 0
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs \
  --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
  env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
  "$4/bin/java" -Xms1G -Xmx3G -Dtlc.weather.mode=smoke \
  -Dtlc.weather.nonce="$6" -Dtlc.weather.root="$5" \
  @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''
def live_world_budget(root,max_total=256<<20,max_file=64<<20,max_entries=4096,scandir=os.scandir,opener=os.open):
    # Mutable live metadata only; strict stopped snapshot later. Only disappearance
    # during a normal atomic save rename is reconsidered at next scan.
    need_budget(root.is_absolute() and root.resolve()==root,"world_root")
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
    count=total=0
    def same(a,b):return (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino)
    def walk(fd,depth):
        nonlocal count,total
        need_budget(depth<=128,"world_depth")
        with scandir(fd) as listing:
            for entry in listing:
                count+=1;need_budget(count<=max_entries,"world_entries")
                try:st=entry.stat(follow_symlinks=False)
                except FileNotFoundError:continue
                if stat.S_ISDIR(st.st_mode):
                    try:child=opener(entry.name,flags,dir_fd=fd)
                    except FileNotFoundError:continue
                    except OSError:raise Refusal("world_race")
                    try:
                        opened=os.fstat(child)
                        need_budget(stat.S_ISDIR(opened.st_mode) and same(st,opened),"world_race")
                        walk(child,depth+1)
                    finally:os.close(child)
                elif stat.S_ISREG(st.st_mode):
                    need_budget(st.st_nlink==1,"world_link")
                    need_budget(st.st_size<=max_file,"world_file_size")
                    total+=st.st_size;need_budget(total<=max_total,"world_size")
                else:raise Refusal("world_link")
    try:fd=opener(root,flags)
    except OSError:raise Refusal("world_root")
    try:
        initial=os.fstat(fd);need_budget(stat.S_ISDIR(initial.st_mode),"world_root")
        walk(fd,0)
        try:current=os.lstat(root)
        except OSError:raise Refusal("world_race")
        need_budget(stat.S_ISDIR(current.st_mode) and same(initial,current) and root.resolve()==root,"world_race")
    except Refusal:raise
    except OSError:raise Refusal("world_io")
    finally:os.close(fd)
    return total,count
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
    except subprocess.TimeoutExpired:raise RuntimeError('group cleanup failed')
    until=time.monotonic()+3
    while group_exists(proc.pid) and time.monotonic()<until:time.sleep(.05)
    r.need(not group_exists(proc.pid))

# Official installer phase ONLY. Keep the pinned helper fetch functions and
# Core/installer bytes, but own the process group and bound disk/output.
INSTALL_LOG_MAX=8<<20
INSTALL_TREE_MAX=2<<30
INSTALL_FILE_MAX=128<<20
INSTALL_ENTRY_MAX=16000
INSTALL_TIMEOUT=420
def installer_budget(d,home,log):
    need_budget(log.is_file() and log.resolve()==log and log.stat().st_nlink==1,"prefetch_scratch")
    need_budget(log.stat().st_size<=INSTALL_LOG_MAX,"prefetch_log_limit")
    try:
        a,na=live_world_budget(d,INSTALL_TREE_MAX,INSTALL_FILE_MAX,INSTALL_ENTRY_MAX)
        b,nb=live_world_budget(home,INSTALL_TREE_MAX,INSTALL_FILE_MAX,INSTALL_ENTRY_MAX)
    except Refusal:raise Refusal("prefetch_scratch")
    need_budget(a+b<=INSTALL_TREE_MAX and na+nb<=INSTALL_ENTRY_MAX,"prefetch_scratch")
def run_installer(lab,java,d,jar):
    home=lab/'home';log=lab/'install-private.log'
    cmd=[str(java/'bin/java'),'-jar',jar.name,'--installServer']
    def limit():
        resource.setrlimit(resource.RLIMIT_FSIZE,(INSTALL_FILE_MAX,INSTALL_FILE_MAX))
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    began=time.monotonic();abort=None
    with log.open('xb') as f:
        try:
            proc=subprocess.Popen(cmd,cwd=d,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,
              close_fds=True,start_new_session=True,preexec_fn=limit,
              env={'HOME':str(home),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
        except (OSError,subprocess.SubprocessError):raise Refusal("prefetch_launch")
        try:
            while proc.poll() is None:
                if time.monotonic()-began>INSTALL_TIMEOUT:abort="prefetch_timeout";break
                installer_budget(d,home,log)
                time.sleep(.5)
        except Refusal as f:abort=f.reason
        except Exception:abort="prefetch_scratch"
        finally:
            # Even a successful installer parent must have no surviving child
            # in its owned process group before any further execution.
            if proc.poll() is None or group_exists(proc.pid):
                if abort is None:abort="prefetch_cleanup"
                try:stop_group(proc)
                except Exception:raise Refusal("prefetch_cleanup")
            if group_exists(proc.pid) or proc.poll() is None:raise Refusal("prefetch_cleanup")
    if abort is not None:raise Refusal(abort)
    installer_budget(d,home,log)
    need_budget(proc.returncode==0,"prefetch_exit")
def prefetch(lab,java):
    d=lab/'installed';d.mkdir()
    jar=d/'installer.jar'
    r.exclusive(jar,r.fetch(r.INSTALLER,'maven.neoforged.net',32<<20));r.need(r.sha(jar)==r.INSTALLER_HASH)
    run_installer(lab,java,d,jar)
    r.need((d/r.ARGS).is_file() and r.sha(jar)==r.INSTALLER_HASH)
    mods=lab/'core';mods.mkdir()
    # Same exact Modrinth pin, length, SHA512 and SHA256 checks as reviewed helper.
    for version,(name,h) in r.CORE.items():
        data=json.loads(r.fetch('https://api.modrinth.com/v2/version/'+version,'api.modrinth.com',1<<20))
        r.need(data['id']==version and 'neoforge' in data['loaders'] and '1.21.1' in data['game_versions'])
        matches=[f for f in data['files'] if f['filename']==name];r.need(len(matches)==1)
        info=matches[0];url=info['url'];r.need(urlparse(url).path.endswith('/'+name))
        raw=r.fetch(url,'cdn.modrinth.com',64<<20)
        r.need(len(raw)==info['size'] and hashlib.sha512(raw).hexdigest()==info['hashes']['sha512'])
        r.exclusive(mods/name,raw);r.need(r.sha(mods/name)==h)
    return d,mods

ACTIVATED='aba660afe8395d003cee9aa63a16fb78c3f7605c92cacc5a9f03b5be994e07a4'
def git(*args):
    return subprocess.run(['git',*args],cwd=REPO,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
        text=True,check=True,timeout=10).stdout.rstrip('\n')
def host_gate(lab):
    e=os.environ
    r.need(e.get('TLC_WEATHER_NATIVE_ARMED')=='yes' and e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted'
      and e.get('RUNNER_OS')=='Linux' and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization'
      and e.get('GITHUB_ACTOR')=='Braoux' and e.get('GITHUB_TRIGGERING_ACTOR')=='Braoux' and e.get('GITHUB_RUN_ATTEMPT')=='1'
      and e.get('GITHUB_EVENT_NAME')=='push' and e.get('GITHUB_REF')==BRANCH and os.getuid()!=0)
    pin=e.get('TLC_WEATHER_NATIVE_SOURCE','');head=e.get('GITHUB_SHA','')
    r.need(re.fullmatch(r'[0-9a-f]{40}',pin) and re.fullmatch(r'[0-9a-f]{40}',head) and pin!=head)
    r.need(git('rev-parse','HEAD')==head and git('rev-list','--parents','-n1','HEAD')==head+' '+pin
           and git('diff-tree','--no-commit-id','--name-status','--no-renames','-r','HEAD')=='A\t'+WORKFLOW
           and not git('status','--porcelain'))
    temp=Path(e['RUNNER_TEMP']).resolve()
    r.need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and lab.name.startswith('tlc-weather-seed.') and lab.is_dir() and not list(lab.iterdir()))
def activate(raw):
    r.need(hashlib.sha256(raw).hexdigest()==PINS[SRC/'WeatherLabMod.java'] and raw.count(b'ACTIVATION=false')==1)
    result=raw.replace(b'ACTIVATION=false',b'ACTIVATION=true')
    r.need(hashlib.sha256(result).hexdigest()==ACTIVATED)
    return result
def build(lab,java,d):
    r.verified(PINS)
    source=lab/'activated-source';source.mkdir()
    out=lab/'classes';out.mkdir()
    for f in (SRC/'WeatherLab.java',SRC/'WeatherLabMod.java'):
        raw=f.read_bytes() if f.name=='WeatherLab.java' else activate(f.read_bytes())
        r.exclusive(source/f.name,raw)
    lines=(d/r.ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='))
    fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar',
          'libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
    refs=[d/x for x in fixed+(module+':'+legacy).split(':')]
    r.need(all(p.is_file() and p.resolve()==p and p.is_relative_to(d/'libraries') for p in refs))
    with (lab/'compile-private.log').open('xb') as f:
        q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(out),
                         *map(str,sorted(source.glob('*.java')))],stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=120,
                         env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
    r.need(q.returncode==0)
    cs=r.files(out,8<<20)
    prefix='fr/tlc/weather/lab/'
    r.need(set(cs)=={prefix+n+'.class' for n in ('WeatherLab','WeatherLab$Action','WeatherLabMod')})
    jar=lab/'tlc-weather-lab.jar'
    with ZipFile(jar,'x',compression=ZIP_DEFLATED) as z:
        for n,p in sorted(cs.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),META.read_bytes(),compress_type=ZIP_DEFLATED)
    with ZipFile(jar) as z:r.need(z.testzip() is None and set(z.namelist())==set(cs)|{'META-INF/neoforge.mods.toml'})
    r.verified(PINS)
    print("TLC_WEATHER_ACTIVATED_COMPILE ready=1 classes=3 minecraft=0",flush=True)
    return jar
def properties(nonce):
    return {'level-name':WORLD+'-'+nonce,'level-seed':'5162026','level-type':'minecraft:flat','generate-structures':'false',
      'generator-settings':json.dumps({'biome':'minecraft:plains','layers':[{'block':'minecraft:bedrock','height':1},{'block':'minecraft:dirt','height':2},{'block':'minecraft:grass_block','height':1}],'structure_overrides':[]},separators=(',',':')),
      'server-ip':'127.0.0.1','server-port':'0','online-mode':'true','enforce-secure-profile':'true','white-list':'true','enforce-whitelist':'true','enable-rcon':'false','enable-query':'false','enable-status':'false',
      'enable-jmx-monitoring':'false','difficulty':'peaceful','spawn-monsters':'false','spawn-animals':'false','spawn-npcs':'false','view-distance':'4','simulation-distance':'4','max-players':'1',
      'gamemode':'adventure','force-gamemode':'true','spawn-protection':'0'}
def mkdir_root(parent,nonce,d,mods,host):
    root=parent/(WORLD+'-'+nonce);root.mkdir(mode=0o700)
    shutil.copytree(d/'libraries',root/'libraries')
    (root/'mods').mkdir();(root/'home').mkdir()
    for name,pin in r.CORE.values():
        r.need(r.sha(mods/name)==pin)
        shutil.copyfile(mods/name,root/'mods'/name);r.need(r.sha(root/'mods'/name)==pin)
    shutil.copyfile(host,root/'mods'/host.name);r.need(r.sha(root/'mods'/host.name)==r.sha(host))
    r.need({p.name for p in (root/'mods').iterdir()}=={name for name,_ in r.CORE.values()}|{host.name})
    for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in properties(nonce).items()),
                  'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n',
                  '.tlc-weather-lab-seal':f'TLC_WEATHER smoke {nonce}\n'}.items():r.exclusive(root/n,raw.encode('ascii'))
    r.need(not (root/root.name).exists())
    return root
def run(root,nonce,java):
    cmd=['timeout','--kill-after=15s','240s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc',
      '/bin/bash','-c',NS,'isolated-weather516',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root),nonce]
    log=root/'weather-private.log';began=time.monotonic();abort=None;seen_world=False
    def limit():
        resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    mark("native_launch")
    with log.open('xb') as out:
        try:
            proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True,start_new_session=True,preexec_fn=limit,
              env={'HOME':str(root/'home'),'JAVA_HOME':str(java),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        except (OSError,subprocess.SubprocessError):raise Refusal("native_launch")
        mark("native_poll")
        try:
            while proc.poll() is None:
                if log.stat().st_size>MAX_LOG:abort="log_limit";break
                if time.monotonic()-began>260:abort="runtime_deadline";break
                w=root/root.name
                if w.exists() or w.is_symlink():seen_world=True;live_world_budget(w)
                elif seen_world:raise Refusal("world_root")
                time.sleep(.5)
        except Refusal as f:abort=f.reason
        except Exception:abort="poll_error"
        finally:
            mark("native_cleanup")
            if proc.poll() is None or group_exists(proc.pid):
                if abort is None:abort="group_remaining"
                try:stop_group(proc)
                except PermissionError:raise Refusal("cleanup_permission")
                except Exception:raise Refusal("cleanup_refused")
            if group_exists(proc.pid) or proc.poll() is None:raise Refusal("cleanup_refused")
    mark("native_log")
    try:
        r.need(log.is_file() and log.resolve()==log and log.stat().st_nlink==1)
        with log.open('rb') as f:raw=f.read(MAX_LOG+1)
    except Exception:raise Refusal("log_read")
    mark("native_parse")
    ok,reason,matched=parse(raw,proc.returncode)
    if abort is not None or not ok:
        print(f"TLC_WEATHER_NATIVE_NOT_PROVEN reason={abort or reason} matched={matched}",flush=True)
        raise Refusal("native_abort" if abort is not None else "parser_refused")
    for marker in MARKS:print(marker,flush=True)
def exact_marker(root,name,want):
    p=root/name
    r.need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and p.stat().st_size<=128)
    actual=p.read_bytes();r.need(actual==want)
    return actual
def check_runtime(root,host,lib):
    r.need(r.index(root/'libraries',900<<20)==lib)
    r.need({p.name for p in (root/'mods').iterdir()}=={name for name,_ in r.CORE.values()}|{host.name})
    r.need(r.sha(root/'mods'/host.name)==r.sha(host))
    for name,pin in r.CORE.values():r.need(r.sha(root/'mods'/name)==pin)
def main(lab):
    mark('host_gate');host_gate(lab);os.umask(0o077)
    java=Path(os.environ['JAVA_HOME_21_X64']).resolve();r.need((java/'bin/javac').is_file())
    mark('source_pins');r.verified(PINS)
    mark('prefetch');(lab/'home').mkdir();d,mods=prefetch(lab,java)
    mark('compile');host=build(lab,java,d);lib=r.index(d/'libraries',900<<20)
    # No fetching below this line. All game processes run net+PID isolated.
    mark('seed_root');nonce=secrets.token_hex(16);source=mkdir_root(lab,nonce,d,mods,host);check_runtime(source,host,lib)
    r.need(not (source/'.weather-installing').exists() and not (source/'.weather-installed').exists())
    run(source,nonce,java);check_runtime(source,host,lib)
    mark('seed_inventory')
    attempt=exact_marker(source,'.weather-installing',f'TLC_WEATHER_INSTALL smoke {nonce}\n'.encode())
    ready=exact_marker(source,'.weather-installed',f'TLC_WEATHER_READY smoke {nonce}\n'.encode())
    try:original=archive.inventory(source/source.name)
    except archive.ArchiveRefusal as f:
        family=rejected_archive_path_family(source/source.name,f.reason)
        print(f"TLC_WEATHER_ARCHIVE_DIAG stage=seed_inventory reason={archive_reason(f)} family={family}",file=sys.stderr,flush=True)
        raise
    r.need('level.dat' in original and 'session.lock' in original)
    mark('clean_copy');clean=lab/'clean-export';wanted=archive.stage_world(source/source.name,clean)
    candidate=lab/'candidate-world.tar.gz';r.need(archive.archive(clean,candidate)==wanted)
    digest=r.sha(candidate);r.need(0<candidate.stat().st_size<=256<<20)
    mark('cold_root');parent=lab/'cold';parent.mkdir();cold=mkdir_root(parent,nonce,d,mods,host);check_runtime(cold,host,lib)
    mark('cold_extract');archive.extract_verified(candidate,cold/cold.name,wanted)
    # Same exact mode/nonce marker, but distinct fresh private root; source
    # marker inode and original stopped save never passed to second runtime.
    r.exclusive(cold/'.weather-installing',attempt);r.exclusive(cold/'.weather-installed',ready)
    run(cold,nonce,java)
    mark('post_integrity');check_runtime(source,host,lib);check_runtime(cold,host,lib)
    exact_marker(cold,'.weather-installing',attempt);exact_marker(cold,'.weather-installed',ready)
    after=archive.inventory(cold/cold.name);r.need('level.dat' in after and 'session.lock' in after)
    archive.sable_pages(cold/cold.name,after)
    mark('source_recheck')
    r.need(archive.inventory(source/source.name)==original and archive.inventory(clean)==wanted and r.sha(candidate)==digest)
    exact_marker(source,'.weather-installing',attempt);exact_marker(source,'.weather-installed',ready);r.verified(PINS)
    mark('checkpoint')
    receipt={'schema':1,'kind':'synthetic closed weather seed, NOT release','archive_sha256':digest,'archive_bytes':candidate.stat().st_size,
      'files':len(wanted),'native_states_seed':6,'native_states_cold':6,'players':0,'client':False,'same_source_unchanged':True,
      'verified_cold':True,'clean_saved':True,'archive_host_absent':True,'cold_host_present':True,'player_release':False}
    r.exclusive(lab/'cold-qualified.json',(json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode())
    print(f"TLC_WEATHER_COLD_ARCHIVE_PASS states_seed=6 states_cold=6 files={len(wanted)} players=0 client=0 release=0",flush=True)
if __name__=='__main__':
    try:r.need(len(sys.argv)==2);main(Path(sys.argv[1]))
    except Refusal as f:
        print(f"TLC_WEATHER_NATIVE_REFUSED stage={stage} reason={f.reason}",file=sys.stderr);raise SystemExit(2)
    except archive.ArchiveRefusal as f:
        print(f"TLC_WEATHER_NATIVE_REFUSED stage={stage} reason={archive_reason(f)}",file=sys.stderr);raise SystemExit(2)
    except Exception:
        print(f"TLC_WEATHER_NATIVE_REFUSED stage={stage} reason=guard_or_io",file=sys.stderr);raise SystemExit(2)

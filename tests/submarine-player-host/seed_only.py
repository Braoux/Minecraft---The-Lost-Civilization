#!/usr/bin/env python3
"""#415 exact hosted setup + cold export candidate. No player or release."""
import hashlib,importlib.util,json,os,re,resource,secrets,shutil,signal,stat,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
import compile_only as c
from parse_sub415_seed import parse,MAX_LOG,MARKS,COLD_MARKS
import sub415_archive as archive
r=c.r
WORLD="tlc-sub415-station"
BRANCH="refs/heads/ci/415-submarine-cold-storage-water-export-once-20261223"
WORKFLOW=".github/workflows/sub415-cold-storage-water-export-once.yml"
ABI=c.B.parent/'gametest-harness/check_naval294_348_abi.py'
ABI_HASH='974e93ee6b12eb99cc782b92e214c2654cbc8701d40dc8dc16211d76ef74043f'
CORE=c.REPO/'pack/core.index.json'
PROFILE=c.REPO/'lab/playable/candidates/naval294/naval-deep-seas-3.4.8-profile.json'
DEEP='create_submarine-3.4.8.jar'
DEEP_URL='https://cdn.modrinth.com/data/mva5q4qZ/versions/ZL3n46XL/'+DEEP
SEAL="TLC_SUB415_STATION_SOURCE_ONLY_V1:852b45ec5bf46066167bfcef14d19f5f426c5c3dd3c25d1a3d95b3ffee6a9fba\n"
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_SUB415_HOST_NAMESPACE_LOOPBACK_ONLY
ulimit -f 65536
ulimit -c 0
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs \
  --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
  env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
  "$4/bin/java" -Xms1G -Xmx3G -Dtlc.playerlab.sub415.armed=true \
  -Dtlc.playerlab.sub415.nonce="$6" -Dtlc.playerlab.sub415.root="$5" -Dtlc.playerlab.sub415.cold="$7" \
  @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''
STAGES={"host_gate","source_pins","profile_abi","dependency_prefetch","artifact_abi","compile","library_index","root_stage","native_launch","native_poll","native_cleanup","native_log","native_parse","receipt","post_integrity","snapshot","snapshot_inventory","snapshot_required","snapshot_private_family","snapshot_drift","identity_receipt","archive_inventory","archive_copy","archive_create","cold_root","cold_extract","cold_native","cold_post_integrity","cold_inventory","source_recheck","checkpoint"}
REASONS={"guard_or_io","native_launch","poll_error","log_limit","runtime_deadline","world_root","world_link","world_race","world_entries","world_size","world_file_size","world_depth","world_io","group_remaining","cleanup_permission","cleanup_refused","log_read","parser_refused","native_abort"}
stage="host_gate"
class Refusal(Exception):
    def __init__(self,reason):self.reason=reason if reason in REASONS else "guard_or_io"
def mark(value):
    global stage
    if value not in STAGES:raise Refusal("guard_or_io")
    stage=value
def need_budget(condition,reason):
    if not condition:raise Refusal(reason)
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
def native_diagnostic(raw,rc,abort,cold=False):
    ok,reason,matched=parse(raw,rc,cold)
    if abort is not None:
        # Diagnostic ONLY even if raw markers happen to be complete.
        need_budget(abort in REASONS,"guard_or_io")
        exitcode=str(rc) if type(rc) is int and -255<=rc<=255 else "unknown"
        print(f"TLC_SUB415_NATIVE_ABORT reason={abort} parser={reason} matched={matched} exit={exitcode}",flush=True)
        raise Refusal("native_abort")
    if not ok:
        print(f"TLC_SUB415_SEED_NOT_PROVEN reason={reason} matched={matched}",flush=True)
        raise Refusal("parser_refused")
    for marker in (COLD_MARKS if cold else MARKS):print(marker,flush=True)
def abi_module():
    r.need(r.sha(ABI)==ABI_HASH)
    spec=importlib.util.spec_from_file_location('sub415_exact_artifact_abi',ABI)
    a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
    a.validate_profile(CORE,PROFILE)
    return a
def abi(a,source,java,lab):
    # Reuse reviewed exact outer/nested JAR walker, no class loading.
    fixed={k:v for k,v in a.CHECKS.items() if k.startswith("dev.ryanhcode.sable.")}
    fixed["dev.ryanhcode.sable.companion.math.Pose3dc"]=(
      r"public (?:default |abstract )?net\.minecraft\.world\.phys\.Vec3 transformPosition\(net\.minecraft\.world\.phys\.Vec3\);",
      r"public (?:default |abstract )?net\.minecraft\.world\.phys\.Vec3 transformPositionInverse\(net\.minecraft\.world\.phys\.Vec3\);")
    discovery={
      ("com/maxenonyme/createsubmarine/","PumpControllerBlockEntity"):(r"public float getSpeed\(\);",),
      ("com/maxenonyme/createsubmarine/","BallastTankBlockEntity"):(r"public int getClusterTotalAmount\(\);",r"public int getClusterTotalCapacity\(\);"),
      ("com/maxenonyme/createsubmarine/","SubmarinePropellerBlockEntity"):(r"public double getThrust\(\);",r"public boolean isActive\(\);"),
      ("com/maxenonyme/createsubmarine/","CommandSubBlockEntity"):(r"public int activeTarget\(\);",r"public int pumpCommand\(\);",r"public float pumpRate\(\);"),
      ("com/simibubi/create/","KineticBlockEntity"):(r"public float getSpeed\(\);",),
      ("com/simibubi/create/","CreativeMotorBlockEntity"):(r"public float getGeneratedSpeed\(\);",)
    }
    r.need({p.name for p in source.iterdir()}==set(a.PIN))
    with tempfile.TemporaryDirectory(prefix="sub415-abi-",dir=lab) as temp:
        staged=[];total=[0];seen=set()
        for name in sorted(a.PIN):a.collect(a.pinned(source/name,name),Path(temp),staged,total,seen)
        names={}
        for f in staged:
            with zipfile.ZipFile(f) as z:
                for n in z.namelist():
                    if n.endswith(".class"):names[n]=names.get(n,0)+1
        for (prefix,name),patterns in discovery.items():
            hits=[n for n in names if n.startswith(prefix) and n.endswith("/"+name+".class")]
            r.need(len(hits)==1 and names[hits[0]]==1)
            cls=hits[0][:-6].replace("/",".");r.need(cls not in fixed);fixed[cls]=patterns
        for cls,patterns in fixed.items():
            r.need(names.get(cls.replace(".","/")+".class")==1)
            result=subprocess.run([str(java/'bin/javap'),'-public','-classpath',os.pathsep.join(map(str,staged)),cls],
                check=True,capture_output=True,text=True,timeout=20,stdin=subprocess.DEVNULL,
                env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
            for pat in patterns:r.need(sum(bool(re.fullmatch(pat,l.strip())) for l in result.stdout.splitlines())==1)
    print(f"TLC_SUB415_EXACT_ABI_OK classes={len(fixed)} mods=4",flush=True)
def properties():
    return {'level-name':WORLD,'level-seed':'4152026','level-type':'minecraft:flat','generate-structures':'false',
      'generator-settings':json.dumps({'biome':'minecraft:plains','layers':[{'block':'minecraft:bedrock','height':1},{'block':'minecraft:dirt','height':1},{'block':'minecraft:grass_block','height':1}],'structure_overrides':[]},separators=(',',':')),
      'server-ip':'127.0.0.1','server-port':'0','online-mode':'true','white-list':'true','enforce-whitelist':'true','enable-rcon':'false','enable-query':'false','enable-status':'false',
      'enable-jmx-monitoring':'false','difficulty':'peaceful','spawn-monsters':'false','spawn-animals':'false','spawn-npcs':'false','view-distance':'4','simulation-distance':'4','max-players':'1',
      'gamemode':'creative','force-gamemode':'true','spawn-protection':'0'}
def mkdir_root(parent,nonce,d,mods,host,a):
    root=parent/(WORLD+'-'+nonce);root.mkdir(mode=0o700)
    shutil.copytree(d/'libraries',root/'libraries')
    (root/'mods').mkdir();(root/'home').mkdir()
    for name in a.PIN:
        a.pinned(mods/name,name)
        shutil.copyfile(mods/name,root/'mods'/name);a.pinned(root/'mods'/name,name)
    shutil.copyfile(host,root/'mods'/host.name);r.need(r.sha(root/'mods'/host.name)==r.sha(host))
    r.need({p.name for p in (root/'mods').iterdir()}==set(a.PIN)|{host.name})
    for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in properties().items()),
                  'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n',
                  '.tlc-sub415-source-seal':SEAL+nonce+'\n'}.items():r.exclusive(root/n,raw.encode('ascii'))
    r.need(not (root/WORLD).exists())
    return root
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
def run(root,nonce,java,cold=False):
    cmd=['timeout','--kill-after=15s','240s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc',
      '/bin/bash','-c',NS,'isolated-sub415',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root),nonce,"true" if cold else "false"]
    log=root/'sub415-private.log';began=time.monotonic();abort=None;seen_world=False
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
                w=root/WORLD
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
        r.need(log.is_file() and not log.is_symlink())
        with log.open('rb') as f:raw=f.read(MAX_LOG+1)
    except Exception:raise Refusal("log_read")
    mark("native_parse")
    native_diagnostic(raw,proc.returncode,abort,cold)
def snapshot(root):
    # Private observed file index only; NOT an approved export allowlist.
    mark('snapshot_inventory');w=root/WORLD;files=r.files(w)
    mark('snapshot_required');r.need('level.dat' in files and 'session.lock' in files)
    prohibited={'playerdata','advancements','stats','usercache.json','ops.json','whitelist.json','server.properties','eula.txt'}
    mark('snapshot_private_family');r.need(not any(set(n.casefold().split('/'))&prohibited or n.casefold().endswith('.log') for n in files))
    # No read of stopped lock content or migration of lock. Never mutate the source.
    mark('snapshot_inventory');return {n:r.sha(p) for n,p in files.items() if n!='session.lock'}
def git(*args):
    return subprocess.run(['git',*args],cwd=c.REPO,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
        text=True,check=True,timeout=10).stdout.rstrip('\n')
def host_gate(lab):
    e=os.environ
    r.need(e.get('TLC_SUB415_SEED_ARMED')=='yes' and e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted'
      and e.get('RUNNER_OS')=='Linux' and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization'
      and e.get('GITHUB_ACTOR')=='Braoux' and e.get('GITHUB_TRIGGERING_ACTOR')=='Braoux' and e.get('GITHUB_RUN_ATTEMPT')=='1'
      and e.get('GITHUB_EVENT_NAME')=='push' and e.get('GITHUB_REF')==BRANCH and os.getuid()!=0)
    pin=e.get('TLC_SUB415_SEED_SOURCE','');head=e.get('GITHUB_SHA','')
    r.need(re.fullmatch(r'[0-9a-f]{40}',pin) and re.fullmatch(r'[0-9a-f]{40}',head) and pin!=head)
    r.need(git('rev-parse','HEAD')==head and git('rev-list','--parents','-n1','HEAD')==head+' '+pin
           and git('diff-tree','--no-commit-id','--name-status','--no-renames','-r','HEAD')=='A\t'+WORKFLOW
           and not git('status','--porcelain'))
    temp=Path(e['RUNNER_TEMP']).resolve()
    r.need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and lab.name.startswith('tlc-sub415-seed.') and lab.is_dir() and not list(lab.iterdir()))
def main(lab):
    mark("host_gate");host_gate(lab);os.umask(0o077)
    java=Path(os.environ['JAVA_HOME_21_X64']).resolve();r.need((java/'bin/javac').is_file())
    mark("source_pins");r.verified(c.PINS);mark("profile_abi");a=abi_module()
    mark("dependency_prefetch");(lab/'home').mkdir();d,mods=r.prefetch(lab,java)
    r.exclusive(mods/DEEP,r.fetch(DEEP_URL,'cdn.modrinth.com',a.PIN[DEEP][0]))
    r.need({p.name for p in mods.iterdir()}==set(a.PIN))
    for name in a.PIN:a.pinned(mods/name,name)
    mark("artifact_abi");abi(a,mods,java,lab)
    mark("compile");host=c.build(lab,java,d);host_hash=r.sha(host);mark("library_index");lib=r.index(d/'libraries',900<<20)
    # No network fetches from this point. Only closed namespaces can start.
    mark("root_stage");nonce=secrets.token_hex(16);source=mkdir_root(lab,nonce,d,mods,host,a)
    r.need(r.index(source/'libraries',900<<20)==lib)
    run(source,nonce,java)
    mark("receipt");r.need((source/'.tlc-sub415-attempt').read_bytes()==f'TLC_SUB415_STATION_ATTEMPT_V1\n{nonce}\n'.encode('ascii'))
    mark("post_integrity")
    for name in a.PIN:a.pinned(source/'mods'/name,name)
    r.need({p.name for p in (source/'mods').iterdir()}==set(a.PIN)|{host.name})
    r.need(r.sha(source/'mods'/host.name)==host_hash and r.index(source/'libraries',900<<20)==lib)
    mark("snapshot");world=snapshot(source);again=snapshot(source);mark("snapshot_drift");r.need(again==world)
    # Closed source-only receipt. No raw UUID, log or path is published.
    # Native seed-only metadata, byte hashes and Sable allocation spans, NOT
    # complete Anvil structural validation. Canonical release gate remains required.
    mark('identity_receipt');identity_path=source/'.tlc-sub415-identity'
    r.need(identity_path.is_file() and identity_path.resolve()==identity_path and identity_path.stat().st_nlink==1 and identity_path.stat().st_size<=100)
    identity=identity_path.read_bytes()
    r.need(re.fullmatch(rb'TLC_SUB415_IDENTITY_V1\n[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\n',identity))
    mark('archive_inventory');original=archive.inventory(source/WORLD)
    mark('archive_copy');staging=lab/'clean-export';wanted=archive.stage_world(source/WORLD,staging)
    # Archive exists only in private job scratch until cold succeeds.
    mark('archive_create');candidate=lab/'candidate-world.tar.gz';r.need(archive.archive(staging,candidate)==wanted)
    candidate_hash=r.sha(candidate)
    mark('cold_root');cold_parent=lab/'cold';cold_parent.mkdir()
    cold_nonce=secrets.token_hex(16);cold_root=mkdir_root(cold_parent,cold_nonce,d,mods,host,a)
    r.need(r.index(cold_root/'libraries',900<<20)==lib)
    mark('cold_extract');archive.extract_verified(candidate,cold_root/WORLD,wanted)
    r.exclusive(cold_root/'.tlc-sub415-expected-identity',identity)
    mark('cold_native');run(cold_root,cold_nonce,java,True)
    r.need((cold_root/'.tlc-sub415-attempt').read_bytes()==f'TLC_SUB415_STATION_ATTEMPT_V1\n{cold_nonce}\n'.encode('ascii'))
    r.need(not (cold_root/'.tlc-sub415-identity').exists())
    mark('cold_post_integrity')
    for directory in (source,cold_root):
        for name in a.PIN:a.pinned(directory/'mods'/name,name)
        r.need({p.name for p in (directory/'mods').iterdir()}==set(a.PIN)|{host.name})
        r.need(r.sha(directory/'mods'/host.name)==host_hash and r.index(directory/'libraries',900<<20)==lib)
    mark('cold_inventory');checked=archive.inventory(cold_root/WORLD,True);archive.sable_pages(cold_root/WORLD,checked)
    mark('source_recheck');r.need(archive.inventory(source/WORLD)==original and identity_path.read_bytes()==identity)
    again=snapshot(source);mark('snapshot_drift');r.need(again==world)
    mark('source_recheck')
    r.need(archive.inventory(staging)==wanted and r.sha(candidate)==candidate_hash)
    r.need(candidate.stat().st_size<=256<<20)
    # Candidate contains only the original clean, stopped world bytes, not
    # either runtime, the verification host, the private identity or a log.
    mark("checkpoint")
    receipt={'schema':1,'kind':'synthetic closed submarine seed, NOT release',
      'archive_sha256':candidate_hash,'archive_bytes':candidate.stat().st_size,'files':len(wanted),
      'same_uuid':True,'cold_verified':True,'clean_saved':True,'source_unchanged':True,
      'storage_water':17383,'archive_host_absent':True,'cold_runtime_probe_present':True,'players':0,'dive':False,'player_release':False}
    r.exclusive(lab/'cold-qualified.json',(json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode())
    print(f"TLC_SUB415_COLD_ARCHIVE_PASS files={len(wanted)} players=0 cold=1 archive=1 release=0",flush=True)
if __name__=='__main__':
    try:r.need(len(sys.argv)==2);main(Path(sys.argv[1]))
    except Refusal as f:
        print(f"TLC_SUB415_SEED_NOT_PROVEN stage={stage} reason={f.reason}",file=sys.stderr);raise SystemExit(2)
    except archive.ArchiveRefusal as f:
        allowed={"archive_guard","private_payload","path_family","non_overworld_sublevel","directory_family","file_depth",
            "data_filename","region_filename","sublevel_filename","file_family","sable_page_size","sable_header","sable_span_bounds",
            "sable_span_overlap","sable_region_empty","sable_storage_empty","root","entry_bound_or_name","case_alias","link",
            "entry_type_or_link","lock_size","lock_bytes_or_race","serverconfig_readme","byte_bound","file_race","copy_hash_mismatch",
            "archive_source_drift","tar_member_missing","tar_member_mismatch","extract_hash_mismatch"}
        reason=f.reason if f.reason in allowed else "archive_guard"
        print(f"TLC_SUB415_SEED_NOT_PROVEN stage={stage} reason={reason}",file=sys.stderr);raise SystemExit(2)
    except Exception:
        print(f"TLC_SUB415_SEED_NOT_PROVEN stage={stage} reason=guard_or_io",file=sys.stderr);raise SystemExit(2)

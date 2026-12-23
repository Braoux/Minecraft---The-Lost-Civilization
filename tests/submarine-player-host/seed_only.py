#!/usr/bin/env python3
"""#415 separately armed exact hosted *seed setup only*. No archive/upload/player/cold run."""
import hashlib,importlib.util,json,os,re,resource,secrets,shutil,signal,subprocess,sys,tempfile,time,zipfile
from pathlib import Path
import compile_only as c
from parse_sub415_seed import parse,MAX_LOG,MARKS
r=c.r
WORLD="tlc-sub415-station"
BRANCH="refs/heads/ci/415-submarine-seed-shapes-once-20261223"
WORKFLOW=".github/workflows/sub415-seed-shapes-once.yml"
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
  -Dtlc.playerlab.sub415.nonce="$6" -Dtlc.playerlab.sub415.root="$5" \
  @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''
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
def run(root,nonce,java):
    cmd=['timeout','--kill-after=15s','240s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc',
      '/bin/bash','-c',NS,'isolated-sub415',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root),nonce]
    log=root/'sub415-private.log';began=time.monotonic();abort=False
    def limit():
        resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with log.open('xb') as out:
        proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True,start_new_session=True,preexec_fn=limit,
          env={'HOME':str(root/'home'),'JAVA_HOME':str(java),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        try:
            while proc.poll() is None:
                if log.stat().st_size>MAX_LOG or time.monotonic()-began>260:abort=True;break
                if (root/WORLD).exists():r.files(root/WORLD)
                time.sleep(.5)
        finally:
            if proc.poll() is None or group_exists(proc.pid):
                abort=True;stop_group(proc)
        r.need(not abort and not group_exists(proc.pid))
    with log.open('rb') as f:raw=f.read(MAX_LOG+1)
    ok,reason,matched=parse(raw,proc.returncode)
    if not ok:
        print(f"TLC_SUB415_SEED_NOT_PROVEN reason={reason} matched={matched}",flush=True);raise RuntimeError('seed proof refused')
    for mark in MARKS:print(mark,flush=True)
def snapshot(root):
    # Private observed file index only; NOT an approved export allowlist.
    w=root/WORLD;files=r.files(w)
    r.need('level.dat' in files and 'session.lock' in files)
    prohibited={'playerdata','advancements','stats','usercache.json','ops.json','whitelist.json','server.properties','eula.txt'}
    r.need(not any(set(n.casefold().split('/'))&prohibited or n.casefold().endswith('.log') for n in files))
    # No read of stopped lock content or migration of lock. Never mutate the source.
    return {n:r.sha(p) for n,p in files.items() if n!='session.lock'}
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
    host_gate(lab);os.umask(0o077)
    java=Path(os.environ['JAVA_HOME_21_X64']).resolve();r.need((java/'bin/javac').is_file())
    r.verified(c.PINS);a=abi_module()
    (lab/'home').mkdir();d,mods=r.prefetch(lab,java)
    r.exclusive(mods/DEEP,r.fetch(DEEP_URL,'cdn.modrinth.com',a.PIN[DEEP][0]))
    r.need({p.name for p in mods.iterdir()}==set(a.PIN))
    for name in a.PIN:a.pinned(mods/name,name)
    abi(a,mods,java,lab)
    host=c.build(lab,java,d);host_hash=r.sha(host);lib=r.index(d/'libraries',900<<20)
    # No network fetches from this point. Only closed namespaces can start.
    nonce=secrets.token_hex(16);source=mkdir_root(lab,nonce,d,mods,host,a)
    r.need(r.index(source/'libraries',900<<20)==lib)
    run(source,nonce,java)
    r.need((source/'.tlc-sub415-attempt').read_bytes()==f'TLC_SUB415_STATION_ATTEMPT_V1\n{nonce}\n'.encode('ascii'))
    for name in a.PIN:a.pinned(source/'mods'/name,name)
    r.need({p.name for p in (source/'mods').iterdir()}==set(a.PIN)|{host.name})
    r.need(r.sha(source/'mods'/host.name)==host_hash and r.index(source/'libraries',900<<20)==lib)
    world=snapshot(source);r.need(snapshot(source)==world)
    # No export: exact host source does not persist the UUID for cold validation.
    manifest={'schema':1,'kind':'private synthetic staging checkpoint, NOT release','nonce':nonce,'source_root_name':source.name,
      'host_jar_sha256':host_hash,'world_sha256':world,'same_uuid_during_run':True,'identity_for_cold':None,
      'cold_verified':False,'archive_verified':False,'player_release':False}
    r.exclusive(lab/'sub415-seed-ready.json',(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode())
    print(f"TLC_SUB415_SEED_SETUP_PASS files={len(world)} players=0 cold=0 archive=0 release=0",flush=True)
if __name__=='__main__':
    try:r.need(len(sys.argv)==2);main(Path(sys.argv[1]))
    except Exception:
        print("TLC_SUB415_SEED_NOT_PROVEN",file=sys.stderr);raise SystemExit(2)

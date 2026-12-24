#!/usr/bin/env python3
"""Inert unless exact reviewed sole-workflow hosted child + fresh scratch.
No old worlds, client, public artifact, self-hosted runner or raw log sharing."""
import hashlib,importlib.util,os,re,resource,shutil,subprocess,sys,time
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from parse_result import parse,ROW,DONE,TICKETS,REMOVED,MAX_LOG,persisted_forced_empty

B=Path(__file__).resolve().parent
ROOT=B.parents[1]
WORLD='tlc-ground-speed-f-289'
BRANCH='refs/heads/ci/289-ground-speed-f-once-20261224'
WORKFLOW='.github/workflows/ground289-speed-f-once.yml'
CAMP=ROOT/'tests/camp-home519-520/native_camp.py'
def need(ok):
    if not ok:raise RuntimeError('refused')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
PINS={
'GroundMotionProbe.java':'a5ca0d2f48aaa01b9f910e4e623ad8177ee0f640c39570bf8ab89f3b0686597c',
'GroundPlan.java':'8145a46416e81d293873122e53d8f2baf439619e35a76ecc57bd78bf0f5e9059',
'GroundSteeringPrepare.java':'12f529922d6af0ad98589398ee66893afbc640a7641b8a964a665f47387b57ae',
'GroundWitness.java':'45d33a85fa752548a154715618ad9c46f0027fe6f94a6e307cd87b5079f2ae01',
}
ACTIVE='39150d0d89aea39e1e6d3f58bc4f47f982d040ef9054c52fcfabeb546e35c3ea'
META='1a0a30eb0cd333c2059480d57e13fa21a26ac5fda67271c27c599dcdb24101d6'
NESTED={
'create-1.21.1-6.0.10.jar':{
'flywheel-neoforge-1.21.1-1.0.6.jar':(873570,'31dda15c205eb596d3b3449ef03f6af7363a6cd35b3da4bfe916b304f9e5337e'),
'ponder-neoforge-1.0.82+mc1.21.1.jar':(820109,'0cf4611ad853042b689ac386184c5bbe02950efcffddb49e5f604e82baddb0dc'),
'Registrate-MC1.21-1.3.0+67.jar':(181448,'510f4041c41739f1d8ea8850ab8364d3e3a5fada8529beed5d9f479e2523db52')},
'sable-neoforge-1.21.1-2.0.6.jar':{
'sable-companion-common-1.21.1-1.6.0.jar':(35444,'873633e35046e3761b277ff8a1ecad0d55d9a3014fa81a0b084c9aecba1f3bed'),
'veil-neoforge-1.21.1-4.3.2.jar':(3359227,'774b83887d882dc47cd4d29d140cef0c8677747a6fe7799649f490926a4e0265')},
'create-aeronautics-bundled-1.21.1-1.3.3.jar':{
'dev.ryanhcode.offroad.offroad-neoforge-1.21.1-1.3.3.jar':(830490,'4f46c8a789b6fcacd3269df0ae0e5af0cf0633c5715af64d70b02d6c4e21f532'),
'dev.simulated_team.simulated.simulated-neoforge-1.21.1-1.3.3.jar':(6317195,'6a7d67e29029836ee366bd5d7d8a67e2581923975ad00e8fa478cad9dcb624c8')}}
ROSTER={'fr/tlc/playlab/'+n+'.class' for n in ('GroundPlan','GroundPlan$Cell','GroundWitness','GroundWitness$Container','GroundSteeringPrepare','GroundMotionProbe','GroundMotionProbe$Frame')}
NS=r'''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_GROUND_SPEED_F_NAMESPACE_LOOPBACK_ONLY
ulimit -f 65536
ulimit -c 0
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs \
  --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
  env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
  "$4/bin/java" -Xms1G -Xmx4G -Dtlc.qa.ground289.speedf.armed=true \
  -Dtlc.qa.ground289.speedf.root="$5/tlc-ground-speed-f-289" \
  @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''
def gate(lab):
    e=os.environ
    need(e.get('TLC_GROUND_SPEED_F_ARMED')=='yes' and e.get('GITHUB_ACTIONS')=='true'
      and e.get('RUNNER_ENVIRONMENT')=='github-hosted' and e.get('RUNNER_OS')=='Linux'
      and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization'
      and e.get('GITHUB_ACTOR')=='Braoux' and e.get('GITHUB_TRIGGERING_ACTOR')=='Braoux'
      and e.get('GITHUB_RUN_ATTEMPT')=='1' and e.get('GITHUB_EVENT_NAME')=='push'
      and e.get('GITHUB_REF')==BRANCH and os.getuid()!=0)
    pin=e.get('TLC_GROUND_SPEED_F_SOURCE','');head=e.get('GITHUB_SHA','')
    need(re.fullmatch(r'[0-9a-f]{40}',pin) and re.fullmatch(r'[0-9a-f]{40}',head) and pin!=head)
    def git(*args):
        return subprocess.run(['git',*args],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,check=True,timeout=10).stdout.rstrip('\n')
    need(git('rev-parse','HEAD')==head and git('rev-list','--parents','-n1','HEAD')==head+' '+pin
         and git('diff-tree','--no-commit-id','--name-status','--no-renames','-r','HEAD')=='A\t'+WORKFLOW
         and not git('status','--porcelain'))
    temp=Path(e['RUNNER_TEMP']).resolve()
    need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and lab.name.startswith('tlc-ground-speed-f.') and lab.is_dir() and not list(lab.iterdir()))
def helper():
    need(sha(CAMP)=='8cbef1f1b8364679f3ccf0cff4d0450209aeee547989b59f57b4ac16450d59bb')
    sys.path.insert(0,str(CAMP.parent))
    spec=importlib.util.spec_from_file_location('ground_steering_reviewed_helpers',CAMP)
    c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c);return c
def refs(lab,mods,r,d):
    lines=(d/r.ARGS).read_text().splitlines();module=[l[3:] for l in lines if l.startswith('-p ')];legacy=[l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath=')]
    need(len(module)==1 and len(legacy)==1)
    fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar',
      'libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar',
      'libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
    out=[d/x for x in fixed+(module[0]+':'+legacy[0]).split(':')]
    need(all(p.is_file() and p.resolve()==p and p.is_relative_to(d/'libraries') for p in out))
    nested=lab/'compile-only-nested';nested.mkdir()
    for name,pin in r.CORE.values():
        p=mods/name;need(p.is_file() and p.resolve()==p and sha(p)==pin);out.append(p)
        with ZipFile(p) as z:
            for n,(size,digest) in NESTED[name].items():
                member='META-INF/jarjar/'+n
                need(z.namelist().count(member)==1 and z.getinfo(member).file_size==size and not z.getinfo(member).flag_bits&1)
                raw=z.read(member);need(len(raw)==size and hashlib.sha256(raw).hexdigest()==digest)
                r.exclusive(nested/n,raw);out.append(nested/n)
    return out
def compile_host(lab,java,d,mods,r):
    src=lab/'src';src.mkdir();out=lab/'classes';out.mkdir()
    for name,pin in PINS.items():
        p=B/'src/main/java'/name;need(sha(p)==pin)
        raw=p.read_bytes()
        if name=='GroundSteeringPrepare.java':
            need(raw.count(b'ACTIVATION=false')==1)
            raw=raw.replace(b'ACTIVATION=false',b'ACTIVATION=true')
            need(hashlib.sha256(raw).hexdigest()==ACTIVE)
        r.exclusive(src/name,raw)
    meta=B/'src/main/resources/META-INF/neoforge.mods.toml';need(sha(meta)==META)
    cp=refs(lab,mods,r,d)
    with (lab/'compile-private.log').open('xb') as f:
        q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,cp)),'-d',str(out),*[str(src/n) for n in PINS]],
          stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=120,
          env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
    need(q.returncode==0)
    classes=r.files(out,8<<20);need(set(classes)==ROSTER)
    jar=lab/'tlc-ground-speed-f-probe.jar'
    with ZipFile(jar,'x',compression=ZIP_DEFLATED) as z:
        for n,p in sorted(classes.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),meta.read_bytes(),compress_type=ZIP_DEFLATED)
    with ZipFile(jar) as z:need(z.testzip() is None and set(z.namelist())==ROSTER|{'META-INF/neoforge.mods.toml'})
    print('TLC_GROUND_SPEED_F_COMPILE classes=7 minecraft=0',flush=True)
    return jar
def make_root(lab,d,mods,host,c):
    r=c.r;root=lab/'runtime';root.mkdir(mode=0o700)
    shutil.copytree(d/'libraries',root/'libraries')
    (root/'mods').mkdir();(root/'home').mkdir()
    for n,pin in r.CORE.values():
        need(sha(mods/n)==pin);shutil.copyfile(mods/n,root/'mods'/n)
    shutil.copyfile(host,root/'mods'/host.name)
    props=c.properties('0'*32);props.update({'level-name':WORLD,'level-seed':'2892026','spawn-animals':'false'})
    for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in props.items()),'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n'}.items():r.exclusive(root/n,raw.encode('ascii'))
    need(not (root/WORLD).exists());return root
def runtime(root,java,c):
    log=root/'steering-private.log';began=time.monotonic();abort=None;seen=False
    cmd=['timeout','--kill-after=15s','240s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc','/bin/bash','-c',NS,
      'isolated-ground-speed-f',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root)]
    def limit():
        resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with log.open('xb') as out:
        proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True,start_new_session=True,preexec_fn=limit,
          env={'HOME':str(root/'home'),'JAVA_HOME':str(java),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        try:
            while proc.poll() is None:
                if log.stat().st_size>MAX_LOG:abort='log_limit';break
                if time.monotonic()-began>260:abort='deadline';break
                w=root/WORLD
                if w.exists() or w.is_symlink():seen=True;c.live_world_budget(w)
                elif seen:abort='world_root';break
                time.sleep(.5)
        except Exception:abort='budget'
        finally:
            if proc.poll() is None or c.group_exists(proc.pid):
                if abort is None:abort='group_remaining'
                c.stop_group(proc)
            need(not c.group_exists(proc.pid) and proc.poll() is not None)
    need(log.is_file() and log.resolve()==log and log.stat().st_nlink==1)
    with log.open('rb') as f:raw=f.read(MAX_LOG+1)
    result,metrics=parse(raw,proc.returncode) if abort is None else ('refused',{})
    for line in raw.decode('utf-8','replace').splitlines():
        p=line.find('TLC_GROUND_SPEED_F_')
        if p>=0:
            s=line[p:]
            if re.fullmatch(r'TLC_GROUND_SPEED_F_STATE_REFUSED cell=\d{1,2} role=[a-z0-9_-]{1,32} property=[a-z0-9_-]{1,32} reason=[a-z0-9_-]{1,32} expected=[a-z0-9_-]{1,32} observed=[a-z0-9_-]{1,32}',s) or ROW.fullmatch(s) or DONE.fullmatch(s) or s==TICKETS or re.fullmatch(r'TLC_GROUND_SPEED_F_TICKETS_REMOVED count=\d{1,2} residual=\d{1,3}',s) or re.fullmatch(r'TLC_GROUND_SPEED_F_REFUSED stage=[0-4] step=[a-z_]{1,40}',s):print(s,flush=True)
    persisted=persisted_forced_empty(root/WORLD/'data/chunks.dat')
    print('TLC_GROUND_SPEED_F_PERSISTED_FORCED_EMPTY '+str(int(persisted)),flush=True)
    for name,value in metrics.items():
        if name=='acceleration':
            # All keys are fixed in the bounded parser, not external input.
            print('TLC_GROUND_SPEED_F_ACCEL '+ ' '.join(k+'='+('unavailable' if v is None else format(v,'.4f')) for k,v in sorted(value.items())),flush=True)
        else:
            print('TLC_GROUND_SPEED_F_METRIC stage='+name+' ticks='+str(value['ticks'])+' sample_path='+format(value['path'],'.4f')+' avg_blocks_s='+format(value['avg_bps'],'.4f')+' peak_blocks_s='+format(value['peak_bps'],'.4f')+' yaw_deg='+format(value['yaw_deg'],'.4f')+' capacity='+format(value['capacity'],'.4f')+' stress='+format(value['stress'],'.4f')+' overstress='+str(value['overstress']),flush=True)
    print('TLC_GROUND_SPEED_F_RESULT result='+result+' actor=0 player_motion=0 release=0',flush=True)
    need(persisted and result!='refused')
    # A diagnostic can complete inconclusively. Only explicit result can earn qualification.
    return result
stage='gate'
def main(lab):
    global stage
    gate(lab);os.umask(0o077);c=helper();r=c.r
    java=Path(os.environ['JAVA_HOME_21_X64']).resolve();need((java/'bin/javac').is_file())
    (lab/'home').mkdir();stage='prefetch';d,mods=c.prefetch(lab,java);lib=r.index(d/'libraries',900<<20)
    stage='compile';host=compile_host(lab,java,d,mods,r)
    stage='runtime';root=make_root(lab,d,mods,host,c)
    names={n:pin for n,pin in r.CORE.values()};names[host.name]=sha(host)
    need(r.index(root/'libraries',900<<20)==lib and {p.name:sha(p) for p in (root/'mods').iterdir()}==names)
    result=runtime(root,java,c)
    need(r.index(root/'libraries',900<<20)==lib and {p.name:sha(p) for p in (root/'mods').iterdir()}==names)
    need(all(sha(B/'src/main/java'/n)==pin for n,pin in PINS.items()))
    # Always hold artifact; no export and no player mod.
    print('TLC_GROUND_SPEED_F_COMPLETE diagnostic_only=1 result='+result,flush=True)
if __name__=='__main__':
    try:need(len(sys.argv)==2);main(Path(sys.argv[1]))
    except Exception:
        print('TLC_GROUND_SPEED_F_RUN_REFUSED stage='+stage,flush=True);raise SystemExit(2)

#!/usr/bin/env python3
"""Locked exact hosted one-shot. No network during native runtime, no release."""
import datetime as dt,hashlib,importlib.util,os,re,resource,secrets,shutil,subprocess,sys,time
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from parse_habitat import parse,MAX_LOG
B=Path(__file__).resolve().parent
ROOT=B.parent.parent.parent
WORLD='tlc-habitat-proof'
BRANCH='refs/heads/ci/558-habitat-native-v2-once-20261224'
WORKFLOW='.github/workflows/habitat-native-v2-once.yml'
CAMP=ROOT/'tests/camp-home519-520/native_camp.py'
LOCK=B.parent/'astronautics.lock.json'
VERIFY=B.parent/'verify_candidate.py'
CORE=ROOT/'pack/core.index.json'
ASTRO='astronautics-0.6.jar'
ASTRO_SHA='6d29580f6c9f1f948ff863d1e05ceeee7a6925ddb914ac667a04497d77214757'
ASTRO_URL='https://cdn.modrinth.com/data/TD1MS21Z/versions/KHxWSf3i/astronautics-0.6.jar'
CREATE_NAME='create-1.21.1-6.0.10.jar'
CREATE_SHA='ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a'
PONDER_ENTRY='META-INF/jarjar/ponder-neoforge-1.0.82+mc1.21.1.jar'
PONDER_SHA='0cf4611ad853042b689ac386184c5bbe02950efcffddb49e5f604e82baddb0dc'
PONDER_SIZE=820109
MAX_COMPILE_LOG=65536
PINS={B/'HabitatProof.java':'afdd2d49326387a9549e32a6a05d9f4b7265d12139eb37b22c230ca92eabe2e4',
      B/'neoforge.mods.toml':'87ca050f9490ac4ecc753846699f59a3ec943f70ab0b1543c707d5a2949d2cf4',
      LOCK:'e8610884f56ec5805a8591bbd4b3753799f5b6dbe22cf9ff8c2adb67fb1ceef8',
      VERIFY:'bef9ab56d2f5adfa106864f66e18f31f563f84b90101b6f8305aaa3106e5592c',
      CORE:'83038ec01b92dce0f2504f4563b18e4a4845063b7d9505627d150d9cdb31b80e',
      CAMP:'8cbef1f1b8364679f3ccf0cff4d0450209aeee547989b59f57b4ac16450d59bb',
      CAMP.parent/'parse_camp.py':'d28f380a2f0bb61bd841931ca5cfa53583559d220fbf70281a5e90225ee66c80',
      ROOT/'tests/rail-station-native/run.py':'679c163fc6586efa371f28ecb9de6d7ee1afac08e2c51081bf7099ff22c2f116',
      ROOT/'tests/weather-lab/weather_archive.py':'b36cddd9650d0bde6528ecc21d05c3ec98defd4a8586f5b0b7c33667f88ab487'}
ACTIVE='a1a7b38f951aff61ced609857729bedcd638b5a5fccfa611ee04915ddd94cc76'
CLASS_NAMES={'fr/tlc/habitat/HabitatProof.class','fr/tlc/habitat/HabitatProof$Sample.class'}
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_HABITAT_NAMESPACE_LOOPBACK_ONLY
ulimit -f 65536
ulimit -c 0
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 "$4/bin/java" -Xms1G -Xmx4G -Dtlc.habitat.qa.armed=true -Dtlc.habitat.qa.mode="$7" -Dtlc.habitat.qa.nonce="$6" -Dtlc.habitat.qa.root="$5" @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''
stage='gate'
def need(v):
    if not v:raise RuntimeError('refused')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def git(*args):return subprocess.run(['git',*args],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,check=True,timeout=10).stdout.rstrip('\n')
def check_deadline():
    e=os.environ;deadline=dt.datetime.fromisoformat(e['TLC_HABITAT_DEADLINE']);need(deadline.utcoffset()==dt.timedelta(0) and dt.timedelta(0)<deadline-dt.datetime.now(dt.timezone.utc)<=dt.timedelta(hours=1))
def gate(lab):
    e=os.environ;need(e.get('TLC_HABITAT_ARMED')=='yes' and e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted' and e.get('RUNNER_OS')=='Linux' and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and e.get('GITHUB_REPOSITORY_ID')=='1505696439' and e.get('GITHUB_REPOSITORY_OWNER_ID')=='41698399' and e.get('GITHUB_ACTOR_ID')=='41698399' and e.get('GITHUB_ACTOR')=='Braoux' and e.get('GITHUB_TRIGGERING_ACTOR')=='Braoux' and e.get('GITHUB_RUN_ATTEMPT')=='1' and e.get('GITHUB_EVENT_NAME')=='push' and e.get('GITHUB_REF')==BRANCH and os.getuid()!=0)
    check_deadline()
    source=e.get('TLC_HABITAT_SOURCE','');head=e.get('GITHUB_SHA','');need(re.fullmatch('[a-f0-9]{40}',source) and re.fullmatch('[a-f0-9]{40}',head) and source!=head)
    need(git('rev-parse','HEAD')==head and git('rev-list','--parents','-n1','HEAD')==head+' '+source and git('diff-tree','--no-commit-id','--name-status','--no-renames','-r','HEAD')=='A\t'+WORKFLOW and not git('status','--porcelain'))
    temp=Path(e['RUNNER_TEMP']).resolve();need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and lab.name.startswith('tlc-habitat.') and lab.is_dir() and not list(lab.iterdir()))
    need(all(p.is_file() and p.resolve()==p and digest(p)==pin for p,pin in PINS.items()))
def activate(raw):
    need(hashlib.sha256(raw).hexdigest()==PINS[B/'HabitatProof.java'] and raw.count(b'ACTIVATION=false')==1)
    data=raw.replace(b'ACTIVATION=false',b'ACTIVATION=true');need(hashlib.sha256(data).hexdigest()==ACTIVE);return data
def helpers():
    sys.path.insert(0,str(CAMP.parent));spec=importlib.util.spec_from_file_location('habitat_reviewed_helpers',CAMP);c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c);return c,c.r
def ponder_bytes(create):
    # Native Create already provides this dependency at runtime through JarJar.
    # Only the compiler needs its interface superclass available separately.
    need(create.is_file() and create.resolve()==create and create.stat().st_nlink==1 and digest(create)==CREATE_SHA)
    with ZipFile(create) as z:
        names=z.namelist();need(names.count(PONDER_ENTRY)==1);info=z.getinfo(PONDER_ENTRY)
        need(info.file_size==PONDER_SIZE)
        with z.open(info) as f:raw=f.read(PONDER_SIZE+1)
    need(len(raw)==PONDER_SIZE and hashlib.sha256(raw).hexdigest()==PONDER_SHA)
    return raw

def compile_category(raw):
    # Bounded closed vocabulary. Do not print compiler messages, paths or snippets.
    if len(raw)>MAX_COMPILE_LOG:return 'log_limit'
    if b'net.createmod.ponder.api.VirtualBlockEntity' in raw:return 'ponder_classpath'
    if b'class file for' in raw or b'package ' in raw and b'does not exist' in raw:return 'classpath'
    if b'cannot find symbol' in raw:return 'symbol'
    if b'incompatible types' in raw:return 'type'
    if b'has private access' in raw or b'has protected access' in raw:return 'access'
    if b'release version' in raw and b'not supported' in raw:return 'java_release'
    return 'other'

def compile_host(lab,java,d,mods,r):
    src=lab/'HabitatProof.java';r.exclusive(src,activate((B/src.name).read_bytes()));lines=(d/r.ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='));fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar','libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar'];refs=[d/x for x in fixed+(module+':'+legacy).split(':')];need(all(p.is_file() and p.resolve()==p and p.is_relative_to(d/'libraries') for p in refs))
    for name,pin in r.CORE.values():p=mods/name;need(digest(p)==pin);refs.append(p)
    p=mods/ASTRO;need(digest(p)==ASTRO_SHA);refs.append(p)
    ponder=lab/'ponder-compile-only.jar';r.exclusive(ponder,ponder_bytes(mods/CREATE_NAME));need(digest(ponder)==PONDER_SHA);refs.append(ponder)
    print('TLC_HABITAT_COMPILE_STAGE embedded_ponder=1',flush=True)
    out=lab/'classes';out.mkdir()
    with (lab/'compile-private.log').open('xb') as f:q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(out),str(src)],stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=120,env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
    if q.returncode!=0:
        with (lab/'compile-private.log').open('rb') as f:raw=f.read(MAX_COMPILE_LOG+1)
        print('TLC_HABITAT_COMPILE_REFUSED category='+compile_category(raw),flush=True);need(False)
    cs=r.files(out,8<<20)
    if set(cs)!=CLASS_NAMES:print('TLC_HABITAT_COMPILE_REFUSED category=class_roster',flush=True);need(False)
    jar=lab/'tlc-habitat-proof.jar'
    with ZipFile(jar,'x',compression=ZIP_DEFLATED) as z:
        for n,p in sorted(cs.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),(B/'neoforge.mods.toml').read_bytes(),compress_type=ZIP_DEFLATED)
    with ZipFile(jar) as z:need(z.testzip() is None and set(z.namelist())==CLASS_NAMES|{'META-INF/neoforge.mods.toml'})
    print('TLC_HABITAT_COMPILED classes=2 minecraft=0',flush=True);return jar
def mk(parent,nonce,d,mods,host,mode,c,r):
    root=parent/(WORLD+'-'+nonce);root.mkdir(mode=0o700);shutil.copytree(d/'libraries',root/'libraries');(root/'mods').mkdir();(root/'home').mkdir()
    for name,pin in r.CORE.values():shutil.copyfile(mods/name,root/'mods'/name);need(digest(root/'mods'/name)==pin)
    shutil.copyfile(mods/ASTRO,root/'mods'/ASTRO);need(digest(root/'mods'/ASTRO)==ASTRO_SHA)
    shutil.copyfile(host,root/'mods'/host.name);need(digest(root/'mods'/host.name)==digest(host))
    props=c.properties(nonce);props.update({'level-name':WORLD,'level-seed':'558339120','spawn-animals':'true'})
    for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in props.items()),'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n','.tlc-seal':f'TLC_HABITAT {mode} {nonce}\n'}.items():r.exclusive(root/n,raw.encode('ascii'))
    need(not (root/WORLD).exists());return root
def run(root,nonce,java,mode,c):
    check_deadline();need(mode in ('seed','cold'));cmd=['timeout','--kill-after=15s','240s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc','/bin/bash','-c',NS,'isolated-habitat',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root),nonce,mode]
    log=root/'habitat-private.log';began=time.monotonic();abort=None;seen_world=False
    def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with log.open('xb') as out:
        proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True,start_new_session=True,preexec_fn=limit,env={'HOME':str(root/'home'),'JAVA_HOME':str(java),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        try:
            while proc.poll() is None:
                if log.stat().st_size>MAX_LOG:abort='log_limit';break
                if time.monotonic()-began>260:abort='deadline';break
                w=root/WORLD
                if w.exists() or w.is_symlink():seen_world=True;c.live_world_budget(w)
                elif seen_world:abort='world_root';break
                c.live_world_budget(root,2<<30,128<<20,16000)
                time.sleep(.5)
        except Exception:abort='budget'
        finally:
            if proc.poll() is None or c.group_exists(proc.pid):
                if abort is None:abort='group_remaining'
                c.stop_group(proc)
            need(not c.group_exists(proc.pid) and proc.poll() is not None)
    need(log.is_file() and log.resolve()==log and log.stat().st_nlink==1)
    with log.open('rb') as f:raw=f.read(MAX_LOG+1)
    ok,marks=parse(raw,proc.returncode,mode)
    for m in marks:print(m,flush=True)
    if abort or not ok:print('TLC_HABITAT_NOT_PROVEN reason='+(abort or 'parser'),flush=True);need(False)
def inventory(root,r):
    files=r.index(root/WORLD);need('level.dat' in files and not any(set(p.split('/'))&{'playerdata','advancements','stats'} for p in files));return files
def check_runtime(root,host,lib,r):
    need(r.index(root/'libraries',900<<20)==lib)
    expected={name:pin for name,pin in r.CORE.values()}|{ASTRO:ASTRO_SHA,host.name:digest(host)}
    need(r.index(root/'mods',256<<20)==expected)
def proof_marker(raw):
    if not re.fullmatch(rb'[0-9]{1,9}\.[0-9]{12}(?: [0-9]{1,9}\.[0-9]{12}){3}\n',raw):return False
    a,c,b,d=map(float,raw.split());return a>0 and b>0 and c>0 and d>=0

def main(lab):
    global stage
    gate(lab);os.umask(0o077);java=Path(os.environ['JAVA_HOME_21_X64']).resolve();need((java/'bin/javac').is_file());c,r=helpers()
    stage='prefetch';(lab/'home').mkdir();d,mods=c.prefetch(lab,java)
    r.exclusive(mods/ASTRO,r.fetch(ASTRO_URL,'cdn.modrinth.com',38325446));need(digest(mods/ASTRO)==ASTRO_SHA)
    spec=importlib.util.spec_from_file_location('habitat_asset_verifier',VERIFY);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
    need(v.check(CORE,mods/ASTRO)=='STATIC_REF_ONLY_PASS');print('TLC_HABITAT_ASSET_EXACT mods=4',flush=True)
    stage='compile';host=compile_host(lab,java,d,mods,r);lib=r.index(d/'libraries',900<<20)
    stage='seed';nonce=secrets.token_hex(16);source=mk(lab,nonce,d,mods,host,'seed',c,r);check_runtime(source,host,lib,r);run(source,nonce,java,'seed',c);check_runtime(source,host,lib,r)
    stage='seed_inventory';original=inventory(source,r);marker=c.bounded_marker(source,'.habitat');need(proof_marker(marker))
    stage='cold_copy';parent=lab/'cold';parent.mkdir();cold=mk(parent,nonce,d,mods,host,'cold',c,r);shutil.copytree(source/WORLD,cold/WORLD);need(inventory(cold,r)==original);r.exclusive(cold/'.habitat',marker);check_runtime(cold,host,lib,r)
    stage='cold';run(cold,nonce,java,'cold',c);check_runtime(cold,host,lib,r);check_runtime(source,host,lib,r)
    stage='post_integrity';need(inventory(source,r)==original and c.bounded_marker(source,'.habitat')==marker and c.bounded_marker(cold,'.habitat')==marker);inventory(cold,r);need(all(digest(p)==pin for p,pin in PINS.items()));print('TLC_HABITAT_COMPLETE fixed_rooms=2 seed_cold=1 source_unchanged=1 scrub_removal_unproven=1 players=0 client=0 release=0',flush=True)
if __name__=='__main__':
    try:need(len(sys.argv)==2);main(Path(sys.argv[1]))
    except Exception:print('TLC_HABITAT_NATIVE_REFUSED stage='+stage,file=sys.stderr);raise SystemExit(2)

#!/usr/bin/env python3
"""Locked exact hosted one-shot. No network during native runtime, no release."""
import datetime as dt,hashlib,importlib.util,json,os,re,resource,secrets,shutil,subprocess,sys,time,uuid
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from parse_ship_symmetric import parse,MAX_LOG,diagnostic
B=Path(__file__).resolve().parent
ROOT=B.parent.parent.parent
ROSTER=ROOT/'experiments/habitable-spacecraft/aeronauten-native/disk_roster.py'
ROSTER_SHA='4a986378206616fb5303f3d8ee725ebd6111ff7fcd6aed0554276ca2bb596020'
WORLD='tlc-ship-symmetric'
BRANCH='refs/heads/ci/339-ship-symmetric-once-20261224'
WORKFLOW='.github/workflows/ship-symmetric-once.yml'
CAMP=ROOT/'tests/camp-home519-520/native_camp.py'
CORE_PROFILE=ROOT/'pack/core.index.json'
SPACE_PROFILE=ROOT/'pack/space.index.json'
STOCK={
 'create-1.21.1-6.0.10.jar':'ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a',
 'sable-neoforge-1.21.1-2.0.6.jar':'9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2',
 'create-aeronautics-bundled-1.21.1-1.3.3.jar':'f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f',
 'create_aeronauten-0.2.0-alpha6c.jar':'b2a6ac6409361c889abfee5a5fc1c34e3dbd21e2c460d87e213e9d2426cde29e',
 'dimensional_sable-1.1.0.jar':'c1cb8db8a4241d7301eb45322807a4cbe8fad3920b7d1a0318f973b4591ba681',
}
SABLE='sable-neoforge-1.21.1-2.0.6.jar'
NESTED='META-INF/jarjar/sable-companion-common-1.21.1-1.6.0.jar'
NESTED_SIZE=35444
PONDER_OUTER='create-1.21.1-6.0.10.jar'
PONDER='META-INF/jarjar/ponder-neoforge-1.0.82+mc1.21.1.jar'
PONDER_SIZE=820109
PONDER_SHA='0cf4611ad853042b689ac386184c5bbe02950efcffddb49e5f604e82baddb0dc'
NESTED_SHA='873633e35046e3761b277ff8a1ecad0d55d9a3014fa81a0b084c9aecba1f3bed'
MAX_COMPILE_LOG=65536
PINS={B/'ShipSymmetricProof.java':'25cd5266e14aaa0862e61fdf27808c1252eb02a0831fa2566c5fcf5245f0a142',
      B/'neoforge.mods.toml':'9cac2fe94784b50b3983cc3afbcd571c4a037d821cf8551bcb3c7c3ef9b41a76',
      ROSTER:ROSTER_SHA,
      CORE_PROFILE:'83038ec01b92dce0f2504f4563b18e4a4845063b7d9505627d150d9cdb31b80e',
      SPACE_PROFILE:'a250fc3c277b572b78ca94ae83a57b3296893744a91d724e5dc809e0fb5a670e',
      CAMP:'8cbef1f1b8364679f3ccf0cff4d0450209aeee547989b59f57b4ac16450d59bb',
      CAMP.parent/'parse_camp.py':'d28f380a2f0bb61bd841931ca5cfa53583559d220fbf70281a5e90225ee66c80',
      ROOT/'tests/rail-station-native/run.py':'679c163fc6586efa371f28ecb9de6d7ee1afac08e2c51081bf7099ff22c2f116',
      ROOT/'tests/weather-lab/weather_archive.py':'b36cddd9650d0bde6528ecc21d05c3ec98defd4a8586f5b0b7c33667f88ab487',
      ROOT/'tests/adastra-stock/stock_world_gate.py':'2d7c55c341ed9766fd9b63331addb47ec201d000289eac83a274f45c0813e61d'}
ACTIVE='7d7d8ad434dd4defd5ab6b2cd423ab74beaefe9d71bd488c9e6c94c3441bda5e'
CLASS_NAMES={'fr/tlc/space/ShipSymmetricProof.class','fr/tlc/space/ShipSymmetricProof$Held.class'}
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_SHIP_SYMMETRIC_NAMESPACE_LOOPBACK_ONLY
ulimit -f 65536
ulimit -c 0
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 "$4/bin/java" -Xms1G -Xmx4G -Dtlc.ship.symmetric.armed=true -Dtlc.ship.symmetric.mode="$7" -Dtlc.ship.symmetric.nonce="$6" -Dtlc.ship.symmetric.root="$5" @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''
stage='gate'
def need(v):
    if not v:raise RuntimeError('refused')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def git(*args):return subprocess.run(['git',*args],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,check=True,timeout=10).stdout.rstrip('\n')
def check_deadline():
    e=os.environ;deadline=dt.datetime.fromisoformat(e['TLC_SHIP_SYMMETRIC_DEADLINE']);need(deadline.utcoffset()==dt.timedelta(0) and dt.timedelta(0)<deadline-dt.datetime.now(dt.timezone.utc)<=dt.timedelta(hours=1))
def gate(lab):
    e=os.environ;need(e.get('TLC_SHIP_SYMMETRIC_ARMED')=='yes' and e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted' and e.get('RUNNER_OS')=='Linux' and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and e.get('GITHUB_REPOSITORY_ID')=='1505696439' and e.get('GITHUB_REPOSITORY_OWNER_ID')=='41698399' and e.get('GITHUB_ACTOR_ID')=='41698399' and e.get('GITHUB_ACTOR')=='Braoux' and e.get('GITHUB_TRIGGERING_ACTOR')=='Braoux' and e.get('GITHUB_RUN_ATTEMPT')=='1' and e.get('GITHUB_EVENT_NAME')=='push' and e.get('GITHUB_REF')==BRANCH and os.getuid()!=0)
    check_deadline()
    source=e.get('TLC_SHIP_SYMMETRIC_SOURCE','');head=e.get('GITHUB_SHA','');need(re.fullmatch('[a-f0-9]{40}',source) and re.fullmatch('[a-f0-9]{40}',head) and source!=head)
    need(git('rev-parse','HEAD')==head and git('rev-list','--parents','-n1','HEAD')==head+' '+source and git('diff-tree','--no-commit-id','--name-status','--no-renames','-r','HEAD')=='A\t'+WORKFLOW and not git('status','--porcelain'))
    temp=Path(e['RUNNER_TEMP']).resolve();need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and lab.name.startswith('tlc-ship-symmetric.') and lab.is_dir() and not list(lab.iterdir()))
    need(all(p.is_file() and p.resolve()==p and digest(p)==pin for p,pin in PINS.items()))
def activate(raw):
    need(hashlib.sha256(raw).hexdigest()==PINS[B/'ShipSymmetricProof.java'] and raw.count(b'ACTIVATION=false')==1)
    data=raw.replace(b'ACTIVATION=false',b'ACTIVATION=true');need(hashlib.sha256(data).hexdigest()==ACTIVE);return data
def helpers():
    sys.path.insert(0,str(CAMP.parent));spec=importlib.util.spec_from_file_location('habitat_reviewed_helpers',CAMP);c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c);return c,c.r
def profile():
    need(digest(CORE_PROFILE)==PINS[CORE_PROFILE] and digest(SPACE_PROFILE)==PINS[SPACE_PROFILE]);d=json.loads(CORE_PROFILE.read_bytes());need(d['dependencies']=={'minecraft':'1.21.1','neoforge':'21.1.268'} and len(d['files'])==3);extra=json.loads(SPACE_PROFILE.read_bytes());need(len(extra)==2)
    files={}
    for a in d['files']+extra:
        name=Path(a['path']).name;need(name in STOCK and name not in files and a['path']=='mods/'+name and len(a['downloads'])==1 and 0<a['fileSize']<=64<<20);files[name]=a
    need(set(files)==set(STOCK));return files

def verify_asset(a,raw):
    name=Path(a['path']).name
    return len(raw)==a['fileSize'] and hashlib.sha256(raw).hexdigest()==STOCK.get(name) and all(hashlib.new(h,raw).hexdigest()==a['hashes'][h] for h in ('sha1','sha512'))

def prefetch(lab,java,c,r):
    d=lab/'installed';d.mkdir();jar=d/'installer.jar';r.exclusive(jar,r.fetch(r.INSTALLER,'maven.neoforged.net',32<<20));need(digest(jar)==r.INSTALLER_HASH)
    c.run_installer(lab,java,d,jar);need((d/r.ARGS).is_file() and digest(jar)==r.INSTALLER_HASH)
    mods=lab/'stock';mods.mkdir()
    for name,a in profile().items():
        raw=r.fetch(a['downloads'][0],'cdn.modrinth.com',a['fileSize']);need(verify_asset(a,raw));r.exclusive(mods/name,raw)
    need(r.index(mods,128<<20)==STOCK);return d,mods

def nested_bytes(outer,source=SABLE,member=NESTED,size=NESTED_SIZE,pin=NESTED_SHA):
    need(outer.is_file() and outer.resolve()==outer and outer.stat().st_nlink==1 and digest(outer)==STOCK[source])
    with ZipFile(outer) as z:
        need(z.namelist().count(member)==1);info=z.getinfo(member);need(info.file_size==size and not info.flag_bits&1)
        with z.open(info) as f:raw=f.read(size+1)
    need(len(raw)==size and hashlib.sha256(raw).hexdigest()==pin);return raw

def compile_category(raw):
    # Bounded closed vocabulary. Do not print compiler messages, paths or snippets.
    if len(raw)>MAX_COMPILE_LOG:return 'log_limit'
    if b'class file for' in raw or b'package ' in raw and b'does not exist' in raw:return 'classpath'
    if b'cannot find symbol' in raw:return 'symbol'
    if b'incompatible types' in raw:return 'type'
    if b'has private access' in raw or b'has protected access' in raw:return 'access'
    if b'release version' in raw and b'not supported' in raw:return 'java_release'
    return 'other'

def compile_host(lab,java,d,mods,r):
    src=lab/'ShipSymmetricProof.java';r.exclusive(src,activate((B/src.name).read_bytes()));lines=(d/r.ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='));fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar','libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar'];refs=[d/x for x in fixed+(module+':'+legacy).split(':')];need(all(p.is_file() and p.resolve()==p and p.is_relative_to(d/'libraries') for p in refs))
    for name,pin in STOCK.items():p=mods/name;need(digest(p)==pin);refs.append(p)
    nested=lab/'sable-companion-compile-only.jar';r.exclusive(nested,nested_bytes(mods/SABLE));need(digest(nested)==NESTED_SHA);refs.append(nested)
    ponder=lab/'ponder-compile-only.jar';r.exclusive(ponder,nested_bytes(mods/PONDER_OUTER,PONDER_OUTER,PONDER,PONDER_SIZE,PONDER_SHA));need(digest(ponder)==PONDER_SHA);refs.append(ponder)
    print('TLC_SHIP_SYMMETRIC_COMPILE_STAGE embedded_sable_companion=1 embedded_ponder=1',flush=True)
    out=lab/'classes';out.mkdir()
    with (lab/'compile-private.log').open('xb') as f:q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(out),str(src)],stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=120,env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
    if q.returncode!=0:
        with (lab/'compile-private.log').open('rb') as f:raw=f.read(MAX_COMPILE_LOG+1)
        print('TLC_SHIP_SYMMETRIC_COMPILE_REFUSED category='+compile_category(raw),flush=True);need(False)
    cs=r.files(out,8<<20)
    if set(cs)!=CLASS_NAMES:print('TLC_SHIP_SYMMETRIC_COMPILE_REFUSED category=class_roster',flush=True);need(False)
    jar=lab/'tlc-ship-symmetric-proof.jar'
    with ZipFile(jar,'x',compression=ZIP_DEFLATED) as z:
        for n,p in sorted(cs.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),(B/'neoforge.mods.toml').read_bytes(),compress_type=ZIP_DEFLATED)
    with ZipFile(jar) as z:need(z.testzip() is None and set(z.namelist())==CLASS_NAMES|{'META-INF/neoforge.mods.toml'})
    print('TLC_SHIP_SYMMETRIC_COMPILED classes=2 minecraft=0',flush=True);return jar
def mk(parent,nonce,d,mods,host,mode,c,r):
    root=parent/(WORLD+'-'+nonce);root.mkdir(mode=0o700);shutil.copytree(d/'libraries',root/'libraries');(root/'mods').mkdir();(root/'home').mkdir()
    for name,pin in STOCK.items():shutil.copyfile(mods/name,root/'mods'/name);need(digest(root/'mods'/name)==pin)
    shutil.copyfile(host,root/'mods'/host.name);need(digest(root/'mods'/host.name)==digest(host))
    props=c.properties(nonce);props.update({'level-name':WORLD,'level-seed':'3395582026','spawn-animals':'false'})
    for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in props.items()),'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n','.tlc-seal':f'TLC_SHIP_SYMMETRIC {mode} {nonce}\n'}.items():r.exclusive(root/n,raw.encode('ascii'))
    need(not (root/WORLD).exists());return root
def run(root,nonce,java,mode,c):
    check_deadline();need(mode=='seed');cmd=['timeout','--kill-after=15s','300s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc','/bin/bash','-c',NS,'isolated-ship-launch',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root),nonce,mode]
    log=root/'habitat-private.log';began=time.monotonic();abort=None;seen_world=False
    def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with log.open('xb') as out:
        proc=subprocess.Popen(cmd,stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,close_fds=True,start_new_session=True,preexec_fn=limit,env={'HOME':str(root/'home'),'JAVA_HOME':str(java),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
        try:
            while proc.poll() is None:
                if log.stat().st_size>MAX_LOG:abort='log_limit';break
                if time.monotonic()-began>320:abort='deadline';break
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
    if abort or not ok:
        print('TLC_SHIP_SYMMETRIC_NOT_PROVEN reason='+(abort or 'parser')+' '+diagnostic(raw,proc.returncode),flush=True);need(False)
def inventory(root,r):
    files=r.index(root/WORLD);need('level.dat' in files and not any(set(p.split('/'))&{'playerdata','advancements','stats'} for p in files));return files
def check_runtime(root,host,lib,r):
    need(r.index(root/'libraries',900<<20)==lib)
    expected=STOCK|{host.name:digest(host)}
    need(r.index(root/'mods',256<<20)==expected)
def proof_marker(raw):
    need(re.fullmatch(rb'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}\n',raw) is not None);ident=uuid.UUID(raw.decode('ascii').strip());need(ident.int!=0);return ident

def load_roster():
    need(ROSTER.is_file() and ROSTER.resolve()==ROSTER and digest(ROSTER)==ROSTER_SHA);spec=importlib.util.spec_from_file_location('pinned_ship_disk_roster',ROSTER);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main(lab):
    global stage
    gate(lab);os.umask(0o077);java=Path(os.environ['JAVA_HOME_21_X64']).resolve();need((java/'bin/javac').is_file());c,r=helpers()
    stage='prefetch';(lab/'home').mkdir();d,mods=prefetch(lab,java,c,r);print('TLC_SHIP_SYMMETRIC_ASSET_EXACT mods=5',flush=True)
    stage='compile';host=compile_host(lab,java,d,mods,r);lib=r.index(d/'libraries',900<<20)
    stage='seed';nonce=secrets.token_hex(16);source=mk(lab,nonce,d,mods,host,'seed',c,r);check_runtime(source,host,lib,r);run(source,nonce,java,'seed',c);check_runtime(source,host,lib,r)
    stage='seed_inventory';original=inventory(source,r);marker=c.bounded_marker(source,'.ship-id');ident=proof_marker(marker)
    stage='seed_disk_roster';disk_roster=load_roster();
    try:disk_roster.scan(source/WORLD,original,ident,disk_roster.ORBIT)
    except disk_roster.Refused as ex:print('TLC_SHIP_SYMMETRIC_DISK_REFUSED gate='+str(ex),flush=True);need(False)
    print('TLC_SHIP_SYMMETRIC_DISK_PASS mode=seed logical_records=1 pointers=1 occupancy=1',flush=True)
    stage='post_integrity';need(inventory(source,r)==original and c.bounded_marker(source,'.ship-id')==marker);need(all(digest(p)==pin for p,pin in PINS.items()));print('TLC_SHIP_SYMMETRIC_COMPLETE native_center=1 native_ascent=1 automatic_orbit=1 same_uuid=1 native_fuel_spent=1 disk_roster=1 players=0 pilot=0 cold=0 release=0',flush=True)
if __name__=='__main__':
    try:need(len(sys.argv)==2);main(Path(sys.argv[1]))
    except Exception:print('TLC_SHIP_SYMMETRIC_NATIVE_REFUSED stage='+stage,file=sys.stderr);raise SystemExit(2)

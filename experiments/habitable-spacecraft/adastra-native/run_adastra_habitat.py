#!/usr/bin/env python3
"""Locked exact hosted one-shot. No network during native runtime, no release."""
import datetime as dt,hashlib,importlib.util,json,os,re,resource,secrets,shutil,subprocess,sys,time,tomllib
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from parse_adastra_habitat import parse,MAX_LOG,diagnostic
B=Path(__file__).resolve().parent
ROOT=B.parent.parent.parent
WORLD='tlc-adastra-habitat'
BRANCH='refs/heads/ci/558-adastra-habitat-v2-once-20261224'
WORKFLOW='.github/workflows/adastra-habitat-v2-once.yml'
CAMP=ROOT/'tests/camp-home519-520/native_camp.py'
PROFILE=ROOT/'lab/playable/candidates/adastra-stock/ad-astra-stock-profile.json'
STOCK={
 'adastra-1.21.1-1.16.26-neoforge.jar':'b8d1441e284db2e1e8ce5ffe739452633c90725312e476db8d8a0a4b64126856',
 'resourcefullib-neoforge-1.21-3.0.12.jar':'5e36f2c69de008dc5795f730c84ab767688f15c810944b585485349a0c911261',
 'resourcefulconfig-neoforge-1.21-3.0.11.jar':'25b4f3502d25c535004acd4a9420272fff01d2f1e2df352239fec93fdab005d4',
 'common-storage-lib-neoforge-1.21.1-0.0.10.jar':'921bd8d255a65b5e21a5c74aa661d1ea4ed034febcfbb5939da054ce08f9d109',
}
CSL='common-storage-lib-neoforge-1.21.1-0.0.10.jar'
NESTED={
 'META-INF/jars/common-storage-lib-data-neoforge-1.21.1-0.0.10.jar':(36646,'3d2c2ddada08ed68ffdef3a77c386d7151b3c17226123579b5f7611b6c808d42'),
 'META-INF/jars/common-storage-lib-lookup-neoforge-1.21.1-0.0.10.jar':(23517,'e47e9ab127d6a15e53210b78affa045c1e24f39ca128f6e09794d669c440e801'),
 'META-INF/jars/common-storage-lib-resources-neoforge-1.21.1-0.0.10.jar':(107168,'f8912dc82f149d29ef5f0c178d7641a968bc668ef8559a0b1df362e1f6186cff'),
}
MAX_COMPILE_LOG=65536
RANGE_LIBS={
 'libraries/net/neoforged/fancymodloader/loader/4.0.45/loader-4.0.45.jar':'8390398e67df23e72d85ed809685be2752c8ec545b7cbb6ad4b70fdc81e4dcd4',
 'libraries/org/apache/maven/maven-artifact/3.8.5/maven-artifact-3.8.5.jar':'91172bc294d6eab02fc9f45f4ea01fd0e418962d128cf489abea7b6957d988ee',
 'libraries/org/apache/commons/commons-lang3/3.14.0/commons-lang3-3.14.0.jar':'7b96bf3ee68949abb5bc465559ac270e0551596fa34523fddf890ec418dde13c',
 'libraries/org/apache/logging/log4j/log4j-api/2.22.1/log4j-api-2.22.1.jar':'5d7beae7ff15d8516d6517121d7f12a79a6ac180df64b5fcec55d5be21056e53',
 'libraries/org/apache/logging/log4j/log4j-core/2.22.1/log4j-core-2.22.1.jar':'46dccecac556623d8e2ce8648496824a82951d139062a4e61148aff1a25ed18d',
}
RANGE_PASS='TLC_ADASTRA_HABITAT_RANGE_PASS duplicate_endpoint_refused=1 singleton_exact=1 minecraft=0' 
PINS={B/'ExactRangeCheck.java':'0bc0b80d134aabbc75ec5daa29fc973d37fb7939beee72c221cc181976569e13',
      B/'AdAstraHabitatProof.java':'a00ef3b4e0295ba209ab7bf81aafe3db5640a6cb3e111f47f35ae975bd620bf7',
      B/'neoforge.mods.toml':'4f64084d5fcada3a0ed26950adf6bfa3cf29a00d3f586701d47c8b305f369b09',
      PROFILE:'38f4e7ab22c3d62c733a8507a5bb154e668dd5e6b387ea595cf3ec0d6c626980',
      CAMP:'8cbef1f1b8364679f3ccf0cff4d0450209aeee547989b59f57b4ac16450d59bb',
      CAMP.parent/'parse_camp.py':'d28f380a2f0bb61bd841931ca5cfa53583559d220fbf70281a5e90225ee66c80',
      ROOT/'tests/rail-station-native/run.py':'679c163fc6586efa371f28ecb9de6d7ee1afac08e2c51081bf7099ff22c2f116',
      ROOT/'tests/weather-lab/weather_archive.py':'b36cddd9650d0bde6528ecc21d05c3ec98defd4a8586f5b0b7c33667f88ab487'}
ACTIVE='1c4b940aea5c5d400f6a522d7b4404cc871071ee8ec8fa7381310e8a25c895ed'
CLASS_NAMES={'fr/tlc/habitat/AdAstraHabitatProof.class','fr/tlc/habitat/AdAstraHabitatProof$Supply.class'}
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_ADASTRA_HABITAT_NAMESPACE_LOOPBACK_ONLY
ulimit -f 65536
ulimit -c 0
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 "$4/bin/java" -Xms1G -Xmx4G -Dtlc.adastra.habitat.armed=true -Dtlc.adastra.habitat.mode="$7" -Dtlc.adastra.habitat.nonce="$6" -Dtlc.adastra.habitat.root="$5" @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''
stage='gate'
def need(v):
    if not v:raise RuntimeError('refused')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def git(*args):return subprocess.run(['git',*args],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,check=True,timeout=10).stdout.rstrip('\n')
def check_deadline():
    e=os.environ;deadline=dt.datetime.fromisoformat(e['TLC_ADASTRA_HABITAT_DEADLINE']);need(deadline.utcoffset()==dt.timedelta(0) and dt.timedelta(0)<deadline-dt.datetime.now(dt.timezone.utc)<=dt.timedelta(hours=1))
def gate(lab):
    e=os.environ;need(e.get('TLC_ADASTRA_HABITAT_ARMED')=='yes' and e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted' and e.get('RUNNER_OS')=='Linux' and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and e.get('GITHUB_REPOSITORY_ID')=='1505696439' and e.get('GITHUB_REPOSITORY_OWNER_ID')=='41698399' and e.get('GITHUB_ACTOR_ID')=='41698399' and e.get('GITHUB_ACTOR')=='Braoux' and e.get('GITHUB_TRIGGERING_ACTOR')=='Braoux' and e.get('GITHUB_RUN_ATTEMPT')=='1' and e.get('GITHUB_EVENT_NAME')=='push' and e.get('GITHUB_REF')==BRANCH and os.getuid()!=0)
    check_deadline()
    source=e.get('TLC_ADASTRA_HABITAT_SOURCE','');head=e.get('GITHUB_SHA','');need(re.fullmatch('[a-f0-9]{40}',source) and re.fullmatch('[a-f0-9]{40}',head) and source!=head)
    need(git('rev-parse','HEAD')==head and git('rev-list','--parents','-n1','HEAD')==head+' '+source and git('diff-tree','--no-commit-id','--name-status','--no-renames','-r','HEAD')=='A\t'+WORKFLOW and not git('status','--porcelain'))
    temp=Path(e['RUNNER_TEMP']).resolve();need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and lab.name.startswith('tlc-adastra-habitat.') and lab.is_dir() and not list(lab.iterdir()))
    need(all(p.is_file() and p.resolve()==p and digest(p)==pin for p,pin in PINS.items()))
def activate(raw):
    need(hashlib.sha256(raw).hexdigest()==PINS[B/'AdAstraHabitatProof.java'] and raw.count(b'ACTIVATION=false')==1)
    data=raw.replace(b'ACTIVATION=false',b'ACTIVATION=true');need(hashlib.sha256(data).hexdigest()==ACTIVE);return data
def helpers():
    sys.path.insert(0,str(CAMP.parent));spec=importlib.util.spec_from_file_location('habitat_reviewed_helpers',CAMP);c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c);return c,c.r
def profile():
    need(digest(PROFILE)==PINS[PROFILE]);d=json.loads(PROFILE.read_bytes());need(d['minecraft']=='1.21.1' and d['neoforge']=='21.1.268' and len(d['files'])==4)
    files={}
    for a in d['files']:
        name=Path(a['path']).name;need(name in STOCK and name not in files and a['path']=='mods/'+name and a['sha256']==STOCK[name] and len(a['downloads'])==1 and 0<a['fileSize']<=8<<20)
        files[name]=a
    need(set(files)==set(STOCK));return files

def verify_asset(a,raw):
    return len(raw)==a['fileSize'] and hashlib.sha256(raw).hexdigest()==a['sha256'] and all(hashlib.new(h,raw).hexdigest()==a['hashes'][h] for h in ('sha1','sha512'))

def prefetch(lab,java,c,r):
    d=lab/'installed';d.mkdir();jar=d/'installer.jar';r.exclusive(jar,r.fetch(r.INSTALLER,'maven.neoforged.net',32<<20));need(digest(jar)==r.INSTALLER_HASH)
    c.run_installer(lab,java,d,jar);need((d/r.ARGS).is_file() and digest(jar)==r.INSTALLER_HASH)
    mods=lab/'stock';mods.mkdir()
    for name,a in profile().items():
        raw=r.fetch(a['downloads'][0],'cdn.modrinth.com',a['fileSize']);need(verify_asset(a,raw));r.exclusive(mods/name,raw)
    need(r.index(mods,32<<20)==STOCK);return d,mods

def nested_bytes(outer):
    need(outer.is_file() and outer.resolve()==outer and outer.stat().st_nlink==1 and digest(outer)==STOCK[CSL]);result={}
    with ZipFile(outer) as z:
        names=[n for n in z.namelist() if n.endswith('.jar')];need(len(names)==len(NESTED) and set(names)==set(NESTED))
        for name,(size,sha) in NESTED.items():
            info=z.getinfo(name);need(info.file_size==size and not info.flag_bits&1)
            with z.open(info) as f:raw=f.read(size+1)
            need(len(raw)==size and hashlib.sha256(raw).hexdigest()==sha);result[Path(name).name]=raw
    return result

def compile_category(raw):
    # Bounded closed vocabulary. Do not print compiler messages, paths or snippets.
    if len(raw)>MAX_COMPILE_LOG:return 'log_limit'
    if b'class file for' in raw or b'package ' in raw and b'does not exist' in raw:return 'classpath'
    if b'cannot find symbol' in raw:return 'symbol'
    if b'incompatible types' in raw:return 'type'
    if b'has private access' in raw or b'has protected access' in raw:return 'access'
    if b'release version' in raw and b'not supported' in raw:return 'java_release'
    return 'other'

def range_check(lab,java,d,r):
    # Use exact FML version adapter and Maven library materialized by this installer.
    refs=[]
    for name,pin in RANGE_LIBS.items():
        p=d/name;need(p.is_file() and p.resolve()==p and digest(p)==pin);refs.append(p)
    meta=tomllib.loads((B/'neoforge.mods.toml').read_text());range_value=meta['dependencies']['tlc_adastra_habitat_proof'][0]['versionRange'];need(range_value=='[1.16.26]')
    out=lab/'range-classes';out.mkdir();env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'};cp=':'.join(map(str,refs))
    with (lab/'range-compile-private.log').open('xb') as f:q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',cp,'-d',str(out),str(B/'ExactRangeCheck.java')],stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=60,env=env)
    need(q.returncode==0 and set(r.files(out,1<<20))=={'ExactRangeCheck.class'})
    config=lab/'range-log4j.xml';r.exclusive(config,b'<Configuration status="OFF"><Appenders/><Loggers><Root level="off"/></Loggers></Configuration>')
    q=subprocess.run([str(java/'bin/java'),'-Dlog4j2.configurationFile='+str(config),'-cp',str(out)+':'+cp,'ExactRangeCheck',range_value],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL,timeout=30,env=env)
    need(q.returncode==0 and q.stdout==RANGE_PASS.encode('ascii')+b'\n');print(RANGE_PASS,flush=True)

def compile_host(lab,java,d,mods,r):
    src=lab/'AdAstraHabitatProof.java';r.exclusive(src,activate((B/src.name).read_bytes()));lines=(d/r.ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='));fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar','libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar'];refs=[d/x for x in fixed+(module+':'+legacy).split(':')];need(all(p.is_file() and p.resolve()==p and p.is_relative_to(d/'libraries') for p in refs))
    for name,pin in STOCK.items():p=mods/name;need(digest(p)==pin);refs.append(p)
    nested=lab/'compile-only-nested';nested.mkdir()
    for name,raw in nested_bytes(mods/CSL).items():p=nested/name;r.exclusive(p,raw);refs.append(p)
    print('TLC_ADASTRA_HABITAT_COMPILE_STAGE embedded_common_storage=3',flush=True)
    out=lab/'classes';out.mkdir()
    with (lab/'compile-private.log').open('xb') as f:q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(out),str(src)],stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=120,env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
    if q.returncode!=0:
        with (lab/'compile-private.log').open('rb') as f:raw=f.read(MAX_COMPILE_LOG+1)
        print('TLC_ADASTRA_HABITAT_COMPILE_REFUSED category='+compile_category(raw),flush=True);need(False)
    cs=r.files(out,8<<20)
    if set(cs)!=CLASS_NAMES:print('TLC_ADASTRA_HABITAT_COMPILE_REFUSED category=class_roster',flush=True);need(False)
    jar=lab/'tlc-adastra-habitat-proof.jar'
    with ZipFile(jar,'x',compression=ZIP_DEFLATED) as z:
        for n,p in sorted(cs.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),(B/'neoforge.mods.toml').read_bytes(),compress_type=ZIP_DEFLATED)
    with ZipFile(jar) as z:need(z.testzip() is None and set(z.namelist())==CLASS_NAMES|{'META-INF/neoforge.mods.toml'})
    print('TLC_ADASTRA_HABITAT_COMPILED classes=2 minecraft=0',flush=True);return jar
def mk(parent,nonce,d,mods,host,mode,c,r):
    root=parent/(WORLD+'-'+nonce);root.mkdir(mode=0o700);shutil.copytree(d/'libraries',root/'libraries');(root/'mods').mkdir();(root/'home').mkdir()
    for name,pin in STOCK.items():shutil.copyfile(mods/name,root/'mods'/name);need(digest(root/'mods'/name)==pin)
    shutil.copyfile(host,root/'mods'/host.name);need(digest(root/'mods'/host.name)==digest(host))
    props=c.properties(nonce);props.update({'level-name':WORLD,'level-seed':'5582642026','spawn-animals':'false'})
    for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in props.items()),'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n','.tlc-seal':f'TLC_ADASTRA_HABITAT {mode} {nonce}\n'}.items():r.exclusive(root/n,raw.encode('ascii'))
    need(not (root/WORLD).exists());return root
def run(root,nonce,java,mode,c):
    check_deadline();need(mode in ('seed','cold'));cmd=['timeout','--kill-after=15s','240s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc','/bin/bash','-c',NS,'isolated-adastra-habitat',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root),nonce,mode]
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
    if abort or not ok:
        print('TLC_ADASTRA_HABITAT_NOT_PROVEN reason='+(abort or 'parser')+' '+diagnostic(raw,proc.returncode),flush=True);need(False)
def inventory(root,r):
    files=r.index(root/WORLD);need('level.dat' in files and not any(set(p.split('/'))&{'playerdata','advancements','stats'} for p in files));return files
def check_runtime(root,host,lib,r):
    need(r.index(root/'libraries',900<<20)==lib)
    expected=STOCK|{host.name:digest(host)}
    need(r.index(root/'mods',256<<20)==expected)
def proof_marker(raw):
    if not re.fullmatch(rb'(?:0|[1-9][0-9]{0,12})(?: (?:0|[1-9][0-9]{0,12})){7}\n',raw):return False
    values=list(map(int,raw.split()))
    return all(values[i+1]>0 and values[i+2]>0 and 0<values[i+3]<32 for i in (0,4))

def main(lab):
    global stage
    gate(lab);os.umask(0o077);java=Path(os.environ['JAVA_HOME_21_X64']).resolve();need((java/'bin/javac').is_file());c,r=helpers()
    stage='prefetch';(lab/'home').mkdir();d,mods=prefetch(lab,java,c,r);print('TLC_ADASTRA_HABITAT_ASSET_EXACT mods=4',flush=True)
    stage='range_check';range_check(lab,java,d,r)
    stage='compile';host=compile_host(lab,java,d,mods,r);lib=r.index(d/'libraries',900<<20)
    stage='seed';nonce=secrets.token_hex(16);source=mk(lab,nonce,d,mods,host,'seed',c,r);check_runtime(source,host,lib,r);run(source,nonce,java,'seed',c);check_runtime(source,host,lib,r)
    stage='seed_inventory';original=inventory(source,r);marker=c.bounded_marker(source,'.habitat');need(proof_marker(marker))
    stage='cold_copy';parent=lab/'cold';parent.mkdir();cold=mk(parent,nonce,d,mods,host,'cold',c,r);shutil.copytree(source/WORLD,cold/WORLD);need(inventory(cold,r)==original);r.exclusive(cold/'.habitat',marker);check_runtime(cold,host,lib,r)
    stage='cold';run(cold,nonce,java,'cold',c);check_runtime(cold,host,lib,r);check_runtime(source,host,lib,r)
    stage='post_integrity';need(inventory(source,r)==original and c.bounded_marker(source,'.habitat')==marker and c.bounded_marker(cold,'.habitat')==marker);inventory(cold,r);need(all(digest(p)==pin for p,pin in PINS.items()));print('TLC_ADASTRA_HABITAT_COMPLETE fixed_rooms=2 seed_cold=1 source_unchanged=1 native_supply=1 sas_sequence=1 players=0 client=0 release=0',flush=True)
if __name__=='__main__':
    try:need(len(sys.argv)==2);main(Path(sys.argv[1]))
    except Exception:print('TLC_ADASTRA_HABITAT_NATIVE_REFUSED stage='+stage,file=sys.stderr);raise SystemExit(2)

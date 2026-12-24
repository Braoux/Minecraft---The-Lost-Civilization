#!/usr/bin/env python3
"""Locked exact hosted one-shot. No network during native runtime, no release."""
import hashlib,importlib.util,os,re,resource,secrets,shutil,subprocess,sys,time
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from parse_crewair import parse,MAX_LOG
B=Path(__file__).resolve().parent
ROOT=B.parent.parent.parent.parent
WORLD='tlc-crew-airship-twin-bearing-trimmed'
BRANCH='refs/heads/ci/120-407-crew-airship-twin-bearing-trimmed-once-20261224-v1'
WORKFLOW='.github/workflows/crew-airship-twin-bearing-trimmed-once-v1.yml'
CAMP=ROOT/'tests/camp-home519-520/native_camp.py'
FIX=ROOT/'experiments/crew-airship/twin-bearing-trimmed/crew-airship-twin-bearing-trimmed-fixture.json'
HEAT=ROOT/'experiments/crew-airship/native/HeatTrim.java'
HEATTEST=ROOT/'experiments/crew-airship/native/HeatTrimTest.java'
PINS={HEAT:'0ba3fd39ae8dd55e3f69e6087c93a09faa25c3f484fe5839a1223837ed26e302',HEATTEST:'b04040a7c9967bbe0f182178dea159090302855155b04bb98d5605dc76be21e4',B/'CrewAirshipNative.java':'f4951de812141622198feec16c39a364ebd6a3401bb9baad67902533e5eb90c0',B/'neoforge.mods.toml':'19aa4855c3a4e835ff53b21e9a44c7c414a96c21cb89d280213cc3f8130508a5',FIX:'e421f78a47e8f8ccb0e84a6e808d53af8599ceeb523d60735df1b4360bbb10ee',CAMP:'8cbef1f1b8364679f3ccf0cff4d0450209aeee547989b59f57b4ac16450d59bb'}
ACTIVE='a07944b31dce8f483e4b403642150b9efc83e47b2b4daf2e0ddc9671aef270bc'
CLASS_NAMES={'fr/tlc/crewair/HeatTrim.class','fr/tlc/crewair/CrewAirshipNative.class','fr/tlc/crewair/CrewAirshipNative$Frame.class','fr/tlc/crewair/CrewAirshipNative$Cell.class'}
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_CREWAIR_NAMESPACE_LOOPBACK_ONLY
ulimit -f 65536
ulimit -c 0
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --inh-caps=-all --ambient-caps=-all --bounding-set=-all env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 "$4/bin/java" -Xms1G -Xmx4G -Dtlc.crewair.qa.armed=true -Dtlc.crewair.qa.mode="$7" -Dtlc.crewair.qa.nonce="$6" -Dtlc.crewair.qa.root="$5" @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''
stage='gate'
def need(v):
    if not v:raise RuntimeError('refused')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def git(*args):return subprocess.run(['git',*args],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,check=True,timeout=10).stdout.rstrip('\n')
def gate(lab):
    e=os.environ;need(e.get('TLC_CREWAIR_ARMED')=='yes' and e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted' and e.get('RUNNER_OS')=='Linux' and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and e.get('GITHUB_ACTOR')=='Braoux' and e.get('GITHUB_TRIGGERING_ACTOR')=='Braoux' and e.get('GITHUB_RUN_ATTEMPT')=='1' and e.get('GITHUB_EVENT_NAME')=='push' and e.get('GITHUB_REF')==BRANCH and os.getuid()!=0)
    source=e.get('TLC_CREWAIR_SOURCE','');head=e.get('GITHUB_SHA','');need(re.fullmatch('[a-f0-9]{40}',source) and re.fullmatch('[a-f0-9]{40}',head) and source!=head)
    need(git('rev-parse','HEAD')==head and git('rev-list','--parents','-n1','HEAD')==head+' '+source and git('diff-tree','--no-commit-id','--name-status','--no-renames','-r','HEAD')=='A\t'+WORKFLOW and not git('status','--porcelain'))
    temp=Path(e['RUNNER_TEMP']).resolve();need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and lab.name.startswith('tlc-crewair.') and lab.is_dir() and not list(lab.iterdir()))
    need(all(p.is_file() and p.resolve()==p and digest(p)==pin for p,pin in PINS.items()))
def activate(raw):
    need(hashlib.sha256(raw).hexdigest()==PINS[B/'CrewAirshipNative.java'] and raw.count(b'ACTIVATION=false')==1)
    data=raw.replace(b'ACTIVATION=false',b'ACTIVATION=true');need(hashlib.sha256(data).hexdigest()==ACTIVE);return data
def helpers():
    sys.path.insert(0,str(CAMP.parent));spec=importlib.util.spec_from_file_location('crewair_reviewed_helpers',CAMP);c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c);return c,c.r
def compile_diagnostics(raw):
    # Exact own source basename, line, fixed diagnostic category only. No raw
    # message, code snippet, external paths, environment or arbitrary text.
    if len(raw)>65536:raw=raw[:65536]
    out=[]
    for line in raw.decode('utf-8','replace').splitlines():
        m=re.search(r'(?:^|[/\\])(CrewAirshipNative|HeatTrim)\.java:(\d{1,5}): error: (.+)',line)
        if m:
            kind=next((k for phrase,k in [('cannot be applied to given types','arity'),('cannot find symbol','missing_symbol'),('incompatible types','type'),('has private access','access'),('no suitable method','method'),('does not exist','missing_dependency'),('is already defined','duplicate'),('unreported exception','exception')] if phrase in m[3]),'other')
            out.append((m[1],int(m[2]),kind))
            if len(out)==8:break
    return out

def compile_host(lab,java,d,mods,r):
    global stage
    stage='compile_input'
    src=lab/'CrewAirshipNative.java';r.exclusive(src,activate((B/src.name).read_bytes()));lines=(d/r.ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='));fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar','libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar'];refs=[d/x for x in fixed+(module+':'+legacy).split(':')];need(all(p.is_file() and p.resolve()==p and p.is_relative_to(d/'libraries') for p in refs))
    for name,pin in r.CORE.values():p=mods/name;need(digest(p)==pin);refs.append(p)
    out=lab/'classes';out.mkdir();stage='compile_javac'
    with (lab/'compile-private.log').open('xb') as f:q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(out),str(src),str(HEAT)],stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=120,env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
    if q.returncode!=0:
        with (lab/'compile-private.log').open('rb') as f:raw=f.read(65536)
        for name,line,kind in compile_diagnostics(raw):print(f'TLC_CREWAIR_COMPILE_DIAGNOSTIC file={name} line={line} kind={kind}',flush=True)
    need(q.returncode==0);stage='compile_roster';cs=r.files(out,8<<20);need(set(cs)==CLASS_NAMES);stage='compile_jar';jar=lab/'tlc-crew-airship-proof.jar'
    with ZipFile(jar,'x',compression=ZIP_DEFLATED) as z:
        for n,p in sorted(cs.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),(B/'neoforge.mods.toml').read_bytes(),compress_type=ZIP_DEFLATED)
    with ZipFile(jar) as z:need(z.testzip() is None and set(z.namelist())==CLASS_NAMES|{'META-INF/neoforge.mods.toml'})
    print('TLC_CREWAIR_COMPILED classes=4 minecraft=0',flush=True);return jar
def mk(parent,nonce,d,mods,host,mode,c,r):
    root=parent/(WORLD+'-'+nonce);root.mkdir(mode=0o700);shutil.copytree(d/'libraries',root/'libraries');(root/'mods').mkdir();(root/'home').mkdir()
    for name,pin in r.CORE.values():shutil.copyfile(mods/name,root/'mods'/name);need(digest(root/'mods'/name)==pin)
    shutil.copyfile(host,root/'mods'/host.name);need(digest(root/'mods'/host.name)==digest(host))
    props=c.properties(nonce);props.update({'level-name':WORLD,'level-seed':'4071202026','spawn-animals':'false'})
    for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in props.items()),'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n','.tlc-seal':f'TLC_CREW_AIRSHIP {mode} {nonce}\n'}.items():r.exclusive(root/n,raw.encode('ascii'))
    r.exclusive(root/FIX.name,FIX.read_bytes());need(digest(root/FIX.name)==PINS[FIX]);need(not (root/WORLD).exists());return root
def run(root,nonce,java,mode,c):
    cmd=['timeout','--kill-after=15s','240s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc','/bin/bash','-c',NS,'isolated-crewair',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root),nonce,mode]
    log=root/'crewair-private.log';began=time.monotonic();abort=None;seen_world=False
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
    if abort or not ok:print('TLC_CREWAIR_NOT_PROVEN reason='+(abort or 'parser'),flush=True);need(False)
def inventory(root,r):
    files=r.index(root/WORLD);need('level.dat' in files and not any(p.split('/')[0] in ('playerdata','advancements','stats') for p in files));return files
def main(lab):
    global stage
    gate(lab);os.umask(0o077);java=Path(os.environ['JAVA_HOME_21_X64']).resolve();need((java/'bin/javac').is_file());c,r=helpers()
    stage='prefetch';(lab/'home').mkdir();d,mods=c.prefetch(lab,java)
    stage='compile';host=compile_host(lab,java,d,mods,r);lib=r.index(d/'libraries',900<<20)
    stage='seed';nonce=secrets.token_hex(16);source=mk(lab,nonce,d,mods,host,'seed',c,r);c.check_runtime(source,host,lib);run(source,nonce,java,'seed',c);c.check_runtime(source,host,lib)
    stage='seed_inventory';original=inventory(source,r);body=c.bounded_marker(source,'.body');need(re.fullmatch(rb'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12} (?:0|[1-9][0-9]{0,6})\n',body) is not None)
    stage='cold_copy';parent=lab/'cold';parent.mkdir();cold=mk(parent,nonce,d,mods,host,'cold',c,r);shutil.copytree(source/WORLD,cold/WORLD);need(inventory(cold,r)==original);r.exclusive(cold/'.body',body);c.check_runtime(cold,host,lib)
    stage='cold';run(cold,nonce,java,'cold',c);c.check_runtime(cold,host,lib);c.check_runtime(source,host,lib)
    need(inventory(source,r)==original and c.bounded_marker(source,'.body')==body and c.bounded_marker(cold,'.body')==body);inventory(cold,r);need(all(digest(p)==pin for p,pin in PINS.items()));print('TLC_CREWAIR_TWIN_BEARING_TRIMMED_COMPLETE seed_cold=1 source_unchanged=1 players=0 client=0 release=0',flush=True)
if __name__=='__main__':
    try:need(len(sys.argv)==2);main(Path(sys.argv[1]))
    except Exception:print('TLC_CREWAIR_NATIVE_REFUSED stage='+stage,file=sys.stderr);raise SystemExit(2)

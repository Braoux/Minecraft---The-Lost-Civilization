#!/usr/bin/env python3
"""One-shot common-world proof; only the exact owned hosted branch may run this.
No releases, ports published, campaign input, actors, or public raw logs."""
import hashlib,importlib.util,json,os,re,resource,secrets,shutil,subprocess,sys,time
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from closed_pack import ROOT,build as pack_build,install as pack_install
from parse_closed import parse,diagnostics,MAX_LOG
import union_profile

B=Path(__file__).resolve().parent
BRANCH='refs/heads/ci/546-unified-core-once-20261224'
WORKFLOW='.github/workflows/unified546-core-once.yml'
UNION_BRANCH='refs/heads/ci/546-unified-habitable-train-seed-once-20261224'
UNION_WORKFLOW='.github/workflows/unified546-habitable-train-seed-once.yml'
ELEVEN_EXPORT_BRANCH='refs/heads/ci/546-unified-eleven-export-once-20261224'
ELEVEN_EXPORT_WORKFLOW='.github/workflows/unified546-eleven-export-once.yml'
JOINT_EXPORT_BRANCH='refs/heads/ci/546-unified-habitable-export-once-20261224'
JOINT_EXPORT_WORKFLOW='.github/workflows/unified546-habitable-export-once.yml'
# Historical ten-station export authority, not a gate for this eleven-station runner.
# Exact old source/trigger commit retain the original validator, wrapper and runner.
TEN_EXPORT_SOURCE='9d8e43c13b22e82c4435610461a871bf26875a7b'
TEN_EXPORT_TRIGGER='53f2a39c2eaf58eb5ed83d705bb3c448935fa19e'
TEN_EXPORT_BRANCH='refs/heads/ci/546-unified-seed-export-state-retry-once-20261224'
TEN_EXPORT_WORKFLOW='.github/workflows/unified546-seed-export-state-retry-once.yml'
WORLD='tlc-unified-core'
CAMP=ROOT/'tests/camp-home519-520/native_camp.py'
def need(v):
    if not v:raise RuntimeError('refused')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
# Import only the reviewed generic prefetch, strict budget and cleanup helpers;
# do not use the older bank's entrypoint, activation, host or release routines.
need(digest(CAMP)=='8cbef1f1b8364679f3ccf0cff4d0450209aeee547989b59f57b4ac16450d59bb')
sys.path.insert(0,str(CAMP.parent))
spec=importlib.util.spec_from_file_location('camp_reviewed_helpers',CAMP)
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
r=c.r
JAVA=B/'UnifiedCoreHost.java'
TRANSIT=B/'TransitSafety.java'
META=B/'neoforge.mods.toml'
STOCK_PINS={"SubmarineStockStation.java": "8e3c5114e36a5e3c467766c39326d2a5793d34c57dfb66c8a94ee196d1960878", "NavalStockStation.java": '146366e5cb26b9d4c79f67dbdf3e6b1bc7d0161e75f49bdf2da4aceb74fa9f52', 'GroundStockStation.java': 'e80ce663385ae8549c3a199ef63dcc54b4bcd02bb1e6fd60ccc65be2d3619325', 'SableLedger.java': '586d800faea7dd43b711a34a438a5716e20b881cea93281b4b2f21fce5e32ba4', 'StockStations.java': 'a34e8f67d4e95e1acc8f51b3a6e6a251cae59f8cc4387e0291a3e2554a965110', 'AirStockStation.java': 'eaff771795c5b80ee140ebc5f339f587d7af109580c8ad5b07572560dfb4011f', 'SpaceStockStation.java': '434bc4871a9878ae2f9b282c5fe2e9237c5c694a252652ea72ad56b8ea5d5274', 'AncillaryStations.java': '8d354e5d5b8f486fed25454e1932c2cfbe71d10cafa8d7fbecdaa27b75b4d735', 'CampStockStation.java': 'dfb3d38e9240b980b12c53b28655f7a7225754663a0a09dbf98893b6219e7047', 'DiscoveryStockStation.java': 'bf9227859d3df31ece2b5816e40285a76107477266f3750c530fef5d174ed25d', 'TrainStockStation.java': 'c4133801f4e9b1d5b69f1955b1d5b7a004ee67387611a127d6520434abe74dba', 'StockTransitWitness.java': '2fdc06dd6891a07b90803ca8b7bf22f28cb3037bd41eca159389468531aeffe1'}
JAVA_PIN='883b0ed9b960ca24bc7e94bd4753b3d611b67482a733eff57378c9196c376cac'
ACTIVE_PIN='e39525b0adc6e060bc68377abd0f4c1981f7cbe10adfefffc4d2d70d0109e641'
TRANSIT_PIN='95887aee932e8450258bace9bccfedd3c9e93c19227c4692c70f1511c516c49e'
META_PIN='d6c87891b3265d8a3176b810def70ea84bf954edc97e49fd3897d8809f7e6e56'
EXPORT_HELPER_PIN='bc58b0987598a090ecaf7d824f7556ad856351e4acd85cc04c40f580e1787c01'
EXPORT_HELPER_ACTIVE_PIN='235596f8f2c582e9d10b625501c6a6e46e7aba14b99bc40ed7d905f7a952b224'
JOINT_HELPER_PIN='ede0b529cb2ad635260228c838d7151093c4dc6dcf24a8274f12b191ef2fc221'
JOINT_HELPER_ACTIVE_PIN='fb83f77d246b39932fad9a2d587274e091a84f260f859f4b711e08d96a9eddc1'
NS='''set -euo pipefail
ip link set lo up
test "$(ip -o link show | wc -l)" -eq 1
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -o -4 route show default)"
test -z "$(ip -o -6 route show default)"
cd "$5"
echo TLC_UNIFIED_CORE_NAMESPACE_LOOPBACK_ONLY
ulimit -f 65536
ulimit -c 0
exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs \
  --inh-caps=-all --ambient-caps=-all --bounding-set=-all \
  env -i HOME="$3" JAVA_HOME="$4" PATH="$4/bin:/usr/bin:/bin" LANG=C.UTF-8 \
  "$4/bin/java" -Xms1G -Xmx4G -Dtlc.unified.qa.armed=true -Dtlc.unified.qa.mode="$7" \
  -Dtlc.unified.qa.nonce="$6" -Dtlc.unified.qa.root="$5" -Dtlc.unified.qa.profile="$8" \
  @libraries/net/neoforged/neoforge/21.1.268/unix_args.txt nogui
'''
stage='gate'
_EXPORT_AUTHORITY=None
def gate(lab,profile):
    global _EXPORT_AUTHORITY
    _EXPORT_AUTHORITY=None
    e=os.environ
    # Export schema 1 proves exactly ten stations/two Sable bodies. Never feed an
    # eleven-station world/receipt into it, even on an exact old export branch.
    flag=e.get('TLC_UNIFIED_CORE_EXPORT','');need(flag in ('','yes'))
    if flag=='yes':
        print('TLC_UNIFIED_EXPORT_REFUSED gate=eleven_export_hold',flush=True)
        raise RuntimeError('refused')
    need(e.get('TLC_UNIFIED_ELEVEN_EXPORT','')=='')  # Historical exports cannot be rearmed.
    export=e.get('TLC_UNIFIED_JOINT_EXPORT','');need(export in ('','yes'))
    need(profile=="union")
    branch,workflow=(JOINT_EXPORT_BRANCH,JOINT_EXPORT_WORKFLOW) if export=='yes' else (UNION_BRANCH,UNION_WORKFLOW)
    need(e.get('TLC_UNIFIED_CORE_ARMED')=='yes' and e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted'
        and e.get('RUNNER_OS')=='Linux' and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization'
        and e.get('GITHUB_ACTOR')=='Braoux' and e.get('GITHUB_TRIGGERING_ACTOR')=='Braoux' and e.get('GITHUB_RUN_ATTEMPT')=='1'
        and e.get('GITHUB_EVENT_NAME')=='push' and e.get('GITHUB_REF')==branch and os.getuid()!=0)
    pin=e.get('TLC_UNIFIED_CORE_SOURCE','');head=e.get('GITHUB_SHA','')
    need(re.fullmatch(r'[0-9a-f]{40}',pin) and re.fullmatch(r'[0-9a-f]{40}',head) and pin!=head)
    need(c.git('rev-parse','HEAD')==head and c.git('rev-list','--parents','-n1','HEAD')==head+' '+pin
         and c.git('diff-tree','--no-commit-id','--name-status','--no-renames','-r','HEAD')=='A\t'+workflow
         and not c.git('status','--porcelain'))
    temp=Path(e['RUNNER_TEMP']).resolve()
    need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and lab.name.startswith('tlc-unified-core.') and lab.is_dir() and not list(lab.iterdir()))
    # Only the fully verified exact sole workflow child may create the
    # non-serializable in-process export authority. Ordinary proofs cannot.
    if export=='yes':_EXPORT_AUTHORITY=(object(),lab,head,pin)
def export_authorized(authority,lab):
    return (_EXPORT_AUTHORITY is not None and authority is _EXPORT_AUTHORITY[0] and lab==_EXPORT_AUTHORITY[1]
        and stage=='final' and os.environ.get('TLC_UNIFIED_JOINT_EXPORT')=='yes'
        and os.environ.get('GITHUB_SHA')==_EXPORT_AUTHORITY[2] and os.environ.get('TLC_UNIFIED_CORE_SOURCE')==_EXPORT_AUTHORITY[3]
        and os.environ.get('GITHUB_REF')==JOINT_EXPORT_BRANCH)
def activate_export_helper(raw):
    need(hashlib.sha256(raw).hexdigest()==EXPORT_HELPER_PIN and raw.count(b'ACTIVATION=False')==1)
    result=raw.replace(b'ACTIVATION=False',b'ACTIVATION=True')
    need(hashlib.sha256(result).hexdigest()==EXPORT_HELPER_ACTIVE_PIN);return result
def activate_joint_export_helper(raw):
    need(hashlib.sha256(raw).hexdigest()==JOINT_HELPER_PIN and raw.count(b'ACTIVATION=False')==1)
    result=raw.replace(b'ACTIVATION=False',b'ACTIVATION=True')
    need(hashlib.sha256(result).hexdigest()==JOINT_HELPER_ACTIVE_PIN);return result
def load_export_helper(lab,authority):
    need(export_authorized(authority,lab))
    # Source remains locked in the immutable tree; only this owned private
    # temp copy is activated after both actual native proofs succeeded.
    source=lab/'joint-export-helper-private.py'
    r.exclusive(source,activate_joint_export_helper((B/'run_export_joint.py').read_bytes()))
    spec=importlib.util.spec_from_file_location('unified_joint_private_export',source)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module
def activate(raw):
    need(hashlib.sha256(raw).hexdigest()==JAVA_PIN and raw.count(b'ACTIVATION=false')==1)
    result=raw.replace(b'ACTIVATION=false',b'ACTIVATION=true')
    need(hashlib.sha256(result).hexdigest()==ACTIVE_PIN);return result
def stock_compile_refs(lab,mods):
    # Same exact three ordinary Common Storage compile modules as the
    # already qualified Ad Astra stock compile. Outer JAR bytes verified
    # before this function. Do not copy/expose these jars to the runtime.
    nested=lab/'compile-only-nested';nested.mkdir()
    with ZipFile(mods/'common-storage-lib-neoforge-1.21.1-0.0.10.jar') as z:
        names={f'META-INF/jars/common-storage-lib-{n}-neoforge-1.21.1-0.0.10.jar' for n in ('data','lookup','resources')}
        need(len(z.infolist())==len({i.filename for i in z.infolist()}))
        need({i.filename for i in z.infolist() if i.filename.endswith('.jar')}==names)
        for name in sorted(names):
            i=z.getinfo(name);need(0<i.file_size<=8<<20 and not i.flag_bits&1)
            raw=z.read(i);need(len(raw)==i.file_size)
            p=nested/Path(name).name;r.exclusive(p,raw)
    return sorted(nested.iterdir())
def camp_recipe():
    # Generate exact already qualified resource; no arbitrary recipe argument.
    author=ROOT/'tests/camp-home519-520/camp_fixture.py'
    need(digest(author)=='900c45e83f2de0ee9ca538d77a4f9f9c529f758ae9dab8549b71174b2c2cfc72')
    sys.path.insert(0,str(author.parent))
    from camp_fixture import build,canonical
    raw=canonical(build());need(len(raw)==108293 and hashlib.sha256(raw).hexdigest()=='b1291f8ece91b30efb1363c33e3dac0b4c0fe7df39922bb9baf4af31bf72e717')
    return raw
def train_compile_refs(lab,mods):
    # Exact Create compile-only children from tests/train290-seed/run_train290_seed.py.
    pins={
     "Registrate-MC1.21-1.3.0+67.jar":(181448,"510f4041c41739f1d8ea8850ab8364d3e3a5fada8529beed5d9f479e2523db52"),
     "flywheel-neoforge-1.21.1-1.0.6.jar":(873570,"31dda15c205eb596d3b3449ef03f6af7363a6cd35b3da4bfe916b304f9e5337e"),
     "ponder-neoforge-1.0.82+mc1.21.1.jar":(820109,"0cf4611ad853042b689ac386184c5bbe02950efcffddb49e5f604e82baddb0dc")}
    nested=lab/'train-compile-only';nested.mkdir()
    with ZipFile(mods/'create-1.21.1-6.0.10.jar') as z:
        for name,(size,pin) in pins.items():
            member='META-INF/jarjar/'+name
            need(z.namelist().count(member)==1 and z.getinfo(member).file_size==size and not z.getinfo(member).flag_bits&1)
            raw=z.read(member);need(len(raw)==size and hashlib.sha256(raw).hexdigest()==pin)
            r.exclusive(nested/name,raw)
    return sorted(nested.iterdir())
GROUND_SOURCES={'GroundPlan.java': '16fb27c46c427097afcc6699c4734b6a43f966d326ac849b6e385b629e2092f5', 'GroundWitness.java': '45d33a85fa752548a154715618ad9c46f0027fe6f94a6e307cd87b5079f2ae01'}
def ground_sources(lab):
    target=lab/'ground-source';target.mkdir()
    for name,pin in GROUND_SOURCES.items():
        src=ROOT/'tests/ground-player-mode/src/main/java'/name
        need(digest(src)==pin)
        raw=src.read_bytes();need(raw.count(b'package fr.tlc.playlab;')==1)
        r.exclusive(target/name,raw.replace(b'package fr.tlc.playlab;',b'package fr.tlc.unified;'))
    return sorted(target.glob('*.java'))
HABITABLE_SOURCES={'tests/train-habitable290/src/main/java/fr/tlc/trainhabitable/TrainHabitablePlan.java': '9d7a306a8c22b1a6f9bef469f88e56cab7c56a0a1ccc296b35f923312b22adca', 'tests/train-habitable290/src/main/java/fr/tlc/trainhabitable/TrainHabitableSchedule.java': '65b69a72513fab68562614a5605f9020a33c68a47c419f03b3bdd34e4cb35c15'}
def habitable_sources():
    paths=[]
    for n,pin in HABITABLE_SOURCES.items():
        path=ROOT/n;need(digest(path)==pin);paths.append(path)
    return paths
def compile_host(lab,java,d,mods,entries):
    need(digest(META)==META_PIN and digest(TRANSIT)==TRANSIT_PIN and all(digest(B/n)==pin for n,pin in STOCK_PINS.items()))
    source=lab/JAVA.name;r.exclusive(source,activate(JAVA.read_bytes()))
    lines=(d/r.ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='))
    fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar',
          'libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
    refs=[d/x for x in fixed+(module+':'+legacy).split(':')]
    need(all(p.is_file() and p.resolve()==p and p.is_relative_to(d/'libraries') for p in refs))
    need(len(entries)==9)
    for name,e in entries.items():
        f=mods/name;union_profile.verify_bytes(name,e,f.read_bytes());need(f.is_file() and f.resolve()==f);refs.append(f)
    refs.extend(stock_compile_refs(lab,mods));refs.extend(train_compile_refs(lab,mods))
    out=lab/'classes';out.mkdir()
    with (lab/'compile-private.log').open('xb') as f:
        q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(out),str(source),str(TRANSIT),*(str(B/n) for n in STOCK_PINS),*map(str,ground_sources(lab)),*map(str,habitable_sources())],
                         stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=120,
                         env={'HOME':str(lab/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'})
    if q.returncode!=0:
        # Only diagnostics in own synthetic source; do not emit raw tool paths, env, or dependencies.
        raw=(lab/'compile-private.log').read_text(errors='replace')[:65536]
        for line in raw.splitlines():
            m=re.search(r'(?:UnifiedCoreHost|TransitSafety|StockStations|AirStockStation|SpaceStockStation|AncillaryStations|CampStockStation|DiscoveryStockStation|TrainStockStation|GroundStockStation|SableLedger|GroundPlan|GroundWitness|NavalStockStation|SubmarineStockStation)\.java:(\d+): error: (.+)',line)
            if m:
                msg=m[2];kind=next((x for x in ('cannot find symbol','incompatible types','has private access','no suitable method','is already defined','does not exist') if x in msg),'other')
                print(f'TLC_UNIFIED_COMPILE_DIAGNOSTIC line={m[1]} kind={kind}',flush=True)
                # Java identifiers only, never arbitrary log/paths.
            elif re.fullmatch(r'\s*symbol:\s+(?:method|variable|class) [A-Za-z0-9_$.(), <>\[\]?]+',line):
                print('TLC_UNIFIED_COMPILE_SYMBOL '+line.strip().split(':',1)[1].strip()[:160],flush=True)
    need(q.returncode==0)
    cs=r.files(out,8<<20)
    need(set(cs)=={'fr/tlc/unified/SubmarineStockStation.class','fr/tlc/unified/SubmarineStockStation$Box.class','fr/tlc/unified/SubmarineStockStation$Cell.class','fr/tlc/unified/SubmarineStockStation$Board.class','fr/tlc/unified/SubmarineStockStation$NativeCall.class','fr/tlc/unified/NavalStockStation.class','fr/tlc/unified/NavalStockStation$Phase.class','fr/tlc/unified/NavalStockStation$Pose.class','fr/tlc/unified/GroundStockStation.class','fr/tlc/unified/SableLedger.class','fr/tlc/unified/SableLedger$Snapshot.class','fr/tlc/unified/GroundPlan.class','fr/tlc/unified/GroundPlan$Cell.class','fr/tlc/unified/GroundWitness.class','fr/tlc/unified/GroundWitness$Container.class','fr/tlc/unified/UnifiedCoreHost.class','fr/tlc/unified/TransitSafety.class','fr/tlc/unified/TransitSafety$Point.class','fr/tlc/unified/TransitSafety$Check.class','fr/tlc/unified/StockStations.class','fr/tlc/unified/AirStockStation.class','fr/tlc/unified/AirStockStation$Spec.class','fr/tlc/unified/SpaceStockStation.class','fr/tlc/unified/AncillaryStations.class','fr/tlc/unified/CampStockStation.class','fr/tlc/unified/CampStockStation$Phase.class','fr/tlc/unified/DiscoveryStockStation.class','fr/tlc/unified/TrainStockStation.class','fr/tlc/unified/StockTransitWitness.class','fr/tlc/unified/StockTransitWitness$Point.class','fr/tlc/unified/StockTransitWitness$Station.class','fr/tlc/unified/StockTransitWitness$Check.class','fr/tlc/unified/StockTransitWitness$SableCheck.class','fr/tlc/trainhabitable/TrainHabitablePlan.class','fr/tlc/trainhabitable/TrainHabitablePlan$Point.class','fr/tlc/trainhabitable/TrainHabitablePlan$Cell.class','fr/tlc/trainhabitable/TrainHabitableSchedule.class'})
    naval=ROOT/'lab/playable/candidates/naval294/naval-basin-v0.1-fixture-rle.json'
    need(digest(naval)=='fd59077972baf33f92255672dd3344219712a158f7d8afe26d3a7842ee92433f')
    jar=lab/'tlc-unified-core-proof.jar'
    with ZipFile(jar,'x',compression=ZIP_DEFLATED) as z:
        for n,p in sorted(cs.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('tlc294/naval-basin-v0.1-fixture-rle.json',(1980,1,1,0,0,0)),naval.read_bytes(),compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('camp_recipe.json',(1980,1,1,0,0,0)),camp_recipe(),compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),META.read_bytes(),compress_type=ZIP_DEFLATED)
    with ZipFile(jar) as z:need(z.testzip() is None and set(z.namelist())==set(cs)|{'META-INF/neoforge.mods.toml','camp_recipe.json','tlc294/naval-basin-v0.1-fixture-rle.json'})
    print('TLC_UNIFIED_CORE_COMPILED classes=37 minecraft=0',flush=True)
    return jar
def properties():
    p=c.properties('0'*32)
    p.update({'level-name':WORLD,'level-seed':'5462026','view-distance':'4','simulation-distance':'4'})
    return p
def mk(parent,nonce,d,mods,host,mode,profile,entries):
    root=parent/(WORLD+'-'+nonce);root.mkdir(mode=0o700)
    shutil.copytree(d/'libraries',root/'libraries')
    (root/'mods').mkdir();(root/'home').mkdir()
    for name in entries:
        shutil.copyfile(mods/name,root/'mods'/name)
    shutil.copyfile(host,root/'mods'/host.name)
    for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in properties().items()),
                  'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n',
                  '.tlc-unified-seal':f'TLC_UNIFIED_CORE {mode} {nonce} {profile}\n'}.items():r.exclusive(root/n,raw.encode('ascii'))
    need(not (root/WORLD).exists())
    if mode=='seed':pack_install(root/WORLD/'datapacks'/'tlc_unified_closed')
    return root
def run(root,nonce,java,mode,profile):
    cmd=['timeout','--kill-after=15s','240s','sudo','-n','unshare','--net','--pid','--fork','--kill-child','--mount-proc',
      '/bin/bash','-c',NS,'isolated-unified546',str(os.getuid()),str(os.getgid()),str(root/'home'),str(java),str(root),nonce,mode,profile]
    log=root/'unified-private.log';began=time.monotonic();abort=None;seen_world=False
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
    marks=parse(raw,proc.returncode,mode,profile)
    if abort or marks is None:
        for mark in diagnostics(raw):print('TLC_UNIFIED_DIAGNOSTIC '+mark,flush=True)
        print(f'TLC_UNIFIED_CORE_NOT_PROVEN mode={mode} reason={abort or "parser"} exit={proc.returncode}',flush=True)
        need(False)
    for marker in marks:print(marker,flush=True)
def inventory(root):
    world=root/WORLD;files=r.index(world)
    need('level.dat' in files and not any(p.split('/')[0] in ('playerdata','advancements','stats') for p in files))
    pack=world/'datapacks'/'tlc_unified_closed'
    need(r.index(pack,2<<20)=={n:hashlib.sha256(b).hexdigest() for n,b in pack_build().items()})
    return files
def check_runtime(root,host,lib,entries,profile):
    if profile=='core':c.check_runtime(root,host,lib);return
    need(r.index(root/'libraries',900<<20)==lib)
    need({p.name for p in (root/'mods').iterdir()}==set(entries)|{host.name})
    need(digest(root/'mods'/host.name)==digest(host))
    for name,e in entries.items():
        f=root/'mods'/name;need(f.is_file() and f.resolve()==f and f.stat().st_nlink==1)
        union_profile.verify_bytes(name,e,f.read_bytes())

def main(lab):
    global stage
    profile=os.environ.get("TLC_UNIFIED_CORE_PROFILE","core");gate(lab,profile);os.umask(0o077);java=Path(os.environ['JAVA_HOME_21_X64']).resolve();need((java/'bin/javac').is_file())
    stage='prefetch';(lab/'home').mkdir();d,mods=c.prefetch(lab,java);entries={name:None for name,_ in r.CORE.values()}
    if profile=='union':entries,_=union_profile.prefetch(lab/'hold',r,mods)
    stage='compile';host=compile_host(lab,java,d,mods,entries);lib=r.index(d/'libraries',900<<20)
    stage='seed';nonce=secrets.token_hex(16);source=mk(lab,nonce,d,mods,host,'seed',profile,entries);check_runtime(source,host,lib,entries,profile)
    run(source,nonce,java,'seed',profile);check_runtime(source,host,lib,entries,profile)
    stage='seed_inventory';original=inventory(source);need(any(n.startswith('entities/') and n.endswith('.mca') for n in original))
    attempt=c.bounded_marker(source,'.attempt');need(attempt==b'ONE CLOSED INSTALL\n')
    cart=c.bounded_marker(source,'.cart');need(re.fullmatch(rb'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\n',cart) is not None)
    stocks=c.bounded_marker(source,'.stocks');need(re.fullmatch(rb'(?:[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\n){3}',stocks) is not None and len(set(stocks.splitlines()))==3)
    animals=c.bounded_marker(source,'.camp-stock');need(re.fullmatch(rb'(?:[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\n){2}',animals) is not None and len(set([cart.strip(),*stocks.splitlines(),*animals.splitlines()]))==6)
    train=c.bounded_marker(source,'.train-stock');need(re.fullmatch(rb'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\n(?:-?0x[0-9a-f]+\.[0-9a-f]+p-?\d+\n){3}',train) is not None and 37<len(train)<=128)
    crew=c.bounded_marker(source,'.crew-train-stock');need(re.fullmatch(rb'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\n(?:-?0x[0-9a-f]+\.[0-9a-f]+p-?\d+\n){3}',crew) is not None and 37<len(crew)<=128)
    need(len(set([cart.strip(),*stocks.splitlines(),*animals.splitlines(),train.splitlines()[0],crew.splitlines()[0]]))==8)
    ground=c.bounded_marker(source,'.ground-stock');need(re.fullmatch(rb'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\n(?:0|[1-9][0-9]{0,9})\n',ground) is not None)
    need(ground.splitlines()[0] not in {cart.strip(),*stocks.splitlines(),*animals.splitlines(),train.splitlines()[0],crew.splitlines()[0]})
    naval=c.bounded_marker(source,'.naval-stock');need(re.fullmatch(rb'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\n(?:0|[1-9][0-9]{0,9})\n(?:-?0x[0-9a-f]+\.[0-9a-f]+p-?\d+\n){3}',naval) is not None)
    need(naval.splitlines()[0] not in {cart.strip(),*stocks.splitlines(),*animals.splitlines(),train.splitlines()[0],crew.splitlines()[0],ground.splitlines()[0]} and naval.splitlines()[1]!=ground.splitlines()[1])
    submarine=c.bounded_marker(source,'.sub415-stock');need(re.fullmatch(rb'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\n(?:0|[1-9][0-9]{0,9})\n',submarine) is not None)
    need(submarine.splitlines()[0] not in {cart.strip(),*stocks.splitlines(),*animals.splitlines(),train.splitlines()[0],crew.splitlines()[0],ground.splitlines()[0],naval.splitlines()[0]} and submarine.splitlines()[1] not in {ground.splitlines()[1],naval.splitlines()[1]})
    stage='cold_copy';parent=lab/'cold';parent.mkdir();cold=mk(parent,nonce,d,mods,host,'cold',profile,entries);check_runtime(cold,host,lib,entries,profile)
    shutil.copytree(source/WORLD,cold/WORLD);need(inventory(cold)==original)
    r.exclusive(cold/'.attempt',attempt);r.exclusive(cold/'.cart',cart);r.exclusive(cold/'.stocks',stocks);r.exclusive(cold/'.camp-stock',animals);r.exclusive(cold/'.train-stock',train);r.exclusive(cold/'.crew-train-stock',crew);r.exclusive(cold/'.ground-stock',ground);r.exclusive(cold/'.naval-stock',naval);r.exclusive(cold/'.sub415-stock',submarine)
    stage='cold';run(cold,nonce,java,'cold',profile)
    stage='final';check_runtime(source,host,lib,entries,profile);check_runtime(cold,host,lib,entries,profile)
    need(inventory(source)==original and c.bounded_marker(source,'.cart')==cart and c.bounded_marker(cold,'.cart')==cart and c.bounded_marker(cold,'.attempt')==attempt)
    need(c.bounded_marker(source,'.stocks')==stocks and c.bounded_marker(cold,'.stocks')==stocks and c.bounded_marker(source,'.camp-stock')==animals and c.bounded_marker(cold,'.camp-stock')==animals and c.bounded_marker(source,'.train-stock')==train and c.bounded_marker(cold,'.train-stock')==train and c.bounded_marker(source,'.crew-train-stock')==crew and c.bounded_marker(cold,'.crew-train-stock')==crew);inventory(cold);need(all(digest(B/n)==pin for n,pin in STOCK_PINS.items()) and digest(JAVA)==JAVA_PIN and digest(META)==META_PIN and digest(TRANSIT)==TRANSIT_PIN)
    need(c.bounded_marker(source,'.ground-stock')==ground and c.bounded_marker(cold,'.ground-stock')==ground)
    need(c.bounded_marker(source,'.naval-stock')==naval and c.bounded_marker(cold,'.naval-stock')==naval)
    need(c.bounded_marker(source,'.sub415-stock')==submarine and c.bounded_marker(cold,'.sub415-stock')==submarine)
    if _EXPORT_AUTHORITY is not None:
        # Exact distinct joint authority, not historical ten or eleven branch.
        import seed_export
        expected={'.attempt':attempt,'.cart':cart,'.stocks':stocks,'.camp-stock':animals,
                  '.train-stock':train,'.crew-train-stock':crew,'.ground-stock':ground,'.naval-stock':naval,'.sub415-stock':submarine}
        authority=_EXPORT_AUTHORITY[0]
        try:
            helper=load_export_helper(lab,authority)
            proof=helper.after_proofs(runner=sys.modules[__name__],authority=authority,lab=lab,nonce=nonce,java=java,d=d,mods=mods,host=host,lib=lib,entries=entries,source=source,cold=cold,original=original,expected=expected)
        except seed_export.Refused as exc:
            stage='joint_export';why=str(exc)
            print('TLC_UNIFIED_EXPORT_REFUSED gate='+why if re.fullmatch(r'[a-z_]{1,48}',why) else 'TLC_UNIFIED_EXPORT_REFUSED gate=unknown',flush=True)
            categories={'overworld_data','vanilla_dimension_data','adastra_dimension_data','overworld_directory','overworld_sable_directory',
              'vanilla_dimension_directory','vanilla_dimension_sable_directory','adastra_dimension_directory','adastra_dimension_sable_directory'}
            if why in ('unknown_data','unknown_directory') and getattr(exc,'category','') in categories and re.fullmatch(r'[a-f0-9]{64}',getattr(exc,'path_sha256','')):
                print('TLC_UNIFIED_EXPORT_UNKNOWN_PATH category='+exc.category+' path_sha256='+exc.path_sha256,flush=True)
            raise
        need(proof['schema']==4 and proof['stations']==11 and proof['sable_bodies']==3 and proof['marker_files']==9
          and proof['players']==proof['clients']==proof['routes']==0 and not proof['player_release'])
        print('TLC_UNIFIED_EXPORT_JOINT_COMPLETE archive_sha256='+proof['archive_sha256']+' bytes='+str(proof['archive_bytes'])+' release=0',flush=True)
    print(f'TLC_UNIFIED_CORE_COMPLETE stations=11 seed_cold=1 source_unchanged=1 files={len(original)} players=0 client=0 routes=0 release=0 profile={profile}',flush=True)
if __name__=='__main__':
    try:need(len(sys.argv)==2);main(Path(sys.argv[1]))
    except Exception:
        print(f'TLC_UNIFIED_CORE_NATIVE_REFUSED stage={stage}',file=sys.stderr);raise SystemExit(2)


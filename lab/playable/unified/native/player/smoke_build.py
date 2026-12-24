"""Private closed WAITING-only candidate. No executable entry point, network or release.
Called only by a separately reviewed one-shot after exact asset prefetch.
"""
import hashlib,io,json,os,re,shutil,stat,subprocess,sys,tarfile,time,uuid
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
NATIVE=HERE.parent
sys.path.insert(0,str(NATIVE))
import run_closed as q
import union_profile
import seed_export
import seed_import11
r=q.r
ARMED=False  # Never arm by environment alone. Requires reviewed source + wrapper.
# Populate only from a reviewed exact 10 or explicitly schema-2 11-station proof.
APPROVED_EXPORT=None
APPROVED_IMAGE=None
PROFILE='f8f32961ace5525997aa931095831e7581b008888a5b0506b0ebd58de51df7cd'
HOST='tlc-unified-player-host.jar'
WORLD='tlc-unified-core'
PORT=25586
CAP=8<<20
LOG_ARGS=['--log-driver','json-file','--log-opt','max-size=1m','--log-opt','max-file=1']
ARCHIVE_CAP=256<<20
SOURCE_PINS={
 'EmergencyEscape.java':'b81deed443a4143705ccba188f79848846aeb2fd753a4215474bee2ce726816c',
 'PlayerPins.java':'271db45cb96272baac41919484bf50f3d246d72c2d893cabfe54e6538a470265',
 'UnifiedPlayerHost.java':'9ca3cad0960647f299e435318ec0deea1f33dd04121a5f55eda06c3945f328df',
 'UnifiedPlayerStations.java':'ab5a6ea8021318e7dccb92956308a96676379bf0b59ec102ed69c3301aab50bc',
 '../SessionJournal.java':'4fd964318400210f270ebf21fceaa54a7268bec70d12df9c97cdd32c820b9d15',
 '../TransitSafety.java':'95887aee932e8450258bace9bccfedd3c9e93c19227c4692c70f1511c516c49e',
 'neoforge.mods.toml':'606240cd08101ff2f7364cd7f5d6c353544c1cd627669c5581184a007a1ca662',
}
LOCKED={'UnifiedPlayerHost.java','UnifiedPlayerStations.java'}
ROSTER={'fr/tlc/unified/'+n+'.class' for n in (
 'EmergencyEscape','EmergencyEscape$Result','PlayerPins','SessionJournal','SessionJournal$EndReason',
 'SessionJournal$Event','SessionJournal$Outcome','TransitSafety','TransitSafety$Check','TransitSafety$Point',
 'UnifiedPlayerHost','UnifiedPlayerStations','UnifiedPlayerStations$Event','UnifiedPlayerStations$Outcome',
 'UnifiedPlayerStations$Owner','UnifiedPlayerStations$Request','UnifiedPlayerStations$Station')}
WAITING=b'TLC_NATIVE_PLAYER_WAITING'
MARK_PREFIX=b'TLC_NATIVE_PLAYER_'
EXPECTED_MARKERS=('.attempt','.cart','.stocks','.camp-stock','.train-stock','.crew-train-stock','.ground-stock','.naval-stock')
STOP=b'Stopping server'
SAVE=b'All dimensions are saved'
class Refused(RuntimeError):pass
def need(test,gate):
    if not test:raise Refused(gate)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def digest(path):
    need(path.is_absolute() and path.resolve()==path and path.is_file() and path.stat().st_nlink==1,'input_scope')
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def exact_json(raw):
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d,'duplicate_json');d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(Refused('json_number')))
def canonical(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('ascii')
def v4(text):
    value=uuid.UUID(text);need(str(value)==text and value.version==4 and value.variant==uuid.RFC_4122,'uuid');return text
def scoped_names(names):
    need(isinstance(names,(list,tuple)) and 1<=len(names)<=4 and all(isinstance(n,str) and re.fullmatch(r'[A-Za-z0-9_]{3,16}',n) for n in names),'approved_names')
    need(len({n.lower() for n in names})==len(names),'approved_names')
    return ','.join(names)
def sources(active=False):
    need(not active or ARMED,'activation')
    result={}
    for rel,pin in SOURCE_PINS.items():
        source=HERE/rel;need(not source.is_symlink(),'source_scope');path=source.resolve();need(path.parent in (HERE,NATIVE),'source_scope');raw=path.read_bytes();need(digest(path)==pin,'source_pin')
        n=path.name
        if n in LOCKED:
            old=b'private static final boolean ACTIVATION=false;'
            need(raw.count(old)==1,'source_lock')
            if active:raw=raw.replace(old,b'private static final boolean ACTIVATION=true;')
        result[n]=raw
    return result

def compile_candidate(build,java,installed,mods,entries,lib,active=False):
    """Inputs must originate in same owned c.prefetch/union_profile.prefetch call.
    Exact installer, installed library index and nine official mod pins are rechecked.
    Locked build is default; active output stays in disposable private work only.
    """
    need(not active or ARMED,'activation')
    need(build.is_absolute() and build.resolve()==build and not build.exists(),'build_scope')
    need(digest(installed/'installer.jar')==r.INSTALLER_HASH,'installer')
    need(r.index(installed/'libraries',900<<20)==lib,'libraries')
    exact,_=union_profile.profile();need(entries==exact,'union_profile');union_profile.check(mods,entries)
    args=(installed/r.ARGS).read_text().splitlines();module=[l[3:] for l in args if l.startswith('-p ')];legacy=[l.split('=',1)[1] for l in args if l.startswith('-DlegacyClassPath=')]
    need(len(module)==len(legacy)==1,'class_path')
    fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar',
      'libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar',
      'libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
    refs=[installed/x for x in fixed+(module[0]+':'+legacy[0]).split(':')]
    need(all(p.is_file() and p.resolve()==p and p.is_relative_to(installed/'libraries') for p in refs),'class_path')
    refs.extend(mods/n for n in sorted(entries))
    build.mkdir(mode=0o700);src=build/'src';src.mkdir();out=build/'classes';out.mkdir();home=build/'home';home.mkdir()
    raw=sources(active)
    for n,b in raw.items():r.exclusive(src/n,b)
    compiler=java/'bin/javac';need(compiler.is_file() and java.resolve()==java,'java')
    with (build/'compile-private.log').open('xb') as log:
        proc=subprocess.run([str(compiler),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(out),*[str(src/n) for n in sorted(raw) if n.endswith('.java')]],
         env={'HOME':str(home),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'},stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,timeout=120)
    need(proc.returncode==0,'compile');cs=r.files(out,8<<20);need(set(cs)==ROSTER,'class_roster')
    host=build/HOST
    with ZipFile(host,'x') as z:
        for n in sorted(cs):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),cs[n].read_bytes(),compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),raw['neoforge.mods.toml'],compress_type=ZIP_DEFLATED)
    with ZipFile(host) as z:need(z.testzip() is None and len(z.namelist())==18 and set(z.namelist())==ROSTER|{'META-INF/neoforge.mods.toml'},'jar_roster')
    need(r.index(installed/'libraries',900<<20)==lib,'libraries');union_profile.check(mods,entries)
    receipt={'mode':'active_private' if active else 'locked','source_sha256':{n:sha(b) for n,b in raw.items()},'classes':17,'jar_sha256':digest(host),'libraries_sha256':sha(canonical(lib))}
    r.exclusive(build/'build-receipt.json',canonical(receipt))
    return host,receipt

def proof_receipt(proof,expected):
    if type(expected) is dict and expected.get('schema')==2:
        try:return seed_import11.proof_receipt(proof,expected)
        except seed_import11.Refused as exc:raise Refused(str(exc)) from None
    need(isinstance(expected,dict) and set(expected)=={'proof_sha256','source_commit','source_run'} and sha(proof)==expected['proof_sha256'],'proof_pin')
    p=exact_json(proof)
    need(canonical(p)==proof and p['schema']==1 and p['source_commit']==expected['source_commit'] and p['source_run']==expected['source_run']
      and p['native_seed_cold'] is True and p['source_unchanged'] is True and p['stations']==10 and p['marker_files']==8
      and p['players']==p['clients']==p['routes']==0 and p['player_release'] is False
      and re.fullmatch(r'[a-f0-9]{64}',p['archive_sha256']) and re.fullmatch(r'[a-f0-9]{64}',p['manifest_sha256'])
      and type(p['archive_bytes']) is int and 0<p['archive_bytes']<=ARCHIVE_CAP,'proof_contract')
    return p

def extract_seed(archive,proof,world,expected):
    """Only exact reviewed exported archive, manually written members, no archive extract()."""
    p=proof_receipt(proof,expected)
    if p['schema']==2:
        try:return seed_import11.extract_seed(archive,proof,world,expected)
        except seed_import11.Refused as exc:raise Refused(str(exc)) from None
    need(archive.stat().st_size==p['archive_bytes'] and digest(archive)==p['archive_sha256'],'archive_pin')
    need(world.is_absolute() and world.resolve()==world and not world.exists(),'world_scope')
    with tarfile.open(archive,'r:gz') as t:
        first=t.next();need(first is not None and first.name=='manifest.json' and first.isreg() and 0<first.size<=1<<20,'manifest_first')
        raw=t.extractfile(first).read((1<<20)+1);need(sha(raw)==p['manifest_sha256'],'manifest_pin')
        m=exact_json(raw);need(canonical(m)==raw and m['schema']==1 and m['kind']=='closed synthetic seed candidate only'
          and m['source_commit']==p['source_commit'] and m['source_run']==p['source_run'] and m['minecraft']=='1.21.1'
          and m['neoforge']=='21.1.268' and m['java']==21 and m['profile']=='union' and m['players']==m['clients']==m['routes']==0
          and m['player_release'] is False and m['native_seed_cold'] is True and m['original_unchanged'] is True
          and m['canonical_cold']==p['canonical_cold'],'manifest_contract')
        entries=m['files'];need(type(entries) is dict and 0<len(entries)<=4096 and len(entries)==p['world_files']+8,'inventory')
        names=set(entries);need({n for n in names if n.startswith('markers/')}=={'markers/'+n for n in EXPECTED_MARKERS},'markers')
        for n,e in entries.items():
            need(type(e) is dict and set(e)=={'bytes','sha256'} and type(e['bytes']) is int and 0<=e['bytes']<=64<<20 and re.fullmatch(r'[a-f0-9]{64}',e['sha256']),'entry')
            if n.startswith('world/'):
                rel=n[6:];fam=seed_export.family(rel,False);need(not rel.startswith(('playerdata/','advancements/','stats/')) and fam!='lock' and (e['bytes']>0 or fam in ('entities','poi')),'world_member')
            else:need(n.startswith('markers/') and 0<e['bytes']<=128,'marker_member')
        need('world/level.dat' in entries and sum(e['bytes'] for e in entries.values())<=ARCHIVE_CAP,'inventory')
        world.mkdir(mode=0o700);seen=set();cart=None
        while (item:=t.next()) is not None:
            n=item.name;need(item.isreg() and n in names and n not in seen and item.size==entries[n]['bytes'] and not item.pax_headers,'tar_member')
            data=t.extractfile(item).read(item.size+1);need(len(data)==item.size and sha(data)==entries[n]['sha256'],'tar_digest')
            if n.startswith('world/'):
                dest=world/n[6:];dest.parent.mkdir(parents=True,exist_ok=True);r.exclusive(dest,data)
            elif n=='markers/.cart':cart=v4(data.decode('ascii').removesuffix('\n'));need(data==(cart+'\n').encode('ascii'),'cart_marker')
            seen.add(n)
        need(seen==names and cart is not None,'tar_inventory')
    need(r.index(world)=={n[6:]:e['sha256'] for n,e in entries.items() if n.startswith('world/')} and digest(archive)==p['archive_sha256'],'extract_inventory')
    return cart,p

def lineage(info):
    schema=info.get('export_schema');source=info.get('export_commit');run=info.get('export_run');proof=info.get('export_proof_sha256')
    need(type(schema) is int and schema in (1,2) and type(source) is str and re.fullmatch(r'[a-f0-9]{40}',source)
      and type(run) is str and re.fullmatch(r'[1-9][0-9]{0,13}',run) and type(proof) is str and re.fullmatch(r'[a-f0-9]{64}',proof),'export_lineage')
    return str(schema),source,run,proof
def seal_text(world,cart,receipt,proof_sha256):
    schema,source,run,proof=lineage({'export_schema':receipt['schema'],'export_commit':receipt['source_commit'],'export_run':receipt['source_run'],'export_proof_sha256':proof_sha256})
    return f'TLC_NATIVE_PLAYER_2 {v4(world)} {PROFILE} {schema} {source} {run} {proof} {v4(cart)}\n'

def prepare_waiting(root,archive,proof,client,host,build_receipt,installed,mods,entries,lib,approved_names):
    need(ARMED and APPROVED_EXPORT is not None,'activation')
    need(build_receipt['mode']=='active_private' and build_receipt['jar_sha256']==digest(host) and build_receipt['source_sha256']=={n:sha(b) for n,b in sources(True).items()} and build_receipt['libraries_sha256']==sha(canonical(lib)),'host_provenance')
    need(digest(client)==PROFILE,'client_profile');names=scoped_names(approved_names)
    need(root.is_absolute() and root.resolve()==root and not root.exists(),'root_scope')
    root.mkdir(mode=0o700);(root/'native-reports').mkdir(mode=0o700);(root/'home').mkdir(mode=0o700)
    cart,receipt=extract_seed(archive,proof,root/WORLD,APPROVED_EXPORT)
    shutil.copytree(installed/'libraries',root/'libraries');(root/'mods').mkdir()
    for n in entries:shutil.copyfile(mods/n,root/'mods'/n)
    shutil.copyfile(host,root/'mods'/HOST);q.check_runtime(root,host,lib,entries,'union');q.inventory(root)
    world,session=str(uuid.uuid4()),str(uuid.uuid4())
    props=q.properties();props.update({'server-port':str(PORT),'gamemode':'adventure','max-players':'4','force-gamemode':'true','online-mode':'true','enforce-secure-profile':'true'})
    for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in props.items()),'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n',
      '.tlc-native-player-seal':seal_text(world,cart,receipt,APPROVED_EXPORT['proof_sha256'])}.items():r.exclusive(root/n,raw.encode('ascii'))
    return {'world':world,'session':session,'names':names,'host_sha256':digest(host),'export_schema':receipt['schema'],'export_commit':receipt['source_commit'],'export_run':receipt['source_run'],'export_proof_sha256':APPROVED_EXPORT['proof_sha256']}

def native_marks(raw,partial=False):
    if len(raw)>CAP or any(x in raw for x in (b'joined the game',b'logged in with entity id')):return None
    marks=[];start=0
    while (at:=raw.find(MARK_PREFIX,start))>=0:
        ends=[n for sep in (b'\n',b'\r') if (n:=raw.find(sep,at))>=0]
        if partial and not ends:break
        end=min(ends,default=len(raw))
        if end-at>128:return None
        marks.append(raw[at:end].strip());start=end+1
        if len(marks)>1:return None
    return marks if not marks or marks==[WAITING] else None
def waiting_pass(raw,exit_code,stop_sent):
    return exit_code==0 and stop_sent is True and native_marks(raw)==[WAITING] and STOP in raw and SAVE in raw and raw.index(WAITING)<raw.index(STOP)<raw.index(SAVE)
def bounded_json_log(host_config):
    log=host_config.get('LogConfig')
    return type(log) is dict and log.get('Type')=='json-file' and log.get('Config')=={'max-size':'1m','max-file':'1'}
def docker_spec(root,info,image):
    schema,source,run,proof=lineage(info)
    need(re.fullmatch(r'sha256:[a-f0-9]{64}',image) is not None and ',' not in str(root),'docker_scope')
    need(os.getuid()!=0 and root.is_absolute() and root.resolve()==root and re.fullmatch(r'[a-f0-9]{64}',info['host_sha256']),'docker_scope')
    return ['docker','create','--pull=never','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges',
      '--user',f'{os.getuid()}:{os.getgid()}','--workdir','/data/play','--mount',f'type=bind,src={root},dst=/data/play',
      '--tmpfs','/tmp:rw,noexec,nosuid,size=64m','--memory=6g','--pids-limit=256',*LOG_ARGS,'--interactive','--env','HOME=/data/play/home',
      '--entrypoint','java',image,'-Xms1G','-Xmx4G','-Dtlc.unified.player.armed=true',
      '-Dtlc.unified.player.world='+v4(info['world']),'-Dtlc.unified.player.session='+v4(info['session']),'-Dtlc.unified.player.port='+str(PORT),
      '-Dtlc.unified.player.whitelist='+scoped_names(info['names'].split(',')),'-Dtlc.unified.player.hostSha256='+info['host_sha256'],
      '-Dtlc.unified.player.exportSchema='+schema,'-Dtlc.unified.player.exportSource='+source,'-Dtlc.unified.player.exportRun='+run,'-Dtlc.unified.player.exportProof='+proof,
      '@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt','nogui']
def inspect_scope(doc,root,image):
    h=doc['HostConfig'];m=doc['Mounts'];binds=[v for v in m if v['Type']=='bind'];other=[v for v in m if v['Type']!='bind']
    need(doc['Image']==image and h['NetworkMode']=='none' and not h.get('PortBindings') and not h.get('PublishAllPorts')
      and not h['Privileged'] and h['ReadonlyRootfs'] and h['CapDrop']==['ALL'] and h['SecurityOpt'] in (['no-new-privileges'],['no-new-privileges:true'])
      and doc['Config']['User']==f'{os.getuid()}:{os.getgid()}' and doc['Config']['WorkingDir']=='/data/play' and doc['Config']['Entrypoint']==['java']
      and len(binds)==1 and binds[0]['Source']==str(root) and binds[0]['Destination']=='/data/play' and binds[0]['RW'] is True
      and all(v['Type']=='tmpfs' and v['Destination']=='/tmp' for v in other) and len(other)<=1
      and h.get('Tmpfs')=={'/tmp':'rw,noexec,nosuid,size=64m'} and bounded_json_log(h),'docker_scope')
def run_waiting(root,info,host,entries,lib):
    """No client, no whitelist add, no input except controlled stop.
    Requires separately reviewed Docker image pin, private root and source arming.
    """
    need(ARMED and APPROVED_IMAGE is not None and APPROVED_EXPORT is not None,'activation')
    need(root.is_absolute() and root.resolve()==root and root.stat().st_uid==os.getuid() and stat.S_IMODE(root.stat().st_mode)==0o700,'root_scope')
    need(not (root/'native-reports').is_symlink() and not list((root/'native-reports').iterdir()),'report_root')
    env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'}
    def command(args):return subprocess.check_output(args,stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=env,timeout=30)
    def inspect(cid):return exact_json(command(['docker','inspect',cid]))[0]
    cid=command(docker_spec(root,info,APPROVED_IMAGE)).decode('ascii').strip();need(re.fullmatch(r'[a-f0-9]{64}',cid),'container_id')
    proc=None
    try:
        inspect_scope(inspect(cid),root,APPROVED_IMAGE)
        log=root/'smoke-private.log';began=time.monotonic();sent=False
        with log.open('xb') as out:
            proc=subprocess.Popen(['docker','start','-ai',cid],stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,env=env,close_fds=True)
            while proc.poll() is None:
                need(time.monotonic()-began<180 and log.stat().st_size<=CAP,'smoke_budget')
                q.c.live_world_budget(root/WORLD)
                with log.open('rb') as inp:raw=inp.read(CAP+1)
                marks=native_marks(raw,partial=True);need(marks is not None,'native_refusal')
                if marks==[WAITING] and not sent:
                    proc.stdin.write(b'stop\n');proc.stdin.flush();sent=True
                time.sleep(.5)
        with log.open('rb') as inp:raw=inp.read(CAP+1)
        final=inspect(cid);inspect_scope(final,root,APPROVED_IMAGE)
        need(waiting_pass(raw,proc.returncode,sent) and final['State']['ExitCode']==0 and not final['State']['Running'],'waiting_stop')
        need(exact_json((root/'ops.json').read_bytes())==[] and exact_json((root/'whitelist.json').read_bytes())==[] and not list((root/'native-reports').iterdir()),'zero_actor')
        q.inventory(root);q.check_runtime(root,host,lib,entries,'union')
        print('TLC_NATIVE_PLAYER_CLOSED_SMOKE waiting=1 clean_stop=1 players=0 ready=0 journal=0 release=0',flush=True)
    finally:
        # Only the exact created container ID, never a named/shared server.
        try:subprocess.run(['docker','rm','-f',cid],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=env,timeout=30,check=True)
        finally:
            if proc is not None and proc.poll() is None:
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=10)

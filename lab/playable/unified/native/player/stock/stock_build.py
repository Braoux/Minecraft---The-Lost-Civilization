"""Separate locked 32-class stock access build candidate. Old 17-class
player smoke_build module is never modified, monkeypatched or superseded.
No runtime entrypoint; no network, world or user activity on import."""
import os,re,sys,subprocess,shutil,uuid
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
HERE=Path(__file__).resolve().parent
PLAYER=HERE.parent
NATIVE=PLAYER.parent
ROOT=HERE.parents[5]
sys.path[:0]=[str(PLAYER),str(NATIVE)]
import smoke_build as s
import stock_access_roster
r,q=s.r,s.q
union_profile=s.union_profile
HOST,WORLD,PORT=s.HOST,s.WORLD,s.PORT
need,sha,digest,canonical=s.need,s.sha,s.digest,s.canonical
STOCK_BUILD_ARMED=False
SOURCE_PINS={
 'lab/playable/unified/native/SessionJournal.java':'4fd964318400210f270ebf21fceaa54a7268bec70d12df9c97cdd32c820b9d15',
 'lab/playable/unified/native/StockTransitWitness.java':'cb5831aa29cdcc43b7ecce40b78bb02ea7a43c341200138f2e24cdace6b57f46',
 'lab/playable/unified/native/TransitSafety.java':'95887aee932e8450258bace9bccfedd3c9e93c19227c4692c70f1511c516c49e',
 'lab/playable/unified/native/player/EmergencyEscape.java':'b81deed443a4143705ccba188f79848846aeb2fd753a4215474bee2ce726816c',
 'lab/playable/unified/native/player/PlayerPins.java':'271db45cb96272baac41919484bf50f3d246d72c2d893cabfe54e6538a470265',
 'lab/playable/unified/native/player/UnifiedPlayerStations.java':'ab5a6ea8021318e7dccb92956308a96676379bf0b59ec102ed69c3301aab50bc',
 'lab/playable/unified/native/player/neoforge.mods.toml':'606240cd08101ff2f7364cd7f5d6c353544c1cd627669c5581184a007a1ca662',
 'lab/playable/unified/native/player/stock/StockPlayerAccess.java':'7f8f166e2dacf07f6b3d7ca67cfb5ee3d954d590d31362aa0b3dee1d5f251fe1',
 'lab/playable/unified/native/player/stock/StockReadback.java':'0202c19070fc116d4fdca70e885ffc1b374c5553c2295fe0397d44d2353ac258',
 'lab/playable/unified/native/player/stock/UnifiedPlayerHost.java':'04efbfee0f5682a1b8eba61292138cb079eeae073a5fca6dde32557622e8b5b0',
 'tests/ground-player-mode/src/main/java/GroundPlan.java':'d916ed3aa08e3cb6b50e25ea6f2d159072ef45110afac0d350ffe5fa6e889f0f',
 'tests/ground-player-mode/src/main/java/GroundWitness.java':'45d33a85fa752548a154715618ad9c46f0027fe6f94a6e307cd87b5079f2ae01',
}
# Source-only product correction. Active source lineage remains historical
# until an exact fresh corrected seed/cold export and player owner are reviewed.
LOCKED_SOURCE_PINS=dict(SOURCE_PINS,**{
 'tests/ground-player-mode/src/main/java/GroundPlan.java':'16fb27c46c427097afcc6699c4734b6a43f966d326ac849b6e385b629e2092f5'})
CORRECTED_GROUND_EXPORT=None
ROSTER=frozenset({
 'fr/tlc/unified/EmergencyEscape$Result.class',
 'fr/tlc/unified/EmergencyEscape.class',
 'fr/tlc/unified/GroundPlan$Cell.class',
 'fr/tlc/unified/GroundPlan.class',
 'fr/tlc/unified/GroundWitness$Container.class',
 'fr/tlc/unified/GroundWitness.class',
 'fr/tlc/unified/PlayerPins.class',
 'fr/tlc/unified/SessionJournal$EndReason.class',
 'fr/tlc/unified/SessionJournal$Event.class',
 'fr/tlc/unified/SessionJournal$Outcome.class',
 'fr/tlc/unified/SessionJournal.class',
 'fr/tlc/unified/StockPlayerAccess$Owner.class',
 'fr/tlc/unified/StockPlayerAccess.class',
 'fr/tlc/unified/StockReadback$1.class',
 'fr/tlc/unified/StockReadback$Pose.class',
 'fr/tlc/unified/StockReadback$Sable.class',
 'fr/tlc/unified/StockReadback.class',
 'fr/tlc/unified/StockTransitWitness$Check.class',
 'fr/tlc/unified/StockTransitWitness$Point.class',
 'fr/tlc/unified/StockTransitWitness$SableCheck.class',
 'fr/tlc/unified/StockTransitWitness$Station.class',
 'fr/tlc/unified/StockTransitWitness.class',
 'fr/tlc/unified/TransitSafety$Check.class',
 'fr/tlc/unified/TransitSafety$Point.class',
 'fr/tlc/unified/TransitSafety.class',
 'fr/tlc/unified/UnifiedPlayerHost.class',
 'fr/tlc/unified/UnifiedPlayerStations$Event.class',
 'fr/tlc/unified/UnifiedPlayerStations$Outcome.class',
 'fr/tlc/unified/UnifiedPlayerStations$Owner.class',
 'fr/tlc/unified/UnifiedPlayerStations$Request.class',
 'fr/tlc/unified/UnifiedPlayerStations$Station.class',
 'fr/tlc/unified/UnifiedPlayerStations.class',
})

def sources(active=False):
    need(not active or (STOCK_BUILD_ARMED and s.ARMED and s.APPROVED_EXPORT is not None and s.APPROVED_EXPORT.get('schema')==2),'stock_activation')
    result={}
    # Do not let an old archive approval authorize a corrected active build.
    # This candidate deliberately has no corrected release authority.
    need(not active or (CORRECTED_GROUND_EXPORT is not None and s.APPROVED_EXPORT==CORRECTED_GROUND_EXPORT),'corrected_ground_export_hold')
    for rel,pin in (SOURCE_PINS if active else LOCKED_SOURCE_PINS).items():
        path=ROOT/rel;need(path.resolve()==path and path.is_relative_to(ROOT) and not path.is_symlink(),'stock_source_scope')
        raw=path.read_bytes();need(digest(path)==pin,'stock_source_pin');name=path.name;need(name not in result,'stock_source_alias')
        if rel.startswith('tests/ground-player-mode/src/main/java/'):
            need(name in {'GroundPlan.java','GroundWitness.java'} and raw.count(b'package fr.tlc.playlab;')==1,'stock_source_relocation')
            raw=raw.replace(b'package fr.tlc.playlab;',b'package fr.tlc.unified;')
        if name in {'UnifiedPlayerHost.java','UnifiedPlayerStations.java','StockPlayerAccess.java'}:
            old=(b'private static final boolean STOCK_ROUTES_ACTIVE=false;' if name=='StockPlayerAccess.java' else b'private static final boolean ACTIVATION=false;')
            need(raw.count(old)==1,'stock_source_lock')
            if active:raw=raw.replace(old,old.replace(b'false',b'true'))
        result[name]=raw
    return result

def compile_candidate(build,java,installed,mods,entries,lib,active=False):
    """Inputs must originate in same owned c.prefetch/union_profile.prefetch call.
    Exact installer, installed library index and nine official mod pins are rechecked.
    Locked build is default; active output stays in disposable private work only.
    """
    need(not active or (STOCK_BUILD_ARMED and s.ARMED),'stock_activation')
    need(not active or (CORRECTED_GROUND_EXPORT is not None and s.APPROVED_EXPORT==CORRECTED_GROUND_EXPORT),'corrected_ground_export_hold')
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
    with ZipFile(host) as z:need(z.testzip() is None and len(z.namelist())==33 and set(z.namelist())==ROSTER|{'META-INF/neoforge.mods.toml'},'jar_roster')
    need(r.index(installed/'libraries',900<<20)==lib,'libraries');union_profile.check(mods,entries)
    receipt={'mode':'active_private' if active else 'locked','source_sha256':{n:sha(b) for n,b in raw.items()},'classes':32,'jar_sha256':digest(host),'libraries_sha256':sha(canonical(lib))}
    r.exclusive(build/'build-receipt.json',canonical(receipt))
    return host,receipt

def prepare_waiting(root,archive,proof,client,host,build_receipt,installed,mods,entries,lib,approved_names):
    need(STOCK_BUILD_ARMED and s.ARMED and s.APPROVED_EXPORT is not None and s.APPROVED_EXPORT.get('schema')==2,'stock_activation')
    need(CORRECTED_GROUND_EXPORT is not None and s.APPROVED_EXPORT==CORRECTED_GROUND_EXPORT,'corrected_ground_export_hold')
    need(build_receipt['mode']=='active_private' and build_receipt['jar_sha256']==digest(host) and build_receipt['source_sha256']=={n:sha(b) for n,b in sources(True).items()} and build_receipt['libraries_sha256']==sha(canonical(lib)),'host_provenance')
    need(digest(client)==s.PROFILE,'client_profile');names=s.scoped_names(approved_names)
    need(root.is_absolute() and root.resolve()==root and not root.exists(),'root_scope')
    root.mkdir(mode=0o700);(root/'native-reports').mkdir(mode=0o700);(root/'home').mkdir(mode=0o700)
    cart,receipt=s.extract_seed(archive,proof,root/WORLD,s.APPROVED_EXPORT)
    shutil.copytree(installed/'libraries',root/'libraries');(root/'mods').mkdir()
    for n in entries:shutil.copyfile(mods/n,root/'mods'/n)
    shutil.copyfile(host,root/'mods'/HOST);q.check_runtime(root,host,lib,entries,'union');q.inventory(root)
    world,session=str(uuid.uuid4()),str(uuid.uuid4())
    raw_stock=stock_access_roster.from_approved_archive(archive,proof,s.APPROVED_EXPORT,world)
    stock_file=root/'.tlc-stock-access-roster'
    with os.fdopen(os.open(stock_file,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:
        f.write(raw_stock);f.flush();os.fsync(f.fileno())
    need(digest(stock_file)==sha(raw_stock),'stock_roster_write')
    props=q.properties();props.update({'server-port':str(PORT),'gamemode':'adventure','max-players':'4','force-gamemode':'true','online-mode':'true','enforce-secure-profile':'true'})
    for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in props.items()),'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n',
      '.tlc-native-player-seal':s.seal_text(world,cart,receipt,s.APPROVED_EXPORT['proof_sha256'])}.items():r.exclusive(root/n,raw.encode('ascii'))
    return {'world':world,'session':session,'names':names,'host_sha256':digest(host),'export_schema':receipt['schema'],'export_commit':receipt['source_commit'],'export_run':receipt['source_run'],'export_proof_sha256':s.APPROVED_EXPORT['proof_sha256'],'stock_roster_sha256':sha(raw_stock)}


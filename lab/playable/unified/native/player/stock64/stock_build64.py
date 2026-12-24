"""Separate locked ground64 packet-gated joint stock access build candidate. Old 17-class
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
import stock64_access_roster as stock_access_roster
import ground64_lineage as joint
r,q=s.r,s.q
union_profile=s.union_profile
HOST,WORLD,PORT=s.HOST,s.WORLD,s.PORT
need,sha,digest,canonical=s.need,s.sha,s.digest,s.canonical
STOCK_BUILD_ARMED=False
HABITABLE_EXPORT=None  # Exact schema4 candidate exists; release approval remains unset.
STOCK_APPROVED_EXPORT=None
SOURCE_PINS={
 'lab/playable/unified/native/SessionJournal.java':'4fd964318400210f270ebf21fceaa54a7268bec70d12df9c97cdd32c820b9d15',
 'lab/playable/unified/native/StockTransitWitness.java':'2fdc06dd6891a07b90803ca8b7bf22f28cb3037bd41eca159389468531aeffe1',
 'lab/playable/unified/native/TransitSafety.java':'95887aee932e8450258bace9bccfedd3c9e93c19227c4692c70f1511c516c49e',
 'lab/playable/unified/native/player/EmergencyEscape.java':'b81deed443a4143705ccba188f79848846aeb2fd753a4215474bee2ce726816c',
 'lab/playable/unified/native/player/PlayerPins.java':'271db45cb96272baac41919484bf50f3d246d72c2d893cabfe54e6538a470265',
 'lab/playable/unified/native/player/UnifiedPlayerStations.java':'ab5a6ea8021318e7dccb92956308a96676379bf0b59ec102ed69c3301aab50bc',
 'lab/playable/unified/native/player/stock64/neoforge.stock64.mods.toml':'48444970442b151c51d2fb760f63876124080af970d1fe14247927d424334130',
 'lab/playable/unified/native/player/stock64/StockPlayerAccess.java':'dd500be2126e8a68951b6e9ea404990a9dcfaad48f4d87b983fdd39f6ab310d0',
 'lab/playable/unified/native/player/stock64/StockReadback.java':'082471fd387ef2e067b9ac2f9bf3735c778ba0e14a12258bbad3260a236b4c17',
 'lab/playable/unified/native/player/stock64/UnifiedPlayerHost.java':'2c68d3d4325f23b217c0cbbbb5562f1c6631bac5a42ba021544e63163b7d081b',
 'tests/ground-speed-64-native/src/main/java/GroundPlan.java':'8145a46416e81d293873122e53d8f2baf439619e35a76ecc57bd78bf0f5e9059',
 'tests/ground-player-mode/src/main/java/GroundWitness.java':'45d33a85fa752548a154715618ad9c46f0027fe6f94a6e307cd87b5079f2ae01',
 'tests/train-habitable290/src/main/java/fr/tlc/trainhabitable/TrainHabitablePlan.java':'9d7a306a8c22b1a6f9bef469f88e56cab7c56a0a1ccc296b35f923312b22adca',
 'lab/playable/unified/native/player/stock64/Ground64InteractionPolicy.java':'31713db4895c5d7ca95102a46a9ef7deba7b83ca8d2a723be464dc742806002c',
 'lab/playable/unified/native/player/stock64/GroundControlAdapter.java':'42c6185d65a71f2814c2e503700bb6cdfff9df926c411e4e9513f84fd8ab7edb',
 'lab/playable/unified/native/player/stock64/GroundSteeringWitness.java':'bef115f0b891b99f9527fcb8480fb558499e12edad3d89ba3e5ae0d0b99fa554',
 'lab/playable/unified/native/player/stock64/SteeringWheelGuardMixin.java':'ca14f581218225b2d1d6d69e4a57678ec3c6371fc783859f6535d738efc81c54',
 'lab/playable/unified/native/player/stock64/tlc_ground_control.mixins.json':'03aa92628d148f5252789ac9d38252e448306c635d812dd8b1f0794ad5baa9d9',
 'lab/playable/unified/native/player/vehicles/VehicleInputBounds.java':'8cbfddd6b11b615858e50b493cba50ee759a8a72093c286d80098a7da4ae16b0',
 'lab/playable/unified/native/player/stock/TrainInteractionGate.java':'da8a36f843d2ddb79695078ac3dc0d0c05e79a55faf972e63496e51307250320',
 'lab/playable/unified/native/player/stock/TrainContraptionPacketMixin.java':'71911d6dc1837f12e9090465411f540c4dd208e23a7a65f5f90a5bbcdc360014',
 'lab/playable/unified/native/player/stock/TrainControlsPacketMixin.java':'032d445cb77df228248d4a45c1df5c45b28a48cca9e9133da286936db13cb6e2',
 'lab/playable/unified/native/player/stock/tlc_unified_stock_train.mixins.json':'b7bd40df1bd744896e92ff9d1e020c3bda68591454ef5cc8ddd26f8b2d44b5df',
 'tests/train-habitable290/src/main/java/fr/tlc/trainhabitable/TrainHabitableSchedule.java':'65b69a72513fab68562614a5605f9020a33c68a47c419f03b3bdd34e4cb35c15',
}
# Source-only product correction. Active source lineage remains historical
# until an exact fresh corrected seed/cold export and player owner are reviewed.
LOCKED_SOURCE_PINS=dict(SOURCE_PINS)
CORRECTED_GROUND_EXPORT=None
JOINT_SOURCE_REVIEWED=False
TARGET_TRIAL_BUILD_ARMED=False
def approved_export():
    need(STOCK_BUILD_ARMED and s.ARMED and JOINT_SOURCE_REVIEWED and joint.exact(STOCK_APPROVED_EXPORT)
      and STOCK_APPROVED_EXPORT==HABITABLE_EXPORT==CORRECTED_GROUND_EXPORT,'stock_habitable_export_hold')
    return dict(STOCK_APPROVED_EXPORT)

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
 'fr/tlc/unified/Ground64InteractionPolicy$BlockAction.class',
 'fr/tlc/unified/Ground64InteractionPolicy$Owner.class',
 'fr/tlc/unified/Ground64InteractionPolicy$Vehicle.class',
 'fr/tlc/unified/Ground64InteractionPolicy.class',
 'fr/tlc/unified/GroundControlAdapter$Scope.class',
 'fr/tlc/unified/GroundControlAdapter.class',
 'fr/tlc/unified/GroundSteeringWitness$Sample.class',
 'fr/tlc/unified/GroundSteeringWitness.class',
 'fr/tlc/unified/UnifiedPlayerHost$1.class',
 'fr/tlc/unified/VehicleInputBounds.class',
 'fr/tlc/unified/mixin/SteeringWheelGuardMixin.class',
 'fr/tlc/unified/TrainInteractionGate.class',
 'fr/tlc/unified/TrainInteractionGate$Control.class',
 'fr/tlc/unified/TrainInteractionGate$Pending.class',
 'fr/tlc/unified/trainmixin/TrainContraptionPacketMixin.class',
 'fr/tlc/unified/trainmixin/TrainControlsPacketMixin.class',
 'fr/tlc/trainhabitable/TrainHabitableSchedule.class',
 'fr/tlc/trainhabitable/TrainHabitablePlan.class',
 'fr/tlc/trainhabitable/TrainHabitablePlan$Point.class',
 'fr/tlc/trainhabitable/TrainHabitablePlan$Cell.class',
})

def sources(active=False):
    if active:approved_export()
    need(digest(ROOT/'tests/ground-player-mode/src/main/java/GroundPlan.java')=='16fb27c46c427097afcc6699c4734b6a43f966d326ac849b6e385b629e2092f5','historic_32_source')
    result={}
    for rel,pin in LOCKED_SOURCE_PINS.items():
        path=ROOT/rel;need(path.resolve()==path and path.is_relative_to(ROOT) and not path.is_symlink(),'stock_source_scope')
        raw=path.read_bytes();need(digest(path)==pin,'stock_source_pin');name='neoforge.mods.toml' if path.name=='neoforge.stock64.mods.toml' else path.name;need(name not in result,'stock_source_alias')
        if rel.startswith(('tests/ground-player-mode/src/main/java/','tests/ground-speed-64-native/src/main/java/')):
            need(name in {'GroundPlan.java','GroundWitness.java'} and raw.count(b'package fr.tlc.playlab;')==1,'stock_source_relocation')
            raw=raw.replace(b'package fr.tlc.playlab;',b'package fr.tlc.unified;')
        if name in {'UnifiedPlayerHost.java','UnifiedPlayerStations.java','StockPlayerAccess.java'}:
            old=(b'private static final boolean STOCK_ROUTES_ACTIVE=false;' if name=='StockPlayerAccess.java' else b'private static final boolean ACTIVATION=false;')
            need(raw.count(old)==1,'stock_source_lock')
            if active:raw=raw.replace(old,old.replace(b'false',b'true'))
        if name=='GroundControlAdapter.java':need(all(raw.count(k+b'=false;')==1 for k in (b'GROUND_CONTROLS_ACTIVE',b'NATIVE_HOOK_PROVEN',b'MENU_PROVEN',b'MOTION_AND_EXIT_PROVEN')),'ground64_source_lock')
        if name=='TrainInteractionGate.java':need(raw.count(b'TRAIN_PACKET_GATE_ACTIVE=false;')==1,'train_packet_gate_lock')
        # Exact stock64-only relocation. Mixin 0.8.7 rejects direct loads
        # of ordinary classes in a defined mixin package (prefix matched).
        # Keep historical schema4 source bytes immutable; the two packet
        # callbacks already expose only their required public static API.
        if name in {'TrainContraptionPacketMixin.java','TrainControlsPacketMixin.java'}:
            old=b'package fr.tlc.unified;'
            need(raw.count(old)==1,'train_mixin_package')
            raw=raw.replace(old,b'package fr.tlc.unified.trainmixin;\n\nimport fr.tlc.unified.TrainInteractionGate;')
        if name=='tlc_unified_stock_train.mixins.json':
            old=b'"package":"fr.tlc.unified"'
            need(raw.count(old)==1,'train_mixin_package')
            raw=raw.replace(old,b'"package":"fr.tlc.unified.trainmixin"')
        if active and TARGET_TRIAL_BUILD_ARMED:
            if name in {'StockPlayerAccess.java','GroundControlAdapter.java'}:
                old=b'TARGET_TRIAL_ACTIVE=false;'
                need(raw.count(old)==1,'target_trial_source_lock')
                raw=raw.replace(old,b'TARGET_TRIAL_ACTIVE=true;')
            elif name=='TrainInteractionGate.java':
                old=b'TRAIN_PACKET_GATE_ACTIVE=false;'
                need(raw.count(old)==1,'target_trial_source_lock')
                raw=raw.replace(old,b'TRAIN_PACKET_GATE_ACTIVE=true;')
        result[name]=raw
    return result

def native_compile_children(build,mods):
    pins={
      'create-aeronautics-bundled-1.21.1-1.3.3.jar':{
        'dev.ryanhcode.offroad.offroad-neoforge-1.21.1-1.3.3.jar':(830490,'4f46c8a789b6fcacd3269df0ae0e5af0cf0633c5715af64d70b02d6c4e21f532'),
        'dev.simulated_team.simulated.simulated-neoforge-1.21.1-1.3.3.jar':(6317195,'6a7d67e29029836ee366bd5d7d8a67e2581923975ad00e8fa478cad9dcb624c8')},
      'sable-neoforge-1.21.1-2.0.6.jar':{'veil-neoforge-1.21.1-4.3.2.jar':(3359227,'774b83887d882dc47cd4d29d140cef0c8677747a6fe7799649f490926a4e0265'),
        'sable-companion-common-1.21.1-1.6.0.jar':(35444,'873633e35046e3761b277ff8a1ecad0d55d9a3014fa81a0b084c9aecba1f3bed')},
      'create-1.21.1-6.0.10.jar':{
        'Registrate-MC1.21-1.3.0+67.jar':(181448,'510f4041c41739f1d8ea8850ab8364d3e3a5fada8529beed5d9f479e2523db52'),
        'flywheel-neoforge-1.21.1-1.0.6.jar':(873570,'31dda15c205eb596d3b3449ef03f6af7363a6cd35b3da4bfe916b304f9e5337e'),
        'ponder-neoforge-1.0.82+mc1.21.1.jar':(820109,'0cf4611ad853042b689ac386184c5bbe02950efcffddb49e5f604e82baddb0dc')}}
    nested=build/'compile-only-ground64';nested.mkdir(mode=0o700)
    for outer,children in pins.items():
        with ZipFile(mods/outer) as z:
            for n,(size,pin) in children.items():
                member='META-INF/jarjar/'+n
                need(z.namelist().count(member)==1 and z.getinfo(member).file_size==size and not z.getinfo(member).flag_bits&1,'ground64_compile_child')
                raw=z.read(member);need(len(raw)==size and sha(raw)==pin,'ground64_compile_child')
                r.exclusive(nested/n,raw)
    return sorted(nested.iterdir())
def compile_candidate(build,java,installed,mods,entries,lib,active=False):
    """Inputs must originate in same owned c.prefetch/union_profile.prefetch call.
    Exact installer, installed library index and nine official mod pins are rechecked.
    Locked build is default; active output stays in disposable private work only.
    """
    if active:approved_export()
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
    build.mkdir(mode=0o700);refs.extend(native_compile_children(build,mods));src=build/'src';src.mkdir();out=build/'classes';out.mkdir();home=build/'home';home.mkdir()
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
        z.writestr(ZipInfo('tlc_unified_stock_train.mixins.json',(1980,1,1,0,0,0)),raw['tlc_unified_stock_train.mixins.json'],compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('tlc_ground_control.mixins.json',(1980,1,1,0,0,0)),raw['tlc_ground_control.mixins.json'],compress_type=ZIP_DEFLATED)
    with ZipFile(host) as z:need(z.testzip() is None and len(z.namelist())==len(ROSTER)+3 and set(z.namelist())==ROSTER|{'META-INF/neoforge.mods.toml','tlc_unified_stock_train.mixins.json','tlc_ground_control.mixins.json'},'jar_roster')
    need(r.index(installed/'libraries',900<<20)==lib,'libraries');union_profile.check(mods,entries)
    receipt={'mode':'active_private' if active else 'locked','source_sha256':{n:sha(b) for n,b in raw.items()},'classes':len(ROSTER),'jar_sha256':digest(host),'libraries_sha256':sha(canonical(lib))}
    r.exclusive(build/'build-receipt.json',canonical(receipt))
    return host,receipt

def prepare_waiting(root,archive,proof,client,host,build_receipt,installed,mods,entries,lib,approved_names):
    expected=approved_export()
    need(build_receipt['mode']=='active_private' and build_receipt['jar_sha256']==digest(host) and build_receipt['source_sha256']=={n:sha(b) for n,b in sources(True).items()} and build_receipt['libraries_sha256']==sha(canonical(lib)),'host_provenance')
    need(digest(client)==s.PROFILE,'client_profile');names=s.scoped_names(approved_names)
    need(root.is_absolute() and root.resolve()==root and not root.exists(),'root_scope')
    root.mkdir(mode=0o700);(root/'native-reports').mkdir(mode=0o700);(root/'home').mkdir(mode=0o700)
    cart,receipt=joint.extract_seed(archive,proof,root/WORLD,expected)
    shutil.copytree(installed/'libraries',root/'libraries');(root/'mods').mkdir()
    for n in entries:shutil.copyfile(mods/n,root/'mods'/n)
    shutil.copyfile(host,root/'mods'/HOST);q.check_runtime(root,host,lib,entries,'union');q.inventory(root)
    world,session=str(uuid.uuid4()),str(uuid.uuid4())
    raw_stock=stock_access_roster.from_approved_archive(archive,proof,expected,world)
    stock_file=root/'.tlc-stock-access-roster'
    with os.fdopen(os.open(stock_file,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:
        f.write(raw_stock);f.flush();os.fsync(f.fileno())
    need(digest(stock_file)==sha(raw_stock),'stock_roster_write')
    props=q.properties();props.update({'server-port':str(PORT),'gamemode':'adventure','max-players':'4','force-gamemode':'true','online-mode':'true','enforce-secure-profile':'true'})
    for n,raw in {'server.properties':''.join(f'{k}={v}\n' for k,v in props.items()),'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n',
      '.tlc-native-player-seal':joint.seal_text(world,cart,receipt,expected['proof_sha256'])}.items():r.exclusive(root/n,raw.encode('ascii'))
    return {'world':world,'session':session,'names':names,'host_sha256':digest(host),'export_schema':receipt['schema'],'export_commit':receipt['source_commit'],'export_run':receipt['source_run'],'export_proof_sha256':expected['proof_sha256'],'stock_roster_sha256':sha(raw_stock)}


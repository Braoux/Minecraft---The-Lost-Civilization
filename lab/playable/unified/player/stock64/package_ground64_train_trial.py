#!/usr/bin/env python3
"""Deterministic, LOCKED stock-access variant with exact closed seed/profile (#546/#624).
No game, Docker, external network, release arming or delivery in this builder.
"""
import argparse,hashlib,io,json,os,re,stat,subprocess,sys,tempfile
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
# Parent must bind exact reviewed source commit before any package generation.
SOURCE_COMMIT='c600fd1fab36999f7f630c3316f791018592d8f1'
STOCK_SOURCE_COMMIT='c600fd1fab36999f7f630c3316f791018592d8f1'
TRIAL_PACKAGE_ARMED=False
# Exact new hosted target trial WAITING receipt only after observed run.
TARGET_TRIAL_WAITING_REFERENCE={'source': 'c600fd1fab36999f7f630c3316f791018592d8f1', 'trigger': '8caa19d8b94daff0ff9732be6b59dcbf9c4fc297', 'run': '51614298720', 'job': '159534028950', 'stations_stocked': 11, 'classes': 52, 'mixins': 3, 'roster': True, 'target_stocks': 2, 'landing_points': 6, 'waiting': True, 'route_tested': False, 'controls_tested': False, 'clean_stop': True, 'network_removed': True, 'players': 0, 'ready': False, 'journal': 0, 'release': False, 'egress_destination_filter': False}
EMPTY_WAITING_REFERENCE={'source':'b78a63d94ce6d5945334d22f5e59f7e829c84124','run':'51611792307','job':'159525610707',
    'classes':52,'mixins':3,'actors':0,'routes':0,'controls':0,'ready':False}

ROUTE_PROOF_SOURCE='9db30402e9539ae92463231c18591e5ab4d6893c'
ROUTE_PROOF_RUN='51605554455'
VARIANT='ground64_train_trial_candidate'
VOLUME='tlc-unified-ground64-train-trial'
LABEL='tlc-unified-ground64-train-trial-v1'
EXPECTED={'schema':5,'stations':11,'source_commit':'9db30402e9539ae92463231c18591e5ab4d6893c','source_run':'51605554455',
 'proof_sha256':'317532bdbe473a2fd0d2762785aaee9c52d9968f4464ec03e9eb1dd894482ecd'}
SEED_SHA='af993b2c8a2cd8c7a2d05ae11ec18f69757cf56d7140c55ab77765198df741b3'
PROFILE_SHA='f8f32961ace5525997aa931095831e7581b008888a5b0506b0ebd58de51df7cd'
FOUNDATION_SHA='02bc87ec27872aeebd7a1f63e9ee01d30e79fed396b9136db0e6b71de9d9d47b'
FOUNDATION_LOCK_SHA='af519a87183317e5c61078e1effd553ed0c5d9452a4ebf5bfffaf64e034f2716'
FOUNDATION_PREFIX_SHA='316b9dbe7cb7e816812b0822158a444d83b66c97029775db7bc03e55e34a5033'
FOUNDATION_WAITING_RUN='51591648339'
FOUNDATION_WAITING_SOURCE='e317cb0cb94819673de96144ef33c432cb6c9533'
FOUNDATION_WAITING_JOB='159458228471'
TRANSPORT='lab/playable/unified/native/player/transport/Transport.ps1'
RELAY='lab/playable/unified/native/player/transport/relay.py'
RELAY_ALIAS='lab/playable/unified/player/transport/relay.py'
P='lab/playable/unified/player/'
TOP=('DEMARRER.bat','ARRETER.bat','Demarrer.ps1','Arreter.ps1')
PIN_FILE=HERE/'stock64-trial-package-pins.sha256'

class Refused(ValueError):pass
def need(test,gate):
    if not test:raise Refused(gate)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')
def safe_name(n):
    need(type(n) is str and 0<len(n)<=240 and all(re.fullmatch(r'[A-Za-z0-9._+\-]+',p) and p not in ('.','..') and not p.endswith('.') for p in n.split('/')),'path')
    return n
def read_file(root,n,limit=64<<20):
    n=safe_name(n);p=root/n
    need(root.is_absolute() and root.resolve()==root and p.resolve()==p and p.is_relative_to(root),'scope')
    st=p.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=limit,'file')
    with p.open('rb') as f:raw=f.read(limit+1)
    need(len(raw)==st.st_size,'size');return raw
def pins():
    need(PIN_FILE.resolve()==PIN_FILE and PIN_FILE.is_file() and PIN_FILE.stat().st_nlink==1 and sha(PIN_FILE.read_bytes())=='1ad03eb3ebcdb0558e91347b7efcbb6f497c66f84900593a36076a2a7dd8686a','source_pin_manifest')
    result={}
    for line in PIN_FILE.read_text(encoding='ascii').splitlines():
        m=re.fullmatch(r'([a-f0-9]{64})  (\S+)',line);need(m is not None,'source_pin')
        n=safe_name(m[2]);need(n not in result,'duplicate_pin');result[n]=m[1]
    need(len(result)==120 and all(P+n in result for n in TOP) and TRANSPORT in result and RELAY in result,'pin_roster')
    return result
def replace_once(raw,old,new):
    need(raw.count(old)==1,'variant_substitution');return raw.replace(old,new,1)
def stock_windows(name,raw):
    if name=='Demarrer.ps1':
        raw=replace_once(raw,b"$Volume='tlc-unified-native-local'",b"$Volume='tlc-unified-ground64-train-trial'")
        raw=replace_once(raw,b"$Label='tlc-unified-native-local-v1'",b"$Label='tlc-unified-ground64-train-trial-v1'")
        raw=replace_once(raw,b"'/opt/tlc/source/lab/playable/unified/player/owner_entrypoint.py'",b"'/opt/tlc/source/lab/playable/unified/player/stock64/stock64_owner_entrypoint.py'")
        marker=b'$release=Get-Content -LiteralPath $releasePath -Raw | ConvertFrom-Json'
        raw=replace_once(raw,marker,marker+b"\n    Need ($release.package_variant -ceq 'ground64_train_trial_candidate' -and $release.native_host_classes -eq 52 -and $release.owner_volume -ceq $Volume -and $release.owner_label -ceq $Label)")
        raw=replace_once(raw,b"Write-Host 'Atelier Create et wagon accessibles; autres stations en attente.'",b"Write-Host 'Atelier Create et wagon accessibles.'")
        marker=b"Write-Host 'Pour terminer, lancez ARRETER.bat (ne fermez pas cette fenetre).'"
        raw=replace_once(raw,marker,b"Write-Host 'Essai cible : train habitable et sol 64; autres bancs non ouverts. Aucune conduite qualifiee.'\n                    "+marker)
        raw=replace_once(raw,b"127.0.0.1:25565:25566/tcp",b"127.0.0.1:25579:25566/tcp")
        raw=replace_once(raw,b"127.0.0.1:25565' -ForegroundColor Green",b"127.0.0.1:25579' -ForegroundColor Green")
        # Preserve the reviewed Docker log safety checks and host loopback.
        need(raw.count(b"'--log-driver','json-file','--log-opt','max-size=1m','--log-opt','max-file=1'")==1
             and raw.count(b'Need-Bounded-Log $c.HostConfig.LogConfig')==1
             and raw.count(b"'127.0.0.1:25579:25566/tcp'")==1,'logger_contract')
    elif name=='Arreter.ps1':
        raw=replace_once(raw,b"'tlc-unified-native-local-v1'",b"'tlc-unified-ground64-train-trial-v1'")
        raw=replace_once(raw,b"if ($s.sessionId -cnotmatch",b"if ($s.volume -cne 'tlc-unified-ground64-train-trial' -or $s.sessionId -cnotmatch")
        marker=b'$signal=Join-Path $PSScriptRoot'
        raw=replace_once(raw,marker,b"if (@($c.Mounts).Count -ne 1 -or $c.Mounts[0].Type -cne 'volume' -or $c.Mounts[0].Name -cne 'tlc-unified-ground64-train-trial' -or $c.Mounts[0].Destination -cne '/data') {throw 'TLC_LAB_REFUSED'}\n    "+marker)
    else:need(name in ('DEMARRER.bat','ARRETER.bat'),'top_file')
    return raw

def stock_dockerfile(raw):
    need(sha(raw)==FOUNDATION_SHA,'foundation_pin')
    need(raw.count(b'COPY --chown=10000:10000 source')==1 and sha(raw.split(b'COPY --chown=10000:10000 source',1)[0])==FOUNDATION_PREFIX_SHA,'foundation_proven_prefix')
    # The reviewed foundation prefix is byte-identical. Only the two exact
    # stock image preparation / entrypoint paths become the explicit variant.
    raw=replace_once(raw,b'/opt/tlc/source/lab/playable/unified/player/prepare_image.py',b'/opt/tlc/source/lab/playable/unified/player/stock64/prepare_stock64_image.py')
    raw=replace_once(raw,b'/opt/tlc/source/lab/playable/unified/player/owner_entrypoint.py',b'/opt/tlc/source/lab/playable/unified/player/stock64/stock64_owner_entrypoint.py')
    return raw

def content(source):
    need(type(SOURCE_COMMIT) is str and SOURCE_COMMIT==STOCK_SOURCE_COMMIT and re.fullmatch(r'[a-f0-9]{40}',SOURCE_COMMIT) is not None,'source_merge_pending')
    data={}
    for n,h in pins().items():
        raw=read_file(source,n);need(sha(raw)==h,'source_pin')
        if n in {P+x for x in TOP}:data[n[len(P):]]=stock_windows(n[len(P):],raw)
        else:data['source/'+n]=raw
    data['source/'+RELAY_ALIAS]=data['source/'+RELAY]
    data['Transport.ps1']=replace_once(replace_once(data['source/'+TRANSPORT],b"'HostPort'='25565'",b"'HostPort'='25579'"),
        b'-LocalPort 25565 ',b'-LocalPort 25579 ')
    need(data['source/'+RELAY_ALIAS]==data['source/'+RELAY] and data['Transport.ps1']!=data['source/'+TRANSPORT],'alias')
    return data

def assert_locked(data):
    for n,markers in {
      'Demarrer.ps1':(b'$LocalEnabled=$false',b"$ApprovedReleaseSha=''"),
      'Arreter.ps1':(b'$LocalEnabled=$false',),
      'source/'+P+'local_owner.py':(b'LOCAL_ACTIVE=False',),
      'source/'+P+'owner_entrypoint.py':(b'ENTRY_ACTIVE=False',),
      'source/'+P+'prepare_image.py':(b'BUILD_ACTIVE=False',),
      'source/'+P+'stock64/stock64_local_owner.py':(b'\nLOCAL_ACTIVE=False\n',b'\nSTOCK_LOCAL_ACTIVE=False\n',b'\nSTOCK_HABITABLE_ROUTE_BOUND=False\n',b'\nTARGET_TRIAL_OWNER_ACTIVE=False\n'),
      'source/'+P+'stock64/prepare_stock64_image.py':(b'BUILD_ACTIVE=False',),
      'source/'+P+'stock64/stock64_owner_entrypoint.py':(b'ENTRY_ACTIVE=False',),
      'source/lab/playable/unified/native/player/stock64/stock_build64.py':(b'STOCK_BUILD_ARMED=False',b'STOCK_APPROVED_EXPORT=None',b'HABITABLE_EXPORT=None',b'CORRECTED_GROUND_EXPORT=None',b'JOINT_SOURCE_REVIEWED=False',b'TARGET_TRIAL_BUILD_ARMED=False'),
      'source/lab/playable/unified/native/player/stock64/UnifiedPlayerHost.java':(b'private static final boolean ACTIVATION=false;',),
      'source/lab/playable/unified/native/player/stock64/StockPlayerAccess.java':(b'STOCK_ROUTES_ACTIVE=false;',b'HABITABLE_ROUTE_BOUND=false;',b'TARGET_TRIAL_ACTIVE=false;'),
      'source/lab/playable/unified/native/player/stock64/GroundControlAdapter.java':(b'GROUND_CONTROLS_ACTIVE=false;',b'NATIVE_HOOK_PROVEN=false;',b'MENU_PROVEN=false;',b'MOTION_AND_EXIT_PROVEN=false;',b'TARGET_TRIAL_ACTIVE=false;'),
      'source/lab/playable/unified/native/player/stock/TrainInteractionGate.java':(b'TRAIN_PACKET_GATE_ACTIVE=false;',),
      'source/lab/playable/unified/native/player/stock/stock_build.py':(b'STOCK_BUILD_ARMED=False',),
      'source/lab/playable/unified/native/player/stock/UnifiedPlayerHost.java':(b'private static final boolean ACTIVATION=false;',),
      'source/lab/playable/unified/native/player/stock/StockPlayerAccess.java':(b'private static final boolean STOCK_ROUTES_ACTIVE=false;',),
      'source/lab/playable/unified/native/player/smoke_build.py':(b'ARMED=False',b'APPROVED_EXPORT=None',b'APPROVED_IMAGE=None'),
      'source/lab/playable/unified/native/player/bridge_waiting.py':(b'BRIDGE_ARMED=False',b'APPROVED_EGRESS_SCOPE=None'),
      'source/lab/playable/unified/native/player/UnifiedPlayerHost.java':(b'private static final boolean ACTIVATION=false;',),
      'source/lab/playable/unified/native/player/UnifiedPlayerStations.java':(b'private static final boolean ACTIVATION=false;',),
    }.items():
        need(all(data[n].count(m)==1 for m in markers),'activation_state')
    need(not any(b'ACTIVATION=true;' in data[n] or b'STOCK_ROUTES_ACTIVE=true;' in data[n] for n in (
         'source/lab/playable/unified/native/player/UnifiedPlayerHost.java','source/lab/playable/unified/native/player/UnifiedPlayerStations.java',
         'source/lab/playable/unified/native/player/stock/UnifiedPlayerHost.java','source/lab/playable/unified/native/player/stock/StockPlayerAccess.java')),'activation_state')

def staged_checks(data):
    """Call exact packaged module closure in disposable scratch, no runtime/network."""
    with tempfile.TemporaryDirectory(prefix='tlc-native-package-') as td:
        root=Path(td).resolve()
        for n,b in data.items():
            dest=root/safe_name(n);dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:f.write(b)
        script=r'''
import hashlib,sys,tempfile,json
from pathlib import Path
root=Path.cwd();sys.path.insert(0,str(root/'source/lab/playable/unified/native/player'))
import smoke_build as s
expected=json.loads(sys.argv[1]);proof=(root/'proof.json').read_bytes()
with tempfile.TemporaryDirectory() as td:
 from seed_import_ground64 import extract_seed
 _,p=extract_seed(root/'seed.tar.gz',proof,Path(td).resolve()/'world',expected)
 assert p['stations']==11 and p['world_files']==160 and p['marker_files']==9 and p['canonical_cold'] is True
assert len(s.sources(False))==7 and len(s.ROSTER)==17
sys.path.insert(0,str(root/'source/lab/playable/unified/native/player/stock64'))
import stock_build64 as sb,stock64_access_roster as sr
assert not sb.STOCK_BUILD_ARMED and len(sb.sources(False))==24 and len(sb.ROSTER)==52
fixture_world='12345678-1234-4234-8234-123456789abc'
roster=sr.from_approved_archive(root/'seed.tar.gz',proof,expected,fixture_world)
assert roster==sr.from_approved_archive(root/'seed.tar.gz',proof,expected,fixture_world) and roster.startswith(b'TLC_STOCK_ACCESS_')
sys.path.insert(0,str(root/'source/lab/playable/unified/client'))
import client_candidate as c
server,_=c.profile();sodium={'path':'mods/'+c.FILENAME,'fileSize':c.PUBLISHED_SIZE,'hashes':c.PUBLISHED_HASHES,'env':{'client':'required','server':'unsupported'},'downloads':[c.URL]}
index=c.lock(server,sodium)
index.update(name='TLC — Laboratoire unifié (préqualification)',versionId='tlc-unified-player-0.1.0',summary='10 stations natives; client à qualifier')
raw=c.pack_bytes(index)
assert len(index['files'])==10 and index['dependencies']=={'minecraft':'1.21.1','neoforge':'21.1.268'}
assert hashlib.sha256(raw).hexdigest()==sys.argv[2]
(root/'profile-generated.mrpack').write_bytes(raw)
sys.path.insert(0,str(root/'source/lab/playable/unified/player'))
import local_owner,owner_entrypoint,prepare_image
sys.path.insert(0,str(root/'source/lab/playable/unified/player/stock64'))
import stock64_local_owner as stock_local_owner,stock64_owner_entrypoint as stock_owner_entrypoint,prepare_stock64_image as prepare_stock_image
assert not local_owner.LOCAL_ACTIVE and not owner_entrypoint.ENTRY_ACTIVE and not prepare_image.BUILD_ACTIVE
assert not stock_local_owner.LOCAL_ACTIVE and not stock_local_owner.STOCK_LOCAL_ACTIVE and not stock_owner_entrypoint.ENTRY_ACTIVE and not prepare_stock_image.BUILD_ACTIVE
print('TLC_STOCK_PACKAGE_IMPORT_OK stations=11 players=0 release=0 client_index=10 classes=52')
'''
        proc=subprocess.run([sys.executable,'-I','-B','-c',script,json.dumps(EXPECTED),PROFILE_SHA],
          cwd=root,env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'LANG':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'},
          stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
        if proc.returncode!=0:raise Refused('staged_import')
        need(proc.stdout.strip()==b'TLC_STOCK_PACKAGE_IMPORT_OK stations=11 players=0 release=0 client_index=10 classes=52','staged_output')
        return (root/'profile-generated.mrpack').read_bytes()

def arm_trial_sources(data):
    # Not a CLI/environment switch. An exact reviewed source lot and explicit
    # parent source authorization are required; never changes production proof flags.
    need(TRIAL_PACKAGE_ARMED and type(SOURCE_COMMIT) is str and SOURCE_COMMIT==STOCK_SOURCE_COMMIT,'trial_release_hold')
    ref=TARGET_TRIAL_WAITING_REFERENCE
    need(type(ref) is dict and ref['source']==SOURCE_COMMIT and ref['run']=='51614298720' and ref['job']=='159534028950'
        and ref['classes']==52 and ref['mixins']==3 and ref['target_stocks']==2 and ref['landing_points']==6
        and ref['waiting'] is True and ref['clean_stop'] is True and ref['network_removed'] is True
        and ref['players']==0 and ref['ready'] is False and ref['route_tested'] is False and ref['controls_tested'] is False
        and ref['journal']==0 and ref['release'] is False,'trial_waiting_receipt')
    n='source/lab/playable/unified/native/player/'
    o='source/'+P+'stock64/'
    proof=repr(EXPECTED).encode('ascii')
    patches={
      n+'smoke_build.py':[(b'ARMED=False',b'ARMED=True')],
      n+'stock64/stock_build64.py':[(b'STOCK_BUILD_ARMED=False',b'STOCK_BUILD_ARMED=True'),
        (b'STOCK_APPROVED_EXPORT=None',b'STOCK_APPROVED_EXPORT='+proof),
        (b'HABITABLE_EXPORT=None',b'HABITABLE_EXPORT='+proof),(b'CORRECTED_GROUND_EXPORT=None',b'CORRECTED_GROUND_EXPORT='+proof),
        (b'JOINT_SOURCE_REVIEWED=False',b'JOINT_SOURCE_REVIEWED=True'),(b'TARGET_TRIAL_BUILD_ARMED=False',b'TARGET_TRIAL_BUILD_ARMED=True')],
      o+'stock64_local_owner.py':[(b'\nLOCAL_ACTIVE=False\n',b'\nLOCAL_ACTIVE=True\n'),
        (b'\nSTOCK_LOCAL_ACTIVE=False\n',b'\nSTOCK_LOCAL_ACTIVE=True\n'),(b'TARGET_TRIAL_OWNER_ACTIVE=False',b'TARGET_TRIAL_OWNER_ACTIVE=True')],
      o+'prepare_stock64_image.py':[(b'BUILD_ACTIVE=False',b'BUILD_ACTIVE=True')],
      o+'stock64_owner_entrypoint.py':[(b'ENTRY_ACTIVE=False',b'ENTRY_ACTIVE=True')],
    }
    for path,changes in patches.items():
        raw=data[path]
        for old,new in changes:raw=replace_once(raw,old,new)
        data[path]=raw
    # No proof relabelling or broad owner activation. Java trial/route flags
    # remain source-locked; the exact compiler applies explicit private trial.
    for path,markers in {
      n+'stock64/GroundControlAdapter.java':(b'GROUND_CONTROLS_ACTIVE=false;',b'NATIVE_HOOK_PROVEN=false;',b'MENU_PROVEN=false;',b'MOTION_AND_EXIT_PROVEN=false;',b'TARGET_TRIAL_ACTIVE=false;'),
      n+'stock64/StockPlayerAccess.java':(b'HABITABLE_ROUTE_BOUND=false;',b'STOCK_ROUTES_ACTIVE=false;',b'TARGET_TRIAL_ACTIVE=false;'),
      n+'stock/TrainInteractionGate.java':(b'TRAIN_PACKET_GATE_ACTIVE=false;',),
      o+'stock64_local_owner.py':(b'STOCK_HABITABLE_ROUTE_BOUND=False',),
      'source/'+P+'local_owner.py':(b'\nLOCAL_ACTIVE=False\n',),
      'source/'+P+'stock_local_owner.py':(b'\nLOCAL_ACTIVE=False\n',),
      'source/'+P+'owner_entrypoint.py':(b'ENTRY_ACTIVE=False',),
      'source/'+P+'stock_owner_entrypoint.py':(b'ENTRY_ACTIVE=False',),
      n+'bridge_waiting.py':(b'BRIDGE_ARMED=False',b'APPROVED_EGRESS_SCOPE=None'),
      n+'smoke_build.py':(b'APPROVED_IMAGE=None',b'APPROVED_EXPORT=None'),
    }.items():need(all(data[path].count(m)==1 for m in markers),'trial_proof_lock')
    return data

def make_data(source,foundation,seed):
    data=content(source)
    foundation_raw=read_file(foundation,'Dockerfile.native')
    data['Dockerfile.native']=stock_dockerfile(foundation_raw)
    data['foundation-lock.json']=read_file(foundation,'foundation-lock.json')
    need(sha(foundation_raw)==FOUNDATION_SHA and sha(data['foundation-lock.json'])==FOUNDATION_LOCK_SHA,'foundation_pin')
    qualification=json.loads(data['foundation-lock.json'])['foundation_prefix_qualification']
    need(qualification['prefix_sha256']==FOUNDATION_PREFIX_SHA and str(qualification['run'])==FOUNDATION_WAITING_RUN
      and qualification['source_commit']==FOUNDATION_WAITING_SOURCE and str(qualification['job'])==FOUNDATION_WAITING_JOB
      and qualification['install']=='dpkg_exact_ok' and qualification['hosted_waiting_only'] is True
      and qualification['local_owner_tail_qualified'] is False,'foundation_qualification')
    data['seed.tar.gz']=read_file(seed,'seed.tar.gz')
    data['proof.json']=read_file(seed,'proof.json',1<<20)
    need(sha(data['seed.tar.gz'])==SEED_SHA and sha(data['proof.json'])==EXPECTED['proof_sha256'],'seed_pin')
    assert_locked(data)
    data['TLC-Lab-Unifie.mrpack']=staged_checks(data)
    need(sha(data['TLC-Lab-Unifie.mrpack'])==PROFILE_SHA,'profile_pin')
    if TRIAL_PACKAGE_ARMED:arm_trial_sources(data)
    inventory={n:sha(b) for n,b in data.items() if n.startswith('source/') or n in ('Dockerfile.native','Transport.ps1')}
    data['native-source-pins.sha256']=''.join(f'{inventory[n]}  {n}\n' for n in sorted(inventory)).encode('ascii')
    lock={'schema':1,'package_state':'bounded_player_trial' if TRIAL_PACKAGE_ARMED else 'locked_prequalification','release_active':bool(TRIAL_PACKAGE_ARMED),'player_release':False,
      'trial_authorized':bool(TRIAL_PACKAGE_ARMED),'trial_scope':['ground64','habitable_train'],'empty_waiting_reference':EMPTY_WAITING_REFERENCE,'target_trial_waiting_reference':TARGET_TRIAL_WAITING_REFERENCE,
      'source_commit':SOURCE_COMMIT,'stock_source_commit':STOCK_SOURCE_COMMIT,'package_variant':VARIANT,'native_host_classes':52,
      'owner_volume':VOLUME,'owner_label':LABEL,'stock_route_proof_source':ROUTE_PROOF_SOURCE,'stock_route_proof_run':ROUTE_PROOF_RUN,'seed_sha256':SEED_SHA,'proof_sha256':EXPECTED['proof_sha256'],
      'export_schema':5,'export_commit':EXPECTED['source_commit'],'export_run':EXPECTED['source_run'],'stations_stocked':11,
      'profile_sha256':PROFILE_SHA,'transport_sha256':sha(data['Transport.ps1']),'source_manifest_sha256':sha(data['native-source-pins.sha256']),
      'foundation_lock_sha256':FOUNDATION_LOCK_SHA,'foundation_source_sha256':FOUNDATION_SHA,'foundation_prefix_sha256':FOUNDATION_PREFIX_SHA,
      'foundation_waiting_run':FOUNDATION_WAITING_RUN,'foundation_waiting_source':FOUNDATION_WAITING_SOURCE,'foundation_waiting_job':FOUNDATION_WAITING_JOB,
      'foundation_prefix_runtime_pass':True,'stock_owner_waiting_runtime_pass':TARGET_TRIAL_WAITING_REFERENCE is not None,'stock_dockerfile_sha256':sha(data['Dockerfile.native']),
      'windows_source_sha256':{n:pins()[P+n] for n in TOP},'windows_variant_sha256':{n:sha(data[n]) for n in TOP},
      'client_menu_runtime_pass':True,'client_auth_handshake':False,'player_routes_qualified':False}
    # Launcher pin refers to the canonical release-lock; top launchers are
    # not part of the inner source manifest to avoid circular hashes.
    if TRIAL_PACKAGE_ARMED:
        lock['windows_variant_sha256']={n:sha(data[n]) for n in TOP}
        lock['windows_variant_hash_stage']='before_static_lock_binding'
    data['release-lock.json']=canonical(lock)
    if TRIAL_PACKAGE_ARMED:
        data['Demarrer.ps1']=replace_once(replace_once(data['Demarrer.ps1'],b'$LocalEnabled=$false',b'$LocalEnabled=$true'),
            b"$ApprovedReleaseSha=''",("$ApprovedReleaseSha='"+sha(data['release-lock.json'])+"'").encode('ascii'))
        data['Arreter.ps1']=replace_once(data['Arreter.ps1'],b'$LocalEnabled=$false',b'$LocalEnabled=$true')
    data['README_FR.md']=(HERE/('PACKAGE-GROUND64-TRAIN-TRIAL.md' if TRIAL_PACKAGE_ARMED else 'PACKAGE-GROUND64-TRAIN-LOCKED.md')).read_bytes()
    data['SHA256SUMS.txt']=''.join(f'{sha(data[n])}  {n}\n' for n in sorted(data)).encode('ascii')
    # No extra player packs, JAR binaries, arbitrary worlds, credentials or logs.
    need(sorted(n for n in data if n.endswith('.mrpack'))==['TLC-Lab-Unifie.mrpack'] and
         not any(n.endswith(('.jar','.deb','.class','.log','.pswd')) for n in data),'package_scope')
    return data
def zip_bytes(data):
    buf=io.BytesIO()
    with ZipFile(buf,'w',compression=ZIP_DEFLATED,compresslevel=9,allowZip64=False) as z:
        for n in sorted(data):
            info=ZipInfo(safe_name(n),(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,data[n],compress_type=ZIP_DEFLATED,compresslevel=9)
    raw=buf.getvalue()
    with ZipFile(io.BytesIO(raw)) as z:
        need(z.testzip() is None and z.namelist()==sorted(data) and all(z.read(n)==data[n] for n in data),'zip_verify')
    return raw
def build_twice(source,foundation,seed,out):
    need(out.is_absolute() and out.resolve()==out and not out.exists(),'output_scope')
    first=zip_bytes(make_data(source,foundation,seed));second=zip_bytes(make_data(source,foundation,seed))
    need(first==second,'determinism')
    with out.open('xb') as f:f.write(first);f.flush();os.fsync(f.fileno())
    return {'bytes':len(first),'sha256':sha(first),'deterministic':True,'package_variant':VARIANT,'stations_stocked':11,'native_host_classes':52,'player_release':False,'activation':bool(TRIAL_PACKAGE_ARMED)}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('source','foundation','seed','out'):parser.add_argument('--'+n,required=True,type=Path)
    a=parser.parse_args();print(json.dumps(build_twice(a.source.resolve(),a.foundation.resolve(),a.seed.resolve(),a.out.resolve()),sort_keys=True))
if __name__=='__main__':main()

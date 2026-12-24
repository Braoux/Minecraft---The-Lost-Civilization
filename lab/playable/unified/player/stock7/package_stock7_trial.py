#!/usr/bin/env python3
"""Source-only stock7 Windows/Prism candidate. No package until exact owner
source, independent native WAITING receipt, and explicit source review.
The CLI has no activation switch. No game, Docker, credentials or network.
"""
import argparse,hashlib,io,json,os,re,stat,subprocess,sys,tempfile
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
HERE=Path(__file__).resolve().parent
P='lab/playable/unified/player/'
BASE_SOURCE_COMMIT='294eb1a1d039b47c31db23c11a0207de7af1d3d3'
BASE_PINS_SHA='7370089844d404fa8946db4b71f31e04bb7b6bddcb5d01bfd6a487d4685d37c8'
LAUNCHER_PINS_SHA='c0d553073a284192893572d518b4b17446f4b81fd8797ac639a4f5bf31c86896'
# Exact new owner commit/bytes must be filled only after review. No caller,
# env or CLI can substitute arbitrary source, proof or activation.
OWNER_SOURCE_COMMIT=None
OWNER_PINS={}
TRIAL_WAITING_REFERENCE=None
TRIAL_PACKAGE_ARMED=False
OWNER_FILES=frozenset(P+'stock7/'+n for n in ('owner_inputs.py','prepare_stock7_image.py','stock7_local_owner.py','stock7_owner_entrypoint.py','transport_authority.py'))
# Exactly these three source-level gates in the future reviewed owner.
# Old schema5 / lineage READY / protocol ACTIVATION remain unchanged.
OWNER_ACTIVATION={
 P+'stock7/prepare_stock7_image.py':((b'BUILD_ACTIVE=False',b'BUILD_ACTIVE=True'),),
 P+'stock7/stock7_local_owner.py':((b'LOCAL_ACTIVE=False',b'LOCAL_ACTIVE=True'),),
 P+'stock7/stock7_owner_entrypoint.py':((b'ENTRY_ACTIVE=False',b'ENTRY_ACTIVE=True'),),
}
ARCHIVE='1a4441b829f01c83ad462e28cee79f9c6c099c469135987da11a692d2f33fadc'
PROOF='225ed7643c817be477456ef92ea7fa57cd4988db61ddccccf6f852789b9f59d7'
PROVENANCE='bcebb34536b87d88159e11a99dd051baf35d4f32086453711a2cfae7a3317790'
SOURCE='334fc3523895b5a06ed5251ef7981da45bcd74f9'
PROFILE='f8f32961ace5525997aa931095831e7581b008888a5b0506b0ebd58de51df7cd'
HOST='5328abddbd38714f805220d930e32ac281a7aed8b1ef8a5ed6c87121d23920d6'
BUILD_RECEIPT='3b2f14d9f3c888709e820609c87edd842511899c3f127259ae8fb5fff2a329a5'
FOUNDATION_SHA='02bc87ec27872aeebd7a1f63e9ee01d30e79fed396b9136db0e6b71de9d9d47b'
FOUNDATION_LOCK_SHA='af519a87183317e5c61078e1effd553ed0c5d9452a4ebf5bfffaf64e034f2716'
FOUNDATION_PREFIX_SHA='316b9dbe7cb7e816812b0822158a444d83b66c97029775db7bc03e55e34a5033'
RELAY='lab/playable/unified/native/player/transport/relay.py'
RELAY_ALIAS=P+'transport/relay.py'
TRANSPORT_PROBE=P+'stock7/transport_closed.py'
VOLUME=IMAGE_NAME='tlc-unified-stock7-target-trial'
LABEL=VOLUME+'-v1'
TOP=('DEMARRER.bat','ARRETER.bat','Demarrer.ps1','Arreter.ps1','Transport.ps1','Dockerfile.native','.dockerignore')
LAUNCHER_NAMES=frozenset(TOP)|{'transport_closed.py','PACKAGE-STOCK7-TRIAL.md'}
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
    st=p.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=limit,'file')
    with p.open('rb') as f:raw=f.read(limit+1)
    need(len(raw)==st.st_size,'size');return raw
def pin_manifest(name,expected,count):
    raw=read_file(HERE,name,1<<20);need(sha(raw)==expected,'pin_manifest')
    result={}
    for line in raw.decode('ascii').splitlines():
        m=re.fullmatch(r'([a-f0-9]{64})  (\S+)',line);need(m is not None,'source_pin')
        n=safe_name(m[2]);need(n not in result,'duplicate_pin');result[n]=m[1]
    need(len(result)==count,'pin_roster');return result
def base_pins():return pin_manifest('stock7-package-base-pins.sha256',BASE_PINS_SHA,161)
def launcher_pins():
    pins=pin_manifest('launcher-pins.sha256',LAUNCHER_PINS_SHA,len(LAUNCHER_NAMES));need(set(pins)==LAUNCHER_NAMES,'launcher_pins');return pins
def base_content(base):
    data={}
    for n,h in base_pins().items():
        raw=read_file(base,n);need(sha(raw)==h,'base_source_pin');data['source/'+n]=raw
    need('source/'+RELAY in data and 'source/'+RELAY_ALIAS not in data,'relay_alias')
    data['source/'+RELAY_ALIAS]=data['source/'+RELAY]
    return data
def launch_content(base):
    data={}
    for n,h in launcher_pins().items():
        raw=read_file(HERE,n);need(sha(raw)==h,'launcher_pin');data[n if n in TOP else ('source/'+TRANSPORT_PROBE if n=='transport_closed.py' else 'README_FR.md')]=raw
    need(data['Demarrer.ps1'].count(b'$LocalEnabled=$false')==1 and data['Demarrer.ps1'].count(b"$ApprovedReleaseSha=''")==1 and data['Arreter.ps1'].count(b'$LocalEnabled=$false')==1 and data['Transport.ps1'].count(b'$TransportEnabled=$false')==1,'launcher_locked')
    foundation=read_file(base,P+'foundation/Dockerfile.native')
    need(sha(foundation)==FOUNDATION_SHA,'foundation_pin')
    prefix,sep,_=data['Dockerfile.native'].partition(b'COPY --chown=10000:10000 source')
    need(sep and sha(prefix)==FOUNDATION_PREFIX_SHA and prefix==foundation.partition(sep)[0],'foundation_prefix')
    data['foundation-lock.json']=read_file(base,P+'foundation/foundation-lock.json')
    need(sha(data['foundation-lock.json'])==FOUNDATION_LOCK_SHA,'foundation_lock')
    return data
def material_inputs(seed,build):
    data={}
    for root,name,pin,limit in ((seed,'seed.tar.gz',ARCHIVE,8<<20),(seed,'proof.json',PROOF,16384),
        (seed,'provenance.json',PROVENANCE,65536),(build,'tlc-unified-player-host.jar',HOST,8<<20),(build,'build-receipt.json',BUILD_RECEIPT,65536)):
        raw=read_file(root,name,limit);need(sha(raw)==pin,'material_pin');data[name]=raw
    return data
def stage_probe(data):
    """Actual exact strict importer, first-party JAR receipt and profile check
    in isolated scratch. Does not create ZIP or start Java/Docker/network.
    """
    with tempfile.TemporaryDirectory(prefix='tlc-stock7-package-import-') as td:
        root=Path(td).resolve()
        for n,b in data.items():
            dest=root/safe_name(n);dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:f.write(b)
        script=r'''
import hashlib,sys,uuid
from pathlib import Path
root=Path.cwd()
sys.path.insert(0,str(root/'source/lab/playable/unified/native/player/stock7'))
import stock7_access_roster as a,stock7_lineage as l,stage_private_owner as stage
raw=a.from_approved_archive(root/'seed.tar.gz',root/'proof.json',root/'provenance.json',str(uuid.uuid4()))
assert len(raw.splitlines())==11 and len(raw)<=2048 and not l.READY
host,receipt=stage.exact_build(root)
assert receipt['classes']==52 and receipt['fixture']==l.candidate() and not receipt['runtime_started'] and not receipt['player_release']
ownerroot=root/'source/lab/playable/unified/player/stock7'
if (ownerroot/'owner_inputs.py').exists():
    sys.path.insert(0,str(ownerroot))
    import owner_inputs,prepare_stock7_image,stock7_local_owner,stock7_owner_entrypoint,transport_authority
    import owner_protocol
    assert not l.READY and not owner_protocol.ACTIVATION
    assert stock7_local_owner.STOP_TOKEN==b'TLC_OWNER_STOP\n'
    assert prepare_stock7_image.BUILD_ACTIVE==stock7_local_owner.LOCAL_ACTIVE==stock7_owner_entrypoint.ENTRY_ACTIVE
sys.path.insert(0,str(root/'source/lab/playable/unified/client'))
import client_candidate as c
server,_=c.profile();sodium={'path':'mods/'+c.FILENAME,'fileSize':c.PUBLISHED_SIZE,'hashes':c.PUBLISHED_HASHES,'env':{'client':'required','server':'unsupported'},'downloads':[c.URL]}
index=c.lock(server,sodium)
index.update(name='TLC — Laboratoire unifié (préqualification)',versionId='tlc-unified-player-0.1.0',summary='10 stations natives; client à qualifier')
profile=c.pack_bytes(index)
assert len(index['files'])==10 and index['dependencies']=={'minecraft':'1.21.1','neoforge':'21.1.268'}
assert hashlib.sha256(profile).hexdigest()==sys.argv[1]
(root/'profile-generated.mrpack').write_bytes(profile)
print('TLC_STOCK7_PACKAGE_IMPORT_PASS stocks=12 bodies=4 classes=52 actors=0 runtime=0 release=0')
'''
        proc=subprocess.run([sys.executable,'-I','-B','-c',script,PROFILE],cwd=root,
          env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'LANG':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'},stdin=subprocess.DEVNULL,
          stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
        need(proc.returncode==0 and proc.stdout.strip()==b'TLC_STOCK7_PACKAGE_IMPORT_PASS stocks=12 bodies=4 classes=52 actors=0 runtime=0 release=0','staged_import')
        return (root/'profile-generated.mrpack').read_bytes()
def replace_once(raw,old,new):
    need(raw.count(old)==1,'activation_substitution');return raw.replace(old,new,1)
def approval():
    need(TRIAL_PACKAGE_ARMED and type(OWNER_SOURCE_COMMIT) is str and re.fullmatch(r'[a-f0-9]{40}',OWNER_SOURCE_COMMIT)
         and set(OWNER_PINS)==OWNER_FILES and all(re.fullmatch(r'[a-f0-9]{64}',v) for v in OWNER_PINS.values())
         and set(OWNER_ACTIVATION)==OWNER_FILES-{P+'stock7/owner_inputs.py',P+'stock7/transport_authority.py'},'trial_package_hold')
    r=TRIAL_WAITING_REFERENCE
    # Must represent observed new owner, never old schema5 or closed-only probe.
    need(type(r) is dict and r.get('owner_source_commit')==OWNER_SOURCE_COMMIT and r.get('archive_sha256')==ARCHIVE
         and r.get('host_jar_sha256')==HOST and r.get('schema')==7 and r.get('waiting') is True
         and r.get('stock_fixtures')==12 and r.get('sable_bodies')==4 and r.get('target_stocks')==2
         and r.get('landing_points')==6 and r.get('mixins')==3 and r.get('actors')==0
         and r.get('auth_effective') is True and r.get('whitelist_empty') is True and r.get('public_ports')==0
         and r.get('ready') is False and r.get('player_release') is False and r.get('clean_stop') is True,'owner_waiting_hold')
def owner_content(owner):
    approval();data={}
    for n,h in OWNER_PINS.items():
        raw=read_file(owner,n);need(sha(raw)==h,'owner_source_pin')
        for old,new in OWNER_ACTIVATION.get(n,()):raw=replace_once(raw,old,new)
        data['source/'+n]=raw
    return data
def make_data(base,owner,seed,build):
    approval() # No output, imports or reads before exact reviewed gate.
    data=base_content(base);data.update(launch_content(base));data.update(material_inputs(seed,build))
    data.update(owner_content(owner))
    for n,marker in (('native/player/stock7/stock7_lineage.py',b'READY=False'),('native/player/stock7/owner_protocol.py',b'ACTIVATION=False'),
      ('native/player/smoke_build.py',b'ARMED=False'),('player/stock64/stock64_owner_entrypoint.py',b'ENTRY_ACTIVE=False'),
      ('player/owner_entrypoint.py',b'ENTRY_ACTIVE=False')):
        need(data['source/lab/playable/unified/'+n].count(marker)==1,'historical_lock')
    data['TLC-Lab-Unifie.mrpack']=stage_probe(data);need(sha(data['TLC-Lab-Unifie.mrpack'])==PROFILE,'profile_pin')
    data['Transport.ps1']=replace_once(data['Transport.ps1'],b'$TransportEnabled=$false',b'$TransportEnabled=$true')
    inventory={n:sha(b) for n,b in data.items() if n.startswith('source/') or n in ('Dockerfile.native','Transport.ps1')}
    data['native-source-pins.sha256']=''.join(f'{inventory[n]}  {n}\n' for n in sorted(inventory)).encode('ascii')
    lock={'schema':1,'package_state':'bounded_player_trial','package_variant':'stock7_target_trial_candidate',
      'release_active':True,'trial_authorized':True,'player_release':False,'client_auth_handshake':False,'player_routes_qualified':False,
      'trial_scope':['ground64','habitable_train'],'crew_airship_route':False,'source_commit':BASE_SOURCE_COMMIT,
      'owner_source_commit':OWNER_SOURCE_COMMIT,'owner_waiting_reference':TRIAL_WAITING_REFERENCE,
      'export_schema':7,'export_commit':SOURCE,'seed_sha256':ARCHIVE,'proof_sha256':PROOF,'provenance_sha256':PROVENANCE,
      'stations_stocked':12,'sable_bodies':4,'native_host_classes':52,'host_jar_sha256':HOST,'build_receipt_sha256':BUILD_RECEIPT,
      'owner_volume':VOLUME,'owner_label':LABEL,'image_name':IMAGE_NAME,'host_port':25579,'profile_sha256':PROFILE,'egress_destination_allowlist':False,'windows_runtime_qualified':False,
      'transport_sha256':sha(data['Transport.ps1']),'source_manifest_sha256':sha(data['native-source-pins.sha256']),
      'dockerignore_sha256':sha(data['.dockerignore']),'foundation_lock_sha256':FOUNDATION_LOCK_SHA,'foundation_prefix_sha256':FOUNDATION_PREFIX_SHA}
    data['release-lock.json']=canonical(lock)
    data['Demarrer.ps1']=replace_once(replace_once(data['Demarrer.ps1'],b'$LocalEnabled=$false',b'$LocalEnabled=$true'),
      b"$ApprovedReleaseSha=''",("$ApprovedReleaseSha='"+sha(data['release-lock.json'])+"'").encode('ascii'))
    data['Arreter.ps1']=replace_once(data['Arreter.ps1'],b'$LocalEnabled=$false',b'$LocalEnabled=$true')
    data['SHA256SUMS.txt']=''.join(f'{sha(data[n])}  {n}\n' for n in sorted(data)).encode('ascii')
    need([n for n in sorted(data) if n.endswith('.jar')]==['tlc-unified-player-host.jar'] and
         [n for n in sorted(data) if n.endswith('.mrpack')]==['TLC-Lab-Unifie.mrpack'] and
         not any(n.endswith(('.deb','.class','.log','.pswd')) for n in data),'package_scope')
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
def build_twice(base,owner,seed,build,out):
    approval()
    need(out.is_absolute() and out.resolve()==out and not out.exists(),'output_scope')
    first=zip_bytes(make_data(base,owner,seed,build));second=zip_bytes(make_data(base,owner,seed,build));need(first==second,'determinism')
    with os.fdopen(os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600),'wb') as f:f.write(first);f.flush();os.fsync(f.fileno())
    return {'bytes':len(first),'sha256':sha(first),'deterministic':True,'stations_stocked':12,'player_release':False,'experimental_trial':True}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('base','owner','seed','build','out'):parser.add_argument('--'+n,required=True,type=Path)
    a=parser.parse_args();print(json.dumps(build_twice(a.base.resolve(),a.owner.resolve(),a.seed.resolve(),a.build.resolve(),a.out.resolve()),sort_keys=True))
if __name__=='__main__':main()

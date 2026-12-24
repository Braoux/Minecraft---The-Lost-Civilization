#!/usr/bin/env python3
"""Deterministic, LOCKED source + exact closed seed/profile package (#546).
No game, Docker, external network, release arming or delivery in this builder.
"""
import argparse,hashlib,io,json,os,re,stat,subprocess,sys,tempfile
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
SOURCE_COMMIT='3354a9df7cb99f71752afe5b4fe55fac19081915'
SOURCE_PINS_SHA256='a07e96529123b91a6a7ad2535a5b5798cc3588dae250c8fa808ab0ec5fb8dc83'
EXPECTED={'proof_sha256':'fec66ca3fe6e191ee49f213d75000f3a641cc55c718c63d16b73757c11af2874',
 'source_commit':'39486b5b430f4d4c7040d765a7ebbf06e33bbbc6','source_run':'51585870517','schema':2,'stations':11}
SEED_SHA='a7a662f892f9d5c3ebf20e90b12e9d07afbbdeba0207efd7fd6226a1fb9663a8'
PROFILE_SHA='f8f32961ace5525997aa931095831e7581b008888a5b0506b0ebd58de51df7cd'
FOUNDATION_SHA='c2df5ed1d06495cfbf8b7c73ecda1a1d32d604130c7e57a6ffd416c2f565902f'
FOUNDATION_LOCK_SHA='d44896186d54f11a1fe68f6e0b6129096ac29319e053a009de7bbf5ce911370b'
TRANSPORT='lab/playable/unified/native/player/transport/Transport.ps1'
RELAY='lab/playable/unified/native/player/transport/relay.py'
RELAY_ALIAS='lab/playable/unified/player/transport/relay.py'
P='lab/playable/unified/player/'
TOP=('DEMARRER.bat','ARRETER.bat','Demarrer.ps1','Arreter.ps1')
PIN_FILE=HERE/'native-package-pins.sha256'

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
    # The reviewed source commit and its exact 59-file pin set advance
    # together. A repinned manifest alone must never relabel newer bytes
    # with the previous source_commit.
    need(PIN_FILE.resolve()==PIN_FILE and PIN_FILE.is_file() and not PIN_FILE.is_symlink() and PIN_FILE.stat().st_nlink==1,'source_pin_manifest')
    raw=PIN_FILE.read_bytes();need(sha(raw)==SOURCE_PINS_SHA256,'source_pin_manifest')
    result={}
    for line in raw.decode('ascii').splitlines():
        m=re.fullmatch(r'([a-f0-9]{64})  (\S+)',line);need(m is not None,'source_pin')
        n=safe_name(m[2]);need(n not in result,'duplicate_pin');result[n]=m[1]
    need(len(result)==59 and all(P+n in result for n in TOP) and TRANSPORT in result and RELAY in result,'pin_roster')
    return result
def content(source):
    data={}
    for n,h in pins().items():
        raw=read_file(source,n);need(sha(raw)==h,'source_pin')
        if n in {P+x for x in TOP}:data[n[len(P):]]=raw
        else:data['source/'+n]=raw
    data['source/'+RELAY_ALIAS]=data['source/'+RELAY]
    data['Transport.ps1']=data['source/'+TRANSPORT]
    need(data['source/'+RELAY_ALIAS]==data['source/'+RELAY] and data['Transport.ps1']==data['source/'+TRANSPORT],'alias')
    return data
def assert_locked(data):
    for n,markers in {
      'Demarrer.ps1':(b'$LocalEnabled=$false',b"$ApprovedReleaseSha=''"),
      'Arreter.ps1':(b'$LocalEnabled=$false',),
      'source/'+P+'local_owner.py':(b'LOCAL_ACTIVE=False',),
      'source/'+P+'owner_entrypoint.py':(b'ENTRY_ACTIVE=False',),
      'source/'+P+'prepare_image.py':(b'BUILD_ACTIVE=False',),
      'source/lab/playable/unified/native/player/smoke_build.py':(b'ARMED=False',b'APPROVED_EXPORT=None',b'APPROVED_IMAGE=None'),
      'source/lab/playable/unified/native/player/bridge_waiting.py':(b'BRIDGE_ARMED=False',b'APPROVED_EGRESS_SCOPE=None'),
      'source/lab/playable/unified/native/player/UnifiedPlayerHost.java':(b'private static final boolean ACTIVATION=false;',),
      'source/lab/playable/unified/native/player/UnifiedPlayerStations.java':(b'private static final boolean ACTIVATION=false;',),
    }.items():
        need(all(data[n].count(m)==1 for m in markers),'activation_state')
    need(b'ACTIVATION=true;' not in data['source/lab/playable/unified/native/player/UnifiedPlayerHost.java'] and
         b'ACTIVATION=true;' not in data['source/lab/playable/unified/native/player/UnifiedPlayerStations.java'],'activation_state')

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
 _,p=s.extract_seed(root/'seed.tar.gz',proof,Path(td).resolve()/'world',expected)
 assert p['stations']==11 and p['world_files']==156 and p['marker_files']==9 and p['canonical_cold'] is True
assert len(s.sources(False))==7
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
assert not local_owner.LOCAL_ACTIVE and not owner_entrypoint.ENTRY_ACTIVE and not prepare_image.BUILD_ACTIVE
print('TLC_NATIVE_PACKAGE_IMPORT_OK stations=11 players=0 release=0 client_index=10')
'''
        proc=subprocess.run([sys.executable,'-I','-B','-c',script,json.dumps(EXPECTED),PROFILE_SHA],
          cwd=root,env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'LANG':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1'},
          stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
        if proc.returncode!=0:raise Refused('staged_import')
        need(proc.stdout.strip()==b'TLC_NATIVE_PACKAGE_IMPORT_OK stations=11 players=0 release=0 client_index=10','staged_output')
        return (root/'profile-generated.mrpack').read_bytes()

def make_data(source,foundation,seed):
    data=content(source)
    data['Dockerfile.native']=read_file(foundation,'Dockerfile.native')
    data['foundation-lock.json']=read_file(foundation,'foundation-lock.json')
    need(sha(data['Dockerfile.native'])==FOUNDATION_SHA and sha(data['foundation-lock.json'])==FOUNDATION_LOCK_SHA,'foundation_pin')
    data['seed.tar.gz']=read_file(seed,'seed.tar.gz')
    data['proof.json']=read_file(seed,'proof.json',1<<20)
    need(sha(data['seed.tar.gz'])==SEED_SHA and sha(data['proof.json'])==EXPECTED['proof_sha256'],'seed_pin')
    assert_locked(data)
    data['TLC-Lab-Unifie.mrpack']=staged_checks(data)
    need(sha(data['TLC-Lab-Unifie.mrpack'])==PROFILE_SHA,'profile_pin')
    inventory={n:sha(b) for n,b in data.items() if n.startswith('source/') or n in ('Dockerfile.native','Transport.ps1')}
    data['native-source-pins.sha256']=''.join(f'{inventory[n]}  {n}\n' for n in sorted(inventory)).encode('ascii')
    lock={'schema':1,'package_state':'locked_prequalification','release_active':False,'player_release':False,
      'source_commit':SOURCE_COMMIT,'seed_sha256':SEED_SHA,'proof_sha256':EXPECTED['proof_sha256'],
      'export_schema':2,'export_commit':EXPECTED['source_commit'],'export_run':EXPECTED['source_run'],'stations_stocked':11,
      'profile_sha256':PROFILE_SHA,'transport_sha256':sha(data['Transport.ps1']),'source_manifest_sha256':sha(data['native-source-pins.sha256']),
      'foundation_lock_sha256':FOUNDATION_LOCK_SHA,'client_menu_runtime_pass':True,'client_auth_handshake':False,'player_routes_qualified':False}
    data['release-lock.json']=canonical(lock)
    data['README_FR.md']=(HERE/'PACKAGE-LOCKED.md').read_bytes()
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
    return {'bytes':len(first),'sha256':sha(first),'deterministic':True,'stations_stocked':11,'player_release':False,'activation':False}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ('source','foundation','seed','out'):parser.add_argument('--'+n,required=True,type=Path)
    a=parser.parse_args();print(json.dumps(build_twice(a.source.resolve(),a.foundation.resolve(),a.seed.resolve(),a.out.resolve()),sort_keys=True))
if __name__=='__main__':main()

"""Schema7 image input and immutable runtime contract; no Java launch.
Official dependencies are fetched only by the separately locked image builder.
The exact first-party host is validated against the reviewed private build.
"""
import json,os,shutil,stat,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
NATIVE=HERE.parents[1]/'native'/'player'/'stock7'
sys.path.insert(0,str(NATIVE))
import stage_private_owner as stage
import stock7_lineage as l
import stock7_access_roster as roster
q=stage.q
FILES={'seed.tar.gz':l.ARCHIVE,'proof.json':l.PROOF,'provenance.json':l.PROVENANCE,
       'TLC-Lab-Unifie.mrpack':l.PROFILE,'tlc-unified-player-host.jar':stage.HOST_SHA,
       'build-receipt.json':stage.BUILD_RECEIPT_SHA}
PREP=Path('/opt/tlc/prepared')
RELEASE=Path('/opt/tlc/release')

class Refused(ValueError):pass
def need(ok):
    if not ok:raise Refused('stock7 input contract')

def exact_json(raw):
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d);d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(Refused('json number')))

def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')

def directory(path):
    need(path.is_absolute() and path.resolve()==path and path.is_dir() and not path.is_symlink())
    return path

def checked(path,limit):
    need(path.is_absolute() and path.resolve()==path and not path.is_symlink())
    before=path.lstat();need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and 0<before.st_size<=limit)
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
    def sig(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_ctime_ns,s.st_mtime_ns)
    try:
        need(sig(os.fstat(fd))==sig(before))
        with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(limit+1)
        need(len(raw)==before.st_size and sig(os.fstat(fd))==sig(before) and sig(path.lstat())==sig(before))
    finally:os.close(fd)
    return raw

def release_inputs(release):
    directory(release);need({p.name for p in release.iterdir()}==set(FILES))
    for n,h in FILES.items():roster.i.file_pin(release/n,h,256<<20 if n=='seed.tar.gz' else 8<<20)
    host,receipt=stage.exact_build(release);need(host==release/'tlc-unified-player-host.jar')
    return host,receipt

def source_manifest():
    data=json.loads(q.pinned(q.ROOT/'tests/crew-checkpoint-native/inputs.json',q.INPUT))
    entries={e['path']:e for e in data['files']}
    need(len(entries)==105 and len(data['files'])==105)
    return entries

def verify_cache(runtime,mods,build):
    directory(runtime);directory(mods)
    common=q.module(q.ROOT/'tests/crew-checkpoint-native/run_local.py',q.COMMON,'stock7_owner_cache')
    manifest=source_manifest();actual=common.files(runtime)
    need(set(actual)==set(manifest) and all(p.stat().st_size==manifest[n]['bytes'] and q.sha(p)==manifest[n]['sha256'] for n,p in actual.items()))
    entries,_=q.union_profile.profile(q.ROOT);need(len(entries)==9 and set(entries)=={p.name for p in mods.iterdir()})
    hashes={}
    for n,e in entries.items():
        p=mods/n;need(p.resolve()==p and p.is_file() and not p.is_symlink() and p.stat().st_nlink==1)
        q.union_profile.verify_bytes(n,e,p.read_bytes());hashes[n]=q.sha(p)
    need(hashes==build['union_outer_sha256'])
    return common,manifest,entries,hashes

def receipt_for(hashes):
    return {'schema':1,'kind':'stock7 prepared immutable inputs','fixture':l.candidate(),
            'profile_sha256':l.PROFILE,'host_sha256':stage.HOST_SHA,'build_receipt_sha256':stage.BUILD_RECEIPT_SHA,
            'core_manifest_sha256':q.INPUT,'union_outer_sha256':hashes,'runtime_started':False,'player_release':False}

def write_prepared_receipt(prepared,release):
    """Call only after fresh image cache staged; no world or UUID in image."""
    directory(prepared);need({p.name for p in prepared.iterdir()}=={'runtime','union'})
    _,build=release_inputs(release);_,_,_,hashes=verify_cache(prepared/'runtime',prepared/'union',build)
    body=receipt_for(hashes)
    stage.exclusive(prepared/'prepared-receipt.json',canonical(body))
    return body

def verify_prepared(prepared,release):
    directory(prepared);need({p.name for p in prepared.iterdir()}=={'runtime','union','prepared-receipt.json'})
    host,build=release_inputs(release);common,manifest,entries,hashes=verify_cache(prepared/'runtime',prepared/'union',build)
    body=receipt_for(hashes);need(checked(prepared/'prepared-receipt.json',65536)==canonical(body))
    return {'host':host,'common':common,'manifest':manifest,'entries':entries,'hashes':hashes}

def prepare_cached(prepared,release,runtime,mods):
    """Disposable offline reproduction, not /data or a launch path."""
    need(prepared.is_absolute() and prepared.resolve()==prepared and prepared.is_relative_to(Path('/tmp')) and prepared!=Path('/tmp') and not prepared.exists())
    _,build=release_inputs(release);common,manifest,entries,hashes=verify_cache(runtime,mods,build)
    prepared.mkdir(mode=0o700);(prepared/'runtime').mkdir(mode=0o700);(prepared/'union').mkdir(mode=0o700)
    common.copy_runtime(prepared/'runtime',runtime,manifest)
    for n in entries:stage.exclusive(prepared/'union'/n,(mods/n).read_bytes())
    return write_prepared_receipt(prepared,release)

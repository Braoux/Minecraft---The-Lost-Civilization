"""Schema 2 exact closed 11-station archive consumer; no server launch."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import tarfile
import tempfile
import sys
import uuid
import seed_export
import seed_export11_canonical
import joint_export_contract as joint
import ground64_export_contract as ground64
# Schema 2 is the historical 178-chunk native lineage, not today's parser.
# Exact old canonical export 39486b5b... / run 51585870517 recorded this
# SHA256 of canonical JSON ([historical UNION_MARK] + historical cold MARKS).
# Keep fixed across subsequent fixture changes; new lineages need own proof.
HISTORICAL_COLD_MARKERS_SHA256='147f6bf9e5720af4c3eaddccd6a7e19855cca46b436f540902c41d8c9ce9b0a6'

class Refused(ValueError):pass
def need(test,gate):
    if not test:raise Refused(gate)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('ascii')
def exact(raw):
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d,'duplicate_json');d[k]=v
        return d
    try:return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(Refused('json_number')))
    except (ValueError,TypeError,UnicodeError):raise Refused('json_format') from None
def digest(path):
    need(path.is_absolute() and path.resolve()==path and path.is_file() and path.stat().st_nlink==1,'input_scope')
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def uint(value,low,high):return type(value) is int and low<=value<=high
def hex64(value):return type(value) is str and re.fullmatch(r'[a-f0-9]{64}',value) is not None
def commit(value):return type(value) is str and re.fullmatch(r'[a-f0-9]{40}',value) is not None
def run(value):return type(value) is str and re.fullmatch(r'[1-9][0-9]{0,13}',value) is not None
def zeros(p):return all(type(p.get(k)) is int and p[k]==0 for k in ('players','clients','routes'))
PROOF_KEYS={'schema','source_commit','source_run','native_seed_cold','source_unchanged','stations','world_files','marker_files',
 'players','clients','routes','player_release','archive_bytes','archive_sha256','manifest_sha256','sable_bodies','canonical_cold','normalization_pages','directory_count'}
MANIFEST_KEYS={'schema','kind','source_commit','source_run','minecraft','neoforge','java','profile','players','clients','routes','player_release',
 'native_seed_cold','original_unchanged','files','stations','sable_bodies','marker_files','canonical_cold','canonical_receipt','directories'}
PERSONAL=('playerdata','advancements','stats')
JOINT_KEYS={'fixture','chunks','landing_points','sable_overlap','foreign_overlap','inventory_run','inventory_source'}
def extra_keys(schema):
    return JOINT_KEYS|ground64.KEYS if schema==ground64.SCHEMA else JOINT_KEYS if schema==joint.SCHEMA else set()
def joint_fields(p):
    return (p['fixture']==joint.FIXTURE and uint(p['chunks'],joint.CHUNKS,joint.CHUNKS)
      and uint(p['landing_points'],joint.LANDINGS,joint.LANDINGS) and uint(p['sable_overlap'],joint.SABLE_OVERLAP,joint.SABLE_OVERLAP)
      and uint(p['foreign_overlap'],joint.FOREIGN_OVERLAP,joint.FOREIGN_OVERLAP)
      and run(joint.INVENTORY_RUN) and commit(joint.INVENTORY_SOURCE)
      and p['inventory_run']==joint.INVENTORY_RUN and p['inventory_source']==joint.INVENTORY_SOURCE)

def proof_receipt(proof,expected,*,schema=2):
    need(type(proof) is bytes and 0<len(proof)<=16384 and type(expected) is dict
        and set(expected)=={'proof_sha256','source_commit','source_run','schema','stations'}
        and schema in (2,joint.SCHEMA,ground64.SCHEMA) and expected['schema']==schema and expected['stations']==11 and type(expected['schema']) is type(expected['stations']) is int
        and hex64(expected['proof_sha256']) and sha(proof)==expected['proof_sha256']
        and commit(expected['source_commit']) and run(expected['source_run']),'proof_pin')
    p=exact(proof)
    need(type(p) is dict and set(p)==(PROOF_KEYS|extra_keys(schema)) and canonical(p)==proof and uint(p['schema'],schema,schema)
      and p['source_commit']==expected['source_commit'] and p['source_run']==expected['source_run']
      and p['native_seed_cold'] is True and p['source_unchanged'] is True and uint(p['stations'],11,11)
      and uint(p['marker_files'],9,9) and uint(p['sable_bodies'],3,3) and zeros(p) and p['player_release'] is False
      and ((p['canonical_cold'] is False and uint(p['normalization_pages'],0,0)) or (p['canonical_cold'] is True and uint(p['normalization_pages'],1,seed_export.MAX_ENTRIES)))
      and uint(p['world_files'],1,seed_export.MAX_ENTRIES-9) and uint(p['directory_count'],1,seed_export.MAX_ENTRIES)
      and hex64(p['archive_sha256']) and hex64(p['manifest_sha256']) and uint(p['archive_bytes'],1,seed_export.CAP),'proof_contract')
    if schema==joint.SCHEMA:need(joint_fields(p) and p['world_files']==joint.SEED_FILES-1,'joint_proof')
    if schema==ground64.SCHEMA:need(ground64.valid(p) and p['world_files']==ground64.SEED_FILES-1,'ground64_proof')
    return p
def private_name(rel):return rel.split('/')[0] in PERSONAL
def parent_paths(rel):
    x=rel.split('/')
    return {'/'.join(x[:i]) for i in range(1,len(x))}
def family(n,dir=False,*,schema=2):
    try:return seed_export.family(n,dir,schema=schema)
    except seed_export.Refused:raise Refused('member_scope') from None
def manifest(raw,p,*,schema=2):
    m=exact(raw)
    need(type(m) is dict and set(m)==(MANIFEST_KEYS|extra_keys(schema)) and canonical(m)==raw and uint(m['schema'],schema,schema) and m['kind']=='closed synthetic seed candidate only'
      and m['source_commit']==p['source_commit'] and m['source_run']==p['source_run'] and m['minecraft']=='1.21.1'
      and m['neoforge']=='21.1.268' and uint(m['java'],21,21) and m['profile']=='union' and zeros(m)
      and m['player_release'] is False and m['native_seed_cold'] is True and m['original_unchanged'] is True
      and m['canonical_cold'] is p['canonical_cold']
      and uint(m['stations'],11,11) and uint(m['sable_bodies'],3,3) and uint(m['marker_files'],9,9),'manifest_contract')
    if schema==joint.SCHEMA:need(joint_fields(m) and all(m[k]==p[k] for k in JOINT_KEYS),'joint_manifest')
    if schema==ground64.SCHEMA:need(ground64.valid(m) and all(m[k]==p[k] for k in extra_keys(schema)),'ground64_manifest')
    entries=m['files'];dirs=m['directories']
    need(type(entries) is dict and len(entries)==p['world_files']+9 and type(dirs) is list and len(dirs)==p['directory_count']
      and all(type(n) is str for n in dirs) and dirs==sorted(set(dirs)) and len(entries)+len(dirs)<=seed_export.MAX_ENTRIES+9,'inventory')
    dirset=set(dirs)
    for n in dirs:
        need(not private_name(n) and family(n,True,schema=schema)=='dir' and parent_paths(n)<=dirset,'directory_scope')
    names=set(entries);need({n for n in names if n.startswith('markers/')}=={'markers/'+n for n in seed_export.ELEVEN_MARKERS},'markers')
    worlds=set()
    for n,item in entries.items():
        need(type(n) is str and type(item) is dict and set(item)=={'bytes','sha256'} and hex64(item['sha256'])
          and uint(item['bytes'],0,seed_export.MAX_FILE),'entry')
        if n.startswith('world/'):
            rel=n[6:];fam=family(rel,schema=schema)
            need(not private_name(rel) and fam!='lock' and parent_paths(rel)<=dirset and rel not in dirset,'world_member')
            need(item['bytes']>0 or fam in ('entities','poi'),'empty_member')
            worlds.add(rel)
        else:need(n.startswith('markers/') and uint(item['bytes'],1,128),'marker_member')
    need(len(worlds)==p['world_files'] and 'world/level.dat' in entries and sum(x['bytes'] for x in entries.values())<=seed_export.CAP,'inventory')
    allpaths=worlds|dirset;need(len({n.casefold() for n in allpaths})==len(allpaths),'case_alias')
    receipt=m['canonical_receipt']
    if p['canonical_cold']:
        need(type(receipt) is dict and set(receipt)=={'original_inventory_sha256','pages','third_cold_markers_sha256'}
            and hex64(receipt['original_inventory_sha256']) and receipt['third_cold_markers_sha256']==(p['third_cold_markers_sha256'] if schema==ground64.SCHEMA else joint.COLD_MARKERS_SHA256 if schema==joint.SCHEMA else HISTORICAL_COLD_MARKERS_SHA256)
            and type(receipt['pages']) is dict and len(receipt['pages'])==p['normalization_pages'],'canonical_receipt')
        for rel,page in receipt['pages'].items():
            need(rel in worlds and family(rel,schema=schema) in ('slvlr','slvls') and type(page) is dict
                 and set(page)=={'before_sha256','after_sha256','bytes','zeroed_nonzero_bytes','records','live_sha256'}
                 and hex64(page['before_sha256']) and hex64(page['after_sha256']) and page['before_sha256']!=page['after_sha256']
                 and hex64(page['live_sha256']) and page['after_sha256']==entries['world/'+rel]['sha256']
                 and page['bytes']==entries['world/'+rel]['bytes'] and uint(page['bytes'],4096,seed_export.MAX_FILE)
                 and uint(page['records'],1,1024) and uint(page['zeroed_nonzero_bytes'],1,page['bytes']),'canonical_receipt')
    else:need(receipt is None,'canonical_receipt')
    return m,entries
def member(item,name,size):
    return item is not None and item.name==name and item.isreg() and item.size==size and not item.pax_headers and item.mode==0o600 and item.uid==item.gid==0 and item.mtime==0
def publish_no_replace(stage,world):
    # Atomic no-overwrite directory publication. Plain POSIX rename could
    # replace an existing empty directory, even after an existence check.
    need(stage.is_absolute() and stage.is_dir() and stage.resolve()==stage and world.is_absolute()
      and world.resolve()==world and not world.exists() and not world.is_symlink(),'publish_scope')
    if os.name=='nt':
        try:os.rename(stage,world)
        except OSError:raise Refused('publish_refused') from None
    elif sys.platform.startswith('linux'):
        try:
            fun=ctypes.CDLL(None,use_errno=True).renameat2
            fun.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
            fun.restype=ctypes.c_int
            need(fun(-100,os.fsencode(stage),-100,os.fsencode(world),1)==0,'publish_refused')
        except AttributeError:raise Refused('publish_unavailable') from None
    else:raise Refused('publish_unavailable')

def extract_seed(archive,proof,world,expected,*,schema=2):
    p=proof_receipt(proof,expected,schema=schema)
    need(archive.stat().st_size==p['archive_bytes'] and digest(archive)==p['archive_sha256'],'archive_pin')
    need(world.is_absolute() and world.resolve()==world and world.parent.resolve()==world.parent and world.parent.is_dir()
         and not world.exists() and not world.is_symlink(),'world_scope')
    # Never leave a partial playable world; remove only invocation-owned private temp on failure.
    with tempfile.TemporaryDirectory(prefix='.seed11-',dir=world.parent) as temp:
        stage=Path(temp)/'world';stage.mkdir(mode=0o700)
        with tarfile.open(archive,'r:gz') as t:
            first=t.next();need(first is not None and uint(first.size,1,1<<20) and member(first,'manifest.json',first.size),'manifest_first')
            raw=t.extractfile(first).read(first.size+1);need(len(raw)==first.size and sha(raw)==p['manifest_sha256'],'manifest_pin')
            m,entries=manifest(raw,p,schema=schema)
            for n in m['directories']:(stage/n).mkdir(mode=0o700,parents=True,exist_ok=True)
            names=set(entries);seen=set();marker_data={}
            while (item:=t.next()) is not None:
                n=item.name;need(n in names and n not in seen and member(item,n,entries[n]['bytes']),'tar_member')
                data=t.extractfile(item).read(item.size+1);need(len(data)==item.size and sha(data)==entries[n]['sha256'],'tar_digest')
                if n.startswith('world/'):
                    dest=stage/n[6:]
                    with os.fdopen(os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(data)
                else:marker_data[n[8:]]=data
                seen.add(n)
            need(seen==names,'tar_inventory')
        try:
            seed_export.validate_markers(marker_data,schema=schema)
            result,dirs=seed_export.scan(stage,{n[6:]:x['sha256'] for n,x in entries.items() if n.startswith('world/')},
                                          schema=schema,marker_data=marker_data,lock=False)
        except seed_export.Refused as exc:raise Refused(str(exc)) from None
        need(result=={n[6:]:x for n,x in entries.items() if n.startswith('world/')} and dirs==set(m['directories']),'extract_inventory')
        if p['canonical_cold']:
            algorithm,validator=seed_export11_canonical.canonical_algorithm()
            for rel,page in m['canonical_receipt']['pages'].items():
                raw=seed_export.secure_read(stage/rel)
                try:count,live,_,_,_=algorithm.live_signature(raw,family(rel,schema=schema))
                except validator.Refused:raise Refused('canonical_live_format') from None
                need(count==page['records'] and live==page['live_sha256'] and sha(raw)==page['after_sha256'],'canonical_live_changed')
        try:
            cart=marker_data['.cart'].decode('ascii').removesuffix('\n');v=uuid.UUID(cart)
            need(v.version==4 and v.variant==uuid.RFC_4122 and str(v)==cart and marker_data['.cart']==(cart+'\n').encode('ascii'),'cart_marker')
        except (ValueError,UnicodeError):raise Refused('cart_marker') from None
        need(digest(archive)==p['archive_sha256'] and not world.exists() and not world.is_symlink(),'extract_inventory')
        # Caller owns canonical private root; no unrelated replacement.
        publish_no_replace(stage,world)
        return cart,p

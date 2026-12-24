"""Independent, exact schema7 candidate reader. No launch, route or player release.
Never extract over an existing directory. The old schema2/4/5/6 importers remain
unchanged; only this currently qualified archive/provenance pair is admitted.
"""
import ctypes,hashlib,io,json,os,re,sys,tarfile,tempfile
from pathlib import Path
import export_joint_ground64 as g
x=g.module()
q=x.q
import seed_export as e
ARCHIVE_SHA='1a4441b829f01c83ad462e28cee79f9c6c099c469135987da11a692d2f33fadc'
ARCHIVE_BYTES=2795296
PROOF_SHA='225ed7643c817be477456ef92ea7fa57cd4988db61ddccccf6f852789b9f59d7'
PROVENANCE_SHA='bcebb34536b87d88159e11a99dd051baf35d4f32086453711a2cfae7a3317790'
MANIFEST_SHA='b2500525dbceb39e77e2c1caa2cca4f5784d1236dcca7394152211d34a201e9a'
SOURCE_COMMIT='334fc3523895b5a06ed5251ef7981da45bcd74f9'
JAR_SHA='e679078e536d74bd0949911383c1940379ef35fdc05d9d79712e05b87ecd44f0'
SOURCE_FILES=frozenset(['lab/playable/unified/native/GroundStockStation.java', 'lab/playable/unified/native/crew_airship/CrewAirshipStockStation.java', 'lab/playable/unified/native/crew_airship/StockTransitWitness.java', 'lab/playable/unified/native/crew_airship/UnifiedCoreHost.java', 'lab/playable/unified/native/crew_airship/export_joint_ground64.py', 'lab/playable/unified/native/crew_airship/export_joint_seed.py', 'lab/playable/unified/native/crew_airship/parse_joint.py', 'lab/playable/unified/native/crew_airship/plan.json', 'lab/playable/unified/native/crew_airship/plan.py', 'lab/playable/unified/native/crew_airship/run_joint_ground64.py', 'lab/playable/unified/native/crew_airship/run_joint_local.py', 'lab/playable/unified/native/crew_airship/sable_roster4.py', 'lab/playable/unified/native/crew_airship/test_export.py', 'lab/playable/unified/native/crew_airship/test_ground64_export.py', 'lab/playable/unified/native/crew_airship/test_joint.py', 'lab/playable/unified/native/crew_airship/test_joint_ground64.py', 'lab/playable/unified/native/crew_airship/verify_joint_export.py', 'lab/playable/unified/native/crew_airship/verify_joint_ground64_export.py', 'lab/playable/unified/native/player/ground64/ground64_overlay.py', 'tests/ground-player-mode/src/main/java/GroundPlan.java', 'tests/ground-player-mode/src/main/java/GroundWitness.java', 'tests/ground-speed-64-native/src/main/java/GroundPlan.java'])
MARKERS={'.attempt','.cart','.stocks','.camp-stock','.train-stock','.crew-train-stock','.ground-stock','.naval-stock','.sub415-stock','.crew-airship-stock'}
class Refused(ValueError):pass
def need(ok,gate):
    if not ok:raise Refused(gate)
def uint(v,low,high):return type(v) is int and low<=v<=high
def hex64(v):return type(v) is str and re.fullmatch(r'[a-f0-9]{64}',v) is not None
def file_pin(path,sha,limit):
    need(path.is_absolute() and path.resolve()==path and path.is_file() and not path.is_symlink() and path.stat().st_nlink==1 and 0<path.stat().st_size<=limit,'input_scope');raw=path.read_bytes();need(x.digest(raw)==sha,'input_pin');return raw

def expected_source(provenance):
    need(provenance['schema']==2 and provenance['fixture']=='joint_crew_airship_ground64_v1' and provenance['ground_target_rpm']==64 and provenance['ground_plan_sha256']==g.v.PLAN_SHA and provenance['derived_runner_sha256']==g.DERIVED_RUNNER_SHA and provenance['source_commit']==SOURCE_COMMIT and provenance['archive_sha256']==ARCHIVE_SHA and provenance['manifest_sha256']==MANIFEST_SHA and provenance['archive_bytes']==ARCHIVE_BYTES and provenance['player_release'] is False and provenance['players']==provenance['routes']==0,'provenance_scope')
    files=provenance['source_files_sha256'];need(type(files) is dict and set(files)==SOURCE_FILES,'source_roster')
    for name,pin in files.items():need(hex64(pin) and q.sha(q.ROOT/name)==pin,'source_pin')
    for name in ('native_trace_sha256','native_markers_sha256'):
        need(set(provenance[name])=={'seed','cold','canonical_cold'} and all(hex64(h) for h in provenance[name].values()),'native_provenance')
    need(hex64(provenance['compiled_jar_observed_sha256']) and provenance['compiled_jar_prelaunch_digest_recorded'] is True and provenance['compiled_jar_observed_sha256']==JAR_SHA and hex64(provenance['canonical_inventory_sha256']),'artifact_provenance')
    return {'host_sha256':q.HOST,'adapter_sha256':q.ADAPTER,'runner_sha256':g.RUNNER_SHA,'ground_plan_sha256':g.v.PLAN_SHA,'derived_runner_sha256':g.DERIVED_RUNNER_SHA,'compiled_jar_prelaunch_sha256':JAR_SHA,'parser_sha256':q.sha(q.HERE/'parse_joint.py'),'plan_sha256':q.PLAN}

def expected_manifest(proof,dirs,entries,receipt):
    return {'schema':7,'kind':'closed synthetic crew-airship ground64 common seed candidate only','fixture':'joint_crew_airship_ground64_v1','ground_target_rpm':64,'ground_plan_sha256':proof['ground_plan_sha256'],'derived_runner_sha256':proof['derived_runner_sha256'],'compiled_jar_prelaunch_sha256':proof['compiled_jar_prelaunch_sha256'],'minecraft':'1.21.1','neoforge':'21.1.268','java':21,'profile':'union','stock_fixtures':12,'sable_bodies':4,'landing_points':29,'chunks':216,'hub_pads':19,'marker_files':10,'players':0,'clients':0,'routes':0,'player_release':False,'native_seed_cold':True,'canonical_cold':bool(receipt),'normalization_pages':len(receipt),'original_unchanged':True,'host_sha256':proof['host_sha256'],'adapter_sha256':proof['adapter_sha256'],'runner_sha256':proof['runner_sha256'],'parser_sha256':proof['parser_sha256'],'plan_sha256':proof['plan_sha256'],'directories':sorted(dirs-x.PERSONAL),'files':entries}
def expected_report(archive_sha,archive_bytes,manifest_sha,world_files,pages):
    return {'schema':7,'fixture':'joint_crew_airship_ground64_v1','ground_target_rpm':64,'geometry_only':True,'native_seed_cold':True,'canonical_cold':bool(pages),'normalization_pages':pages,'stock_fixtures':12,'sable_bodies':4,'marker_files':10,'world_files':world_files,'players':0,'clients':0,'routes':0,'player_release':False,'archive_bytes':archive_bytes,'archive_sha256':archive_sha,'manifest_sha256':manifest_sha}

def manifest_contract(raw,report,provenance,source):
    need(x.digest(raw)==MANIFEST_SHA,'manifest_pin');m=json.loads(raw);need(type(m) is dict and type(m.get('files')) is dict and type(m.get('directories')) is list,'manifest_type')
    entries=m['files'];dirs=m['directories'];receipt=provenance['canonical_receipts'];need(len(entries)==183 and len(dirs)==len(set(dirs)) and dirs==sorted(dirs) and len(dirs)<=e.MAX_ENTRIES and len(receipt)==8,'manifest_roster')
    need(raw==x.json_bytes(expected_manifest(source,set(dirs),entries,receipt)),'manifest_contract');need(report==expected_report(ARCHIVE_SHA,ARCHIVE_BYTES,MANIFEST_SHA,173,8),'report_contract')
    names=set();total=0;world_names=set();markers=set()
    for name,meta in entries.items():
        need(name.casefold() not in names and set(meta)=={'bytes','sha256'} and uint(meta['bytes'],0,e.MAX_FILE) and hex64(meta['sha256']),'entry_contract');names.add(name.casefold());total+=meta['bytes'];need(total<=e.CAP,'size_bound')
        if name.startswith('world/'):
            rel=name[6:];need(not rel.startswith('/') and rel.split('/')[0] not in x.PERSONAL and rel!='session.lock' and x.family(rel,False)!='lock','world_path');world_names.add(rel)
            need(all('/'.join(rel.split('/')[:i]) in dirs for i in range(1,len(rel.split('/')))),'parent_missing')
        elif name.startswith('markers/'):
            rel=name[8:];need(rel in MARKERS,'marker_path');markers.add(rel)
        else:raise Refused('member_scope')
    need(len(world_names)==173 and markers==MARKERS and all(x.family(n,True)=='dir' and n.split('/')[0] not in x.PERSONAL for n in dirs),'member_roster')
    for name,p in receipt.items():
        need(name in world_names and x.family(name,False) in ('slvlr','slvls') and set(p)=={'before_sha256','after_sha256','bytes','records','zeroed_nonzero_bytes','live_sha256'} and hex64(p['before_sha256']) and hex64(p['after_sha256']) and hex64(p['live_sha256']) and p['before_sha256']!=p['after_sha256'] and p['after_sha256']==entries['world/'+name]['sha256'] and p['bytes']==entries['world/'+name]['bytes'] and uint(p['records'],0,1024) and uint(p['zeroed_nonzero_bytes'],1,p['bytes']),'canonical_receipt')
    return m,entries

def member(item,n,size):return item is not None and item.name==n and item.isreg() and item.size==size and not item.pax_headers and item.mode==0o600 and item.uid==item.gid==0 and item.mtime==0

def publish(stage,dest):
    need(stage.is_absolute() and stage.is_dir() and stage.resolve()==stage and dest.is_absolute() and dest.resolve()==dest and not dest.exists() and not dest.is_symlink(),'publish_scope')
    if os.name=='nt':os.rename(stage,dest)
    elif sys.platform.startswith('linux'):
        try:fn=ctypes.CDLL(None,use_errno=True).renameat2
        except AttributeError:raise Refused('publish_unavailable') from None
        fn.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint);fn.restype=ctypes.c_int;need(fn(-100,os.fsencode(stage),-100,os.fsencode(dest),1)==0,'publish_refused')
    else:raise Refused('publish_unavailable')

def extract_seed(archive,proof_path,provenance_path,dest):
    # Pin all three inputs *before* opening any TAR member.
    raw_proof=file_pin(proof_path,PROOF_SHA,16384);raw_side=file_pin(provenance_path,PROVENANCE_SHA,65536);report=json.loads(raw_proof);provenance=json.loads(raw_side);source=expected_source(provenance)
    need(archive.stat().st_size==ARCHIVE_BYTES,'archive_bytes');archive_raw=file_pin(archive,ARCHIVE_SHA,e.CAP)
    need(dest.is_absolute() and dest.resolve()==dest and dest.parent.resolve()==dest.parent and dest.parent.is_dir() and not dest.exists() and not dest.is_symlink(),'destination')
    with tempfile.TemporaryDirectory(prefix='.seed7-',dir=dest.parent) as tmp:
        stage=Path(tmp)/'stock';stage.mkdir(mode=0o700);world=stage/q.WORLD;world.mkdir(mode=0o700)
        with tarfile.open(fileobj=io.BytesIO(archive_raw),mode='r:gz') as tar:
            first=tar.next();need(first is not None and uint(first.size,1,1<<20) and member(first,'manifest.json',first.size),'manifest_first');raw=tar.extractfile(first).read(first.size+1);m,entries=manifest_contract(raw,report,provenance,source)
            for n in m['directories']:(world/n).mkdir(mode=0o700,parents=True,exist_ok=True)
            seen=set()
            while (item:=tar.next()) is not None:
                n=item.name;need(n in entries and n not in seen and member(item,n,entries[n]['bytes']),'tar_member');data=tar.extractfile(item).read(item.size+1);need(len(data)==item.size and x.digest(data)==entries[n]['sha256'],'tar_digest')
                target=world/n[6:] if n.startswith('world/') else stage/n[8:]
                with os.fdopen(os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600),'wb') as f:f.write(data)
                seen.add(n)
            need(seen==set(entries),'tar_inventory')
        marks=q.receipts(stage);need({n:x.digest(raw) for n,raw in marks.items()} and set(marks)==MARKERS,'receipts');index=q.inventory(world);need(x.digest(x.json_bytes(index))==provenance['canonical_inventory_sha256'],'canonical_inventory')
        files,dirs,stale,hold,_=x.scan(world,index,marks);need(files==index and dirs==set(m['directories']) and not stale and len(hold)==4,'native_format')
        need(q.sha(archive)==ARCHIVE_SHA and archive.stat().st_size==ARCHIVE_BYTES,'archive_changed');publish(stage,dest)
    return {'schema':7,'fixture':'joint_crew_airship_ground64_v1','ground_target_rpm':64,'world_files':173,'receipts':10,'sable_bodies':4,'stock_fixtures':12,'archive_sha256':ARCHIVE_SHA,'player_release':False}
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path,required=True);p.add_argument('--proof',type=Path,required=True);p.add_argument('--provenance',type=Path,required=True);p.add_argument('--destination',type=Path,required=True);a=p.parse_args()
    try:
        result=extract_seed(a.archive.absolute(),a.proof.absolute(),a.provenance.absolute(),a.destination.absolute());print('TLC_CREW_SEED7_IMPORT_PASS '+json.dumps(result,sort_keys=True),flush=True)
    except (OSError,ValueError,RuntimeError,tarfile.TarError,KeyError) as err:print('TLC_CREW_SEED7_IMPORT_REFUSED gate='+str(err) if re.fullmatch('[a-z_]{1,48}',str(err)) else 'TLC_CREW_SEED7_IMPORT_REFUSED gate=unknown',flush=True);raise SystemExit(2)

"""Independent read-only verification and provenance sidecar for schema 6.
No Minecraft launch or changes to donor/archive. Not a player importer.
"""
import argparse,hashlib,json,re,subprocess,tarfile,zipfile
from pathlib import Path
import run_joint_local as q
import export_joint_seed as x
import seed_export as e
import seed_export11_canonical as c

FILES=('UnifiedCoreHost.java','StockTransitWitness.java','CrewAirshipStockStation.java','plan.json','plan.py','run_joint_local.py','parse_joint.py','export_joint_seed.py','sable_roster4.py','verify_joint_export.py','test_joint.py','test_export.py')
def need(ok,gate):
    if not ok:raise ValueError(gate)
def source_commit(repo,commit):
    need(repo.is_absolute() and repo.resolve()==repo and repo.is_dir() and re.fullmatch(r'[0-9a-f]{40}',commit),'source_commit')
    def git(*args):return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.DEVNULL,timeout=10)
    need(git('cat-file','-t',commit)==b'commit\n','source_commit');out={}
    for name in FILES:
        p=q.HERE/name;rel=p.relative_to(q.ROOT).as_posix();raw=p.read_bytes();need(git('show',commit+':'+rel)==raw,'source_blob');out[rel]=x.digest(raw)
    return out

def expected_manifest(proof,dirs,entries,receipt):
    return {'schema':6,'kind':'closed synthetic crew-airship common seed candidate only','fixture':'joint_crew_airship_v1','minecraft':'1.21.1','neoforge':'21.1.268','java':21,'profile':'union','stock_fixtures':12,'sable_bodies':4,'landing_points':29,'chunks':216,'hub_pads':19,'marker_files':10,'players':0,'clients':0,'routes':0,'player_release':False,'native_seed_cold':True,'canonical_cold':bool(receipt),'normalization_pages':len(receipt),'original_unchanged':True,'host_sha256':proof['host_sha256'],'adapter_sha256':proof['adapter_sha256'],'runner_sha256':proof['runner_sha256'],'parser_sha256':proof['parser_sha256'],'plan_sha256':proof['plan_sha256'],'directories':sorted(dirs-x.PERSONAL),'files':entries}
def expected_report(archive_sha,archive_bytes,manifest_sha,world_files,pages):
    return {'schema':6,'native_seed_cold':True,'canonical_cold':bool(pages),'normalization_pages':pages,'stock_fixtures':12,'sable_bodies':4,'marker_files':10,'world_files':world_files,'players':0,'clients':0,'routes':0,'player_release':False,'archive_bytes':archive_bytes,'archive_sha256':archive_sha,'manifest_sha256':manifest_sha}
def exact_json(raw,expected,gate):need(raw==x.json_bytes(expected),gate)

def verify(base,repo,commit):
    # Bind archive to checked public Git bytes; no fetch, checkout or write.
    source_hashes=source_commit(repo,commit);proof,pairs=x.get_proof(base);(source,original,marks),(cold,coldinv,_)=pairs
    seedscan=x.scan(source/q.WORLD,original,marks,True);coldscan=x.scan(cold/q.WORLD,coldinv,marks,True);need(seedscan[3]==coldscan[3],'same_active_regions')
    stale=seedscan[2];donor=base/'canonical-donor'/q.WORLD;need(bool(stale) and donor.is_dir() and donor.resolve()==donor,'canonical_donor')
    alg,validator=c.canonical_algorithm();wanted=dict(original);canonical_receipts={}
    for n,v in sorted(original.items()):
        raw=e.secure_read(source/q.WORLD/n);need((len(raw),x.digest(raw))==v,'source_changed')
        if n in stale:
            cleaned,receipt=alg.canonical_page(raw,x.family(n,False));count,clean=validator.verify_page(cleaned,x.family(n,False));need(receipt['before_sha256']==v[1] and receipt['after_sha256']==x.digest(cleaned) and receipt['records']==count and receipt['zeroed_nonzero_bytes']>0 and clean,'canonical_page');raw=cleaned;wanted[n]=(len(raw),x.digest(raw));canonical_receipts[n]=receipt
        need(e.secure_read(donor/n)==raw,'canonical_donor_changed')
    need(q.inventory(donor)==wanted and len(canonical_receipts)==len(stale),'canonical_index');_,dirs,_,hold,_=x.scan(donor,wanted,marks);need(hold==seedscan[3],'canonical_roster')
    thirds=list((base/'canonical-cold').glob('tlc-unified-core-*'));need(len(thirds)==1,'third_root');third=thirds[0];need(third.resolve()==third and re.fullmatch(r'tlc-unified-core-[0-9a-f]{32}',third.name),'third_root');nonce=third.name.rsplit('-',1)[1]
    need(e.secure_read(third/'.tlc-unified-seal',128)==f'TLC_UNIFIED_CORE cold {nonce} union\n'.encode('ascii') and q.receipts(third)==marks,'third_seal')
    trace_hashes={};marker_hashes={}
    for mode,root in [('seed',source),('cold',cold),('canonical_cold',third)]:
        raw=e.secure_read(root/'private-joint.log',q.MAX_LOG);trace=q.parse(raw,0,'seed' if mode=='seed' else 'cold','union');need(trace is not None and b'Stopping server' in raw,'trace');trace_hashes[mode]=x.digest(raw);marker_hashes[mode]=x.digest(x.json_bytes(trace))
    thirdindex=q.inventory(third/q.WORLD);need(x.scan(third/q.WORLD,thirdindex,marks,True)[3]==hold,'third_roster')
    jar=base/'tlc-unified-crew-airship-proof.jar';jarsha=q.sha(jar);need(all(q.sha(root/'mods'/jar.name)==jarsha for root in (source,cold,third)),'same_compiled_jar')
    _,class_names=q.historical_roster();with_expected=class_names|{'META-INF/neoforge.mods.toml','camp_recipe.json','tlc294/naval-basin-v0.1-fixture-rle.json'}
    with zipfile.ZipFile(jar) as z:need(z.testzip() is None and len(z.namelist())==len(with_expected) and set(z.namelist())==with_expected,'jar_roster')
    folder=base/'seed-export-v6';archive=folder/'seed.tar.gz';report_raw=e.secure_read(folder/'proof.json',65536)
    archive_sha=q.sha(archive);archive_bytes=archive.stat().st_size
    entries={'world/'+k:{'bytes':v[0],'sha256':v[1]} for k,v in wanted.items()};entries.update({'markers/'+k:{'bytes':len(v),'sha256':x.digest(v)} for k,v in marks.items()});seen=set();manifest=expected_manifest(proof,dirs,entries,canonical_receipts);manifest_raw=x.json_bytes(manifest)
    report=expected_report(archive_sha,archive_bytes,x.digest(manifest_raw),len(wanted),len(canonical_receipts));exact_json(report_raw,report,'export_report')
    with tarfile.open(archive,'r:gz') as tar:
        for item in tar:
            n=item.name;need(item.isreg() and n not in seen and n in set(entries)|{'manifest.json'},'archive_inventory');seen.add(n);raw=tar.extractfile(item).read(e.MAX_FILE+1)
            if n=='manifest.json':exact_json(raw,manifest,'manifest_scope')
            else:need(entries[n]=={'bytes':len(raw),'sha256':x.digest(raw)},'archive_content')
    need(seen==set(entries)|{'manifest.json'} and q.sha(archive)==archive_sha and archive.stat().st_size==archive_bytes,'archive_final')
    need(q.inventory(source/q.WORLD)==original and q.inventory(cold/q.WORLD)==coldinv and q.inventory(donor)==wanted and q.inventory(third/q.WORLD)==thirdindex,'source_changed')
    result={'schema':1,'kind':'schema6 private candidate provenance; no player release','source_commit':commit,'source_files_sha256':source_hashes,'archive_sha256':report['archive_sha256'],'manifest_sha256':report['manifest_sha256'],'archive_bytes':report['archive_bytes'],'native_trace_sha256':trace_hashes,'native_markers_sha256':marker_hashes,'compiled_jar_observed_sha256':jarsha,'compiled_jar_prelaunch_digest_recorded':False,'canonical_receipts':canonical_receipts,'seed_inventory_sha256':proof['seed_inventory_sha256'],'cold_inventory_sha256':proof['cold_inventory_sha256'],'canonical_inventory_sha256':x.digest(x.json_bytes(wanted)),'third_inventory_sha256':x.digest(x.json_bytes(thirdindex)),'players':0,'routes':0,'player_release':False}
    with (folder/'provenance.json').open('xb') as f:f.write(x.json_bytes(result))
    print('TLC_CREW_JOINT_EXPORT_PROVENANCE_PASS archive_sha256='+report['archive_sha256']+' provenance_sha256='+q.sha(folder/'provenance.json')+' normalization_pages='+str(len(canonical_receipts))+' release=0',flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--proof-root',type=Path,required=True);a.add_argument('--repo',type=Path,required=True);a.add_argument('--source-commit',required=True);ns=a.parse_args()
    try:verify(ns.proof_root.resolve(),ns.repo.resolve(),ns.source_commit)
    except Exception as exc:print('TLC_CREW_JOINT_EXPORT_PROVENANCE_REFUSED gate='+str(exc) if re.fullmatch(r'[a-z_]{1,48}',str(exc)) else 'TLC_CREW_JOINT_EXPORT_PROVENANCE_REFUSED gate=unknown',flush=True);raise SystemExit(2)

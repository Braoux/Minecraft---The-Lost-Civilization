"""Private canonical seed candidate for the *one* new common lab. No player release.
Only accepts owned stopped donors from the exact local four-body proof. Uses
finite projected region scope and native-format/roster checks; stale Sable bytes
require a separate canonical donor and new actual cold execution before export.
"""
import argparse,gzip,hashlib,io,json,os,re,shutil,stat,sys,tarfile,types
from pathlib import Path
import run_joint_local as q
ROOT=q.ROOT;NATIVE=q.NATIVE;HERE=q.HERE
sys.path.insert(0,str(NATIVE))
## The old scanner is a format library only; its historical schemas stay unchanged.
OLD_SCAN='590ae4b16ccdb40343ad9e01f7327451f4871a8bbd86b548c8d47eea449d7850'
CANONICAL='46ea9f6e005a204f245a3c22bb77567c6b09b256a792d542e153a33b71e234c3'
q.pinned(NATIVE/'seed_export.py',OLD_SCAN);q.pinned(NATIVE/'seed_export11_canonical.py',CANONICAL)
import seed_export as e
import sable_roster4 as roster
EXTRA=frozenset(((9,-1),(9,0))) # physical 6 chunks + 2-chunk region ticket halo
REGIONS=e.ELEVEN_REGIONS|EXTRA
PERSONAL={'playerdata','advancements','stats'}

def need(ok,gate):
    if not ok:raise ValueError(gate)
def digest(data):return hashlib.sha256(data).hexdigest()
def json_bytes(data):return (json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')
def family(n,is_dir):
    dim,rel=e.scoped(n)
    if not dim:
        m=e.EXTDIR.fullmatch(rel) if is_dir else e.SLVR.fullmatch(rel) or e.SLVS.fullmatch(rel)
        if m:
            need((int(m[1]),int(m[2])) in REGIONS,'holding_region')
            need(m.lastindex<3 or m[3] is None or int(m[3])<=1023,'storage_index')
            return 'dir' if is_dir else 'slvlr' if m.lastindex==2 else 'slvls'
    return e.family(n,is_dir,schema=2)

def scan(world,index,markers,allow_stale=False):
    validator=e.pinned_naval();parser=e.pinned_stock_nbt();observer=roster.Observer(markers,parser);pack=e.pack_build();need(set(pack)==e.PACK_NAMES,'pack_set')
    need(world.is_absolute() and world.resolve()==world and world.is_dir(),'scope');files={};dirs=set();seen=set();stale={};regions=set();hold=set();storage=set();total=0
    def stamp(p):
        st=p.lstat();need(stat.S_ISDIR(st.st_mode) and p.resolve()==p,'dir_type');return(st.st_dev,st.st_ino,st.st_mtime_ns,st.st_ctime_ns,st.st_mode)
    registered={world:stamp(world)};ids={registered[world][:2]};visited=set()
    def err(_):raise ValueError('walk')
    for par,sub,names in os.walk(world,topdown=True,followlinks=False,onerror=err):
        here=Path(par);need(here in registered and stamp(here)==registered[here] and here not in visited,'directory_race');visited.add(here)
        for name in sorted(sub):
            p=here/name;n=p.relative_to(world).as_posix();key=n.casefold();need(key not in seen and len(seen)<e.MAX_ENTRIES,'entry_bound');seen.add(key);st=stamp(p);need(st[:2] not in ids,'directory_alias');ids.add(st[:2]);registered[p]=st;need(family(n,True)=='dir','directory_family');dirs.add(n)
        for name in sorted(names):
            p=here/name;n=p.relative_to(world).as_posix();key=n.casefold();need(key not in seen and len(seen)<e.MAX_ENTRIES and p.resolve()==p,'entry_bound');seen.add(key)
            need(n.split('/')[0] not in PERSONAL,'player_data');st=p.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=e.MAX_FILE,'entry_type')
            fam=family(n,False);raw=e.secure_read(p);total+=len(raw);need(total<=e.CAP,'size')
            if fam=='lock':need(raw==bytes.fromhex('e29883') and n not in index,'stopped_lock');continue
            need(index.get(n)==(len(raw),digest(raw)),'source_index');files[n]=(len(raw),digest(raw))
            if fam=='notice':need(len(raw)==469 and digest(raw)==e.NOTICE_HASH,'notice')
            elif fam=='pack':need(raw==pack[n[len(e.PACK):]],'datapack')
            elif fam=='command_nbt':e.command_state(n,raw,parser)
            elif fam=='nbt':validator.gzip_nbt(raw)
            elif fam in ('entities','poi') and raw==b'':pass
            elif fam in ('region','entities','poi'):validator.verify_mca(raw)
            else:
                count,clean=validator.verify_page(raw,fam);m=(e.SLVR if fam=='slvlr' else e.SLVS).fullmatch(n);pair=(int(m[1]),int(m[2]));regions.add(pair)
                if count:(hold if fam=='slvlr' else storage).add(pair)
                if not clean:need(allow_stale,'stale_hold');stale[n]=files[n]
            observer.observe(n,fam,raw)
    need(visited==set(registered) and all(stamp(p)==s for p,s in registered.items()),'directory_race');need(files==index,'source_index');need({'level.dat',roster.OCCUPANCY,*e.COMMAND_NBT}<=set(files),'required');need({e.PACK+x for x in e.PACK_NAMES}=={n for n in files if n.startswith(e.PACK)},'pack_set')
    need({n.split('/')[2] for n in dirs if n.count('/')==2 and n.startswith('dimensions/ad_astra/')}==e.DIMS,'dimensions');need(len(hold)==len(storage)==4 and hold==storage,'active_regions');need(all(len(hold&g)==1 for g in roster.BODY_REGIONS),'active_region_identity');observer.finish()
    for name in dirs:
        m=e.EXTDIR.fullmatch(name)
        if m:need(name[:-2]+('.slvls' if m[3] is not None else '.slvlr') in files,'orphan')
    return files,dirs,stale,hold,regions

def canonical(base,world,index,markers,scan_result):
    files,dirs,stale,hold,regions=scan_result
    if not stale:return world,index,dirs,{}
    q.pinned(NATIVE/'seed_export11_canonical.py',CANONICAL);import seed_export11_canonical as c
    alg,validator=c.canonical_algorithm();donor=base/'canonical-donor';need(not donor.exists(),'donor_exists');donor.mkdir(mode=0o700);out=donor/q.WORLD;out.mkdir(mode=0o700)
    for name in sorted(dirs-PERSONAL):
        need(name.split('/')[0] not in PERSONAL,'directory_personal');(out/name).mkdir(mode=0o700)
    wanted=dict(index);receipt={}
    for name,v in sorted(files.items()):
        raw=e.secure_read(world/name);need((len(raw),digest(raw))==v,'source_changed')
        if name in stale:
            fam=family(name,False);clean,proof=alg.canonical_page(raw,fam);count,isclean=validator.verify_page(clean,fam)
            need(proof['before_sha256']==digest(raw) and proof['after_sha256']==digest(clean) and proof['bytes']==len(raw)==len(clean) and proof['records']==count and proof['zeroed_nonzero_bytes']>0 and isclean,'canonical_page')
            receipt[name]=proof;raw=clean;wanted[name]=(len(raw),digest(raw))
        with (out/name).open('xb') as f:f.write(raw)
    need(q.inventory(out)==wanted,'donor_index');after=scan(out,wanted,markers);need(after[2]=={} and after[3]==hold and after[4]==regions and after[1]==dirs-PERSONAL,'donor_roster');need(q.inventory(world)==index,'source_changed');return out,wanted,after[1],receipt

def get_proof(base):
    need(base.is_absolute() and base.resolve()==base and base.parent==Path('/tmp') and re.fullmatch(r'tlc-crew-joint407-[a-z0-9_]{8}',base.name) and base.is_dir() and stat.S_IMODE(base.stat().st_mode)==0o700,'proof_base')
    p=base/'private-proof.json';raw=e.secure_read(p,65536);proof=json.loads(raw);need((proof['schema'],proof['release'],proof['actors'],proof['routes'],proof['stock_fixtures'],proof['sable_bodies'],proof['points'])==(1,False,0,0,12,4,29),'proof_scope')
    need(proof['host_sha256']==q.HOST and proof['adapter_sha256']==q.ADAPTER and proof['plan_sha256']==q.PLAN and proof['runner_sha256']==q.sha(HERE/'run_joint_local.py') and proof['parser_sha256']==q.sha(HERE/'parse_joint.py'),'proof_source')
    roots=[]
    for mode in ('seed','cold'):
        name=proof[mode];need(re.fullmatch(r'tlc-unified-core-[0-9a-f]{32}',name) is not None,'root_name');root=base/name;need(root.is_dir() and root.resolve()==root,'root');nonce=name.rsplit('-',1)[1]
        need(e.secure_read(root/'.tlc-unified-seal',128)==f'TLC_UNIFIED_CORE {mode} {nonce} union\n'.encode('ascii'),'seal');log=e.secure_read(root/'private-joint.log',q.MAX_LOG);need(q.parse(log,0,mode,'union') is not None and b'Stopping server' in log,'native_trace');inv=q.inventory(root/q.WORLD);need(digest(json.dumps(inv,sort_keys=True,separators=(',',':')).encode())==proof[mode+'_inventory_sha256'],'inventory_receipt');marks=q.receipts(root);need({n:digest(v) for n,v in marks.items()}==proof['receipt_sha256'],'receipt_hash');roots.append((root,inv,marks))
    need(roots[0][0]!=roots[1][0] and roots[0][2]==roots[1][2],'paired_scope');return proof,roots

def export(base,donor,index,dirs,markers,proof,receipt):
    # Private seed artefact only, deliberately incompatible with older schemas.
    output=base/'seed-export-v6';need(not output.exists(),'output_exists');output.mkdir(mode=0o700)
    entries={'world/'+k:{'bytes':v[0],'sha256':v[1]} for k,v in index.items()};entries.update({'markers/'+k:{'bytes':len(v),'sha256':digest(v)} for k,v in markers.items()})
    manifest={'schema':6,'kind':'closed synthetic crew-airship common seed candidate only','fixture':'joint_crew_airship_v1','minecraft':'1.21.1','neoforge':'21.1.268','java':21,'profile':'union','stock_fixtures':12,'sable_bodies':4,'landing_points':29,'chunks':216,'hub_pads':19,'marker_files':10,'players':0,'clients':0,'routes':0,'player_release':False,'native_seed_cold':True,'canonical_cold':bool(receipt),'normalization_pages':len(receipt),'original_unchanged':True,'host_sha256':proof['host_sha256'],'adapter_sha256':proof['adapter_sha256'],'runner_sha256':proof['runner_sha256'],'parser_sha256':proof['parser_sha256'],'plan_sha256':proof['plan_sha256'],'directories':sorted(dirs-PERSONAL),'files':entries}
    rawmanifest=json_bytes(manifest);path=output/'seed.tar.gz'
    try:
        with path.open('xb') as f,gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0) as gz,tarfile.open(fileobj=gz,mode='w',format=tarfile.USTAR_FORMAT) as tar:
            for n in sorted(set(entries)|{'manifest.json'}):
                raw=rawmanifest if n=='manifest.json' else e.secure_read(donor/n[6:]) if n.startswith('world/') else markers[n[8:]]
                if n!='manifest.json':need(entries[n]=={'bytes':len(raw),'sha256':digest(raw)},'archive_copy')
                info=tarfile.TarInfo(n);info.size=len(raw);info.mode=0o600;info.mtime=0;info.uid=info.gid=0;tar.addfile(info,io.BytesIO(raw))
        need(0<path.stat().st_size<=e.CAP,'archive_size');seen=set()
        with tarfile.open(path,'r:gz') as tar:
            for item in tar:
                n=item.name;need(item.isreg() and n not in seen and n in set(entries)|{'manifest.json'},'archive_inventory');seen.add(n);raw=tar.extractfile(item).read(e.MAX_FILE+1)
                if n=='manifest.json':need(raw==rawmanifest,'archive_manifest')
                else:need(entries[n]=={'bytes':len(raw),'sha256':digest(raw)},'archive_hash')
        need(seen==set(entries)|{'manifest.json'} and q.inventory(donor)==index,'archive_inventory')
        result={'schema':6,'native_seed_cold':True,'canonical_cold':bool(receipt),'normalization_pages':len(receipt),'stock_fixtures':12,'sable_bodies':4,'marker_files':10,'world_files':len(index),'players':0,'clients':0,'routes':0,'player_release':False,'archive_bytes':path.stat().st_size,'archive_sha256':q.sha(path),'manifest_sha256':digest(rawmanifest)}
        with (output/'proof.json').open('xb') as f:f.write(json_bytes(result))
        return result
    except Exception:
        for n in ('seed.tar.gz','proof.json'):(output/n).unlink(missing_ok=True)
        output.rmdir();raise

def main():
    q.pinned(NATIVE/'seed_export.py',OLD_SCAN);q.pinned(NATIVE/'seed_export11_canonical.py',CANONICAL)
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--proof-root',type=Path,required=True);a.add_argument('--runtime',type=Path,required=True);a.add_argument('--union-cache',type=Path,required=True);a.add_argument('--java-home',type=Path,required=True);a.add_argument('--accept-eula',action='store_true',required=True);args=a.parse_args();need(args.accept_eula,'eula')
    base=args.proof_root.resolve();proof,pairs=get_proof(base);(source,original,marks),(cold,coldinv,_)=pairs
    seedscan=scan(source/q.WORLD,original,marks,True);coldscan=scan(cold/q.WORLD,coldinv,marks,True);need(seedscan[3]==coldscan[3],'same_active_regions')
    print(f'TLC_CREW_JOINT_EXPORT_INVENTORY seed_files={len(seedscan[0])} cold_files={len(coldscan[0])} seed_dirs={len(seedscan[1])} cold_dirs={len(coldscan[1])} stale_pages={len(seedscan[2])} bodies=4 players=0 release=0',flush=True)
    donor,wanted,dirs,receipt=canonical(base,source/q.WORLD,original,marks,seedscan)
    if receipt:
        common=q.module(ROOT/'tests/crew-checkpoint-native/run_local.py',q.COMMON,'crew_export_common');cleanup=q.module(ROOT/'tests/ground-motion-e-native/parse_result.py',q.CLEANUP,'crew_export_cleanup');cp=ROOT/'tests/camp-home519-520/native_camp.py';sys.path.insert(0,str(cp.parent));budget=q.module(cp,q.CAMP,'crew_export_budget')
        runtime=args.runtime.resolve();mods=args.union_cache.resolve();jdk=args.java_home.resolve();manifest={e['path']:e for e in json.loads(q.pinned(ROOT/'tests/crew-checkpoint-native/inputs.json',q.INPUT))['files']};entries,_=q.union_profile.profile(ROOT)
        jar=base/'tlc-unified-crew-airship-proof.jar';need(jar.is_file() and q.sha(jar)==q.sha(source/'mods'/jar.name)==q.sha(cold/'mods'/jar.name),'proof_jar')
        common.enable_isolated_loopback();parent=base/'canonical-cold';parent.mkdir(mode=0o700);third,nonce=q.prepare(parent,runtime,manifest,mods,entries,jar,'cold',common);shutil.copytree(donor,third/q.WORLD);need(q.inventory(third/q.WORLD)==wanted,'third_copy')
        for n,v in marks.items():
            with (third/n).open('xb') as f:f.write(v)
        q.run(third,nonce,'cold',jdk,common,cleanup,budget);need(q.receipts(third)==marks and q.inventory(donor)==wanted,'third_receipts');third_index=q.inventory(third/q.WORLD);third_scan=scan(third/q.WORLD,third_index,marks,True);need(third_scan[3]==seedscan[3],'third_roster')
        print(f'TLC_CREW_JOINT_EXPORT_CANONICAL_COLD pages={len(receipt)} bodies=4 native=1 source_unchanged=1 release=0',flush=True)
    need(q.inventory(source/q.WORLD)==original and q.inventory(cold/q.WORLD)==coldinv and q.receipts(source)==q.receipts(cold)==marks,'original_changed')
    result=export(base,donor,wanted,dirs,marks,proof,receipt);print('TLC_CREW_JOINT_EXPORT_PASS '+json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':
    try:main()
    except Exception as exc:
        why=str(exc);print('TLC_CREW_JOINT_EXPORT_REFUSED gate='+why if re.fullmatch(r'[a-z_]{1,48}',why) else 'TLC_CREW_JOINT_EXPORT_REFUSED gate=unknown',flush=True);raise SystemExit(2)

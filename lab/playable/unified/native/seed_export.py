"""Strict export of the owned closed unified seed; no runner or release entrypoint.

Call from the exact owned runner only *after* successful seed/cold native proofs,
original inventory equality, runtime/source pin checks and both marker checks.
Nothing here opens Minecraft or grants a player host permission.
"""
import gzip
import hashlib
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import tarfile

from closed_pack import ROOT, build as pack_build

CAP=256<<20
MAX_FILE=64<<20
MAX_ENTRIES=4096
WORLD="tlc-unified-core"
LOCK="session.lock"
PACK="datapacks/tlc_unified_closed/"
DIMS=frozenset(("earth_orbit","glacio","glacio_orbit","mars","mars_orbit",
 "mercury","mercury_orbit","moon","moon_orbit","venus","venus_orbit"))
DAT=frozenset(("chunks.dat","random_sequences.dat","raids.dat","raids_end.dat",
 "scoreboard.dat","neoforge_data_attachments.dat","adastra_planet_data.dat",
 "adastra_space_station_data.dat","create_tracks.dat","aeronautics_unloaded_balloons.dat",
 "sable_sub_level_force_load_tickets.dat","sable_sub_level_occupancy.dat",
 "create_submarine_breaches.dat","plant_physics_registry.dat"))
# Exact closed world config is a known third-party default notice, not user config.
NOTICE="serverconfig/readme.txt"
NOTICE_HASH="b1022ab932f8f0ea0cf78d9f312e95b85a4f96f59ca430e63f9a435e512d1186"
# Exact three synthetic CommandStorage containers created and disarmed by
# UnifiedCoreHost. Minecraft writes command_storage_<namespace>.dat in the
# Overworld; historical native rail318 proves the envelope/DataVersion 3955.
# No other namespace or authorization/arming key is admitted.
COMMAND_NBT={
 "data/command_storage_tlc_unified.dat":{"revision":(3,1),"hub_attempted":(1,1),"hub_built":(1,1)},
 "data/command_storage_tlc_playlab.dat":{"installed":(1,1),"version":(3,1)},
 "data/command_storage_tlc_rail_lab.dat":{"attempted":(1,1),"attempt_complete":(1,1)},
}
REG=r"(?:0|-?[1-9][0-9]{0,4})"
MCA=re.compile(r"(region|entities|poi)/r\.("+REG+r")\.("+REG+r")\.mca")
# Sable 2.0.6 uses the physical holding ChunkPos, not plot storage coordinates.
# Exact 11 addChunks rectangles of ten-station UnifiedCoreHost and 2-chunk
# ticket radius produce these 22 region pairs (unchanged for halo 0..8).
# Ground and naval logical poses lie in separate exact bounded station regions.
# Empty native pages elsewhere in the whitelist may exist; occupied records
# may only belong to one region per corresponding ground/naval group.
SABLE_REGIONS=frozenset(((-4,1),(-4,2),(-2,-3),(-2,-2),(-2,-1),(-2,0),
 (-1,-1),(-1,0),(0,-1),(0,0),(1,-3),(1,-2),(1,-1),(1,0),(1,1),(1,2),
 (3,1),(3,2),(7,-1),(7,0),(8,-1),(8,0)))
SABLE_ACTIVE_REGIONS=(frozenset(((1,-1),(1,0))),frozenset(((1,-3),(1,-2))))
SREG=REG
IDX=r"(?:0|[1-9][0-9]{0,3})"
SLVR=re.compile(r"sublevels/r\.("+SREG+r")\.("+SREG+r")\.slvlr")
SLVS=re.compile(r"sublevels/r\.("+SREG+r")\.("+SREG+r")\.("+IDX+r")\.slvls")
EXTDIR=re.compile(r"sublevels/r\.("+SREG+r")\.("+SREG+r")(?:\.("+IDX+r")\.s|\.r)")
PACK_NAMES=frozenset(("pack.mcmeta","data/tlc_unified/function/install_hub.mcfunction",
 "data/tlc_playlab/function/build_station.mcfunction","data/tlc_playlab/function/smoke.mcfunction",
 "data/tlc_rail_lab/function/install.mcfunction"))
MARKERS=(".attempt",".cart",".stocks",".camp-stock",".train-stock",".crew-train-stock",".ground-stock",".naval-stock")
UUID=rb"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
FLOAT=rb"-?0x[0-9a-f]+\.[0-9a-f]+p-?\d+"
SLOT=rb"(?:0|[1-9][0-9]{0,9})"
class Refused(ValueError): pass
def need(v,gate):
    if not v:raise Refused(gate)
def sha(b):return hashlib.sha256(b).hexdigest()
def json_bytes(v):return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode("ascii")
def pinned_naval():
    # Reuse exact Sable 2.0.6 framing/MCA/NBT checks reviewed for naval stock.
    p=ROOT/"tests/naval-player-host/naval_world_gate.py"
    need(sha(p.read_bytes())=="549686397ba40f01cdabf69dce0170af48a9931a40b87894335655c2f6d40715","validator_pin")
    spec=importlib.util.spec_from_file_location("unified_pinned_naval",p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def pinned_stock_nbt():
    # Complete bounded parser reviewed for the native Ad Astra stock seed.
    p=ROOT/"tests/adastra-stock/stock_world_gate.py"
    need(sha(p.read_bytes())=="2d7c55c341ed9766fd9b63331addb47ec201d000289eac83a274f45c0813e61d","nbt_validator_pin")
    spec=importlib.util.spec_from_file_location("unified_pinned_stock_nbt",p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

def command_state(n,raw,parser):
    # This is generated nonhuman fixture state, never arbitrary command
    # storage. Exact complete typed NBT rejects hidden/private/extra fields,
    # duplicate keys, additional members, capability tokens and arming bits.
    need(n in COMMAND_NBT and 0<len(raw)<=4096,"command_state_size")
    try:doc=parser.nbt(parser.inflate(raw,31))
    except parser.Refusal:raise Refused("command_state_format") from None
    expected={"data":(10,{"contents":(10,{"state":(10,COMMAND_NBT[n])})}),"DataVersion":(3,3955)}
    need(doc==expected,"command_state_content")

def scope_label(dim):
    return 'overworld' if not dim else 'vanilla_dimension' if dim in ('DIM1','DIM-1') else 'adastra_dimension'

def unknown_directory(n,dim,rel):
    # Path has passed scoped ASCII and dimension gates. Only a fixed scope,
    # family category and the relative path digest are emitted, never its
    # actual name, file contents or names of directory descendants.
    exc=Refused('unknown_directory')
    exc.category=scope_label(dim)+('_sable_directory' if rel.startswith('sublevels/') else '_directory')
    exc.path_sha256=sha(n.encode('ascii'))
    return exc

def in_sable_regions(m):
    return bool(m) and (int(m[1]),int(m[2])) in SABLE_REGIONS

def unknown_data(n,dim):
    # Fixed category and digest of the *relative path only*, not its name or
    # bytes. Paths have already passed scoped ASCII and exact dimension gates.
    exc=Refused("unknown_data")
    exc.category=("overworld_data" if not dim else "vanilla_dimension_data" if dim in ("DIM1","DIM-1") else "adastra_dimension_data")
    exc.path_sha256=sha(n.encode("ascii"))
    return exc

def scoped(n):
    x=n.split("/")
    need(n and len(n)<=240 and all(re.fullmatch(r"[A-Za-z0-9_.-]+",p) and p not in (".","..") and not p.endswith(".") for p in x),"world_path")
    if x[0] in ("DIM1","DIM-1"):return x[0],"/".join(x[1:])
    if x[0]=="dimensions":
        if len(x)<=2:
            need(x in (["dimensions"],["dimensions","ad_astra"]),"dimension")
            return "parent",""
        need(x[1]=="ad_astra" and x[2] in DIMS,"dimension")
        return "/".join(x[:3]),"/".join(x[3:])
    need(x[0].casefold() not in ("dim1","dim-1","dimensions"),"dimension")
    return "","/".join(x)
def family(n,is_dir):
    dim,rel=scoped(n)
    if is_dir:
        if dim and not rel:return "dir"
        if rel in ("data","region","entities","poi","sublevels"):return "dir"
        if not dim:
            if rel in ("serverconfig","datapacks","playerdata","advancements","stats",PACK.rstrip("/")):return "dir"
            if rel.startswith(PACK) and any(k.startswith(rel[len(PACK):]+"/") for k in PACK_NAMES):return "dir"
            m=EXTDIR.fullmatch(rel)
            if in_sable_regions(m) and (m[3] is None or int(m[3])<=1023):return "dir"
        raise unknown_directory(n,dim,rel)
    if not dim and rel in ("level.dat","level.dat_old"):return "nbt"
    if not dim and rel==LOCK:return "lock"
    if not dim and rel==NOTICE:return "notice"
    if not dim and rel.startswith(PACK) and rel[len(PACK):] in PACK_NAMES:return "pack"
    if rel.startswith("data/"):
        if not dim and rel in COMMAND_NBT:return "command_nbt"
        if rel.split("/",1)[1] not in DAT:raise unknown_data(n,dim)
        return "nbt"
    if MCA.fullmatch(rel):return MCA.fullmatch(rel)[1]
    if not dim and in_sable_regions(SLVR.fullmatch(rel)):return "slvlr"
    m=SLVS.fullmatch(rel)
    if not dim and in_sable_regions(m) and int(m[3])<=1023:return "slvls"
    raise Refused("unknown_file")
def secure_read(path,cap=MAX_FILE):
    st=path.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=cap and path.resolve()==path,"file_shape")
    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),"rb") as f:
        cur=os.fstat(f.fileno())
        need((st.st_dev,st.st_ino,st.st_size)==(cur.st_dev,cur.st_ino,cur.st_size),"file_race")
        b=f.read(cap+1)
    after=path.lstat()
    need(len(b)==st.st_size and (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)==(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns),"file_race")
    return b
def markers(root,expected):
    need(type(expected) is dict and set(expected)==set(MARKERS),"marker_set")
    data={n:secure_read(root/n,128) for n in MARKERS}
    need(data==expected and data[".attempt"]==b"ONE CLOSED INSTALL\n","marker_bytes")
    ids=[];slots=[]
    for n,count,tail in ((".cart",1,b""),(".stocks",3,b""),(".camp-stock",2,b""),
       (".train-stock",1,(FLOAT+b"\n")*3),(".crew-train-stock",1,(FLOAT+b"\n")*3),
       (".ground-stock",1,SLOT+b"\n"),(".naval-stock",1,SLOT+b"\n"+(FLOAT+b"\n")*3)):
        raw=data[n];need(re.fullmatch((UUID+b"\n")*count+tail,raw),"marker_format")
        lines=raw.splitlines();ids+=lines[:count]
        if n in (".ground-stock",".naval-stock"):
            slot=int(lines[count]);need(slot<1048576,"marker_slot");slots.append(slot)
        if n in (".train-stock",".crew-train-stock",".naval-stock"):
            try:valid=all(math.isfinite(float.fromhex(x.decode("ascii"))) for x in lines[-3:])
            except (ValueError,OverflowError):valid=False
            need(valid,"marker_pose")
    need(len(ids)==len(set(ids))==10 and b"00000000-0000-0000-0000-000000000000" not in ids and len(set(slots))==2,"marker_identity")
    return data
def scan(world,original,*,stale=None):
    need(world.is_absolute() and world.resolve()==world and world.is_dir(),"world_root")
    need(type(original) is dict and all(type(k) is str and type(v) is str and re.fullmatch(r"[a-f0-9]{64}",v) for k,v in original.items()),"original_inventory")
    validator=pinned_naval();parser=pinned_stock_nbt();pack=pack_build();need(set(pack)==PACK_NAMES,"pack_set")
    files={};dirs=set();seen=set();total=0;activeR=set();activeS=set();countR=0
    # The owned runner has already stopped both processes. Explicit walk
    # errors are fatal; Path.rglob may silently suppress inaccessible paths.
    # Record directory identity before descent and compare again after scan.
    def dir_stamp(p):
        st=p.lstat()
        need(stat.S_ISDIR(st.st_mode) and p.resolve()==p,"directory_link")
        return (st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
    def walk_error(_):raise Refused("world_traversal")
    registered={world:dir_stamp(world)};dir_ids={registered[world][:2]};visited=set()
    try:
        for parent,subdirs,names in os.walk(world,topdown=True,onerror=walk_error,followlinks=False):
            here=Path(parent)
            need(here in registered and dir_stamp(here)==registered[here],"directory_changed")
            need(here not in visited,"directory_alias");visited.add(here)
            subdirs.sort();names.sort()
            for name in subdirs:
                p=here/name;n=p.relative_to(world).as_posix()
                need(len(seen)<MAX_ENTRIES and n.casefold() not in seen,"entry_bound")
                seen.add(n.casefold());stamp=dir_stamp(p)
                need(stamp[:2] not in dir_ids,"directory_alias")
                dir_ids.add(stamp[:2]);registered[p]=stamp
                need(family(n,True)=="dir","directory_family");dirs.add(n)
            for name in names:
                p=here/name;n=p.relative_to(world).as_posix()
                need(len(seen)<MAX_ENTRIES and n.casefold() not in seen and p.resolve()==p,"entry_bound")
                seen.add(n.casefold());st=p.lstat()
                need(stat.S_ISREG(st.st_mode) and st.st_nlink==1,"entry_type")
                fam=family(n,False)
                raw=secure_read(p);total+=len(raw);need(total<=CAP and original.get(n)==sha(raw),"world_inventory")
                if fam=="lock":need(raw==bytes.fromhex("e29883"),"lock")
                elif fam=="notice":need(len(raw)==469 and sha(raw)==NOTICE_HASH,"notice")
                elif fam=="pack":need(raw==pack[n[len(PACK):]],"pack_content")
                elif fam=="command_nbt":command_state(n,raw,parser)
                else:
                    try:
                        if fam=="nbt":validator.gzip_nbt(raw)
                        elif fam in ("entities","poi") and raw==b"":pass
                        elif fam in ("region","entities","poi"):validator.verify_mca(raw)
                        else:
                            count,clean=validator.verify_page(raw,fam)
                            # Only the separate canonical donor preparation can
                            # explicitly request this private stale-page inventory.
                            if not clean:
                                need(stale is not None,"sable_stale_hold")
                                stale[n]={"bytes":len(raw),"sha256":sha(raw)}
                            if count:
                                if fam=="slvlr":activeR.add(n.removesuffix(".slvlr"));countR+=count
                                else:activeS.add(n.rsplit(".",2)[0])
                    except validator.Refused:raise Refused("world_native_format") from None
                files[n]={"bytes":len(raw),"sha256":sha(raw)}
        need(visited==set(registered) and len(registered)==len(dirs)+1 and all(dir_stamp(p)==v for p,v in registered.items()),"directory_changed")
    except OSError:raise Refused("world_traversal") from None
    need(set(files)==set(original) and {"level.dat",LOCK,"data/sable_sub_level_occupancy.dat"}<=set(files),"required_files")
    need(set(COMMAND_NBT)<=set(files),"command_state_missing")
    need({PACK+x for x in PACK_NAMES}=={n for n in files if n.startswith(PACK)},"pack_set")
    need({n.split("/")[2] for n in dirs if n.count("/")==2 and n.startswith("dimensions/ad_astra/")}==DIMS,"dimensions_missing")
    need(countR==2 and len(activeR)==2 and activeS==activeR,"sable_occupied")
    need(all(len(activeR & {f'sublevels/r.{x}.{z}' for x,z in group})==1
        for group in SABLE_ACTIVE_REGIONS),"sable_active_region")
    for d in dirs:
        m=EXTDIR.fullmatch(d)
        if m:need(d[:-2]+(".slvls" if m[3] is not None else ".slvlr") in files,"sable_orphan")
    return files,dirs
def canonical_algorithm():
    # Exact previously approved standalone naval Sable 2.0.6 page algorithm.
    # Only use its bytewise canonical_page, never its single-world policy.
    p=ROOT/"tests/naval-player-host/naval_sable_canonical.py"
    need(sha(p.read_bytes())=="aa9f6fc0bbdda79879ef17547435d1a1c6eb85e22aa218cbf8567d9429377a3e","canonical_pin")
    validator=pinned_naval()
    spec=importlib.util.spec_from_file_location("unified_pinned_sable_canonical",p)
    module=importlib.util.module_from_spec(spec)
    saved=sys.modules.get("naval_world_gate")
    sys.modules["naval_world_gate"]=validator
    try:spec.loader.exec_module(module)
    finally:
        if saved is None:del sys.modules["naval_world_gate"]
        else:sys.modules["naval_world_gate"]=saved
    return module,validator

def canonical_bytes(raw,n,algorithm,validator):
    fam=family(n,False);need(fam in ("slvlr","slvls"),"canonical_family")
    # Prior algorithm proves exact unchanged header, record offsets, record
    # compressed size/type/payload and live signature, and cleans only
    # allocated trailing slack or unallocated sectors. No structure rewritten.
    try:
        cleaned,receipt=algorithm.canonical_page(raw,fam)
        count,clean=validator.verify_page(cleaned,fam)
    except validator.Refused:raise Refused("canonical_format") from None
    need(receipt["before_sha256"]==sha(raw) and receipt["after_sha256"]==sha(cleaned)
        and receipt["bytes"]==len(raw)==len(cleaned) and receipt["records"]==count
        and receipt["zeroed_nonzero_bytes"]>0 and clean,"canonical_proof")
    return cleaned,receipt

def canonical_plan(source,original,expected_markers):
    need(source.is_absolute() and source.resolve()==source,"canonical_source")
    markers(source,expected_markers)
    stale={};before,dirs=scan(source/WORLD,original,stale=stale)
    algorithm,validator=canonical_algorithm()
    wanted=dict(original);receipts={}
    for n,item in sorted(stale.items()):
        raw=secure_read(source/WORLD/n)
        need(item=={"bytes":len(raw),"sha256":sha(raw)},"canonical_source_changed")
        _,proof=canonical_bytes(raw,n,algorithm,validator)
        receipts[n]=proof;wanted[n]=proof["after_sha256"]
    need(scan(source/WORLD,original,stale={})==(before,dirs),"canonical_source_changed")
    return before,dirs,wanted,receipts

def verify_canonical(source,original,donor,donor_index,expected_markers):
    before,dirs,wanted,receipts=canonical_plan(source,original,expected_markers)
    need(receipts and donor_index==wanted,"canonical_inventory")
    after,donor_dirs=scan(donor/WORLD,donor_index)
    need(donor_dirs==dirs and set(after)==set(before),"canonical_inventory")
    algorithm,validator=canonical_algorithm()
    for n,proof in receipts.items():
        raw=secure_read(source/WORLD/n)
        cleaned,again=canonical_bytes(raw,n,algorithm,validator)
        need(again==proof and secure_read(donor/WORLD/n)==cleaned,"canonical_live_changed")
    markers(donor,expected_markers)
    need(scan(source/WORLD,original,stale={})==(before,dirs),"canonical_source_changed")
    return {"original_inventory_sha256":sha(json_bytes(original)),"pages":receipts}

def prepare_canonical(source,original,donor,expected_markers):
    """Prepare a separate synthetic donor. Never start, edit or export source.
    Caller MUST freshly run exact cold oracle in an execution clone, and
    verify_canonical after that run before exporting donor.
    Returns None if original already fully clean.
    """
    before,dirs,wanted,receipts=canonical_plan(source,original,expected_markers)
    if not receipts:return None
    need(donor.is_absolute() and donor.resolve()==donor and not donor.exists()
         and not donor.is_relative_to(source) and not source.is_relative_to(donor),"canonical_target")
    donor.mkdir(mode=0o700);(donor/WORLD).mkdir()
    algorithm,validator=canonical_algorithm()
    for n in sorted(dirs):(donor/WORLD/n).mkdir()
    for n,item in sorted(before.items()):
        raw=secure_read(source/WORLD/n)
        need(item=={"bytes":len(raw),"sha256":sha(raw)},"canonical_source_changed")
        if n in receipts:
            raw,again=canonical_bytes(raw,n,algorithm,validator)
            need(again==receipts[n],"canonical_proof")
        need(wanted[n]==sha(raw),"canonical_inventory")
        with (donor/WORLD/n).open("xb") as f:f.write(raw)
    for n,raw in markers(source,expected_markers).items():
        with (donor/n).open("xb") as f:f.write(raw)
    proof=verify_canonical(source,original,donor,wanted,expected_markers)
    return wanted,proof

def export(*,source,cold,original,expected_markers,destination,source_commit,source_run,canonical_context=None):
    """Only call after verified native seed+cold and exact runner identity checks.

    destination is a new, empty-by-construction path under the owned runner
    temp directory, separate from both worlds. Never upload the runner root.
    """
    need(re.fullmatch(r"[a-f0-9]{40}",source_commit) and re.fullmatch(r"[1-9][0-9]{0,13}",source_run),"receipt")
    need(all(p.is_absolute() and p.resolve()==p for p in (source,cold,destination)) and source!=cold
         and not any(destination.is_relative_to(p) or p.is_relative_to(destination) for p in (source,cold)),"output_scope")
    before,dirs=scan(source/WORLD,original)
    canonical_receipt=None
    if canonical_context is not None:
        canonical_source,canonical_index,expected_receipt=canonical_context
        canonical_receipt=verify_canonical(canonical_source,canonical_index,source,original,expected_markers)
        need(canonical_receipt==expected_receipt,"canonical_receipt")
    marker_data=markers(source,expected_markers);markers(cold,marker_data)
    entries={"world/"+k:v for k,v in before.items() if k!=LOCK}
    entries.update({"markers/"+k:{"bytes":len(v),"sha256":sha(v)} for k,v in marker_data.items()})
    manifest={"schema":1,"kind":"closed synthetic seed candidate only","source_commit":source_commit,
      "source_run":source_run,"minecraft":"1.21.1","neoforge":"21.1.268","java":21,"profile":"union",
      "players":0,"clients":0,"routes":0,"player_release":False,"native_seed_cold":True,
      "original_unchanged":True,"canonical_cold":canonical_receipt is not None,
      "canonical_receipt":canonical_receipt,"files":entries}
    body=json_bytes(manifest)
    need(not destination.exists() and not destination.is_symlink(),"output_exists")
    destination.mkdir(mode=0o700)
    try:
        tarpath=destination/"seed.tar.gz"
        with tarpath.open("xb") as f,gzip.GzipFile(filename="",mode="wb",fileobj=f,mtime=0) as gz,tarfile.open(fileobj=gz,mode="w",format=tarfile.USTAR_FORMAT) as tar:
            for n in sorted(set(entries)|{"manifest.json"}):
                if n=="manifest.json":raw=body
                elif n.startswith("world/"):raw=secure_read(source/WORLD/n[6:])
                else:raw=marker_data[n[8:]]
                if n!="manifest.json":need(entries[n]=={"bytes":len(raw),"sha256":sha(raw)},"copy_changed")
                info=tarfile.TarInfo(n);info.size=len(raw);info.mode=0o600;info.mtime=0;info.uid=info.gid=0
                tar.addfile(info,io.BytesIO(raw))
        need(tarpath.stat().st_size<=CAP,"archive_size")
        with tarfile.open(tarpath,"r:gz") as tar:
            seen=set()
            for item in tar:
                n=item.name;need(item.isreg() and n not in seen and n in set(entries)|{"manifest.json"},"archive_inventory");seen.add(n)
                raw=tar.extractfile(item).read(MAX_FILE+1)
                if n=="manifest.json":need(raw==body,"archive_manifest")
                else:need(entries[n]=={"bytes":len(raw),"sha256":sha(raw)},"archive_content")
            need(seen==set(entries)|{"manifest.json"},"archive_inventory")
        need(scan(source/WORLD,original)==(before,dirs),"source_changed")
        if canonical_context is not None:
            need(verify_canonical(canonical_source,canonical_index,source,original,expected_markers)==canonical_receipt,"canonical_receipt")
        markers(source,marker_data);markers(cold,marker_data)
        with tarpath.open("rb") as f:archive_sha=hashlib.file_digest(f,"sha256").hexdigest()
        proof={"schema":1,"source_commit":source_commit,"source_run":source_run,"native_seed_cold":True,
          "source_unchanged":True,"stations":10,"world_files":len(before)-1,"marker_files":len(marker_data),
          "players":0,"clients":0,"routes":0,"player_release":False,
          "canonical_cold":canonical_receipt is not None,
          "normalization_pages":len(canonical_receipt["pages"]) if canonical_receipt else 0,
          "archive_bytes":tarpath.stat().st_size,
          "archive_sha256":archive_sha,"manifest_sha256":sha(body)}
        with (destination/"proof.json").open("xb") as f:f.write(json_bytes(proof))
        return proof
    except Exception:
        # Cleanup only the two exact files this invocation owns; leave no
        # partial export artifact eligible for upload.
        for n in ("seed.tar.gz","proof.json"):
            (destination/n).unlink(missing_ok=True)
        destination.rmdir()
        raise

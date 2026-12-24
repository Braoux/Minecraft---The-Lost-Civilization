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
import tarfile
import sable_roster
import joint_export_contract as joint
import ground64_export_contract as ground64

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
# Exact #594 translated submarine rectangle adds two holding regions only.
# Allocation slots are independently verified from NBT, not region coordinates.
ELEVEN_REGIONS=SABLE_REGIONS|frozenset(((3,-3),(3,-2)))
ELEVEN_ACTIVE_REGIONS=sable_roster.BODY_REGIONS
SREG=REG
IDX=r"(?:0|[1-9][0-9]{0,3})"
SLVR=re.compile(r"sublevels/r\.("+SREG+r")\.("+SREG+r")\.slvlr")
SLVS=re.compile(r"sublevels/r\.("+SREG+r")\.("+SREG+r")\.("+IDX+r")\.slvls")
EXTDIR=re.compile(r"sublevels/r\.("+SREG+r")\.("+SREG+r")(?:\.("+IDX+r")\.s|\.r)")
PACK_NAMES=frozenset(("pack.mcmeta","data/tlc_unified/function/install_hub.mcfunction",
 "data/tlc_playlab/function/build_station.mcfunction","data/tlc_playlab/function/smoke.mcfunction",
 "data/tlc_rail_lab/function/install.mcfunction"))
MARKERS=(".attempt",".cart",".stocks",".camp-stock",".train-stock",".crew-train-stock",".ground-stock",".naval-stock")
ELEVEN_MARKERS=MARKERS+(".sub415-stock",)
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

def joint_regions(contract=joint):
    import joint_inventory as j
    need(type(contract.SEED_MASKS) is dict and set(contract.SEED_MASKS)==set(j.TYPES)
         and all(type(v) is int and 0<=v<1<<len(j.PAIRS) for v in contract.SEED_MASKS.values()),"joint_inventory_hold")
    mask=contract.SEED_MASKS['hold']|contract.SEED_MASKS['region_dir']|contract.SEED_MASKS['slot']|contract.SEED_MASKS['slot_dir']
    regions=frozenset(pair for i,pair in enumerate(j.PAIRS) if mask&(1<<i))
    need(regions==ELEVEN_REGIONS,"joint_inventory_hold")
    return regions
def scope_contract(schema):
    need(type(schema) is int and schema in (1,2,joint.SCHEMA,ground64.SCHEMA),"export_schema")
    if schema in (joint.SCHEMA,ground64.SCHEMA):return joint_regions(ground64 if schema==ground64.SCHEMA else joint),ELEVEN_ACTIVE_REGIONS,ELEVEN_MARKERS,11,3
    return (SABLE_REGIONS,SABLE_ACTIVE_REGIONS,MARKERS,10,2) if schema==1 else (ELEVEN_REGIONS,ELEVEN_ACTIVE_REGIONS,ELEVEN_MARKERS,11,3)
def joint_inventory_match(files,dirs,*,cold=False,lock=True,contract=joint):
    import joint_inventory as j
    expected=contract.COLD_MASKS if cold else contract.SEED_MASKS
    expected_files=contract.COLD_FILES if cold else contract.SEED_FILES
    expected_dirs=contract.COLD_DIRS if cold else contract.SEED_DIRS
    need(type(expected) is dict and type(expected_files) is int and type(expected_dirs) is int,"joint_inventory_hold")
    # Light roster calculation from already validated metadata. Personal dirs
    # were empty and excluded on import; the source has lock, import omits it.
    masks={t:0 for t in j.TYPES}
    for is_dir,names in ((False,files),(True,dirs)):
        for name in names:
            try:result=j.classify(name,is_dir)
            except ValueError:raise Refused("joint_inventory") from None
            if result:
                pair,kind=result;masks[kind]|=1<<j.PAIRS.index(pair)
    # Dirs are exact path inventory (source contains empty personal roots).
    dir_count_ok=(len(dirs)==expected_dirs if lock else expected_dirs-3<=len(dirs)<=expected_dirs and not (set(dirs)&{'playerdata','advancements','stats'}))
    need(masks==expected and len(files)==expected_files-(not lock) and dir_count_ok,"joint_inventory")
def in_sable_regions(m,regions=SABLE_REGIONS):
    return bool(m) and (int(m[1]),int(m[2])) in regions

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
def family(n,is_dir,*,schema=1):
    regions,_,_,_,_=scope_contract(schema)
    dim,rel=scoped(n)
    if is_dir:
        if dim and not rel:return "dir"
        if rel in ("data","region","entities","poi","sublevels"):return "dir"
        if not dim:
            if rel in ("serverconfig","datapacks","playerdata","advancements","stats",PACK.rstrip("/")):return "dir"
            if rel.startswith(PACK) and any(k.startswith(rel[len(PACK):]+"/") for k in PACK_NAMES):return "dir"
            m=EXTDIR.fullmatch(rel)
            if in_sable_regions(m,regions) and (m[3] is None or int(m[3])<=1023):return "dir"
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
    if not dim and in_sable_regions(SLVR.fullmatch(rel),regions):return "slvlr"
    m=SLVS.fullmatch(rel)
    if not dim and in_sable_regions(m,regions) and int(m[3])<=1023:return "slvls"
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
def markers(root,expected,*,schema=1):
    _,_,names,stations,bodies=scope_contract(schema)
    need(type(expected) is dict and set(expected)==set(names),"marker_set")
    data={n:secure_read(root/n,128) for n in names}
    need(data==expected,"marker_bytes")
    return validate_markers(data,schema=schema)
def validate_markers(data,*,schema=1):
    _,_,names,stations,bodies=scope_contract(schema)
    need(type(data) is dict and set(data)==set(names) and all(type(b) is bytes and 0<len(b)<=128 for b in data.values()),"marker_set")
    need(data[".attempt"]==b"ONE CLOSED INSTALL\n","marker_bytes")
    ids=[];slots=[]
    roster=((".cart",1,b""),(".stocks",3,b""),(".camp-stock",2,b""),
       (".train-stock",1,(FLOAT+b"\n")*3),(".crew-train-stock",1,(FLOAT+b"\n")*3),
       (".ground-stock",1,SLOT+b"\n"),(".naval-stock",1,SLOT+b"\n"+(FLOAT+b"\n")*3))
    if schema!=1:roster+=((".sub415-stock",1,SLOT+b"\n"),)
    for n,count,tail in roster:
        raw=data[n];need(re.fullmatch((UUID+b"\n")*count+tail,raw),"marker_format")
        lines=raw.splitlines();ids+=lines[:count]
        if n in (".ground-stock",".naval-stock",".sub415-stock"):
            slot=int(lines[count]);need(slot<(1048576 if schema==1 else sable_roster.PLOT_SIDE**2),"marker_slot");slots.append(slot)
        if n in (".train-stock",".crew-train-stock",".naval-stock"):
            try:valid=all(math.isfinite(float.fromhex(x.decode("ascii"))) for x in lines[-3:])
            except (ValueError,OverflowError):valid=False
            need(valid,"marker_pose")
    need(len(ids)==len(set(ids))==stations and b"00000000-0000-0000-0000-000000000000" not in ids and len(set(slots))==bodies,"marker_identity")
    return data
def scan(world,original,*,schema=1,marker_data=None,lock=True,stale=None):
    _,active_regions,_,_,body_count=scope_contract(schema)
    need((schema==1 and marker_data is None and lock is True or schema in (2,joint.SCHEMA,ground64.SCHEMA) and type(marker_data) is dict) and type(lock) is bool,"scan_contract")
    need(stale is None or schema in (2,joint.SCHEMA,ground64.SCHEMA) and lock is True and type(stale) is dict and not stale,"canonical_scan_contract")
    need(world.is_absolute() and world.resolve()==world and world.is_dir(),"world_root")
    need(type(original) is dict and all(type(k) is str and type(v) is str and re.fullmatch(r"[a-f0-9]{64}",v) for k,v in original.items()),"original_inventory")
    validator=pinned_naval();parser=pinned_stock_nbt();pack=pack_build();need(set(pack)==PACK_NAMES,"pack_set")
    try:observer=sable_roster.Observer(marker_data,parser) if schema!=1 else None
    except sable_roster.Refused as exc:raise Refused(str(exc)) from None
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
                need(family(n,True,schema=schema)=="dir","directory_family");dirs.add(n)
            for name in names:
                p=here/name;n=p.relative_to(world).as_posix()
                need(len(seen)<MAX_ENTRIES and n.casefold() not in seen and p.resolve()==p,"entry_bound")
                seen.add(n.casefold());st=p.lstat()
                need(stat.S_ISREG(st.st_mode) and st.st_nlink==1,"entry_type")
                fam=family(n,False,schema=schema)
                raw=secure_read(p);total+=len(raw);need(total<=CAP and original.get(n)==sha(raw),"world_inventory")
                if fam=="lock":need(lock and raw==bytes.fromhex("e29883"),"lock")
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
                            # No stale/deallocated bytes exported. A canonicalized copy
                            # would need its own qualified cold proof, not this exporter.
                            if not clean:
                                need(stale is not None,"sable_stale_hold")
                                stale[n]={"bytes":len(raw),"sha256":sha(raw)}
                            if count:
                                if fam=="slvlr":activeR.add(n.removesuffix(".slvlr"));countR+=count
                                else:activeS.add(n.rsplit(".",2)[0])
                    except validator.Refused:raise Refused("world_native_format") from None
                if observer is not None:
                    try:observer.observe(n,fam,raw)
                    except sable_roster.Refused as exc:raise Refused(str(exc)) from None
                files[n]={"bytes":len(raw),"sha256":sha(raw)}
        need(visited==set(registered) and len(registered)==len(dirs)+1 and all(dir_stamp(p)==v for p,v in registered.items()),"directory_changed")
    except OSError:raise Refused("world_traversal") from None
    need(set(files)==set(original) and {"level.dat","data/sable_sub_level_occupancy.dat"}<=set(files) and (LOCK in files)==lock,"required_files")
    need(set(COMMAND_NBT)<=set(files),"command_state_missing")
    need({PACK+x for x in PACK_NAMES}=={n for n in files if n.startswith(PACK)},"pack_set")
    need({n.split("/")[2] for n in dirs if n.count("/")==2 and n.startswith("dimensions/ad_astra/")}==DIMS,"dimensions_missing")
    need(countR==body_count and len(activeR)==body_count and activeS==activeR,"sable_occupied")
    need(all(len(activeR & {f'sublevels/r.{x}.{z}' for x,z in group})==1
        for group in active_regions),"sable_active_region")
    if observer is not None:
        try:observer.finish()
        except sable_roster.Refused as exc:raise Refused(str(exc)) from None
    for d in dirs:
        m=EXTDIR.fullmatch(d)
        if m:need(d[:-2]+(".slvls" if m[3] is not None else ".slvlr") in files,"sable_orphan")
    if schema in (joint.SCHEMA,ground64.SCHEMA):joint_inventory_match(files,dirs,lock=lock,contract=ground64 if schema==ground64.SCHEMA else joint)
    return files,dirs
def export(*,source,cold,original,expected_markers,destination,source_commit,source_run):
    return _export(source=source,cold=cold,original=original,expected_markers=expected_markers,destination=destination,source_commit=source_commit,source_run=source_run,schema=1)
def export_eleven(*,source,cold,original,expected_markers,destination,source_commit,source_run,canonical_context=None):
    return _export(source=source,cold=cold,original=original,expected_markers=expected_markers,destination=destination,source_commit=source_commit,source_run=source_run,schema=2,canonical_context=canonical_context)
def export_joint(*,source,cold,original,expected_markers,destination,source_commit,source_run,canonical_context=None):
    return _export(source=source,cold=cold,original=original,expected_markers=expected_markers,destination=destination,source_commit=source_commit,source_run=source_run,schema=joint.SCHEMA,canonical_context=canonical_context)
def export_ground64(*,source,cold,original,expected_markers,destination,source_commit,source_run,ground64_fields,ground64_first_cold,canonical_context=None):
    return _export(source=source,cold=cold,original=original,expected_markers=expected_markers,destination=destination,source_commit=source_commit,source_run=source_run,schema=ground64.SCHEMA,canonical_context=canonical_context,ground64_fields=ground64_fields,ground64_first_cold=ground64_first_cold)
def _export(*,source,cold,original,expected_markers,destination,source_commit,source_run,schema,canonical_context=None,ground64_fields=None,ground64_first_cold=None):
    """Only call after verified native seed+cold and exact runner identity checks.

    destination is a new, empty-by-construction path under the owned runner
    temp directory, separate from both worlds. Never upload the runner root.
    """
    need(re.fullmatch(r"[a-f0-9]{40}",source_commit) and re.fullmatch(r"[1-9][0-9]{0,13}",source_run),"receipt")
    need(all(p.is_absolute() and p.resolve()==p for p in (source,cold,destination)) and source!=cold
         and not any(destination.is_relative_to(p) or p.is_relative_to(destination) for p in (source,cold)),"output_scope")
    _,_,_,stations,bodies=scope_contract(schema)
    if schema==ground64.SCHEMA:
        need(type(ground64_fields) is dict and ground64.valid(dict(ground64_fields,source_commit=source_commit,source_run=source_run)),"ground64_fields")
        need(ground64_fields==ground64.fields(source_commit,source_run,ground64.expected(),ground64.expected(True),ground64.expected(True),ground64_fields['cold_markers_sha256'],ground64_fields['third_cold_markers_sha256']),"ground64_fields")
        import joint_inventory as capture
        from seed_export11_canonical import cold_receipt
        need(isinstance(ground64_first_cold,Path) and ground64_first_cold.is_absolute() and ground64_first_cold.resolve()==ground64_first_cold
             and ground64_first_cold not in (source,cold) and not any(ground64_first_cold.is_relative_to(p) or p.is_relative_to(ground64_first_cold) for p in (source,cold)),"ground64_cold_scope")
        if canonical_context is not None:need(canonical_context[2]==ground64_first_cold,"ground64_cold_scope")
        try:
            actual=ground64.fields(source_commit,source_run,capture.inspect(source/WORLD),capture.inspect(ground64_first_cold/WORLD),capture.inspect(cold/WORLD),
                   cold_receipt(ground64_first_cold,expected_markers,schema=schema),cold_receipt(cold,expected_markers,schema=schema))
        except ValueError:raise Refused("ground64_inventory_hold") from None
        need(actual==ground64_fields,"ground64_fields")
    else:need(ground64_fields is None and ground64_first_cold is None,"ground64_schema")
    # Preserve the historical ten call sequence and result. For 11 read exact
    # seed/cold markers first, so storage roster is bound during scan.
    if schema==1:
        before,dirs=scan(source/WORLD,original)
        marker_data=markers(source,expected_markers);markers(cold,marker_data)
    else:
        marker_data=markers(source,expected_markers,schema=schema);markers(cold,marker_data,schema=schema)
        before,dirs=scan(source/WORLD,original,schema=schema,marker_data=marker_data)
    canonical_receipt=None
    need(canonical_context is None or schema!=1,"canonical_schema")
    if canonical_context is not None:
        from seed_export11_canonical import verified_receipt
        canonical_receipt=verified_receipt(canonical_context,source,cold,original,marker_data,schema=schema)
    entries={"world/"+k:v for k,v in before.items() if k!=LOCK}
    entries.update({"markers/"+k:{"bytes":len(v),"sha256":sha(v)} for k,v in marker_data.items()})
    manifest={"schema":schema,"kind":"closed synthetic seed candidate only","source_commit":source_commit,
      "source_run":source_run,"minecraft":"1.21.1","neoforge":"21.1.268","java":21,"profile":"union",
      "players":0,"clients":0,"routes":0,"player_release":False,"native_seed_cold":True,
      "original_unchanged":True,"files":entries}
    if schema!=1:
        # Exact scoped empty/parent directories needed for post-import scan,
        # excluding empty personal-use directories (no playerdata in export).
        public_dirs=sorted(dirs-{"playerdata","advancements","stats"})
        manifest.update(stations=stations,sable_bodies=bodies,marker_files=len(marker_data),canonical_cold=canonical_receipt is not None,canonical_receipt=canonical_receipt,directories=public_dirs)
    if schema==joint.SCHEMA:
        manifest.update(fixture=joint.FIXTURE,chunks=joint.CHUNKS,landing_points=joint.LANDINGS,sable_overlap=joint.SABLE_OVERLAP,foreign_overlap=joint.FOREIGN_OVERLAP,inventory_run=joint.INVENTORY_RUN,inventory_source=joint.INVENTORY_SOURCE)
    if schema==ground64.SCHEMA:manifest.update(ground64_fields)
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
        if schema==1:
            need(scan(source/WORLD,original)==(before,dirs),"source_changed")
            markers(source,marker_data);markers(cold,marker_data)
        else:
            need(scan(source/WORLD,original,schema=schema,marker_data=marker_data)==(before,dirs),"source_changed")
            markers(source,marker_data,schema=schema);markers(cold,marker_data,schema=schema)
            if canonical_context is not None:
                need(verified_receipt(canonical_context,source,cold,original,marker_data,schema=schema)==canonical_receipt,"canonical_receipt")
        with tarpath.open("rb") as f:archive_sha=hashlib.file_digest(f,"sha256").hexdigest()
        proof={"schema":schema,"source_commit":source_commit,"source_run":source_run,"native_seed_cold":True,
          "source_unchanged":True,"stations":stations,"world_files":len(before)-1,"marker_files":len(marker_data),
          "players":0,"clients":0,"routes":0,"player_release":False,"archive_bytes":tarpath.stat().st_size,
          "archive_sha256":archive_sha,"manifest_sha256":sha(body)}
        if schema!=1:proof.update(sable_bodies=bodies,canonical_cold=canonical_receipt is not None,normalization_pages=len(canonical_receipt["pages"]) if canonical_receipt else 0,directory_count=len(public_dirs))
        if schema==joint.SCHEMA:
            proof.update(fixture=joint.FIXTURE,chunks=joint.CHUNKS,landing_points=joint.LANDINGS,sable_overlap=joint.SABLE_OVERLAP,foreign_overlap=joint.FOREIGN_OVERLAP,inventory_run=joint.INVENTORY_RUN,inventory_source=joint.INVENTORY_SOURCE)
        if schema==ground64.SCHEMA:proof.update(ground64_fields)
        with (destination/"proof.json").open("xb") as f:f.write(json_bytes(proof))
        return proof
    except Exception:
        # Cleanup only the two exact files this invocation owns; leave no
        # partial export artifact eligible for upload.
        for n in ("seed.tar.gz","proof.json"):
            (destination/n).unlink(missing_ok=True)
        destination.rmdir()
        raise

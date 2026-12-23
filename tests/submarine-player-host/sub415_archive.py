"""Closed disposable submarine seed archive contract. No launch, no network,
no player/account payload; exact allowlisted world paths only.
This validates closed metadata, hashes and Sable allocation spans, NOT all
Anvil structures or NBT. The canonical player release gate is independent."""
import hashlib,shutil,re,stat,struct,tarfile,zlib
LIMIT=256<<20;COUNT=4096;OMIT={'session.lock'}
class ArchiveRefusal(ValueError):
    def __init__(self,reason):self.reason=reason
def need(ok,reason="archive_guard"):
    if not ok:raise ArchiveRefusal(reason)

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
DAT={'aeronautics_unloaded_balloons.dat','neoforge_data_attachments.dat','raids.dat','raids_end.dat',
     'sable_sub_level_force_load_tickets.dat','sable_sub_level_occupancy.dat','random_sequences.dat','chunks.dat','scoreboard.dat'}
N=r'(?:0|-?[1-9][0-9]{0,5})'
REG=r'r\.'+N+r'\.'+N
# Exact stock Sable 2.0.6 near-origin empty page family. Native constructor
# initializes sublevels per dimension; do not allow external children or data.
EMPTY_DIM_PAGE=re.compile(r'DIM(?:1|-1)/sublevels/r\.(?:-1|0)\.(?:-1|0)(?:\.slvlr|\.(0|[1-9][0-9]{0,3})\.slvls)')
DIM_SABLE_META=re.compile(r'DIM(?:1|-1)/data/sable_sub_level_(force_load_tickets|occupancy)\.dat')
def empty_dim_metadata(kind,raw):
    # Same exact 1.21.1 DataVersion 3955 envelope as checked naval seed.
    # Tickets: empty TAG_List; occupancy: empty TAG_Long_Array per exact Sable save.
    field=(bytes.fromhex('0900077469636b6574730000000000') if kind=='force_load_tickets'
           else bytes.fromhex('0c00137375625f6c6576656c5f6f63637570616e637900000000'))
    data=bytes.fromhex('0a000464617461')+field+b'\x00'
    version=bytes.fromhex('03000b4461746156657273696f6e00000f73')
    try:
        d=zlib.decompressobj(31);plain=d.decompress(raw,128)
    except zlib.error:raise ArchiveRefusal("non_overworld_sublevel") from None
    need(d.eof and not d.unused_data and not d.unconsumed_tail
         and plain in (b'\x0a\x00\x00'+data+version+b'\x00',b'\x0a\x00\x00'+version+data+b'\x00'),"non_overworld_sublevel")
def world_path(r,is_dir):
    parts=r.split('/')
    need(not any(x.casefold() in ('playerdata','advancements','stats') for x in parts) or
         (is_dir and len(parts)==1 and r in ('playerdata','advancements','stats')),'private_payload')
    if is_dir and r in ('playerdata','advancements','stats','datapacks','serverconfig','DIM1','DIM-1'):return
    if not is_dir and (r in OMIT or r in ('level.dat','level.dat_old','serverconfig/readme.txt')):return
    non_overworld=parts[0] in ('DIM1','DIM-1')
    if non_overworld:parts=parts[1:]
    need(bool(parts),"path_family")
    if is_dir:
        if non_overworld and parts[0]=='sublevels':
            need(len(parts)==1,'non_overworld_sublevel');return
        need((len(parts)==1 and parts[0] in ('data','entities','region','poi','sublevels')) or
             (len(parts)==2 and parts[0]=='sublevels' and re.fullmatch(REG+r'(?:\.[0-9]{1,6})?\.[rs]',parts[1])),'directory_family')
    else:
        need(len(parts)==2,'file_depth')
        kind,name=parts
        if non_overworld and kind=='sublevels':
            m=EMPTY_DIM_PAGE.fullmatch(r)
            need(m is not None and (m[1] is None or int(m[1])<=1023),'non_overworld_sublevel');return
        need((kind=='data' and name in DAT) or
             (kind in ('entities','region','poi') and re.fullmatch(REG+r'\.mca',name)) or
             (kind=='sublevels' and re.fullmatch(REG+r'(?:\.slvlr|\.[0-9]{1,6}\.slvls)',name)),
             {'data':'data_filename','entities':'region_filename','region':'region_filename','poi':'region_filename','sublevels':'sublevel_filename'}.get(kind,'file_family'))
def sable_pages(root,manifest):
    # Exact 2.0.6 4096-byte span header. Region sectors are 128 bytes,
    # storage sectors 4096. Check allocated span bounds and overlap, not NBT.
    occupied={'slvlr':0,'slvls':0}
    for r,(size,_) in manifest.items():
        if not r.startswith('sublevels/') or not r.endswith(('.slvlr','.slvls')):continue
        ext=r.rsplit('.',1)[1];sector=128 if ext=='slvlr' else 4096
        need(size>=4096 and size%sector==0,"sable_page_size")
        with (root/r).open('rb') as f:header=f.read(4096)
        need(len(header)==4096,"sable_header")
        spans=[]
        for (span,) in struct.iter_unpack('>I',header):
            if span==0:continue
            start=span>>8;length=span&255
            need(start>=4096//sector and length>0 and (start+length)*sector<=size,"sable_span_bounds")
            spans.append((start,start+length))
        spans.sort()
        need(all(a[1]<=b[0] for a,b in zip(spans,spans[1:])),"sable_span_overlap")
        occupied[ext]+=len(spans)
    need(all(occupied.values()),"sable_region_empty" if not occupied["slvlr"] else "sable_storage_empty")
def inventory(root, omit=False, world=True):
    need(root.is_dir() and root.resolve()==root and root.is_absolute(),"root")
    out={};total=0;aliases=set();entries=0
    for p in sorted(root.rglob('*')):
        r=p.relative_to(root).as_posix()
        entries+=1
        need(entries<=COUNT and len(r)<=300 and re.fullmatch(r'[A-Za-z0-9_./+!\-]+',r) is not None,'entry_bound_or_name')
        need(r.casefold() not in aliases,"case_alias");aliases.add(r.casefold())
        st=p.lstat()
        need(not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400,'link')
        need(stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode) and st.st_nlink==1,"entry_type_or_link")
        if world:world_path(r,stat.S_ISDIR(st.st_mode))
        if p.is_dir():continue
        if r in OMIT:
            # Minecraft DirectoryLock writes exactly the UTF-8 snowman.
            # Both owning process groups have stopped before this function.
            # Verify/hash these three root lock bytes even when omission is requested.
            need(r=="session.lock" and st.st_size==3,"lock_size")
            with p.open('rb') as f:raw=f.read(4)
            after=p.lstat()
            need(raw==bytes.fromhex('e29883') and
                 (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==
                 (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns),"lock_bytes_or_race")
            if not omit:out[r]=(st.st_size,hashlib.sha256(raw).hexdigest())
            continue
        validated_raw=None
        if world and EMPTY_DIM_PAGE.fullmatch(r):
            need(st.st_size==4096,'non_overworld_sublevel')
            with p.open('rb') as f:raw=f.read(4097)
            need(raw==bytes(4096),'non_overworld_sublevel');validated_raw=raw
        if world and (m:=DIM_SABLE_META.fullmatch(r)):
            need(0<st.st_size<=128,'non_overworld_sublevel')
            with p.open('rb') as f:raw=f.read(129)
            need(len(raw)==st.st_size,'non_overworld_sublevel');empty_dim_metadata(m[1],raw);validated_raw=raw
        if world and r=='serverconfig/readme.txt':need(st.st_size==469 and sha(p)=='b1022ab932f8f0ea0cf78d9f312e95b85a4f96f59ca430e63f9a435e512d1186','serverconfig_readme')
        total+=st.st_size;need(total<=LIMIT and st.st_size<=64<<20,"byte_bound")
        digest=sha(p);after=p.lstat()
        if validated_raw is not None:need(digest==hashlib.sha256(validated_raw).hexdigest(),'file_race')
        need((st.st_ino,st.st_size,st.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),"file_race")
        out[r]=(st.st_size,digest)
    return out
def stage_world(source, target):
    before=inventory(source)
    need(not target.exists());target.mkdir()
    wanted=inventory(source,True)
    need('level.dat' in wanted)
    for r in wanted:
        p=target/r;p.parent.mkdir(parents=True,exist_ok=True)
        with (source/r).open('rb') as src,p.open('xb') as dst:shutil.copyfileobj(src,dst,1<<20)
    need(inventory(target)==wanted and inventory(source)==before,"copy_hash_mismatch")
    sable_pages(target,wanted)
    return wanted
def archive(source,target):
    # Source is the cleaned copy, not the live or original seed.
    before=inventory(source)
    need(not target.exists() and 'level.dat' in before and 'session.lock' not in before);sable_pages(source,before)
    with tarfile.open(target,'x:gz',format=tarfile.PAX_FORMAT) as tar:
        for r,(n,d) in sorted(before.items()):
            info=tarfile.TarInfo(r);info.size=n;info.mode=0o600
            with (source/r).open('rb') as f:tar.addfile(info,f)
    need(inventory(source)==before,"archive_source_drift")
    return before
def extract_verified(path,target,expected):
    need(not target.exists());target.mkdir()
    with tarfile.open(path,'r:gz') as tar:
        seen=set()
        for member in tar:
            r=member.name
            need(r in expected and r not in seen and member.isreg() and member.size==expected[r][0],"tar_member_mismatch");seen.add(r)
            dest=target/r;dest.parent.mkdir(parents=True,exist_ok=True)
            with tar.extractfile(member) as a,dest.open('xb') as b:shutil.copyfileobj(a,b,1<<20)
        need(seen==set(expected),"tar_member_missing")
    need(inventory(target)==expected and "session.lock" not in expected,"extract_hash_mismatch");sable_pages(target,expected)

"""Closed disposable neutral weather seed archive contract. No launch, no network,
no player/account payload; exact allowlisted world paths only.
This validates closed metadata, hashes and absence of Sable occupied allocation spans, NOT all
Anvil structures or NBT. The canonical player release gate is independent."""
import hashlib,shutil,re,stat,struct,tarfile,os
LIMIT=256<<20;COUNT=4096;OMIT={'session.lock'}
EMPTY_NATIVE_DIM_DIRS=frozenset({'DIM1/sublevels','DIM-1/sublevels'})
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
        # Exact Sable 2.0.6 constructor creates this directory for each
        # ServerLevel even without any assembled body. Inventory below
        # independently verifies it is empty; no file/child is admitted.
        if r in EMPTY_NATIVE_DIM_DIRS:return
        need(not (non_overworld and parts[0]=='sublevels'),'non_overworld_sublevel')
        need((len(parts)==1 and parts[0] in ('data','entities','region','poi','sublevels')) or
             (len(parts)==2 and parts[0]=='sublevels' and re.fullmatch(REG+r'(?:\.[0-9]{1,6})?\.[rs]',parts[1])),'directory_family')
    else:
        need(len(parts)==2,'file_depth')
        kind,name=parts
        need(not (non_overworld and kind=='sublevels'),'non_overworld_sublevel')
        need((kind=='data' and name in DAT) or
             (kind in ('entities','region','poi') and re.fullmatch(REG+r'\.mca',name)) or
             (kind=='sublevels' and re.fullmatch(REG+r'(?:\.slvlr|\.[0-9]{1,6}\.slvls)',name)),
             {'data':'data_filename','entities':'region_filename','region':'region_filename','poi':'region_filename','sublevels':'sublevel_filename'}.get(kind,'file_family'))
def sable_pages(root,manifest):
    # This fixture never assembles a Sable body. If the empty Core creates
    # Sable page files, accept only the canonical zero 4096-byte header with
    # no extra payload. Never archive unallocated arbitrary storage.
    for r,(size,_) in manifest.items():
        if not r.startswith('sublevels/') or not r.endswith(('.slvlr','.slvls')):continue
        need(size==4096,"sable_unexpected_body")
        with (root/r).open('rb') as f:raw=f.read(4097)
        need(raw==bytes(4096),"sable_unexpected_body")
def strict_paths(root):
    # A missing/unreadable subtree is a refusal, not an empty directory.
    def fail(_):raise ArchiveRefusal("traversal_io")
    for parent,dirs,names in os.walk(root,followlinks=False,onerror=fail):
        here=root.__class__(parent)
        need(here.resolve()==here and len(here.relative_to(root).parts)<=128,"traversal_root")
        for name in sorted(dirs+names):yield here/name

def verify_empty_native_dim_dir(p,st):
    # Only the caller's two exact native directory paths may reach here.
    need(stat.S_ISDIR(st.st_mode) and not stat.S_ISLNK(st.st_mode) and p.resolve()==p,
         "non_overworld_sublevel")
    # Do not dereference a replacement link even if a stopped fixture
    # unexpectedly changes during recheck.
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
    def same(a,b):
        return (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mtime_ns,b.st_ctime_ns)
    try:
        fd=os.open(p,flags)
        try:
            opened=os.fstat(fd)
            need(stat.S_ISDIR(opened.st_mode) and same(st,opened),"non_overworld_sublevel_race")
            with os.scandir(fd) as entries:
                need(next(entries,None) is None,"non_overworld_sublevel_nonempty")
            after=p.lstat()
            need(stat.S_ISDIR(after.st_mode) and p.resolve()==p and same(st,after) and same(st,os.fstat(fd)),
                 "non_overworld_sublevel_race")
        finally:os.close(fd)
    except OSError:raise ArchiveRefusal("non_overworld_sublevel_io") from None

def inventory(root, omit=False, world=True):
    need(root.is_dir() and root.resolve()==root and root.is_absolute(),"root")
    root_before=root.lstat()
    out={};total=0;aliases=set();entries=0
    for p in strict_paths(root):
        r=p.relative_to(root).as_posix()
        entries+=1
        need(entries<=COUNT and len(r)<=300 and re.fullmatch(r'[A-Za-z0-9_./+!\-]+',r) is not None,'entry_bound_or_name')
        need(r.casefold() not in aliases,"case_alias");aliases.add(r.casefold())
        st=p.lstat()
        need(not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400,'link')
        need(stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode) and st.st_nlink==1,"entry_type_or_link")
        if world:
            if r in EMPTY_NATIVE_DIM_DIRS:verify_empty_native_dim_dir(p,st)
            world_path(r,stat.S_ISDIR(st.st_mode))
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
        if world and r=='serverconfig/readme.txt':need(st.st_size==469 and sha(p)=='b1022ab932f8f0ea0cf78d9f312e95b85a4f96f59ca430e63f9a435e512d1186','serverconfig_readme')
        total+=st.st_size;need(total<=LIMIT and st.st_size<=64<<20,"byte_bound")
        digest=sha(p);after=p.lstat()
        need(stat.S_ISREG(after.st_mode) and after.st_nlink==1 and (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns),"file_race")
        out[r]=(st.st_size,digest)
    root_after=root.lstat()
    need(stat.S_ISDIR(root_after.st_mode) and (root_before.st_dev,root_before.st_ino,root_before.st_mtime_ns,root_before.st_ctime_ns)==(root_after.st_dev,root_after.st_ino,root_after.st_mtime_ns,root_after.st_ctime_ns) and root.resolve()==root,"traversal_root")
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

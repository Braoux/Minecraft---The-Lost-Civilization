#!/usr/bin/env python3
"""Create Train290 closed synthetic-world gate only. No raw content/log export.
Private cold-copy policy differs from public export; neither is release authority."""
import hashlib,os,re,stat,struct,zlib,shutil
from pathlib import Path
CAP=256<<20;MAX_FILE=64<<20;MAX_ENTRIES=4096
LOCK="session.lock";LOCK_BYTES=bytes.fromhex("e29883")
NOTICE="serverconfig/readme.txt";NOTICE_HASH="b1022ab932f8f0ea0cf78d9f312e95b85a4f96f59ca430e63f9a435e512d1186"
# Exact names from the pinned mod registration and observed synthetic Core,
# not arbitrary data/*.dat or TOML files.
DATA=frozenset(("chunks.dat","random_sequences.dat","raids.dat","raids_end.dat",
 "neoforge_data_attachments.dat","aeronautics_unloaded_balloons.dat",
 "sable_sub_level_force_load_tickets.dat","sable_sub_level_occupancy.dat",
 "create_tracks.dat","scoreboard.dat"))
PRIVATE_TOML=frozenset()
DIMS=frozenset(("DIM-1","DIM1"))
REG=r"(?:0|-?[1-9][0-9]{0,4})"
SREG=r"(?:-1|0)"
IDX=r"(?:0|[1-9][0-9]{0,3})"
MCA=re.compile(r"(?:region|entities|poi)/r\.("+REG+r")\.("+REG+r")\.mca")
SLVR=re.compile(r"sublevels/r\.("+SREG+r")\.("+SREG+r")\.slvlr")
SLVS=re.compile(r"sublevels/r\.("+SREG+r")\.("+SREG+r")\.("+IDX+r")\.slvls")
EXTDIR=re.compile(r"sublevels/r\.("+SREG+r")\.("+SREG+r")(?:\.("+IDX+r")\.s|\.r)")
FORBIDDEN=frozenset(("playerdata","advancements","stats","logs","crash-reports","usercache.json","ops.json","whitelist.json","banned-players.json","banned-ips.json"))
ILLEGAL_KEY=re.compile(r"secret|token|password|api[_-]?key|credential|username|user[_-]?name|private[_-]?key",re.I)
class Refused(ValueError):pass
def need(v,reason):
 if not v:raise Refused(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def parts(name):
 need(type(name) is str and 1<=len(name)<=240 and bool(re.fullmatch(r"[A-Za-z0-9._/-]+",name)),"WORLD_PATH")
 x=name.split("/")
 need(all(k not in ("",".","..") and not k.endswith(".") and k.split(".")[0].upper() not in {"CON","PRN","AUX","NUL",*[f"COM{i}" for i in range(1,10)],*[f"LPT{i}" for i in range(1,10)]} for k in x),"WORLD_PATH")
 # The generated empty root playerdata directory is handled explicitly as
 # a directory only. Every file, child, alias or other personal path refuses.
 need(x==["playerdata"] or not any(k.casefold() in FORBIDDEN for k in x),"WORLD_PLAYER_OR_LOG")
 return x
def scoped(name):
 x=parts(name);dimension=""
 if x[0] in DIMS:
  dimension=x[0]+"/";x=x[1:]
 elif x[0].casefold() in {"dim-1","dim1","dimensions"}:raise Refused("WORLD_UNKNOWN_DIMENSION")
 return dimension,"/".join(x)
def allowed_dir(name):
 dim,rel=scoped(name)
 if dim and not rel:return True
 if rel in ("data","region","entities","poi","sublevels"):return True
 if not dim and rel in ("serverconfig","datapacks","playerdata"):return True
 m=EXTDIR.fullmatch(rel)
 if m and (m[3] is None or int(m[3])<=1023):return True
 return False
def family(name):
 dim,rel=scoped(name)
 if not dim and rel in ("level.dat","level.dat_old"):return "nbt"
 if not dim and rel==LOCK:return "lock"
 if not dim and rel==NOTICE:return "notice"
 if not dim and rel in PRIVATE_TOML:return "private_toml"
 if rel.startswith("data/"):
  name=rel.split("/",1)[1]
  need(name in DATA and (name!="create_tracks.dat" or not dim),"WORLD_UNKNOWN_DATA");return "nbt"
 m=MCA.fullmatch(rel)
 if m:
  need(all(abs(int(k))<=65535 for k in m.groups()),"WORLD_REGION_RANGE");return "mca"
 if SLVR.fullmatch(rel):return "slvlr"
 m=SLVS.fullmatch(rel)
 if m:
  need(int(m[3])<=1023,"WORLD_SUBLEVEL_STORAGE_INDEX");return "slvls"
 if rel.startswith("sublevels/"):raise Refused("WORLD_UNKNOWN_SUBLEVELS")
 if rel.startswith("serverconfig/"):raise Refused("WORLD_UNKNOWN_CONFIG")
 if rel.startswith("datapacks/"):raise Refused("WORLD_UNKNOWN_DATAPACK")
 if rel=="playerdata":raise Refused("WORLD_PLAYER_OR_LOG")
 raise Refused("WORLD_UNKNOWN_FILE")
def gzip_nbt(raw):
 # Native storage uses GZIP NBT. Bound expansion, validate CRC and one
 # complete member, not the semantic contents of arbitrary NBT.
 need(type(raw) is bytes and raw[:3]==b"\x1f\x8b\x08","WORLD_NBT_HEADER")
 try:
  d=zlib.decompressobj(31);plain=d.decompress(raw,8*1024*1024+1)
 except zlib.error:raise Refused("WORLD_NBT_GZIP") from None
 need(d.eof and not d.unused_data and not d.unconsumed_tail and len(plain)<=8*1024*1024
      and len(plain)>=4 and plain[:3]==b"\x0a\x00\x00","WORLD_NBT_GZIP")
def verify_page(raw,fam):
 # Sable exact 2.0.6 uses 4096-byte span header, sector size 128 (.slvlr)
 # or 4096 (.slvls), start high 24 bits, count low 8, type0 internal GZIP NBT.
 sector=128 if fam=="slvlr" else 4096
 need(type(raw) is bytes and len(raw)>=4096 and len(raw)%sector==0,"WORLD_SABLE_LENGTH")
 total=len(raw)//sector;header=4096//sector;used=set(range(header));count=0;clean=True
 for i in range(1024):
  span=struct.unpack_from(">I",raw,4*i)[0]
  if not span:continue
  start=span>>8;length=span&255
  need(start>=header and 0<length and start+length<=total and not any(k in used for k in range(start,start+length)),"WORLD_SABLE_SPAN")
  used.update(range(start,start+length));count+=1
  off=start*sector;size=struct.unpack_from(">I",raw,off)[0]
  need(2<=size<=length*sector-4 and raw[off+4]==0,"WORLD_SABLE_EXTERNAL_OR_RECORD")
  gzip_nbt(raw[off+5:off+4+size])
  if any(raw[off+4+size:(start+length)*sector]):clean=False
 if not count:need(raw==bytes(4096),"WORLD_SABLE_EMPTY_PAGE")
 else:
  for i in range(header,total):
   if i not in used and any(raw[i*sector:(i+1)*sector]):clean=False
 return count,clean
def verify_mca(raw):
 need(type(raw) is bytes and len(raw)>=8192 and len(raw)%4096==0,"WORLD_MCA_LENGTH")
 total=len(raw)//4096;used={0,1}
 for i in range(1024):
  span=struct.unpack_from(">I",raw,4*i)[0]
  if not span:continue
  start=span>>8;length=span&255
  need(start>=2 and 0<length and start+length<=total and not any(k in used for k in range(start,start+length)),"WORLD_MCA_SPAN")
  used.update(range(start,start+length))
  off=start*4096;size=struct.unpack_from(">I",raw,off)[0]
  # No external .mcc/reference. Known MC compression only.
  need(2<=size<=length*4096-4 and raw[off+4] in (1,2,3,4),"WORLD_MCA_EXTERNAL_OR_RECORD")
def verify_member(name,raw):
 fam=family(name);hold=None;active=0
 if fam=="lock":need(raw==LOCK_BYTES,"WORLD_LOCK_BYTES")
 elif fam=="notice":need(len(raw)==469 and sha(raw)==NOTICE_HASH,"WORLD_README_PIN")
 elif fam=="nbt":gzip_nbt(raw)
 elif fam=="mca":
  # Vanilla 1.21.1 RegionFile can create a zero-byte entity/POI file
  # without a chunk write. Preserve those exact bytes only. No zero terrain,
  # arbitrary path, nonzero truncated header, or external record waiver.
  _,rel=scoped(name)
  if type(raw) is bytes and raw==b"" and rel.split("/",1)[0] in ("entities","poi"):pass
  else:verify_mca(raw)
 elif fam in ("slvlr","slvls"):
  active,clean=verify_page(raw,fam)
  if not clean:hold="WORLD_SABLE_STALE_PRIVATE_ONLY"
 
 return fam,active,hold
def secure_read(path,cap=MAX_FILE):
 need(path.resolve()==path and not path.is_symlink(),"WORLD_LINK")
 st=path.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=cap,"WORLD_FILE_SIZE")
 fd=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
 with os.fdopen(fd,"rb") as f:
  x=os.fstat(f.fileno());need((st.st_dev,st.st_ino,st.st_size)==(x.st_dev,x.st_ino,x.st_size),"WORLD_RACE")
  data=f.read(cap+1);need(len(data)==st.st_size,"WORLD_RACE")
 after=path.lstat();need((st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns),"WORLD_RACE")
 return data
def walk_error(_):raise Refused("WORLD_TRAVERSAL")
def snapshot(world,expect_lock):
 need(type(expect_lock) is bool and world.is_absolute() and world.resolve()==world and world.is_dir() and not world.is_symlink(),"WORLD_ROOT")
 out={};dirs=set();fold=set();total=count=0;holds=set()
 def register(rel):
  nonlocal count
  count+=1;need(count<=MAX_ENTRIES and rel.casefold() not in fold,"WORLD_CASE_OR_COUNT");fold.add(rel.casefold())
 try:
  for parent,ds,fs,fd in os.fwalk(world,topdown=True,onerror=walk_error,follow_symlinks=False):
   current=Path(parent);need(current.is_relative_to(world) and current.resolve()==current,"WORLD_LINK")
   for d in ds:
    p=current/d;rel=p.relative_to(world).as_posix();register(rel)
    st=os.stat(d,dir_fd=fd,follow_symlinks=False)
    need(stat.S_ISDIR(st.st_mode) and p.resolve()==p and not p.is_symlink(),"WORLD_LINK")
    need(allowed_dir(rel),"WORLD_UNKNOWN_DIR");dirs.add(rel)
   for f in fs:
    p=current/f;rel=p.relative_to(world).as_posix();register(rel)
    st=os.stat(f,dir_fd=fd,follow_symlinks=False)
    need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=MAX_FILE and p.resolve()==p,"WORLD_FILE_SIZE")
    fam=family(rel)
    cap=65536 if fam=="private_toml" else 469 if fam=="notice" else 3 if fam=="lock" else MAX_FILE
    raw=secure_read(p,cap);total+=len(raw);need(total<=CAP,"WORLD_SIZE")
    try:fam,count_active,hold=verify_member(rel,raw)
    except Refused as exc:
     if str(exc)=="WORLD_MCA_LENGTH" and fam=="mca":
      _,member=scoped(rel)
      exc.mca_length=(member.split("/",1)[0],len(raw),sha(raw),sha(rel.encode("ascii")))
     raise
    if hold:holds.add(hold)
    dim,n=scoped(rel)
    if fam in ("slvlr","slvls"):
      need(not count_active and raw==bytes(4096),"WORLD_UNEXPECTED_SABLE_BODY")
    out[rel]={"bytes":len(raw),"sha256":sha(raw)}
 except OSError:raise Refused("WORLD_TRAVERSAL") from None
 need("level.dat" in out and ((LOCK in out)==expect_lock),"WORLD_REQUIRED_FILES")
 # Exact upstream RailwaySavedData file in overworld is mandatory; the
 # independent cold Java guard establishes native graph and UUID, not this parser.
 need("data/create_tracks.dat" in out,"WORLD_NO_CREATE_TRACKS")
 for d in dirs:
  dim,rel=scoped(d);m=EXTDIR.fullmatch(rel)
  if m:
   corresponding=dim+rel[:-2]+(".slvls" if m[3] is not None else ".slvlr")
   need(corresponding in out,"WORLD_ORPHAN_EXTERNAL_DIR")
 # An empty lower-case default playerdata directory may be created by
 # vanilla before any player exists; it is never archived, nor any entries
 # under it. Empty datapacks/dimension dirs are likewise only directory metadata.
 return {"files":dict(sorted(out.items())),"dirs":sorted(dirs),"export_hold":sorted(holds)}
def without_lock(s):
 need(LOCK in s["files"] and s["files"][LOCK]=={"bytes":3,"sha256":sha(LOCK_BYTES)},"WORLD_LOCK_BYTES")
 return {"files":{k:v for k,v in s["files"].items() if k!=LOCK},"dirs":s["dirs"],"export_hold":s["export_hold"]}
def export_index(s):
 # File-only index. No session.lock, empty playerdata directory or raw logs.
 # Unknown configs, stale pages, unrecognized paths are refused.
 need(not s["export_hold"],"WORLD_EXPORT_HELD")
 return without_lock(s)["files"]
def clone_without_lock(source,target,expected):
 # The source has stopped and its exact lock was verified. Omit
 # only that root lock in the new clone; never alter or unlink the source.
 need(not target.exists() and not target.is_symlink() and source.resolve()==source,"WORLD_CLONE_TARGET")
 need(snapshot(source,True)==expected,"WORLD_SOURCE_CHANGED")
 def ignore(directory,names):
  if Path(directory)==source:
   need(LOCK in names,"WORLD_LOCK_MISSING")
   return {LOCK}
  return set()
 shutil.copytree(source,target,ignore=ignore)
 need(snapshot(target,False)==without_lock(expected),"WORLD_CLONE_MISMATCH")
 need(snapshot(source,True)==expected,"WORLD_SOURCE_CHANGED")
 return True

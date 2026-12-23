"""Private local closed-backup receipt. No Docker, start/stop, or migration authority."""
from dataclasses import dataclass
from datetime import datetime
import builtins
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import types

HEX=re.compile(r"[a-f0-9]{64}")
LINEAGE=re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
VER=re.compile(r"(?:0|[1-9][0-9]{0,5})(?:\.(?:0|[1-9][0-9]{0,5})){2}")
NAME=re.compile(r"alpha-[0-9]{8}-[0-9]{6}-[a-f0-9]{8}\.tar")
TIMESTAMP=re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,9})?Z")
MAX_TAR=8*1024**3
MAX_RECEIPT=4096
TAR_HELPER_SHA="867ad7960e978374b270b7e756b9972d870b359f72aee9a25452be8bb5ca1643"
WORLD_HELPER_SHA="5dac02a80698313cf15242402254c93305df47f4d5fef4b0d3017f42d3da7051"
_SUPPORT=None
KIND="tlc-local-closed-backup-receipt"
LIMIT="local-proof-not-signature; no-migration-authority"
REQUIRED={"schema","kind","release_version","lineage","release_manifest_sha256",
          "pack_sha256","archive_name","archive_bytes","archive_sha256","closed_proof","limit"}

class Refused(ValueError): pass
class ResultUncertain(OSError): pass

def need(test):
    if not test:raise Refused("closed backup receipt refused")
def hx(value):
    return type(value) is str and HEX.fullmatch(value) is not None
def matches(p,v):
    return type(v) is str and p.fullmatch(v) is not None
def digest(b):return hashlib.sha256(b).hexdigest()
def canonical(d):
    return (json.dumps(d,sort_keys=True,ensure_ascii=True,separators=(",",":"))+"\n").encode("ascii")
def instant(value):
    need(matches(TIMESTAMP,value))
    stem,sep,tail=value[:-1].partition(".")
    return datetime.fromisoformat(stem),int(tail.ljust(9,"0")) if sep else 0

def distinct(rows):
    out={}
    for k,v in rows:
        need(k not in out);out[k]=v
    return out

@dataclass(frozen=True)
class ClosedObservation:
    # Private in-memory binding. Never serialize this object as a receipt.
    container_id:str
    volume:str
    started_at:str
    finished_at:str
    release_version:str
    lineage:str
    manifest_sha256:str
    pack_sha256:str
    config_object_sha256:str
    lineage_observation_sha256:str
    stopped:bool
    exit_code:int

    def validate(self):
        need(all(hx(v) for v in (self.container_id,self.manifest_sha256,self.pack_sha256,
                                  self.config_object_sha256,self.lineage_observation_sha256))
             and matches(LINEAGE,self.volume) and matches(LINEAGE,self.lineage)
             and matches(VER,self.release_version) and matches(TIMESTAMP,self.started_at)
             and matches(TIMESTAMP,self.finished_at) and not self.started_at.startswith("0001-")
             and not self.finished_at.startswith("0001-")
             and self.stopped is True and type(self.exit_code) is int and self.exit_code==0)
        need(instant(self.finished_at)>=instant(self.started_at))
        return self

    def epoch_commitment(self):
        return digest(b"TLC-CLOSED-BACKUP-EPOCH-V1\0"+canonical([
            self.container_id,self.volume,self.started_at,self.finished_at,self.release_version,self.lineage,
            self.manifest_sha256,self.pack_sha256,self.config_object_sha256,self.lineage_observation_sha256,
            self.stopped,self.exit_code]))

def ancestor_guard(path,may_absent_leaf=False):
    """No link/reparse endpoints, including parents. Caller still owns path exclusively."""
    need(path.is_absolute() and path.resolve()==path)
    for p in reversed((path,*path.parents)):
        if may_absent_leaf and p==path and not os.path.lexists(p):continue
        info=p.lstat()
        need(not stat.S_ISLNK(info.st_mode) and not getattr(info,"st_file_attributes",0)&0x400
             and (p==path or stat.S_ISDIR(info.st_mode)))
    return path

def regular_stat(st,cap):
    need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and not getattr(st,"st_file_attributes",0)&0x400
         and type(st.st_ino) is int and st.st_ino>0 and 0<st.st_size<=cap)
    return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_mode,st.st_nlink)

def posix_open(path):
    need(os.name=="posix" and hasattr(os,"O_NOFOLLOW"))
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|getattr(os,"O_NONBLOCK",0))
    try:return os.fdopen(fd,"rb")
    except (OSError,ValueError,TypeError):
        os.close(fd);raise

def support_bytes(path,sha):
    # Bootstrap modules by exact digest, before executing any bytes. On Windows only these
    # read-only code pins use pathname snapshots; archive/receipt/sidecar use native handles.
    path=ancestor_guard(path)
    old=regular_stat(path.lstat(),65536)
    stream=path.open("rb") if os.name=="nt" else posix_open(path)
    with stream as f:
        if os.name=="posix":need(regular_stat(os.fstat(f.fileno()),65536)==old)
        raw=f.read(65537)
        if os.name=="posix":need(regular_stat(os.fstat(f.fileno()),65536)==old)
        need(regular_stat(ancestor_guard(path).lstat(),65536)==old and len(raw)==old[2]
             and digest(raw)==sha)
    return raw

def support():
    global _SUPPORT
    if _SUPPORT is None:
        here=Path(__file__).resolve().parent
        world_file=here/"world_backup.py";tar_file=here/"alpha_tar_restore.py"
        world_raw=support_bytes(world_file,WORLD_HELPER_SHA)
        tar_raw=support_bytes(tar_file,TAR_HELPER_SHA)
        world=types.ModuleType("tlc_receipt_world_backup");world.__file__=str(world_file)
        restore=types.ModuleType("tlc_receipt_alpha_tar_restore");restore.__file__=str(tar_file)
        exec(compile(world_raw,str(world_file),"exec"),world.__dict__)
        def import_bound(name,globals=None,locals=None,fromlist=(),level=0):
            if name=="world_backup" and level==0:return world
            return builtins.__import__(name,globals,locals,fromlist,level)
        restore.__dict__["__builtins__"]=dict(vars(builtins),__import__=import_bound)
        exec(compile(tar_raw,str(tar_file),"exec"),restore.__dict__)
        _SUPPORT=(world,restore)
    return _SUPPORT

def observe_file(path,cap,read):
    path=ancestor_guard(Path(path))
    world,restore=support()
    path=world.safe_path(path)
    st=path.lstat();start=regular_stat(st,cap)
    if os.name=="nt":
        with restore.open_source(path) as f:
            native=restore.windows_api().snapshot(f)
            need(native[2]==start[2])
            restore.windows_unchanged(path,st,f,native)
            raw=f.read(cap+1) if read else None
            restore.windows_unchanged(path,st,f,native)
            end=regular_stat(ancestor_guard(path).lstat(),cap)
            need(start==end and (not read or len(raw)==start[2]))
            return raw,(*start,native)
    else:
        with posix_open(path) as f:
            need(regular_stat(os.fstat(f.fileno()),cap)==start)
            raw=f.read(cap+1) if read else None
            need(regular_stat(os.fstat(f.fileno()),cap)==start
                 and regular_stat(ancestor_guard(path).lstat(),cap)==start
                 and (not read or len(raw)==start[2]))
            return raw,start

def token(path,cap):
    return observe_file(path,cap,False)[1]

def small_read(path,cap):
    return observe_file(path,cap,True)

def directory(folder,may_absent=False):
    ancestor_guard(folder,may_absent_leaf=may_absent)
    if not os.path.lexists(folder):
        need(may_absent and folder.parent.is_dir() and folder.parent.resolve()==folder.parent)
        return False
    st=folder.lstat()
    need(stat.S_ISDIR(st.st_mode) and not getattr(st,"st_file_attributes",0)&0x400)
    return True

def prior_names(folder):
    if not directory(folder,may_absent=True):return set()
    seen=set()
    with os.scandir(folder) as entries:
        for i,row in enumerate(entries):
            need(i<100000)
            seen.add(row.name.casefold())
    return seen

def sidecar_for(archive):
    return archive.with_name(archive.name+".sha256")

def receipt_for(archive):
    return archive.with_name(archive.name+".receipt.json")

def inspect_backup(archive,declared,folder):
    need(isinstance(archive,Path) and archive.parent==folder and matches(NAME,archive.name) and hx(declared))
    arc=token(archive,MAX_TAR)
    need(arc[2]%512==0)
    side,sc=small_read(sidecar_for(archive),MAX_RECEIPT)
    need(side in ((declared+"  "+archive.name+"\n").encode("ascii"),
                  (declared+"  "+archive.name+"\r\n").encode("ascii")))
    return arc,sc

def receipt_for_evidence(before,archive_name,archive_bytes,archive_sha256):
    before.validate()
    return validate({
        "schema":1,"kind":KIND,"release_version":before.release_version,"lineage":before.lineage,
        "release_manifest_sha256":before.manifest_sha256,"pack_sha256":before.pack_sha256,
        "archive_name":archive_name,"archive_bytes":archive_bytes,"archive_sha256":archive_sha256,
        "closed_proof":{"epoch_sha256":before.epoch_commitment(),"exit_code":0,
                        "same_scope_before_after":True,"tar_verified":True},
        "limit":LIMIT})

def validate(d):
    need(type(d) is dict and set(d)==REQUIRED and type(d["schema"]) is int and d["schema"]==1
         and d["kind"]==KIND and d["limit"]==LIMIT and matches(VER,d["release_version"])
         and matches(LINEAGE,d["lineage"]) and matches(NAME,d["archive_name"])
         and all(hx(d[k]) for k in ("release_manifest_sha256","pack_sha256","archive_sha256"))
         and type(d["archive_bytes"]) is int and 0<d["archive_bytes"]<=MAX_TAR
         and d["archive_bytes"]%512==0)
    evidence=d["closed_proof"]
    need(type(evidence) is dict and set(evidence)=={"epoch_sha256","exit_code","same_scope_before_after","tar_verified"}
         and hx(evidence["epoch_sha256"]) and type(evidence["exit_code"]) is int and evidence["exit_code"]==0
         and evidence["same_scope_before_after"] is True and evidence["tar_verified"] is True)
    return d

def parse_receipt(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_RECEIPT)
    d=validate(json.loads(raw,object_pairs_hook=distinct))
    need(raw==canonical(d))
    return d

def publish(path,raw):
    """Atomic visibility with no clobber: create and fsync sibling, then hardlink new name."""
    path=Path(path);folder=path.parent
    need(path.is_absolute() and directory(folder))
    need(not os.path.lexists(path) and path.name.casefold() not in prior_names(folder) and len(raw)<=MAX_RECEIPT)
    fd,tmp=tempfile.mkstemp(prefix=".receipt-",suffix=".part",dir=folder)
    tmp=Path(tmp);linked=False
    try:
        try:
            stream=os.fdopen(fd,"wb")
        except (OSError,ValueError,TypeError):
            os.close(fd);raise
        with stream as f:
            if os.name!="nt":os.fchmod(f.fileno(),0o600)
            f.write(raw);f.flush();os.fsync(f.fileno())
        need(small_read(tmp,MAX_RECEIPT)[0]==raw)
        # os.link is atomic create-only, unlike os.replace. No fallback on unsupported filesystem.
        need(path.name.casefold() not in prior_names(folder))
        os.link(tmp,path)
        linked=True
        tmp.unlink()
        need(small_read(path,MAX_RECEIPT)[0]==raw)
    except (OSError,ValueError,TypeError):
        if linked:raise ResultUncertain("receipt publication uncertain; inspect without overwriting") from None
        raise
    finally:
        if os.path.lexists(tmp):
            try:tmp.unlink()
            except OSError:
                if linked:raise ResultUncertain("receipt publication uncertain; inspect without overwriting") from None
                raise

def exact_verify_tar(archive,sha):
    """Call pinned #359 verify-only in-process; no extraction and no debug output."""
    need(isinstance(archive,Path) and hx(sha))
    _,restore=support()
    result=restore.verify_or_restore(archive,destination=None,expected=sha)
    need(type(result) is dict and set(result)=={"files","bytes","session_lock_omitted"}
         and type(result["files"]) is int and result["files"]>=1
         and type(result["bytes"]) is int and result["bytes"]>=1
         and type(result["session_lock_omitted"]) is bool)
    return True

def make_receipt(folder,observe_closed,backup_closed,verify_tar):
    """Trusted caller holds exact project lock over this invocation and owns all four inputs.

    observe_closed: returns a fresh authoritative ClosedObservation, or raises.
    backup_closed: accepts exact ClosedObservation, returns final (Path,digest) from audited backup.
    verify_tar: exact audited #359 verification, expected pin and no extraction; return True only on success.
    Calling this callback API with mocks is not evidence or authorization; no interactive CLI exists.
    """
    folder=Path(folder)
    occupied=prior_names(folder)
    before=observe_closed();need(type(before) is ClosedObservation);before.validate()
    archive,sha=backup_closed(before)
    need(directory(folder))
    seal=inspect_backup(archive,sha,folder)
    need(not {p.name.casefold() for p in (archive,sidecar_for(archive),receipt_for(archive))}&occupied)
    need(verify_tar(archive,sha) is True)
    need(inspect_backup(archive,sha,folder)==seal)
    after=observe_closed();need(type(after) is ClosedObservation and after.validate()==before)
    need(inspect_backup(archive,sha,folder)==seal)
    target=receipt_for(archive)
    raw=canonical(receipt_for_evidence(before,archive.name,seal[0][2],sha))
    publish(target,raw)
    return target

def verify_receipt_locally(path,archive,verify_tar):
    """Check exact receipt binding and independently rerun TAR validation. Not an authority check."""
    need(path==receipt_for(archive))
    raw,receipt_id=small_read(path,MAX_RECEIPT);d=parse_receipt(raw)
    need(archive.name==d["archive_name"])
    seal=inspect_backup(archive,d["archive_sha256"],archive.parent)
    need(seal[0][2]==d["archive_bytes"])
    need(verify_tar(archive,d["archive_sha256"]) is True)
    need(inspect_backup(archive,d["archive_sha256"],archive.parent)==seal
         and small_read(path,MAX_RECEIPT)==(raw,receipt_id))
    return d

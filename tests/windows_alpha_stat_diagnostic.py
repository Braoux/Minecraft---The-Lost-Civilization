"""Synthetic stdlib-only diagnostic: no supplied paths, no restore, and no raw identifiers."""
import ctypes
from ctypes import wintypes
import io
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import time

FIELDS=("st_dev","st_ino","st_size","st_mtime_ns","st_ctime_ns","st_birthtime_ns","st_nlink")
EPOCH_WIN100NS=116444736000000000

class FileIdInfo(ctypes.Structure):
    _fields_=[("volume",ctypes.c_uint64),("file_id",ctypes.c_ubyte*16)]

class FileBasicInfo(ctypes.Structure):
    _fields_=[("created",ctypes.c_int64),("access",ctypes.c_int64),("write",ctypes.c_int64),
              ("change",ctypes.c_int64),("attributes",ctypes.c_uint32)]

def native(fp):
    import msvcrt
    call=ctypes.WinDLL("Kernel32",use_last_error=True).GetFileInformationByHandleEx
    call.argtypes=(wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD)
    call.restype=wintypes.BOOL
    handle=wintypes.HANDLE(msvcrt.get_osfhandle(fp.fileno()))
    i,b=FileIdInfo(),FileBasicInfo()
    if ctypes.sizeof(i)!=24 or ctypes.sizeof(b)!=40:
        raise RuntimeError("native ABI")
    if not call(handle,18,ctypes.byref(i),ctypes.sizeof(i)):
        raise OSError("native ID unavailable")
    if not call(handle,0,ctypes.byref(b),ctypes.sizeof(b)):
        raise OSError("native basic unavailable")
    file_id=bytes(i.file_id)
    if not any(file_id):raise OSError("native ID missing")
    return (int(i.volume),file_id),b

def epoch(t):
    return (int(t)-EPOCH_WIN100NS)*100

def mismatch(before,after):
    return [key for key in FIELDS if getattr(before,key,None)!=getattr(after,key,None)]

def create_tar(f,fmt):
    with tarfile.open(f,"w:",format=fmt) as t:
        for name,value in (("world/level.dat",b"fixture"),("world/"+("p"*145),b"archive")):
            item=tarfile.TarInfo(name);item.size=len(value);t.addfile(item,io.BytesIO(value))

def sample(case,f):
    old=f.lstat()
    with f.open("rb") as a,f.open("rb") as b:
        a0=os.fstat(a.fileno());b0=os.fstat(b.fileno())
        ia,ba=native(a);ib,bb=native(b)
        a.read(1);a1=os.fstat(a.fileno());ia1,ba1=native(a)
        end=f.lstat()
    path_birth=getattr(old,"st_birthtime_ns",None)
    handle_birth=getattr(a0,"st_birthtime_ns",None)
    return {
        "case":case,"path_vs_handle":mismatch(old,a0),
        "handle_vs_second_handle":mismatch(a0,b0),
        "path_same_api_delta":mismatch(old,end),"handle_same_api_delta":mismatch(a0,a1),
        "same_native_id":ia==ib==ia1,
        "native_change_stable":ba.change==bb.change==ba1.change,
        "path_ctime_eq_path_birth":path_birth is not None and old.st_ctime_ns==path_birth,
        "handle_ctime_eq_handle_birth":handle_birth is not None and a0.st_ctime_ns==handle_birth,
        "path_ctime_eq_native_creation":old.st_ctime_ns==epoch(ba.created),
        "handle_ctime_eq_native_change":a0.st_ctime_ns==epoch(ba.change),
        "native_birth_differs_change":ba.created!=ba.change,
        "path_write_eq_native_write":old.st_mtime_ns==epoch(ba.write),
        "handle_write_eq_native_write":a0.st_mtime_ns==epoch(ba.write),
    }

def main():
    if len(sys.argv)!=1 or sys.platform!="win32":
        print('{"status":"UNSUPPORTED_OR_ARGUMENT"}')
        return 2
    try:
        with tempfile.TemporaryDirectory(prefix="tlc-stat-diag-") as loc:
            root=Path(loc)
            plain=root/"x"
            plain.write_bytes(b"fixture")
            rows=[sample("plain_immediate",plain)]
            time.sleep(.025)
            old_mtime=plain.stat().st_mtime_ns
            os.utime(plain,ns=(old_mtime,old_mtime-60_000_000_000))
            rows.append(sample("plain_after_utime",plain))
            for case,fmt in (("gnu_tar",tarfile.GNU_FORMAT),("pax_tar",tarfile.PAX_FORMAT)):
                f=root/(case+".tar");create_tar(f,fmt)
                rows.append(sample(case,f))
                ready=root/(case+"-renamed.tar")
                f.replace(ready);rows.append(sample(case+"_renamed",ready))
            other=root/"y";other.write_bytes(b"fixture")
            with plain.open("rb") as a,other.open("rb") as b:
                same_payload=a.read()==b.read()
                distinct=native(a)[0]!=native(b)[0]
        if not (same_payload and distinct and all(r["same_native_id"] for r in rows)):
            print('{"status":"HOLD_NATIVE_ID_ASSUMPTIONS"}')
            return 2
    except (OSError,ValueError,TypeError,RuntimeError,tarfile.TarError):
        print('{"status":"HOLD_NATIVE_DIAGNOSTIC"}')
        return 2
    print(json.dumps({"status":"MEASURED","python":list(sys.version_info[:3]),"cases":rows,
                      "equal_content_distinct_id":distinct},sort_keys=True,separators=(",",":")))
    return 0
if __name__=="__main__":
    raise SystemExit(main())

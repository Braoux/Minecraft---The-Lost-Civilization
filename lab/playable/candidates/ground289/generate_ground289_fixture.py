#!/usr/bin/env python3
"""Original spoiler-free #289 test pad. No Minecraft launch or production world access."""
import gzip, struct, hashlib, sys
from pathlib import Path
def utf(s):
    b=s.encode("utf-8");return struct.pack(">H",len(b))+b
def tag(k,n,d):return bytes([k])+utf(n)+d
def i(n):return struct.pack(">i",n)
def seq(k,e):return bytes([k])+i(len(e))+b"".join(e)
def block(x,y,z):
    # Two equal 21x21 stone lanes separated by five air columns; total 47x4x21.
    state=int(y!=0 or 21<=x<26)
    return tag(9,"pos",seq(3,[i(x),i(y),i(z)]))+tag(3,"state",i(state))+b"\0"
def fixture():
    size=(47,4,21)
    cells=[block(x,y,z) for y in range(size[1]) for z in range(size[2]) for x in range(size[0])]
    payload=tag(10,"",b"".join([
        tag(3,"DataVersion",i(3955)),tag(9,"size",seq(3,[i(v) for v in size])),
        tag(9,"palette",seq(10,[tag(8,"Name",utf(v))+b"\0" for v in ("minecraft:stone","minecraft:air")])),
        tag(9,"blocks",seq(10,cells)),tag(9,"entities",seq(10,[]))
    ])+b"\0")
    return gzip.compress(payload,mtime=0)
if __name__=="__main__":
    raw=fixture()
    if len(sys.argv)==2 and sys.argv[1]=="--describe":
        print(f"ground289_diagnostic_pad cells={47*4*21} supported={2*21*21} bytes={len(raw)} sha256={hashlib.sha256(raw).hexdigest()}")
    elif len(sys.argv)==2:
        path=Path(sys.argv[1])
        if path.name!="ground289_diagnostic_pad.nbt":raise SystemExit("refusing unexpected output name")
        with path.open("xb") as f:f.write(raw)
    else:raise SystemExit("Use --describe or new output NBT path")

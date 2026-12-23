#!/usr/bin/env python3
"""Canonical copy of a closed synthetic Sable save; never edit original."""
import hashlib,os,struct
from pathlib import Path
import naval_world_gate as g
def need(v,reason="NORMALIZE_GUARD"):
    if not v:raise g.Refused(reason)
def live_signature(raw,fam):
    # The exact Sable 2.0.6 framing is already verified by verify_page:
    # 4096-byte span header, sector size 128/4096; each allocated record is
    # a big-endian size, type byte0, and one complete GZIP NBT stream.
    count,_=g.verify_page(raw,fam)
    sector=128 if fam=="slvlr" else 4096
    h=hashlib.sha256(raw[:4096]);used=set(range(4096//sector));ranges=[]
    for i in range(1024):
        span=struct.unpack_from(">I",raw,i*4)[0]
        if not span:continue
        start,length=span>>8,span&255
        first=start*sector;end=(start+length)*sector
        size=struct.unpack_from(">I",raw,first)[0];payload_end=first+4+size
        need(payload_end<=end,"NORMALIZE_RECORD")
        # Header pins allocation positions and order; additionally pin
        # exact size/type/compressed payload bytes of every live record.
        h.update(struct.pack(">III",i,first,payload_end-first));h.update(raw[first:payload_end])
        used.update(range(start,start+length));ranges.append((first,payload_end,end))
    need(len(ranges)==count,"NORMALIZE_RECORD_COUNT")
    return count,h.hexdigest(),used,ranges,sector
def canonical_page(raw,fam):
    need(fam in ("slvlr","slvls"))
    count,live,used,ranges,sector=live_signature(raw,fam)
    out=bytearray(raw)
    for first,payload_end,end in ranges:
        out[payload_end:end]=bytes(end-payload_end) # allocated trailing slack only
    for i in range(4096//sector,len(raw)//sector):
        if i not in used:out[i*sector:(i+1)*sector]=bytes(sector)
    out=bytes(out)
    need(len(out)==len(raw) and out[:4096]==raw[:4096],"NORMALIZE_HEADER")
    need(all(out[first:payload_end]==raw[first:payload_end] for first,payload_end,_ in ranges),"NORMALIZE_LIVE_BYTES")
    new_count,clean=g.verify_page(out,fam);need(new_count==count and clean,"NORMALIZE_NOT_CLEAN")
    count2,live2,_,_,_=live_signature(out,fam);need(count2==count and live2==live,"NORMALIZE_LIVE_CHANGED")
    changed=sum(x!=y for x,y in zip(raw,out));need(changed>0 or out==raw,"NORMALIZE_CHANGED")
    return out,{"before_sha256":g.sha(raw),"after_sha256":g.sha(out),"bytes":len(raw),"zeroed_nonzero_bytes":changed,"records":count,"live_sha256":live}
def expected(source,original):
    need(g.snapshot(source,True)==original,"NORMALIZE_SOURCE_CHANGED")
    idx=g.without_lock(original);files=dict(idx["files"]);receipt={}
    for n,meta in sorted(files.items()):
        fam=g.family(n)
        if fam not in ("slvlr","slvls"):continue
        raw=g.secure_read(source/n);need(len(raw)==meta["bytes"] and g.sha(raw)==meta["sha256"],"NORMALIZE_SOURCE_CHANGED")
        _,clean=g.verify_page(raw,fam)
        if clean:continue
        clean_raw,proof=canonical_page(raw,fam);need(proof["zeroed_nonzero_bytes"]>0,"NORMALIZE_EMPTY_CHANGE")
        receipt[n]=proof;files[n]={"bytes":len(clean_raw),"sha256":g.sha(clean_raw)}
    need(bool(receipt)==("WORLD_SABLE_STALE_PRIVATE_ONLY" in original["export_hold"]),"NORMALIZE_HOLD_MISMATCH")
    expect={"files":files,"dirs":idx["dirs"],"export_hold":[x for x in idx["export_hold"] if x!="WORLD_SABLE_STALE_PRIVATE_ONLY"]}
    need(g.snapshot(source,True)==original,"NORMALIZE_SOURCE_CHANGED")
    return expect,receipt
def verify(source,target,original):
    expect,receipt=expected(source,original)
    need(g.snapshot(target,False)==expect,"NORMALIZE_COPY_CHANGED")
    # Independent byte comparison of exact reconstructed canonical output,
    # including allocated live spans and page lengths, not merely count.
    for n,proof in receipt.items():
        raw=g.secure_read(source/n)
        derived,again=canonical_page(raw,g.family(n))
        need(again==proof and g.secure_read(target/n)==derived,"NORMALIZE_COPY_CHANGED")
    need(g.snapshot(source,True)==original,"NORMALIZE_SOURCE_CHANGED")
    return expect,receipt
def prepare(source,target,original):
    need(not target.exists() and not target.is_symlink(),"NORMALIZE_TARGET")
    expect,receipt=expected(source,original);need(bool(receipt),"NORMALIZE_NO_STALE")
    g.clone_without_lock(source,target,original)
    for n,proof in receipt.items():
        p=target/n;raw=g.secure_read(p)
        out,check=canonical_page(raw,g.family(n));need(check==proof,"NORMALIZE_COPY_CHANGED")
        tmp=p.with_name(p.name+".canonical.tmp")
        with tmp.open("xb") as f:f.write(out);f.flush();os.fsync(f.fileno())
        need(g.secure_read(p)==raw,"NORMALIZE_COPY_CHANGED")
        os.replace(tmp,p)
        need(g.secure_read(p)==out,"NORMALIZE_COPY_CHANGED")
    need(verify(source,target,original)==(expect,receipt),"NORMALIZE_VERIFY")
    return expect,receipt

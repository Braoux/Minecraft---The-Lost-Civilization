"""Read-only aggregate Anvil inspection of the exact stopped synthetic #222 roots.

Use the local bounded NBT reader; all framing/bounds and scope guards are local.
Never use with a running server or a real player world.
"""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import zlib

WORLD="tlc-seam-fixture"
BASE,ADD=(40,40),(41,40)
MAX_FILE=64*1024**2
MAX_TREE=256*1024**2
MAX_INFLATED=256*1024**2
MAX_CHUNKS=2048
MAX_NBT=4*1024**2
REGION=re.compile(r"r\.(-?[0-9]{1,6})\.(-?[0-9]{1,6})\.mca")
PIN=re.compile(r"[0-9a-f]{64}")
RID=re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+")
from nbt_reader import loads
AIR={"palette":[{"Name":"minecraft:air"}]}
STATUSES={"empty","structure_starts","structure_references","biomes","noise","surface","carvers","features","initialize_light","light","spawn","full"}


def need(ok):
    if not ok: raise ValueError("invalid or out-of-scope fixture")


def bounded_bytes(path,n):
    need(path.is_file() and not path.is_symlink())
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,"rb") as f:raw=f.read(n+1)
    need(len(raw)<=n)
    return raw


def fixture(path,mode):
    d=Path(path).absolute()
    need(d.resolve(strict=True)==d and d.is_dir() and d.name==WORLD)
    r=d.parent
    m=re.fullmatch(r"tlc-seam-fixture-([0-9a-f]{32})",r.name)
    need(m is not None)
    marker=f"TLC_ATLAS_SEAM_V1\n{m.group(1)}\n{mode}\n".encode()
    need(bounded_bytes(r/".tlc-seam-proof",128)==marker)
    return d


def tree(root):
    out={};total=0
    for p in root.rglob("*"):
        mode=p.lstat().st_mode
        if stat.S_ISDIR(mode):continue
        need(stat.S_ISREG(mode) and not p.is_symlink())
        name=p.relative_to(root).as_posix()
        need(name.split("/")[0] not in ("playerdata","advancements","stats"))
        size=p.stat().st_size
        need(len(out)<2048 and size<=MAX_FILE and total+size<=MAX_TREE)
        total+=size
        with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW),"rb") as f:
            out[name]=(size,hashlib.file_digest(f,"sha256").hexdigest())
    need("level.dat" in out)
    return out


def sha_index(index):
    return hashlib.sha256(json.dumps(index,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def inflate(raw,codec):
    if codec==3:
        need(len(raw)<=MAX_NBT);return raw
    need(codec in (1,2))
    dec=zlib.decompressobj(31 if codec==1 else 15)
    out=dec.decompress(raw,MAX_NBT+1)
    need(len(out)<=MAX_NBT and dec.eof and not dec.unconsumed_tail and not dec.unused_data)
    return out


def status_name(raw):
    need(type(raw) is str)
    status=raw.removeprefix("minecraft:")
    need(status in STATUSES)
    return status


def chunks(root,loads,visit=None):
    kept={}; statuses={};total=0
    reg=root/"region"
    need(reg.is_dir() and not reg.is_symlink())
    for path in sorted(reg.iterdir()):
        match=REGION.fullmatch(path.name)
        need(match is not None)
        rx,rz=(int(v) for v in match.groups())
        raw=bounded_bytes(path,MAX_FILE)
        need(len(raw)>=8192 and len(raw)%4096==0)
        used={0,1}
        for i in range(1024):
            offset=int.from_bytes(raw[i*4:i*4+3],"big")
            size=raw[i*4+3]
            if not offset:
                need(size==0);continue
            occupied=set(range(offset,offset+size))
            need(size>0 and offset>=2 and not occupied & used and (offset+size)*4096<=len(raw)
                 and len(statuses)<MAX_CHUNKS)
            used|=occupied
            at=offset*4096; n=struct.unpack_from(">I",raw,at)[0]
            need(1<n<=size*4096-4)
            unpacked=inflate(raw[at+5:at+4+n],raw[at+4])
            total+=len(unpacked);need(total<=MAX_INFLATED)
            obj=loads(unpacked)
            key=(rx*32+i%32,rz*32+i//32)
            need(key not in statuses and (obj["xPos"],obj["zPos"])==key and type(obj["Status"]) is str)
            statuses[key]=status_name(obj["Status"])
            if visit is not None:visit(key,obj,statuses[key])
            if key in (BASE,ADD):kept[key]=obj
    return statuses,kept


def unpack(field,n,floor):
    palette=field["palette"];need(type(palette) is list and 1<=len(palette)<=n)
    data=field.get("data",())
    if len(palette)==1:
        need(not data);return [palette[0]]*n
    bits=max(floor,(len(palette)-1).bit_length());width=64//bits
    need(len(data)==(n+width-1)//width)
    ids=[(data[i//width]>>((i%width)*bits))&((1<<bits)-1) for i in range(n)]
    need(max(ids)<len(palette))
    return [palette[i] for i in ids]


def sections(obj):
    raw=obj["sections"]; out={s["Y"]:s for s in raw}
    need(len(out)==len(raw) and all(y in out for y in range(-4,20)))
    return out


def same_retained(a,b):
    x,y=sections(a),sections(b)
    block_delta=biome_delta=0
    for k in range(-4,20):
        block_delta+=sum(u!=v for u,v in zip(unpack(x[k].get("block_states",AIR),4096,4),
                                           unpack(y[k].get("block_states",AIR),4096,4)))
        biome_delta+=sum(u!=v for u,v in zip(unpack(x[k]["biomes"],64,1),unpack(y[k]["biomes"],64,1)))
    def be(c):return sorted(c.get("block_entities",[]),key=lambda d:(d["x"],d["y"],d["z"],d["id"]))
    return dict(block_cells=98304,changed_block_cells=block_delta,biome_quarts=1536,changed_biome_quarts=biome_delta,
                block_entities_changed=be(a)!=be(b),structure_tags_changed=a.get("structures")!=b.get("structures"))


def boundary(path,expected_pin=None):
    payload=bounded_bytes(path,16384)
    pin=hashlib.sha256(payload).hexdigest()
    if expected_pin is not None:need(PIN.fullmatch(expected_pin) and pin==expected_pin)
    raw=payload.decode("ascii")
    rows=list(csv.reader(io.StringIO(raw),strict=True))
    need(len(rows)==17 and rows[0]==["column","floor","surface","surface_water","biome"])
    result=[]
    for i,r in enumerate(rows[1:]):
        need(len(r)==5 and r[0]==str(i) and r[3] in ("true","false") and len(r[4])<=128 and RID.fullmatch(r[4]))
        a,b=map(int,r[1:3]); need(-65<=a<=b<=319)
        result.append((a,b,r[3]=="true",r[4]))
    return result,pin


def main(args):
    need(len(args) in (2,5))
    mode=args[0]
    source=fixture(args[1],"stage")
    baseline=tree(source)
    chosen=sha_index(baseline)
    src,old=chunks(source,loads)
    need(src.get(BASE)=="full" and src.get(ADD)!="full")
    stage_path=source.parent/"frontier-stage.csv"
    stage_rows,stage_frontier_pin=boundary(stage_path)
    if mode=="stage":
        need(len(args)==2)
        out=dict(base_full=True,addition_non_full=True,addition_record_present=ADD in src,
                 archive_tree_pin=chosen,frontier_stage_pin=stage_frontier_pin,observed_file_bytes=sum(x[0] for x in baseline.values()))
    else:
        need(mode in ("clone","compare") and len(args)==5 and PIN.fullmatch(args[3]) and args[3]==chosen and PIN.fullmatch(args[4]) and args[4]==stage_frontier_pin)
        target=fixture(args[2],"extend")
        need(target!=source and not target.is_relative_to(source) and not source.is_relative_to(target))
        mapped=tree(target)
        if mode=="clone":
            need(mapped==baseline)
            need(all(not os.path.samefile(source/key,target/key) for key in baseline))
            # A byte-exact clone implies identical offline statuses before launch.
            out=dict(exact_clone=True,base_full=True,addition_non_full=True)
        else:
            now,other=chunks(target,loads)
            need(now.get(BASE)=="full" and now.get(ADD)=="full")
            retained=same_retained(old[BASE],other[BASE])
            a=stage_rows
            extension_path=target.parent/"frontier-extend.csv"
            b,extension_frontier_pin=boundary(extension_path)
            frontier=dict(pairs=len(a),floor_max_neighbor_delta=max(abs(x[0]-y[0]) for x,y in zip(a,b)),
                          surface_max_neighbor_delta=max(abs(x[1]-y[1]) for x,y in zip(a,b)),
                          wet_surface_pairs=sum(x[2] or y[2] for x,y in zip(a,b)),
                          different_sampled_biomes=sum(x[3]!=y[3] for x,y in zip(a,b)))
            ambient=dict(added_records=len(set(now)-set(src)),removed_records=len(set(src)-set(now)),
                newly_full_outside_request=sum(k!=ADD and v=="full" and src.get(k)!="full" for k,v in now.items()),
                old_full_no_longer_full=sum(v=="full" and now.get(k)!="full" for k,v in src.items()))
            out=dict(base_full=True,addition_full=True,retained=retained,frontier=frontier,ambient=ambient,
                observed_file_bytes_before=sum(x[0] for x in baseline.values()),
                observed_file_bytes_after=sum(x[0] for x in mapped.values()),
                separate_entity_files_changed=sum(baseline.get(k)!=mapped.get(k)
                    for k in set(baseline)|set(mapped) if k.startswith("entities/")),
                out_of_overworld_region_files_changed=sum(baseline.get(k)!=mapped.get(k)
                    for k in set(baseline)|set(mapped) if not k.startswith("region/")),
                promotion="not-evaluated")
    need(tree(source)==baseline and boundary(stage_path,stage_frontier_pin)[0]==stage_rows)
    if mode!="stage":need(tree(target)==mapped)
    if mode=="compare":need(boundary(extension_path,extension_frontier_pin)[0]==b)
    print(json.dumps(out,sort_keys=True))


if __name__=="__main__":
    try:main(sys.argv[1:])
    except (OSError,ValueError,TypeError,KeyError,IndexError,AssertionError,RecursionError,zlib.error):
        raise SystemExit("Synthetic seam evidence refused")

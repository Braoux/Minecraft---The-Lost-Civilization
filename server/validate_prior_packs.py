"""Read-only prior additive-controller inventory check. No placement authority."""
import hashlib,io,json,os,re,stat,struct,types,zipfile,zlib,sys
from pathlib import Path
CAP=8<<20;ITEMS=100000
RECEIPT_SHA="f215fe53ee7209101b13bb305ec82d9af0c4567c7dec1889d17e5b8be536313f"
COMPILER_SHA="58c3bac015cdb4c018b0a329b85073af380bfdb3bce989235d82c1c81a74b4b8"
NS=re.compile(r"tlc_[a-z0-9_]{1,24}")
FILENAME=re.compile(r"[a-z0-9][a-z0-9_-]{0,80}\.zip")
BUILTIN=re.compile(r"[a-z0-9][a-z0-9_:/.-]{0,100}")
DIGEST=re.compile(r"[a-f0-9]{64}")
def require(ok):
    if not ok:raise ValueError("prior controller inventory refused")
def sha(b):return hashlib.sha256(b).hexdigest()
def decode(payload):
    zipped = zlib.decompressobj(31)
    raw = zipped.decompress(payload, CAP + 1)
    require(0 < len(raw) <= CAP and zipped.eof and not zipped.unused_data and not zipped.unconsumed_tail)
    pos = count = 0

    def take(n):
        nonlocal pos
        require(0 <= n <= len(raw) - pos)
        result = raw[pos:pos+n]
        pos += n
        return result

    def number(fmt):
        return struct.unpack(">" + fmt, take(struct.calcsize(fmt)))[0]

    def string():
        # This conservative UTF-8 subset does not guess alternate/modified encodings.
        encoded = take(number("H"))
        require(b"\0" not in encoded and all(byte < 0xf0 for byte in encoded))
        return encoded.decode("utf-8", "strict")

    def read(kind, depth):
        nonlocal count
        count += 1
        require(count <= ITEMS and depth <= 64)
        if kind in range(1, 7):
            item = take((1, 2, 4, 8, 4, 8)[kind - 1])
        elif kind == 8:
            item = string()
        elif kind == 9:
            child, length = number("B"), number("i")
            require(0 <= length <= ITEMS-count and (child in range(1, 13) or child == length == 0))
            item = child, tuple(read(child, depth + 1) for _ in range(length))
        elif kind == 10:
            item = {}
            while (child := number("B")) != 0:
                require(child in range(1, 13))
                key = string()
                require(key not in item)
                item[key] = read(child, depth + 1)
        elif kind in (7, 11, 12):
            length = number("i")
            require(0 <= length <= ITEMS)
            item = take(length * {7: 1, 11: 4, 12: 8}[kind])
        else:
            require(False)
        return kind, item

    require(number("B") == 10)
    root_name = string()
    require(root_name == "")
    _, root = read(10, 0)
    require(pos == len(raw))
    return root


def tag(d,k,t):
    a,b=d.get(k,(None,None));require(a==t);return b
def pairs(xs):
    d={}
    for k,v in xs:require(k not in d);d[k]=v
    return d
def j(b):return json.loads(b,object_pairs_hook=pairs)

def inventory(path,cap=512):
    require(path.is_absolute() and path.resolve()==path)
    for p in (path,*path.parents):
        st=p.lstat()
        require(stat.S_ISDIR(st.st_mode) and not getattr(st,"st_file_attributes",0)&0x400)
    out={}
    with os.scandir(path) as items:
        for i,v in enumerate(items):
            require(i<cap and v.name.casefold() not in out)
            st=v.stat(follow_symlinks=False)
            out[v.name.casefold()]=(v.name,st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_mode)
    return out

def module(path,pin):
    info=path.lstat()
    require(path.is_absolute() and path.resolve()==path and stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_size<=262144)
    with path.open("rb") as f:b=f.read(262145)
    require(len(b)==info.st_size and sha(b)==pin)
    key="_tlc386_"+path.stem
    require(key not in sys.modules)
    m=types.ModuleType(key);m.__file__=str(path);sys.modules[key]=m
    exec(compile(b,str(path),"exec"),m.__dict__)
    return m

def identity(plan):
    coords=lambda k:[[tuple(e["pos"]),e["state"]] for e in sorted(plan[k],key=lambda item:tuple(item["pos"]))]
    data=[plan["schema"],plan["namespace"],plan["anchor"],coords("guards"),coords("writes"),
          plan["footprint"]["min"],plan["footprint"]["max"]]
    return sha(json.dumps(data,separators=(",",":"),ensure_ascii=True).encode())

def compare_zip(raw,expected):
    require(type(expected) is dict and len(expected)==6 and len(raw)<=1<<20)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        require(len(infos)==6 and {x.filename for x in infos}==set(expected))
        for x in infos:
            require(not x.is_dir() and not x.flag_bits&1 and x.file_size==len(expected[x.filename])
                    and stat.S_IFMT(x.external_attr>>16) in (0,stat.S_IFREG))
            with z.open(x) as f:require(f.read(x.file_size+1)==expected[x.filename])

def stringlist(d,k):
    t,rows=tag(d,k,9);require(t==8 or (t==0 and not rows))
    values=tuple(x[1] for x in rows)
    require(len(values)<=64 and len({x.casefold() for x in values})==len(values))
    return set(values)

def enrollment(raw,enabled,disabled):
    data=tag(decode(raw),"Data",10)
    dv=tag(data,"DataVersion",3);require(struct.unpack(">i",dv)[0]>0)
    dp=tag(data,"DataPacks",10)
    require(stringlist(dp,"Enabled")==enabled and stringlist(dp,"Disabled")==disabled)
    return dv

def controller(raw,schema,pin,data_version):
    root=decode(raw)
    require(set(root)=={"DataVersion","data"} and type(data_version) is bytes and len(data_version)==4
            and tag(root,"DataVersion",3)==data_version)
    d=tag(root,"data",10);require(set(d)=={"contents"})
    d=tag(d,"contents",10);require(set(d)=={"state"})
    d=tag(d,"state",10);require(set(d)=={"controller"})
    d=tag(d,"controller",10)
    require(tag(d,"schema",3)==struct.pack(">i",schema) and tag(d,"plan",8)==pin)
    phase=tag(d,"phase",8)
    base={"schema","plan","phase"}
    if phase=="disabled":require(set(d)==base)
    elif phase=="installed":
        require(set(d)==base|{"geometry","postflight"} and tag(d,"geometry",1)==tag(d,"postflight",1)==b"\1")
    else:require(False)
    return phase=="installed"

def catalog(c):
    require(type(c) is dict and set(c)=={"schema","new_namespace","prior","builtin_enabled","builtin_disabled"}
            and type(c["schema"]) is int and c["schema"]==1 and type(c["new_namespace"]) is str and NS.fullmatch(c["new_namespace"]))
    sets=[]
    for k in ("builtin_enabled","builtin_disabled"):
        x=c[k];require(type(x) is list and len(x)<=32 and all(type(v) is str and not v.startswith("file/") and BUILTIN.fullmatch(v) for v in x))
        require(len(set(x))==len(x));sets.append(set(x))
    require("vanilla" in sets[0] and not sets[0]&sets[1])
    records=c["prior"];require(type(records) is list and len(records)<=16)
    names=set();scopes={c["new_namespace"]}
    for r in records:
        require(type(r) is dict and set(r)=={"name","namespace","plan_path","plan_sha256","zip_path","zip_sha256"})
        require(all(type(v) is str for v in r.values()) and FILENAME.fullmatch(r["name"]) and NS.fullmatch(r["namespace"])
                and r["name"] not in names and r["namespace"] not in scopes and DIGEST.fullmatch(r["plan_sha256"]) and DIGEST.fullmatch(r["zip_sha256"]))
        require(all(Path(r[k]).is_absolute() and str(Path(r[k]))==r[k] for k in ("plan_path","zip_path")))
        names.add(r["name"]);scopes.add(r["namespace"])
    return sets,names

RESERVED={"playerdata","advancements","stats","session.lock"}
def external(path,world):
    require(path.is_absolute() and path.resolve()==path and
            not any(x.casefold() in RESERVED|{".",".."} for x in path.parts))
    pkeys=tuple(v.casefold() for v in path.parts)
    wkeys=tuple(v.casefold() for v in world.parts)
    require(pkeys[:len(wkeys)]!=wkeys)
    for p in (path,*path.parents):
        st=p.lstat()
        require(not getattr(st,"st_file_attributes",0)&0x400 and
                (stat.S_ISDIR(st.st_mode) if p!=path else stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_ino>0))
    st=path.lstat()
    return pkeys,(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)

def pathset(world,catalog_path,c):
    paths=[catalog_path]+[Path(r[k]) for r in c["prior"] for k in ("plan_path","zip_path")]
    marks=[external(p,world) for p in paths]
    require(len({x for x,_ in marks})==len(marks) and len({v[:2] for _,v in marks})==len(marks))
    return marks

def verify(world,catalog_path,expected_catalog_sha,read,generate):
    """Caller attests exclusive stopped target; presence of lock always refuses."""
    require(world.is_absolute() and world.resolve()==world and type(expected_catalog_sha) is str and DIGEST.fullmatch(expected_catalog_sha))
    catalog_id=external(catalog_path,world)
    sealed=read(catalog_path,64<<10)
    require(sha(sealed[0])==expected_catalog_sha and external(catalog_path,world)==catalog_id)
    c=j(sealed[0]);sets,names=catalog(c)
    marks=pathset(world,catalog_path,c)
    require(marks[0]==catalog_id)
    dp=world/"datapacks";data=world/"data"
    def snapshot():
        root=inventory(world);require("session.lock" not in root)
        require(pathset(world,catalog_path,c)==marks and read(catalog_path,64<<10)==sealed)
        packs=inventory(dp);storage=inventory(data,2048)
        require(set(packs)==names and all(v[0]==k and stat.S_ISREG(v[-1]) for k,v in packs.items()))
        allowed={f'command_storage_{r["namespace"]}.dat' for r in c["prior"]}
        # Unknown command-storage domains and any .dat_old are not silently admitted.
        known={k:v for k,v in storage.items() if k.startswith("command_storage")}
        require(set(known)==allowed and all(v[0]==k and stat.S_ISREG(v[-1]) for k,v in known.items()))
        level=read(world/"level.dat",CAP)
        data_version=enrollment(level[0],sets[0]|{"file/"+n for n in names},sets[1])
        seen=[root,packs,storage,level];installed=0
        for r in c["prior"]:
            p=read(Path(r["plan_path"]),128<<10);z=read(Path(r["zip_path"]),1<<20)
            target=read(dp/r["name"],1<<20)
            require(sha(p[0])==r["plan_sha256"] and sha(z[0])==r["zip_sha256"] and z[0]==target[0])
            plan=j(p[0]);require(plan["namespace"]==r["namespace"])
            compare_zip(z[0],generate(plan))
            nbt=read(data/f'command_storage_{r["namespace"]}.dat',1<<20)
            installed+=controller(nbt[0],plan["schema"],identity(plan),data_version)
            seen.extend((p,z,target,nbt))
        require(pathset(world,catalog_path,c)==marks and read(catalog_path,64<<10)==sealed)
        return seen,installed
    a,i=snapshot();b,k=snapshot();require(a==b and i==k)
    return {"ok":True,"prior_packs":len(names),"installed":i,"disabled":len(names)-i,"placement_authorized":False}

def main(argv):
    try:
        require(len(argv)==4 and all(str(Path(v))==v for v in argv[1:3]))
        here=Path(__file__).resolve().parent
        receipt=module(here/"alpha_backup_receipt.py",RECEIPT_SHA)
        compiler=module(here/"generate_marker_pack.py",COMPILER_SHA)
        print(json.dumps(verify(Path(argv[1]),Path(argv[2]),argv[3],receipt.small_read,compiler.generate),sort_keys=True));return 0
    except (OSError,ValueError,TypeError,KeyError,IndexError,RuntimeError,zipfile.BadZipFile,struct.error,zlib.error):
        print('{"ok":false,"placement_authorized":false}')
        return 2
if __name__=="__main__":raise SystemExit(main(sys.argv))

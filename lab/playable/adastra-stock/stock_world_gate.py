#!/usr/bin/env python3
"""Independent closed stock Ad Astra seed export. No QA JAR, no runtime.
Allowlist derives from pinned Ad Astra 1.16.26 registry and generated world names.
Unknown path/content refuses; not a general Minecraft save migration tool."""
import hashlib,io,json,math,os,re,stat,struct,tarfile,uuid,zlib
from pathlib import Path
LIMIT=256<<20;MAX_FILE=64<<20;MAX_ENTRIES=4096
LOCK=bytes.fromhex("e29883")
NOTICE="b1022ab932f8f0ea0cf78d9f312e95b85a4f96f59ca430e63f9a435e512d1186"
DIMS={"earth_orbit","glacio","glacio_orbit","mars","mars_orbit","mercury","mercury_orbit","moon","moon_orbit","venus","venus_orbit"}
DAT={"chunks.dat","random_sequences.dat","raids.dat","raids_end.dat","scoreboard.dat","neoforge_data_attachments.dat","adastra_planet_data.dat","adastra_space_station_data.dat"}
MCA=re.compile(r"(region|entities|poi)/r\.(-1|0)\.(-1|0)\.mca")
class Refusal(ValueError):pass
def need(v,gate):
    if not v:raise Refusal(gate)
def sha(b):return hashlib.sha256(b).hexdigest()
def scoped(n):
    p=n.split("/");need(n and len(n)<=240 and all(re.fullmatch(r"[a-zA-Z0-9_.-]+",x) and x not in (".","..") for x in p),"path")
    if p[0] in ("DIM1","DIM-1"):return p[0],"/".join(p[1:])
    if p[0]=="dimensions":
        if len(p)<=2:
            need(p in (["dimensions"],["dimensions","ad_astra"]),"dimension");return "parent",""
        need(p[1]=="ad_astra" and p[2] in DIMS,"dimension");return "/".join(p[:3]),"/".join(p[3:])
    need(p[0].casefold() not in ("dim1","dim-1","dimensions"),"dimension")
    return "","/".join(p)
def family(n,directory):
    dim,rel=scoped(n)
    if directory:
        if dim and not rel:return "dir"
        if rel in ("data","region","entities","poi"):return "dir"
        if not dim and rel in ("playerdata","advancements","stats","datapacks","serverconfig"):return "dir"
        raise Refusal("directory_family")
    if not dim and rel in ("level.dat","level.dat_old"):return "nbt"
    if not dim and rel=="session.lock":return "lock"
    if not dim and rel=="serverconfig/readme.txt":return "notice"
    if rel.startswith("data/"):
        need(rel.split("/",1)[1] in DAT,"data_family");return "nbt"
    m=MCA.fullmatch(rel)
    if m:return m[1]
    raise Refusal("file_family")
def read(path,cap=MAX_FILE):
    st=path.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and path.resolve()==path and st.st_size<=cap,"file_shape")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,"rb") as f:
        cur=os.fstat(f.fileno());need((cur.st_dev,cur.st_ino,cur.st_size)==(st.st_dev,st.st_ino,st.st_size),"file_race");b=f.read(cap+1)
    after=path.lstat();need(len(b)==st.st_size and (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)==(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns),"file_race");return b
def inflate(b,wbits):
    try:d=zlib.decompressobj(wbits);plain=d.decompress(b,(8<<20)+1)
    except zlib.error:raise Refusal("nbt_compression") from None
    need(d.eof and not d.unused_data and not d.unconsumed_tail and len(plain)<=8<<20,"nbt_compression");return plain
def nbt(raw):
    # Complete bounded standard NBT parser (no raw data printed).
    f=io.BytesIO(raw);count=0
    def take(n):need(0<=n<=8<<20,"nbt_bound");b=f.read(n);need(len(b)==n,"nbt_truncated");return b
    def u(fmt):return struct.unpack(">"+fmt,take(struct.calcsize(">"+fmt)))[0]
    def string():
        n=u("H");need(n<=8192,"nbt_bound")
        try:return take(n).decode("utf8","strict")
        except UnicodeError:raise Refusal("nbt_string") from None
    def value(t,d):
        nonlocal count
        count+=1;need(d<=64 and count<=300000,"nbt_bound")
        if t in (1,2,3,4,5,6):return (t,u({1:"b",2:"h",3:"i",4:"q",5:"f",6:"d"}[t]))
        if t in (7,11,12):
            n=u("i");need(0<=n<=2000000,"nbt_bound")
            if t==7:return (t,take(n))
            need(n<=300000,"nbt_bound");return (t,[u("i" if t==11 else "q") for _ in range(n)])
        if t==8:return (t,string())
        if t==9:
            child=u("B");n=u("i");need(0<=n<=300000 and (1<=child<=12 or child==0 and n==0),"nbt_list")
            return (t,(child,[value(child,d+1) for _ in range(n)]))
        if t==10:
            out={}
            while True:
                k=u("B")
                if not k:return (t,out)
                name=string();need(name not in out,"nbt_duplicate");out[name]=value(k,d+1)
        raise Refusal("nbt_type")
    need(u("B")==10 and string()=="","nbt_root");v=value(10,0);need(not f.read(1),"nbt_trailing");return v[1]
def mca(raw,fam):
    if not raw and fam in ("entities","poi"):return []
    need(len(raw)>=8192 and len(raw)%4096==0,"mca_size")
    used={0,1};records=[];total=len(raw)//4096
    for i in range(1024):
        span=struct.unpack_from(">I",raw,i*4)[0]
        if not span:continue
        start=span>>8;n=span&255
        need(start>=2 and n>0 and start+n<=total and not any(k in used for k in range(start,start+n)),"mca_span")
        used.update(range(start,start+n));off=start*4096;size=struct.unpack_from(">I",raw,off)[0]
        need(2<=size<=n*4096-4 and raw[off+4] in (1,2,3,4),"mca_record")
        if fam=="entities":
            typ=raw[off+4];b=raw[off+5:off+4+size]
            # Exact supported entity codec; unfamiliar compression refuses.
            need(typ in (1,2,3),"entity_compression")
            records.append(nbt(inflate(b,31 if typ==1 else 15) if typ in (1,2) else b))
    return records
def tagged(obj,key,tag,gate):
    v=obj.get(key);need(type(v) is tuple and len(v)==2 and v[0]==tag,gate);return v[1]
def list_tag(obj,key,child,gate):
    v=tagged(obj,key,9,gate)
    need(type(v) is tuple and len(v)==2 and v[0]==child and type(v[1]) is list
         and all(type(x) is tuple and len(x)==2 and x[0]==child for x in v[1]),gate)
    return [x[1] for x in v[1]]
def witness(records,expected):
    entities=[]
    for dim,doc in records:
        # Empty lists may carry END, native nonempty entity lists are compounds.
        payload=tagged(doc,"Entities",9,"entity_list")
        if payload==(0,[]):continue
        for ent in list_tag(doc,"Entities",10,"entity_list"):
            need(not dim and type(ent) is dict,"foreign_entity");entities.append(ent)
    need(len(entities)==1,"entity_count");e=entities[0]
    need(tagged(e,"id",8,"entity_type")=="ad_astra:tier_1_rocket","entity_type")
    raw=tagged(e,"UUID",11,"entity_uuid")
    need(type(raw) is list and len(raw)==4 and all(type(x) is int and -(1<<31)<=x<1<<31 for x in raw),"entity_uuid")
    u=uuid.UUID(bytes=struct.pack(">4i",*raw));need(u==expected and u.int!=0,"entity_identity")
    p=list_tag(e,"Pos",6,"entity_pose");vel=list_tag(e,"Motion",6,"entity_pose")
    need(len(p)==3 and len(vel)==3 and all(type(x) is float and math.isfinite(x) for x in p+vel),"entity_pose")
    need(math.dist(p,(.5,65.125,.5))<=.05 and math.hypot(*vel)<=.05,"entity_pose")
    need(tagged(e,"Launching",1,"entity_launch")==0 and tagged(e,"HasLaunched",1,"entity_launch")==0
         and ("Passengers" not in e or e["Passengers"] in ((9,(0,[])),(9,(10,[])))),"entity_launch")
    # Exact CSL 0.0.10 FluidStorageData.CODEC = ResourceStack.FLUID_CODEC.listOf().
    # ResourceStack map groups FluidResource.MAP_CODEC (id, optional components)
    # and Codec.LONG.fieldOf("amount"). NeoForge platform unit is identity.
    attach=tagged(e,"neoforge:attachments",10,"entity_fuel_attachment")
    fuel=list_tag(attach,"ad_astra:fluids",10,"entity_fuel_attachment")
    need(len(fuel)==1,"entity_fuel_attachment");slot=fuel[0]
    need(type(slot) is dict and set(slot) in ({"id","amount"},{"id","amount","components"}),"entity_fuel_attachment")
    need(tagged(slot,"id",8,"entity_fuel_attachment")=="ad_astra:fuel"
         and tagged(slot,"amount",4,"entity_fuel_attachment")==3000
         and ("components" not in slot or slot["components"]==(10,{})),"entity_fuel_attachment")
    # Capacity itself comes from actual exact native Java tank proof, 
    # not a serialized capacity field. Hash typed attachment for replay.
    canonical=json.dumps(attach["ad_astra:fluids"],sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
    need(0<len(canonical)<=8192,"entity_fuel_attachment")
    return sha(canonical)
def snapshot(root,expected,lock=True):
    need(root.is_absolute() and root.resolve()==root and root.is_dir() and not root.is_symlink(),"root")
    files={};seen=set();count=total=0;entities=[]
    for p in sorted(root.rglob("*")):
        n=p.relative_to(root).as_posix();count+=1;need(count<=MAX_ENTRIES and n.casefold() not in seen,"entry_bound");seen.add(n.casefold())
        st=p.lstat();need(stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode) and st.st_nlink==1,"entry_type")
        fam=family(n,stat.S_ISDIR(st.st_mode))
        if fam=="dir":continue
        b=read(p);total+=len(b);need(total<=LIMIT,"world_bound")
        if fam=="lock":need(lock and b==LOCK,"lock")
        elif fam=="notice":need(len(b)==469 and sha(b)==NOTICE,"notice")
        elif fam=="nbt":nbt(inflate(b,31))
        else:
            dim,_=scoped(n)
            for record in mca(b,fam):entities.append((dim,record))
        files[n]={"bytes":len(b),"sha256":sha(b)}
    need("level.dat" in files and ("session.lock" in files)==lock,"required")
    return files,witness(entities,expected)
def export(root,out,expected,source_run,source_commit,pack_sha):
    need(re.fullmatch(r"[1-9][0-9]{0,13}",source_run) and re.fullmatch(r"[a-f0-9]{40}",source_commit) and re.fullmatch(r"[a-f0-9]{64}",pack_sha),"receipt")
    before,fuel=snapshot(root,expected,True)
    entries={n:v for n,v in before.items() if n!="session.lock"}
    manifest={"schema":1,"kind":"checked stock Ad Astra seed, not player release","source_run":source_run,"source_commit":source_commit,
      "pack_sha256":pack_sha,"minecraft":"1.21.1","neoforge":"21.1.268","java":21,"files":entries,"same_uuid":True,"fuel_attachment_sha256":fuel,
      "players":0,"launch":False,"gameplay":False,"player_release":False,"qa_host_absent":True,"seed_and_cold_native":True}
    with tarfile.open(out,"x:gz",format=tarfile.PAX_FORMAT) as tar:
        for n,v in sorted(entries.items()):
            b=read(root/n);need(len(b)==v["bytes"] and sha(b)==v["sha256"],"copy_race")
            info=tarfile.TarInfo("world/"+n);info.size=len(b);info.mode=0o600;tar.addfile(info,io.BytesIO(b))
        b=(json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()
        info=tarfile.TarInfo("manifest.json");info.size=len(b);info.mode=0o600;tar.addfile(info,io.BytesIO(b))
    need(out.stat().st_size<=LIMIT and snapshot(root,expected,True)==(before,fuel),"source_changed")
    with tarfile.open(out,"r:gz") as tar:
        seen=set()
        for x in tar:
            need(x.isreg() and x.name not in seen,"archive_member");seen.add(x.name)
            with tar.extractfile(x) as f:b=f.read((64<<20)+1)
            if x.name=="manifest.json":need(json.loads(b)==manifest,"archive_manifest")
            else:
                need(x.name.startswith("world/") and x.name[6:] in entries,"archive_member");v=entries[x.name[6:]]
                need(len(b)==v["bytes"] and sha(b)==v["sha256"],"archive_hash")
        need(seen=={"manifest.json",*("world/"+n for n in entries)},"archive_missing")
    return manifest

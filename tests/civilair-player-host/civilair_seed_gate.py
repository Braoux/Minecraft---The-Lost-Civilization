#!/usr/bin/env python3
"""Civilian air seed/cold proof parsing and strict synthetic archive gate. No native execution."""
import hashlib,io,json,re,stat,uuid,zipfile,zlib
MAX_LOG=8<<20
MAX_WORLD=256<<20
MAX_CHUNK_NBT=16<<20
MAX_UNCOMPRESSED_NBT=512<<20
WORLD="tlc-civilair-fallback"
PROFILE_SHA="e6e69b5428700c46a4d82810e50d0215bf7a2d72cf423490d1b35cb38819bb14"
P="TLC_CIVILAIR_"
ISO=P+"HOST_NAMESPACE_LOOPBACK_ONLY"
LOGGER=re.compile(r"^\[[^\r\n\]]{1,100}\](?: \[[^\r\n\]]{1,240}\]){1,3}: (?:\[[^\r\n\]]{1,240}\]: )?(TLC_CIVILAIR_[A-Za-z0-9_= -]+)$")
PLAYER=re.compile(r"joined the game|logged in with entity id",re.I)
STOP=re.compile(r"\bStopping server\b")
SAVE=re.compile(r"\bAll dimensions are saved\b")
PHASES={"WAIT","SETTLE","OBSERVE","DONE","FAIL"}
METANOTICE="serverconfig/readme.txt"
NOTICE_SHA="b1022ab932f8f0ea0cf78d9f312e95b85a4f96f59ca430e63f9a435e512d1186"
LOCK_SHA="51643361c79ecaef25a8de802de24f570ba25d9c2df1d22d94fade11b4f466cc"
# Exact vanilla/NeoForge data names observed in prior real synthetic seed + standard bounded Vanilla names.
DAT={"raids.dat","raids_end.dat","neoforge_data_attachments.dat","chunks.dat","random_sequences.dat","scoreboard.dat"}
FORBIDDEN={"playerdata","advancements","stats","logs","crash-reports","usercache.json","ops.json","whitelist.json","banned-players.json","banned-ips.json","server.properties","eula.txt"}
HOST_NAME="tlc-civilair-fallback-host.jar"
def need(v):
    if not v:raise ValueError("civil air gate refused")
def sha(b):return hashlib.sha256(b).hexdigest()
def markers(mode):
    need(mode in ("SEED","COLD"))
    return [ISO,P+"HOST_ARMED mode="+mode+" tickets=40 players=0",
      P+("SEED_INSTALL floors=1617 signs=4 civilian_entities=2 fuel_per_entity=32" if mode=="SEED" else "COLD_IDENTITIES same=2"),
      P+mode+"_PASS same_uuid=2 idle_samples=21 actors=0 fuel=64 gameplay=0"]
def parse(raw,rc,mode):
    if len(raw)>MAX_LOG:return False,"LOG_LIMIT",0
    try:lines=raw.decode("utf8","strict").splitlines()
    except UnicodeError:return False,"LOG_ENCODING",0
    if any(PLAYER.search(l) for l in lines):return False,"PLAYER_INTERFERENCE",0
    seen=[];indices=[]
    for i,line in enumerate(lines):
        if line.startswith(P):mark=line
        elif m:=LOGGER.fullmatch(line):mark=m.group(1)
        elif P in line:return False,"MALFORMED_MARKER",len(seen)
        else:continue
        seen.append(mark);indices.append(i)
    seq=markers(mode);count=0
    for a,b in zip(seen,seq):
        if a!=b:break
        count+=1
    if len(seen)==count+1 and seen[-1].startswith(P+"REFUSED phase="):
        phase=seen[-1].removeprefix(P+"REFUSED phase=")
        if phase in PHASES:return False,"REFUSED_"+phase,count
    if rc!=0:return False,"NATIVE_EXIT",count
    if seen!=seq:return False,"STAGE_SEQUENCE",count
    stop=[i for i in range(indices[-1]+1,len(lines)) if STOP.search(lines[i])]
    if len(stop)!=1:return False,"STOP_COUNT",count
    saved=[i for i in range(stop[0]+1,len(lines)) if SAVE.search(lines[i])]
    if len(saved)!=1:return False,"SAVE_COUNT_OR_ORDER",count
    return True,"PASS",count
def canonical_uuid(text):
    u=uuid.UUID(text);need(u.int!=0 and str(u)==text);return text
def proof(seed,cold,attempt,nonce):
    need(re.fullmatch(r"[a-f0-9]{32}",nonce) is not None)
    a=seed.decode("ascii").split("\n")
    need(len(a)==5 and a[:2]==["TLC_CIVILAIR_SEED_V1",nonce] and a[4]=="")
    ids=[canonical_uuid(a[2]),canonical_uuid(a[3])];need(ids[0]!=ids[1])
    need(attempt==f"TLC_CIVILAIR_ONE_ATTEMPT_V1\n{nonce}\n".encode("ascii"))
    if cold is not None:need(cold==f"TLC_CIVILAIR_COLD_PASS_V1\n{nonce}\n{ids[0]}\n{ids[1]}\n".encode("ascii"))
    return ids
def allowed_world(name):
    if type(name) is not str or len(name)>240 or re.fullmatch(r"[A-Za-z0-9._/-]+",name) is None:return False
    parts=name.split("/")
    if any(p in {"",".",".."} or p.endswith(".") or p.casefold() in FORBIDDEN or p.split(".")[0].upper() in {"CON","PRN","AUX","NUL",*[f"COM{i}" for i in range(1,10)],*[f"LPT{i}" for i in range(1,10)]} for p in parts):return False
    if name in {"level.dat","level.dat_old",METANOTICE}:return True
    if parts[0] in ("DIM-1","DIM1"):parts=parts[1:]
    if len(parts)!=2:return False
    if parts[0]=="data":return parts[1] in DAT
    if parts[0] not in ("region","entities","poi"):return False
    m=re.fullmatch(r"r\.(-?[0-9])\.(-?[0-9])\.mca",parts[1])
    return bool(m and all(-1<=int(x)<=1 and str(int(x))==x for x in m.groups()))
def region_family(name):
    parts=name.split("/")
    if parts[0] in ("DIM-1","DIM1"):parts=parts[1:]
    return parts[0] if len(parts)==2 and parts[0] in ("region","entities","poi") and parts[1].endswith(".mca") else None
def anvil_records(name,raw):
    family=region_family(name);need(family is not None and allowed_world(name))
    # Actual Minecraft can create zero-byte canonical entity/POI region files.
    # No zero terrain, no arbitrary empty data, no malformed nonzero region accepted.
    if len(raw)==0:
        need(family in ("entities","poi"));return 0,0
    need(len(raw)>=8192 and len(raw)%4096==0)
    sectors=len(raw)//4096;occupied={0,1};records=0;decoded=0
    for i in range(0,4096,4):
        offset=int.from_bytes(raw[i:i+3],"big");count=raw[i+3]
        if offset==0 and count==0:continue
        need(offset>=2 and count>=1 and offset+count<=sectors)
        covered=set(range(offset,offset+count));need(not occupied.intersection(covered));occupied.update(covered)
        pos=offset*4096;length=int.from_bytes(raw[pos:pos+4],"big")
        need(2<=length<=count*4096-4 and pos+4+length<=len(raw))
        # Standard internal deflate/gzip/raw only; unknown/external compression HOLD.
        kind=raw[pos+4];payload=raw[pos+5:pos+4+length];need(kind in (1,2,3))
        if kind==3:nbt=payload
        else:
            try:
                d=zlib.decompressobj(31 if kind==1 else 15);nbt=d.decompress(payload,MAX_CHUNK_NBT+1)
            except zlib.error:raise ValueError("civil air gate refused") from None
            need(d.eof and not d.unused_data and not d.unconsumed_tail)
        # Bounded complete stream + root compound framing, not semantic NBT validation.
        need(4<=len(nbt)<=MAX_CHUNK_NBT and nbt[0]==10 and nbt[-1]==0)
        decoded+=len(nbt);need(decoded<=MAX_UNCOMPRESSED_NBT);records+=1
    return records,decoded
def verify_world(files):
    need(type(files) is dict and 3<=len(files)<=4096 and "level.dat" in files)
    need(len({n.casefold() for n in files})==len(files))
    total=decoded=0;terrain_records=entity_records=0
    for n,b in files.items():
        need(allowed_world(n) and type(b) is bytes and len(b)<=64<<20)
        total+=len(b);need(total<=MAX_WORLD)
        if region_family(n) is not None:
            count,uncompressed=anvil_records(n,b);decoded+=uncompressed;need(decoded<=MAX_UNCOMPRESSED_NBT)
            if n.startswith("region/"):terrain_records+=count
            if n.startswith("entities/"):entity_records+=count
        else:need(len(b)>0)
        if n==METANOTICE:need(len(b)==469 and sha(b)==NOTICE_SHA)
    need(terrain_records>0 and entity_records>0)
    return {n:{"bytes":len(b),"sha256":sha(b)} for n,b in sorted(files.items())}
def without_root_lock(files):
    # Source snapshot includes exactly the stopped vanilla lock, but archive/clone omit
    # only this exact root relative path. Every other member still passes allowlist.
    need(type(files) is dict and type(files.get("session.lock")) is bytes
         and len(files["session.lock"])==3 and sha(files["session.lock"])==LOCK_SHA)
    payload={n:b for n,b in files.items() if n!="session.lock"}
    verify_world(payload);return payload
def collect_world(world,g):
    # Actual clean stop and owned process-group absence required before any read.
    files={};fold=set()
    for path,st in g.bounded_world_walk(world):
        n=path.relative_to(world).as_posix()
        need(n.casefold() not in fold);fold.add(n.casefold())
        if n=="session.lock":
            need(st.st_size==3);raw=g.secure_read(path,3)
            need(len(raw)==3 and sha(raw)==LOCK_SHA);files[n]=raw;continue
        need(allowed_world(n))
        files[n]=g.secure_read(path,64<<20)
    without_root_lock(files);return files
def build_archive(world,host,profile,seed,cold,attempt,nonce,source_commit,seed_log,cold_log,seed_rc,cold_rc):
    # No CLI and no release claim. Runner must supply actual independently checked proof.
    need(parse(seed_log,seed_rc,"SEED")[0] and parse(cold_log,cold_rc,"COLD")[0])
    ids=proof(seed,cold,attempt,nonce);need(cold is not None and re.fullmatch(r"[a-f0-9]{40}",source_commit))
    payload=without_root_lock(world);idx=verify_world(payload);need(sha(profile)==PROFILE_SHA and 0<len(host)<=8<<20)
    with zipfile.ZipFile(io.BytesIO(host)) as z:
        prefix="fr/tlc/playlab/CivilAirFallbackHost"
        need(z.testzip() is None and len(z.namelist())==5 and set(z.namelist())=={prefix+".class",prefix+"$Spec.class",prefix+"$Mode.class",prefix+"$Phase.class","META-INF/neoforge.mods.toml"})
    files={WORLD+"/"+n:b for n,b in payload.items()}
    files.update({HOST_NAME:host,"modrinth.index.json":profile,".civilair-seed-proof":seed,".civilair-cold-done":cold,".civilair-seed-attempt":attempt})
    m={"schema":1,"kind":"synthetic civilian parked seed only, NOT player release","source_commit":source_commit,"nonce":nonce,"uuids":ids,
       "seed_and_cold_native":True,"seed_log_sha256":sha(seed_log),"cold_log_sha256":sha(cold_log),"player_release":False,"gameplay":False,"windows":False,"world":idx,"source_root_lock_sha256":LOCK_SHA,
       "files":{n:{"bytes":len(b),"sha256":sha(b)} for n,b in sorted(files.items())}}
    files["CIVILAIR-PROVENANCE.json"]=(json.dumps(m,sort_keys=True,indent=2)+"\n").encode()
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_STORED) as z:
        for n,b in sorted(files.items()):
            i=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o600<<16;z.writestr(i,b,compress_type=zipfile.ZIP_STORED)
    archive=out.getvalue();need(len(archive)<=MAX_WORLD+(16<<20))
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        need(z.namelist()==sorted(files) and len({n.casefold() for n in z.namelist()})==len(files) and z.testzip() is None)
        need(all(z.read(n)==b for n,b in files.items()))
    return archive

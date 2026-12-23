#!/usr/bin/env python3
"""Windows/Docker Desktop spatial lab candidate. No runtime until exact package + Docker path are independently prequalified."""
import base64,importlib.util,argparse,contextlib,hashlib,io,json,os,re,secrets,signal,stat,subprocess,sys,tarfile,zipfile,tempfile,time,urllib.request,uuid
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
PROJECT="tlc-playlab-adastra-stock-v1"
NAME=PROJECT
PORT=25582
WORLD="tlc-adastra-stock-station"
IMAGE="docker.io/itzg/minecraft-server:2026.12.0-java21@sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456"
CORE_PACK="12a4baa317f9cc9039dbf1ed2bb2bbceea14a3f63957d757cbcd2a5c055660f0"
CORE={"adastra-1.21.1-1.16.26-neoforge.jar":["https://cdn.modrinth.com/data/3ufwT9JF/versions/9pnKHdCG/adastra-1.21.1-1.16.26-neoforge.jar","b8d1441e284db2e1e8ce5ffe739452633c90725312e476db8d8a0a4b64126856"],"resourcefullib-neoforge-1.21-3.0.12.jar":["https://cdn.modrinth.com/data/G1hIVOrD/versions/x99nCLTm/resourcefullib-neoforge-1.21-3.0.12.jar","5e36f2c69de008dc5795f730c84ab767688f15c810944b585485349a0c911261"],"resourcefulconfig-neoforge-1.21-3.0.11.jar":["https://cdn.modrinth.com/data/M1953qlQ/versions/lSbyRD6v/resourcefulconfig-neoforge-1.21-3.0.11.jar","25b4f3502d25c535004acd4a9420272fff01d2f1e2df352239fec93fdab005d4"],"common-storage-lib-neoforge-1.21.1-0.0.10.jar":["https://cdn.modrinth.com/data/RgLrNK7l/versions/SCkdlli6/common-storage-lib-neoforge-1.21.1-0.0.10.jar","921bd8d255a65b5e21a5c74aa661d1ea4ed034febcfbb5939da054ce08f9d109"]}
INSTALLER=("https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar","6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff")
# Release assembler may populate these only after actual matching hosted closed Docker smoke.
ARCHIVE_SHA256="8d8158d51bde0309e7cde4fe872ab3cdf746a8302ceb48556b37abee4a179737"
DOCKER_PATH_QUALIFIED=False
SOURCE_READY=False
INPUTS_SHA256='6e1eae4e5d486cb62b0a43260857d1a8d1acfa2e90c4fe2d95485f90c72b180d'
GATE_SHA256='2d7c55c341ed9766fd9b63331addb47ec201d000289eac83a274f45c0813e61d'
QUALIFICATION_SHA256='UNSEALED'
DOCKER_ENDPOINT=None
MAX_ARCHIVE=128<<20
MAX_EXPANDED=256<<20
MAX_FILES=4096
HEX=re.compile(r"[a-f0-9]{64}")
NONCE=re.compile(r"[a-f0-9]{32}")
STAGE="guard"
STOP_WITNESS=None
OWNED_ACTIVE=None
OWNED_SMOKE_NONCE=None
OWNED_SMOKE_CID=None
IMAGE_VALIDATED=False
class Refused(Exception):pass
def need(test,msg):
    if not test:raise Refused(msg)
def stage(name):
    global STAGE
    STAGE=name
def run(args,timeout=60,ok=True,input_text=None):
    kw={"input":input_text} if input_text is not None else {"stdin":subprocess.DEVNULL}
    p=subprocess.run(docker_args(args),cwd=HERE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=timeout,**kw)
    if ok:need(p.returncode==0,"commande Docker refusée")
    return p
def sha(data):return hashlib.sha256(data).hexdigest()
def regular(path,maximum):
    st=path.lstat()
    need(stat.S_ISREG(st.st_mode) and not path.is_symlink() and path.resolve()==path and st.st_nlink==1 and not getattr(st,'st_file_attributes',0)&0x400 and st.st_size<=maximum,"fichier local inattendu")
    with path.open("rb") as f:b=f.read(maximum+1)
    after=path.lstat();need(len(b)==st.st_size and (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns),"fichier modifié")
    return b
def check_bytes(path,maximum,digest):
    b=regular(path,maximum);need(HEX.fullmatch(digest) and sha(b)==digest,"empreinte divergente");return b
def names(raw):
    n=raw.split(",")
    need(1<=len(n)<=4 and all(re.fullmatch(r"[A-Za-z0-9_]{3,16}",x) for x in n)
         and len({x.lower() for x in n})==len(n),"pseudos invalides")
    return n
def docker_args(args):
    need(args and args[0]=='docker',"commande moteur inattendue")
    return [args[0],"--host",DOCKER_ENDPOINT,*args[1:]] if DOCKER_ENDPOINT else args
def local_engine(smoke=False):
    global DOCKER_ENDPOINT
    need(not os.environ.get("DOCKER_HOST") and not os.environ.get("DOCKER_CONTEXT"),"contexte Docker distant refusé")
    if smoke:
        need(os.name=="posix" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization" and os.environ.get("GITHUB_RUN_ATTEMPT")=="1" and os.environ.get("TLC_ADASTRA_STOCK_SMOKE_ARMED")=="yes","smoke hors périmètre")
        need(stat.S_ISSOCK(Path("/var/run/docker.sock").stat().st_mode),"moteur Docker local absent")
        DOCKER_ENDPOINT="unix:///var/run/docker.sock"
    else:
        need(os.name=="nt","candidat réservé à Windows/Docker Desktop")
        endpoint=json.loads(run(["docker","context","inspect","--format","{{json .Endpoints.docker.Host}}"]).stdout)
        need(endpoint in ("npipe:////./pipe/dockerDesktopLinuxEngine","npipe:////./pipe/docker_engine"),"contexte Docker non local")
        DOCKER_ENDPOINT=endpoint
    version=run(["docker","version","--format","{{.Server.Version}}"]).stdout.strip()
    m=re.match(r"^(\d+)\.(\d+)\.(\d+)",version)
    need(m and tuple(map(int,m.groups()))>=(28,0,0),"Docker Engine 28+ nécessaire")
    need(run(["docker","info","--format","{{.OSType}}"]).stdout.strip()=="linux","conteneurs Linux requis")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return None
def exact_open(url,timeout):
    # Reject redirect response before a request to its destination.
    return urllib.request.build_opener(NoRedirect()).open(url,timeout=timeout)
def validate_image_config(rows):
    need(type(rows) is list and len(rows)==1,"image ambiguë")
    x=rows[0];cfg=x.get("Config") or {}
    digest=IMAGE.split("@",1)[1]
    repos=x.get("RepoDigests") or []
    need(any(r in ("itzg/minecraft-server@"+digest,"docker.io/itzg/minecraft-server@"+digest) for r in repos),"digest image divergent")
    need(type(cfg.get("Volumes")) is dict and set(cfg["Volumes"])=={"/data"},"volumes déclarés image divergents")
    return True
def image_guard():
    global IMAGE_VALIDATED
    IMAGE_VALIDATED=False
    run(["docker","pull",IMAGE],timeout=600)
    validate_image_config(json.loads(run(["docker","image","inspect",IMAGE]).stdout))
    IMAGE_VALIDATED=True
def profile(name):
    # Local user supplies public Java profile name; only official Mojang profile lookup.
    url="https://api.mojang.com/users/profiles/minecraft/"+name
    with exact_open(url,15) as f:
        need(f.geturl()==url,"redirection de profil refusée")
        b=f.read(4097)
    need(len(b)<=4096,"profil trop volumineux")
    x=json.loads(b);need(NONCE.fullmatch(x["id"]) and x["name"].lower()==name.lower(),"profil Mojang divergent")
    return {"uuid":str(uuid.UUID(hex=x["id"])),"name":x["name"]}
def config():
    root=Path(os.environ["LOCALAPPDATA"]).resolve()/"TLC-AdAstraStock"
    root.mkdir(exist_ok=True)
    need(root.resolve()==root and root.is_dir() and not root.is_symlink() and not getattr(root.lstat(),'st_file_attributes',0)&0x400,"configuration locale non sûre")
    path=root/"identities.json"
    if not path.exists():
        print("Premier lancement uniquement : pseudos Minecraft Java (1 à 4), séparés par des virgules.")
        raw=input("Pseudos : ").strip()
        n=names(raw);entries=[profile(x) for x in n]
        need(len({x["uuid"] for x in entries})==len(entries),"profils Mojang dupliqués")
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="ascii") as f:json.dump(entries,f)
    entries=json.loads(regular(path,4096))
    need(isinstance(entries,list) and 1<=len(entries)<=4,"configuration locale divergente")
    for e in entries:
        need(set(e)=={"uuid","name"} and str(uuid.UUID(e["uuid"]))==e["uuid"]
             and uuid.UUID(e["uuid"]).int!=0,"profil local invalide")
    names(",".join(e["name"] for e in entries))
    need(len({x["uuid"] for x in entries})==len(entries),"profils locaux dupliqués")
    return entries
def safe_member(n):
    p=PurePosixPath(n)
    need(not p.is_absolute() and p.parts and n=="/".join(p.parts)
         and all(re.fullmatch(r"[A-Za-z0-9_.-]+",part) and part not in (".","..") for part in p.parts),"chemin archive refusé")
    need(all(not part.endswith(".") and part.split(".")[0].lower() not in
      {"con","prn","aux","nul",*["com"+str(k) for k in range(1,10)],*["lpt"+str(k) for k in range(1,10)]} for part in p.parts),"nom Windows interdit")
    return p
def volume_name(nonce):
    need(NONCE.fullmatch(nonce),"nonce invalide");return PROJECT+"-data-"+nonce
def validate_index(index):
    need(type(index) is dict and len(index)==40 and "level.dat" in index,"index exact du monde absent")
    seen=set();total=0
    for name,rec in index.items():
        p=safe_member(name);need(name.lower() not in seen and not any(x.lower() in ("playerdata","advancements","stats","session.lock","uid.dat") for x in p.parts),"membre monde interdit")
        seen.add(name.lower());need(type(rec) is dict and set(rec)=={"bytes","sha256"} and type(rec["bytes"]) is int and 0<=rec["bytes"]<=64<<20 and HEX.fullmatch(rec["sha256"]),"index invalide");total+=rec["bytes"]
    need(total<=MAX_EXPANDED,"taille totale inattendue");return index
def gate():
    path=HERE/"stock_world_gate.py";raw=check_bytes(path,65536,GATE_SHA256)
    import types
    m=types.ModuleType("stock_world_gate");exec(compile(raw,str(path),"exec"),m.__dict__)
    return m
def entity_witness(data,expected=None):
    g=gate();records=[]
    for n,b in data.items():
        dim,rel=g.scoped(n)
        if rel.startswith("entities/"):
            records.extend((dim,doc) for doc in g.mca(b,"entities"))
    if expected is None:
        candidates=[]
        for dim,doc in records:
            for ent in g.list_tag(doc,"Entities",10,"entity_list") if doc.get("Entities")!=(9,(0,[])) else []:
                vals=g.tagged(ent,"UUID",11,"entity_uuid")
                import struct
                candidates.append(uuid.UUID(bytes=struct.pack(">4i",*vals)))
        need(len(candidates)==1,"identité native divergente");expected=candidates[0]
    return expected,g.witness(records,expected)
def seed_members(raw,index):
    need(sha(raw)==ARCHIVE_SHA256,"archive native divergente");files=validate_index(index["files"]);data={}
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as z:
        seen=set();manifest=None
        for x in z:
            need(x.isreg() and x.name not in seen and len(seen)<41 and x.size<=64<<20,"membre TAR inattendu");seen.add(x.name)
            with z.extractfile(x) as f:b=f.read(x.size+1)
            need(len(b)==x.size,"taille TAR divergente")
            if x.name=="manifest.json":manifest=json.loads(b);continue
            need(x.name.startswith("world/") and x.name[6:] in files,"membre TAR divergent");n=x.name[6:];rec=files[n]
            need(len(b)==rec["bytes"] and sha(b)==rec["sha256"],"empreinte TAR divergente");data[n]=b
        need(manifest==index and seen=={"manifest.json",*("world/"+n for n in files)},"manifeste natif divergent")
    identity,fuel=entity_witness(data);need(fuel==index["fuel_attachment_sha256"],"preuve carburant divergente")
    return data,identity
def unpack_seed(raw,index,dest):
    data,identity=seed_members(raw,index);need(not dest.exists() and not dest.is_symlink(),"destination déjà présente");dest.mkdir()
    for name,b in data.items():
        out=dest.joinpath(*safe_member(name).parts);out.parent.mkdir(parents=True,exist_ok=True)
        with out.open("xb") as f:f.write(b)
    return identity
def inputs():
    raw=check_bytes(HERE/"ADASTRA-INPUTS.json",2<<20,INPUTS_SHA256);m=json.loads(raw)
    need(set(m)=={"manifest","runtime"},"manifeste invalide");manifest=m["manifest"];validate_index(manifest["files"])
    need(manifest["source_run"]=="51428238260" and manifest["same_uuid"] is True and manifest["seed_and_cold_native"] is True and manifest["qa_host_absent"] is True and manifest["players"]==0 and manifest["launch"] is False and manifest["player_release"] is False,"preuve source divergente")
    rt=m["runtime"];need(rt["minecraft"]=="1.21.1" and rt["neoforge"]=="21.1.268" and rt["java"]==21 and rt["client_core_mrpack_sha256"]==CORE_PACK and rt["installer_url"]==INSTALLER[0] and rt["installer_sha256"]==INSTALLER[1],"versions divergentes")
    need(set(rt["core_artifacts"])==set(CORE),"Core divergent")
    for n,rec in rt["core_artifacts"].items():need(rec["sha256"]==CORE[n][1] and type(rec["bytes"]) is int and 0<rec["bytes"]<=64<<20 and re.fullmatch(r"[a-f0-9]{40}",rec["sha1"]) and re.fullmatch(r"[a-f0-9]{128}",rec["sha512"]),"empreintes invalides")
    library_checks(rt);m["world"]=manifest["files"];return m
def source_guard(player):
    need(SOURCE_READY and (DOCKER_PATH_QUALIFIED or not player),"chemin Docker non qualifié")
    m=inputs();check_bytes(HERE/"tlc-ad-astra-stock.mrpack",2<<20,CORE_PACK)
    raw=check_bytes(HERE/"adastra-stock-seed-not-playable.tar.gz",MAX_ARCHIVE,ARCHIVE_SHA256)
    _,identity=seed_members(raw,m["manifest"]);m["uuid"]=identity
    if player:qualification()
    return m
def qualification():
    need(DOCKER_PATH_QUALIFIED and HEX.fullmatch(QUALIFICATION_SHA256),"qualification Docker absente")
    raw=check_bytes(HERE/'player-qualification.txt',512,QUALIFICATION_SHA256)
    expected=("schema=1\narchive_sha256="+ARCHIVE_SHA256+"\npack_sha256="+CORE_PACK+"\nsmoke=1\nsame_path_docker=1\n").encode("ascii")
    need(raw==expected,"qualification Docker divergente");return raw
def java_args(nonce,mode):
    need(mode in ("player","smoke") and NONCE.fullmatch(nonce),"mode inconnu")
    return ["-Xms1G","-Xmx3G","@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt","nogui"]
def console_path(nonce):
    need(NONCE.fullmatch(nonce),"console nonce invalide")
    return "/tmp/tlc-adastra-console-"+nonce
def console_check(path):
    # Literal path derived only from a validated nonce, not a user argument.
    need(re.fullmatch(r"/tmp/tlc-adastra-console-[a-f0-9]{32}",path),"console chemin invalide")
    return f"test ! -L '{path}'; test -p '{path}'; test \"$(stat -c '%u:%g:%a' '{path}')\" = '1000:1000:600'"
def runtime_args(nonce,mode):
    path=console_path(nonce)
    script=f"set -eu; umask 077; test ! -e '{path}'; test ! -L '{path}'; mkfifo -m 600 '{path}'; "+console_check(path)+f"; exec 3<>'{path}'; exec java \"$@\" <&3"
    return ["-c",script,"tlc-stock-console",*java_args(nonce,mode)]
def library_checks(runtime):
    index=runtime["libraries_sha256"]
    need(type(index) is dict and 1<=len(index)<=4096,"index bibliothèques invalide")
    seen=set()
    for path,digest in index.items():
        p=PurePosixPath(path)
        need(p.parts and not p.is_absolute() and path=="/".join(p.parts) and
             all(re.fullmatch(r"[A-Za-z0-9_.+-]+",x) and x not in (".","..") for x in p.parts)
             and path.lower() not in seen and HEX.fullmatch(digest),"chemin bibliothèque invalide")
        seen.add(path.lower())
    need("net/neoforged/neoforge/21.1.268/unix_args.txt" in index,"arguments NeoForge absents de l'index")
    return ("\n".join(f"{h}  libraries/{p}" for p,h in sorted(index.items()))+"\n").encode("ascii")
def fetch(url,digest,target):
    # Official exact references, bounded bytes and digest; no JAR is bundled in client pack.
    with exact_open(url,120) as f:
        need(f.geturl()==url,"redirection de téléchargement refusée")
        b=f.read((64<<20)+1)
    need(len(b)<=64<<20 and sha(b)==digest,"artefact officiel divergent")
    with target.open("xb") as f:f.write(b)
def root_path(nonce):
    need(NONCE.fullmatch(nonce),"nonce invalide");return "/data/"+WORLD+"-"+nonce
def volume(nonce):
    p=run(["docker","volume","inspect",volume_name(nonce)],ok=False)
    if p.returncode:return False
    x=json.loads(p.stdout);need(len(x)==1,"volume ambigu");v=x[0];labels=v.get("Labels") or {}
    need(v.get("Name")==volume_name(nonce) and v.get("Driver")=="local" and not v.get("Options")
         and labels.get("com.tlc.project")==PROJECT and labels.get("com.tlc.nonce")==nonce,"volume existant étranger; refus")
    return True
def inspect_owned(cid,expected_nonce=None):
    need(HEX.fullmatch(cid),"identifiant conteneur invalide")
    rows=json.loads(run(["docker","inspect",cid]).stdout)
    need(isinstance(rows,list) and len(rows)==1,"conteneur ambigu")
    x=rows[0];cfg=x["Config"];host=x["HostConfig"];labels=cfg.get("Labels") or {}
    nonce=labels.get("com.tlc.nonce","")
    need(NONCE.fullmatch(nonce) and (expected_nonce is None or expected_nonce==nonce),"nonce conteneur divergent")
    need(x["Id"]==cid and x["Name"]=="/"+NAME and labels.get("com.tlc.project")==PROJECT
         and cfg["Image"]==IMAGE and cfg["WorkingDir"]==root_path(nonce) and cfg["User"]=="1000:1000"
         and cfg.get("Entrypoint")==["/bin/bash"] and cfg.get("Cmd")==runtime_args(nonce,labels.get('com.tlc.mode'))
         and cfg.get("OpenStdin") is True and not cfg.get("Tty") and (cfg.get("Healthcheck") or {}).get("Test")==["NONE"],"conteneur étranger")
    need(not host.get("Privileged") and not host.get("CapAdd") and set(host.get("CapDrop") or [])=={"ALL"}
         and set(host.get("SecurityOpt") or []) in ({"no-new-privileges"},{"no-new-privileges:true"})
         and host.get("PidMode") in ("",None) and host.get("RestartPolicy",{}).get("Name")=="no"
         and host.get("RestartPolicy",{}).get("MaximumRetryCount")==0 and host.get("LogConfig")=={"Type":"json-file","Config":{"max-size":"8m","max-file":"1"}},"garde conteneur divergente")
    mounts=x["Mounts"];need(len(mounts)==1 and mounts[0]["Destination"]=="/data"
         and mounts[0]["Type"]=="volume" and mounts[0]["Name"]==volume_name(nonce) and mounts[0].get("RW") is True
         and volume(nonce),"montages non dédiés")
    mode=host.get("NetworkMode")
    need((mode,labels.get("com.tlc.mode")) in (("none","smoke"),("bridge","player")),"réseau conteneur divergent")
    bindings(x,mode=="bridge")
    return x
def container():
    p=run(["docker","ps","-a","--no-trunc","--filter","label=com.tlc.project="+PROJECT,"--format","{{.ID}}"])
    ids=p.stdout.split();need(len(ids)<=1 and all(HEX.fullmatch(i) for i in ids),"projet ambigu")
    return inspect_owned(ids[0]) if ids else None
def attached(nonce,expected=None):
    ids=run(["docker","ps","-a","--no-trunc","--filter","volume="+volume_name(nonce),"--format","{{.ID}}"]).stdout.split()
    need(ids==([expected] if expected else []),"volume associé à un autre conteneur")
def bindings(x,player):
    b=x["HostConfig"].get("PortBindings") or {}
    need(x["HostConfig"].get("NetworkMode")==("bridge" if player else "none")
         and b==({"25565/tcp":[{"HostIp":"127.0.0.1","HostPort":str(PORT)}]} if player else {}),"réseau ou port inattendu")
def owned_helper(volume,root,body,tag,staging=None,network="none",timeout=120,readonly=False):
    """Tracked helper: detached start/wait, bounded logs, exact captured CID cleanup even on timeout."""
    need(IMAGE_VALIDATED and re.fullmatch(r"[a-z0-9-]{3,80}",volume) and re.fullmatch(r"[a-z0-9-]{3,60}",tag)
         and re.fullmatch(r"/data/"+WORLD+r"-[a-f0-9]{32}",root)
         and network in ("none","bridge") and (not staging or network=="none"),"helper hors périmètre")
    token=secrets.token_hex(8);name=tag+"-helper-"+token
    mount=f"type=volume,source={volume},target=/data,volume-nocopy"+(",readonly" if readonly else "")
    caps={"CHOWN","DAC_OVERRIDE","FOWNER"} if staging else set()
    user="0:0" if staging else "1000:1000"
    work="/data" if staging else root
    with tempfile.TemporaryDirectory(prefix="tlc-helper-id-") as td:
        cidfile=Path(td).resolve()/"cid"
        args=["docker","create","--cidfile",str(cidfile),"--name",name,"--label","com.tlc.helper="+token,
              "--network",network,"--restart","no","--no-healthcheck","--user",user,"--workdir",work,
              "--cap-drop","ALL","--security-opt","no-new-privileges","--log-driver","json-file",
              "--log-opt","max-size=8m","--log-opt","max-file=1","--mount",mount]
        if staging:
            need("," not in str(staging) and "\n" not in str(staging),"chemin Docker ambigu")
            args+=["--read-only","--cap-add","CHOWN","--cap-add","DAC_OVERRIDE","--cap-add","FOWNER",
                   "--mount",f"type=bind,source={staging},target=/fixture,readonly"]
        elif readonly:args+=["--read-only"]
        args+=["--entrypoint","/bin/bash",IMAGE,"-c",body]
        def identity(cid):
            need(HEX.fullmatch(cid),"helper identifiant invalide")
            rows=json.loads(run(["docker","inspect",cid]).stdout)
            need(len(rows)==1,"helper ambigu");x=rows[0]
            need(x["Id"]==cid and x["Name"]=="/"+name and (x["Config"].get("Labels") or {}).get("com.tlc.helper")==token,"helper non identifié")
            return x
        def exact(cid):
            x=identity(cid);c=x["Config"];h=x["HostConfig"]
            need(c["Image"]==IMAGE and c["User"]==user and c["WorkingDir"]==work
                 and c["Entrypoint"]==["/bin/bash"] and c["Cmd"]==["-c",body]
                 and (c.get("Healthcheck") or {}).get("Test")==["NONE"],"helper non identifié")
            need(h.get("NetworkMode")==network and not h.get("PortBindings") and not h.get("Privileged")
                 and set(h.get("CapDrop") or [])=={"ALL"} and {v.removeprefix("CAP_") for v in (h.get("CapAdd") or [])}==caps
                 and set(h.get("SecurityOpt") or []) in ({"no-new-privileges"},{"no-new-privileges:true"})
                 and h.get("PidMode") in ("",None) and h.get("RestartPolicy",{}).get("Name")=="no"
                 and h.get("LogConfig")=={"Type":"json-file","Config":{"max-size":"8m","max-file":"1"}}
                 and bool(h.get("ReadonlyRootfs"))==bool(staging or readonly),"helper garde divergente")
            mounts={v["Destination"]:v for v in x["Mounts"]}
            need(len(mounts)==len(x["Mounts"]) and set(mounts)==({"/data","/fixture"} if staging else {"/data"})
                 and mounts["/data"]["Type"]=="volume" and mounts["/data"]["Name"]==volume
                 and mounts["/data"].get("RW") is (not readonly),"helper montages divergents")
            if staging:need(mounts["/fixture"]["Type"]=="bind" and mounts["/fixture"].get("RW") is False,"helper fixture non protégée")
            return x
        cid=None
        try:
            p=run(args,timeout=60)
            cid=p.stdout.strip();need(HEX.fullmatch(cid) and regular(cidfile,128).decode("ascii").strip()==cid,"helper create ambigu")
            need(not exact(cid)["State"]["Running"],"helper actif avant start")
            run(["docker","start",cid],timeout=60)
            need(run(["docker","wait",cid],timeout=timeout).stdout.strip()=="0","helper exit non confirmé")
            x=exact(cid);need(not x["State"]["Running"] and x["State"]["ExitCode"]==0,"helper non propre")
            out=run(["docker","logs","--tail","20000",cid],timeout=30)
            need(len(out.stdout.encode())+len(out.stderr.encode())<=8<<20,"helper logs trop volumineux")
            return out
        finally:
            # If create/start/wait CLI timed out, the exclusive cidfile may still identify the exact owned helper.
            if cid is None or not HEX.fullmatch(cid):
                if cidfile.exists():cid=regular(cidfile,128).decode("ascii").strip()
            if cid is not None and HEX.fullmatch(cid):
                x=identity(cid)
                if x["State"]["Running"]:
                    run(["docker","stop","-t","10",cid],timeout=30,ok=False)
                    x=identity(cid)
                need(not x["State"]["Running"] and x["State"]["Pid"]==0,"helper encore actif; arrêt refusé")
                run(["docker","rm",cid],timeout=30)
def helper(nonce,body,staging=None,network="none",timeout=120,readonly=False):
    return owned_helper(volume_name(nonce),root_path(nonce),body,PROJECT,staging,network,timeout,readonly)
def props(mode):
    need(mode in ("player","smoke"),"mode inconnu")
    player=mode=="player"
    generator=json.dumps({"biome":"minecraft:plains","layers":[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:dirt","height":127},{"block":"minecraft:stone","height":1}],"structure_overrides":[]},separators=(",",":"))
    return {"server-ip":"0.0.0.0" if player else "127.0.0.1","server-port":"25565" if player else "0","online-mode":"true","white-list":"true","enforce-whitelist":"true","max-players":"4" if player else "1",
      "enable-rcon":"false","enable-query":"false","enable-status":"false","enable-jmx-monitoring":"false","level-name":WORLD,"level-seed":"2642026","level-type":"minecraft:flat","generate-structures":"false","generator-settings":generator,"gamemode":"creative","force-gamemode":"true","difficulty":"peaceful","spawn-animals":"false","spawn-monsters":"false","spawn-npcs":"false","spawn-protection":"0","view-distance":"4","simulation-distance":"4"}
def mode_seal(mode,m):
    stem="player" if mode=="player" else "cold"
    return ".stock-"+stem+"-seal",f"TLC_ADASTRA_STOCK_{'PLAYER' if mode=='player' else 'COLD'}_V1\n{m['nonce']}\n".encode("ascii")
def prepare_fresh(staging,m,entries,mode):
    nonce=m["nonce"];root=root_path(nonce)
    stage('prefetch_unpack')
    identity=unpack_seed(check_bytes(HERE/"adastra-stock-seed-not-playable.tar.gz",MAX_ARCHIVE,ARCHIVE_SHA256),m["manifest"],staging/WORLD)
    need(identity==m["uuid"],"identité native divergente");(staging/"mods").mkdir()
    stage('prefetch_mods')
    for name,(url,digest) in CORE.items():
        path=staging/"mods"/name;fetch(url,digest,path);b=regular(path,64<<20);rec=m["runtime"]["core_artifacts"][name]
        need(len(b)==rec["bytes"] and hashlib.sha1(b).hexdigest()==rec["sha1"] and hashlib.sha512(b).hexdigest()==rec["sha512"],"empreintes complémentaires divergentes")
    stage('prefetch_installer')
    fetch(*INSTALLER,staging/"installer.jar")
    (staging/"whitelist.json").write_bytes(json.dumps(entries).encode("ascii"));(staging/"ops.json").write_bytes(b"[]")
    (staging/"eula.txt").write_bytes(b"eula=true\n")
    (staging/"server.properties").write_bytes("".join(f"{k}={v}\n" for k,v in props(mode).items()).encode("ascii"))
    seal,seal_bytes=mode_seal(mode,m);(staging/seal).write_bytes(seal_bytes)
    if mode=="player":(staging/".tlc-player-qualification").write_bytes(qualification())
    (staging/".tlc-local-release").write_bytes((ARCHIVE_SHA256+"\n").encode("ascii"))
    (staging/".tlc-libraries.sha256").write_bytes(library_checks(m["runtime"]))
    files=[WORLD,"mods","installer.jar","whitelist.json","ops.json","eula.txt","server.properties",".tlc-local-release",".tlc-libraries.sha256",seal]
    if mode=="player":files.append(".tlc-player-qualification")
    checks="".join(f"{r['sha256']}  {WORLD}/{p}\n" for p,r in sorted(m["world"].items()))
    checks+="".join(f"{h}  mods/{n}\n" for n,(_,h) in sorted(CORE.items()))+INSTALLER[1]+"  installer.jar\n"
    checks+="".join(f"{sha(regular(staging/n,65536))}  {n}\n" for n in files if n not in (WORLD,"mods","installer.jar"))
    sc=checks.encode("ascii");(staging/".tlc-source-checks").write_bytes(sc)
    script=f"""set -euo pipefail
existing=$(ls -A /data)
test -z "$existing"
cd /fixture
source_hash=$(sha256sum .tlc-source-checks | cut -d ' ' -f1)
test "$source_hash" = '{sha(sc)}'
sha256sum -c .tlc-source-checks
mkdir {root}
cp -R {' '.join(files)} {root}/
chown -R 1000:1000 {root}
"""
    stage('prefetch_stage_copy')
    helper(nonce,script,staging,timeout=180)
    stage('prefetch_install')
    helper(nonce,f"set -eu\ncd {root}\njava -jar installer.jar --installServer\ntest -f libraries/net/neoforged/neoforge/21.1.268/unix_args.txt",network="bridge",timeout=900)
def verify_root(m,entries,mode,allow_reset=False,fresh=False):
    nonce=m["nonce"];root=root_path(nonce)
    checks="".join(f"{h}  mods/{n}\n" for n,(_,h) in sorted(CORE.items()))
    seal,seal_bytes=mode_seal(mode,m)
    checks+=sha((ARCHIVE_SHA256+"\n").encode())+"  .tlc-local-release\n"+sha(library_checks(m["runtime"]))+"  .tlc-libraries.sha256\n"+sha(seal_bytes)+"  "+seal+"\n"
    if mode=="player":checks+=QUALIFICATION_SHA256+"  .tlc-player-qualification\n"
    lib_count=len(m["runtime"]["libraries_sha256"])
    script=f"""set -euo pipefail
cd {root}
test -d {WORLD}
test ! -L {WORLD}
test -f {WORLD}/level.dat
test ! -L {WORLD}/level.dat
test -d mods
test ! -L mods
test -d libraries
test ! -L libraries
for n in {seal} .tlc-local-release .tlc-libraries.sha256 whitelist.json ops.json server.properties; do test -f "$n"; test ! -L "$n"; done
unexpected=$(find mods -mindepth 1 -maxdepth 1 ! -type f -print -quit)
test -z "$unexpected"
count=$(find mods -mindepth 1 -maxdepth 1 -type f -printf '.\\n' | wc -l)
test "$count" = 4
unexpected=$(find libraries ! -type d ! -type f -print -quit)
test -z "$unexpected"
count=$(find libraries -type f -printf '.\\n' | wc -l)
test "$count" = {lib_count}
sha256sum -c .tlc-libraries.sha256
sha256sum -c - <<'CHECKS'
{checks}CHECKS
"""
    other=".stock-cold-seal" if mode=="player" else ".stock-player-seal"
    script+=f"test ! -e {other}\ntest ! -L {other}\n"
    if fresh:
        script+=f"count=$(find {WORLD} -type f -printf '.\\n' | wc -l)\ntest \"$count\" = {len(m['world'])}\nunexpected=$(find {WORLD} ! -type d ! -type f -print -quit)\ntest -z \"$unexpected\"\n"
        checks2="".join(f"{rec['sha256']}  {WORLD}/{name}\n" for name,rec in sorted(m["world"].items()))
        script+="sha256sum -c - <<'WORLD_CHECKS'\n"+checks2+"WORLD_CHECKS\n"
    for key,value in props(mode).items():
        if key in ("level-type","generator-settings"):continue
        script+=f"test \"$(grep -Fxc -- '{key}={value}' server.properties)\" = 1\ntest \"$(grep -c '^{key}=' server.properties)\" = 1\n"
    poststop=STAGE=="closed_root_verify"
    if poststop:stage("closed_root_files")
    helper(nonce,script,timeout=60,readonly=True)
    if poststop:stage("closed_root_access")
    out=helper(nonce,"set -euo pipefail; cat whitelist.json; printf '\\n'; cat ops.json",readonly=True).stdout
    dec=json.JSONDecoder();wl,i=dec.raw_decode(out.lstrip());tail=out.lstrip()[i:].lstrip();ops,j=dec.raw_decode(tail)
    need(isinstance(wl,list) and sorted((e["uuid"],e["name"].lower()) for e in wl)==sorted((e["uuid"],e["name"].lower()) for e in entries) and ops==[] and not tail[j:].strip(),"identités persistées divergentes")
def create(m,player):
    global OWNED_SMOKE_CID
    # Never construct an armed launch from an unsealed package.
    need(SOURCE_READY and (DOCKER_PATH_QUALIFIED or not player) and HEX.fullmatch(ARCHIVE_SHA256) and IMAGE_VALIDATED,"stock ou image non qualifié; armement refusé")
    nonce=m["nonce"];root=root_path(nonce)
    attached(nonce)
    args=["docker","create","--name",NAME,"--label","com.tlc.project="+PROJECT,"--label","com.tlc.nonce="+nonce,
          "--label","com.tlc.mode="+("player" if player else "smoke"),"--network","bridge" if player else "none","--restart","no","--no-healthcheck","--interactive","--log-driver","json-file","--log-opt","max-size=8m","--log-opt","max-file=1","--user","1000:1000","--cap-drop","ALL",
          "--security-opt","no-new-privileges","--mount",f"type=volume,source={volume_name(nonce)},target=/data,volume-nocopy",
          "--workdir",root]
    if player:args+=["--publish",f"127.0.0.1:{PORT}:25565"]
    args+=["--entrypoint","/bin/bash",IMAGE,*runtime_args(nonce,"player" if player else "smoke")]
    # Only the id returned by this exact docker create is ours. No broad label lookup for rollback.
    cid=run(args,timeout=120).stdout.strip()
    need(HEX.fullmatch(cid),"identifiant création ambigu")
    if not player:OWNED_SMOKE_CID=cid
    x=inspect_owned(cid,nonce);need(not x["State"]["Running"],"création non confirmée");bindings(x,player);attached(nonce,cid)
    return cid
def console_send(cid,commands):
    # A stock FIFO keeps Java stdin open across independent command writes.
    # No RCON port/password, no external listener, no background reader.
    need(commands==["stop"] or commands==stock_commands()[0],"commande console hors liste")
    x=inspect_owned(cid);need(x["State"]["Running"],"console serveur non actif")
    nonce=x["Config"]["Labels"]["com.tlc.nonce"];path=console_path(nonce)
    # Commands are separate argv values; the shell never interprets them.
    script="set -eu; "+console_check(path)+f"; printf '%s\\n' \"$@\" > '{path}'"
    p=run(["docker","exec","--user","1000:1000",cid,"/usr/bin/timeout","10s","/bin/bash","-c",script,"tlc-stock-write",*commands],timeout=20)
    need(not p.stdout and not p.stderr,"console écriture non confirmée")
def clean_stop(cid):
    stage("closed_stop_fifo")
    console_send(cid,["stop"])
    end=time.monotonic()+120
    while time.monotonic()<end:
        stage("closed_stop_inspect")
        x=inspect_owned(cid);need(x["Id"]==cid,"conteneur changé pendant arrêt")
        if not x["State"]["Running"]:
            stage("closed_stop_java_exit")
            need(x["State"]["ExitCode"]==0,"arrêt serveur non propre")
            return
        time.sleep(2)
    stage("closed_stop_deadline")
    raise Refused("arrêt propre non confirmé")
def ready(cid,mode,ident):
    end=time.monotonic()+600
    while time.monotonic()<end:
        x=inspect_owned(cid);need(x["State"]["Running"],"serveur arrêté avant préparation")
        p=run(["docker","logs","--tail","300",cid]);logs=p.stdout+"\n"+p.stderr
        if sum(bool(re.search(r"\bDone \([0-9.]+s\)! For help, type ",line)) for line in logs.splitlines())==1:return
        time.sleep(3)
    raise Refused("serveur non prêt")
def stock_commands():
    # Genuine console commands, no player or launch. Every pad state plus sign block.
    commands=["list"];markers=[]
    parts=[("top_left",1,1),("top",1,0),("top_right",1,-1),("left",0,1),("center",0,0),("right",0,-1),("bottom_left",-1,1),("bottom",-1,0),("bottom_right",-1,-1)]
    for i,(part,x,z) in enumerate(parts):
        m=f"TLC_ADASTRA_PAD_{i}_PASS";commands.append(f"execute if block {x} 65 {z} ad_astra:launch_pad[part={part},powered=false,waterlogged=false] run say {m}");markers.append(m)
    for i,x in enumerate((-2,2)):
        m=f"TLC_ADASTRA_SIGN_{i}_PASS";commands.append(f"execute if block {x} 65 10 minecraft:oak_sign run say {m}");markers.append(m)
    commands.append("save-all flush")
    return commands,markers
def smoke_console(cid):
    commands,markers=stock_commands()
    console_send(cid,commands)
    end=time.monotonic()+60
    while time.monotonic()<end:
        need(inspect_owned(cid)["State"]["Running"],"serveur fermé avant preuve")
        q=run(["docker","logs","--tail","600",cid]);logs=q.stdout+"\n"+q.stderr
        if all(len(re.findall(r"(?m)\[Server\] "+m+r"$",logs))==1 for m in markers) and re.search(r"There are 0 of a max of 1 players online",logs) and "Saved the game" in logs:return
        time.sleep(2)
    raise Refused("preuve console non confirmée")
def stock_inventory_body(root,files):
    need(files==["entities/r.-1.-1.mca","entities/r.-1.0.mca","entities/r.0.-1.mca","entities/r.0.0.mca"],"index entités divergent")
    return f"set -euo pipefail\ncd {root}/{WORLD}\n"+"unexpected=$(find . -type f -path '*/entities/*' -print | LC_ALL=C sort)\ntest \"$unexpected\" = \"$(printf '%s\\n' "+" ".join("./"+k for k in files)+")\"\n"
def stock_readback(m):
    # Exact closed Overworld entity region family; no raw UUID is printed.
    n=m["nonce"];root=root_path(n);files=sorted(k for k in m["world"] if k.startswith("entities/"))
    stage("stock_readback_inventory")
    inventory=stock_inventory_body(root,files)
    helper(n,inventory,readonly=True)
    stage("stock_readback_region_read")
    # Repeat the same inventory check in the read helper to preserve the strict
    # pre-read family equality; the world is stopped and the mount read-only.
    body=inventory
    for k in files:body+=f"test -f {k}\ntest ! -L {k}\ntest \"$(stat -c %s {k})\" -le 1048576\nbase64 -w0 {k}\nprintf '\\n'\n"
    raw=helper(n,body,readonly=True).stdout.splitlines()
    stage("stock_readback_decode")
    need(len(raw)==4,"lecture entités divergente")
    data={k:base64.b64decode(v,validate=True) for k,v in zip(files,raw,strict=True)}
    stage("stock_readback_typed_witness")
    identity,fuel=entity_witness(data,m["uuid"]);need(identity==m["uuid"] and fuel==m["manifest"]["fuel_attachment_sha256"],"identité ou carburant perdu")

def check_closed(cid):
    global STOP_WITNESS
    stage("closed_state_inspect")
    x=inspect_owned(cid);state=x["State"]
    stage("closed_state_running")
    need(not state["Running"] and not state.get("Restarting") and not state.get("Dead"),"arrêt non confirmé")
    stage("closed_state_oom")
    need(not state.get("OOMKilled"),"arrêt non confirmé")
    stage("closed_state_pid")
    need(state.get("Pid")==0,"arrêt non confirmé")
    stage("closed_state_exit")
    need(state["ExitCode"]==0,"arrêt non confirmé")
    stage("closed_log_read")
    p=run(["docker","logs","--tail","1200",cid]);lines=(p.stdout+"\n"+p.stderr).splitlines()
    stop=[i for i,l in enumerate(lines) if "Stopping server" in l];save=[i for i,l in enumerate(lines) if "All dimensions are saved" in l]
    after=len([i for i in save if i>stop[0]]) if len(stop)==1 else 0
    STOP_WITNESS=(min(len(stop),1201),min(len(save),1201),min(after,1201))
    stage("closed_log_stop")
    need(len(stop)==1,"arrêt/sauvegarde non observés")
    stage("closed_log_save")
    need(after==1,"arrêt/sauvegarde non observés")
    stage("closed_attachment")
    attached(x["Config"]["Labels"]["com.tlc.nonce"],cid)
    return x
def reset_requested(cid,m):
    check_closed(cid);return False
def create_volume(nonce):
    need(not volume(nonce),"génération déjà présente")
    run(["docker","volume","create","--label","com.tlc.project="+PROJECT,"--label","com.tlc.nonce="+nonce,volume_name(nonce)])
    need(volume(nonce),"création volume refusée")
@contextlib.contextmanager
def project_lock(smoke):
    root=(HERE if smoke else Path(os.environ["LOCALAPPDATA"]).resolve()/"TLC-AdAstraStock")
    root.mkdir(exist_ok=True)
    need(root.resolve()==root and not root.is_symlink() and not getattr(root.lstat(),'st_file_attributes',0)&0x400,"dossier local non sûr")
    path=root/".launcher.lock"
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);before=path.lstat()
    try:yield
    finally:
        os.close(fd);after=path.lstat()
        need((before.st_dev,before.st_ino)==(after.st_dev,after.st_ino) and after.st_nlink==1 and not path.is_symlink(),"verrou remplacé; refus suppression")
        path.unlink()
def cleanup_failed_smoke():
    # Hosted and newly allocated synthetic volume only. Never look up a replacement
    # container by label; unknown attachment/identity is a hard refusal.
    global OWNED_SMOKE_CID,OWNED_SMOKE_NONCE
    nonce=OWNED_SMOKE_NONCE
    if nonce is None:
        need(OWNED_SMOKE_CID is None,"smoke identité ambiguë")
        return
    need(NONCE.fullmatch(nonce) and DOCKER_ENDPOINT=="unix:///var/run/docker.sock","smoke hors périmètre")
    cid=OWNED_SMOKE_CID
    if cid is not None:
        x=inspect_owned(cid,nonce)
        need(x["Config"]["Labels"]["com.tlc.mode"]=="smoke","smoke mode divergent")
        attached(nonce,cid)
        if x["State"]["Running"]:
            run(["docker","stop","-t","10",cid],timeout=30,ok=False)
        x=inspect_owned(cid,nonce)
        need(not x["State"]["Running"] and x["State"]["Pid"]==0,"smoke actif")
        run(["docker","rm",cid],timeout=30)
        OWNED_SMOKE_CID=None
    attached(nonce)
    need(volume(nonce),"smoke volume ambigu")
    run(["docker","volume","rm",volume_name(nonce)],timeout=30)
    need(not volume(nonce),"smoke nettoyage non confirmé")
    OWNED_SMOKE_NONCE=None

def main():
    global OWNED_ACTIVE,OWNED_SMOKE_NONCE,OWNED_SMOKE_CID
    parser=argparse.ArgumentParser();parser.add_argument("action",nargs="?",choices=("start","stop","status","smoke"),default="start");args=parser.parse_args()
    smoke=args.action=="smoke"
    if smoke and os.name=='posix':
        def interrupt(signum,frame):raise KeyboardInterrupt()
        signal.signal(signal.SIGTERM,interrupt)
    # Public launch cannot be armed by env or command line. The hosted smoke
    # path also needs separate immutable source review and exact wrapper.
    need(SOURCE_READY and (DOCKER_PATH_QUALIFIED or smoke),"stock et chemin Docker non qualifiés")
    stage("sealed_artifacts");m=source_guard(not smoke)
    stage("local_engine");local_engine(smoke)
    with project_lock(smoke):
        current=container()
        if args.action=="status":
            print("Labo spatial : "+("démarré" if current and current["State"]["Running"] else "arrêté"));return
        if args.action=="stop":
            if current and current["State"]["Running"]:
                stage("stop");OWNED_ACTIVE=current["Id"];clean_stop(OWNED_ACTIVE);check_closed(OWNED_ACTIVE);OWNED_ACTIVE=None
            print("Labo spatial arrêté. Volume conservé.");return
        need(not(current and current["State"]["Running"]),"labo déjà démarré")
        entries=[] if smoke else config()
        stage("image_guard");image_guard()
        # Existing published player instance can restart only unchanged with
        # exact access and host guards; requested reset generates a NEW volume.
        mode="smoke" if smoke else "player"
        need(not smoke or current is None,"smoke doit être neuf")
        new=True
        if current:
            old=current["Config"]["Labels"]["com.tlc.nonce"];need(current["Config"]["Labels"]["com.tlc.mode"]=="player","mode précédent divergent")
            m["nonce"]=old;verify_root(m,entries,mode,allow_reset=True)
            requested=reset_requested(current["Id"],m)
            # This host has an exclusive create-only init. A new run always
            # uses a fresh verified seed and leaves the previous volume intact.
            print("Reset demandé." if requested else "Nouveau départ du banc; ancienne sauvegarde conservée.")
            new=True
        if new:
            # Fresh cryptographic generation, no delete/overwrite/reuse.
            m["nonce"]=secrets.token_hex(16)
            create_volume(m["nonce"])
            if smoke:OWNED_SMOKE_NONCE=m['nonce']
            with tempfile.TemporaryDirectory(prefix="tlc-adastra-stock-") as td:
                stage("prefetch");prepare_fresh(Path(td).resolve(),m,entries,mode)
            stage("verified_root");verify_root(m,entries,mode,fresh=True)
        if current:
            oldid=current["Id"];need(not inspect_owned(oldid)["State"]["Running"],"ancien conteneur relancé")
            run(["docker","rm",oldid]) # deliberately NO -v; old volume retained
            need(volume(old),"ancien volume non confirmé")
        stage("create");cid=create(m,not smoke)
        stage("boot");OWNED_ACTIVE=cid;run(["docker","start",cid]);ready(cid,mode,m["uuid"])
        if smoke:
            stage("stock_console");smoke_console(cid);stage("closed_stop");clean_stop(cid);check_closed(cid);OWNED_ACTIVE=None;stage("closed_root_verify");verify_root(m,entries,mode)
            stage("closed_player_log");logs=run(["docker","logs","--tail","1200",cid]);need(not re.search(r"joined the game|logged in with entity id",logs.stdout+"\n"+logs.stderr,re.I),"joueur pendant smoke")
            stage("stock_readback");stock_readback(m)
            run(["docker","rm",cid]);OWNED_SMOKE_CID=None;attached(m["nonce"]);need(volume(m["nonce"]),"fixture volume divergent")
            run(["docker","volume","rm",volume_name(m["nonce"])]);need(not volume(m["nonce"]),"nettoyage smoke non confirmé");OWNED_SMOKE_NONCE=None
            print("TLC_ADASTRA_STOCK_DOCKER_CLOSED_PASS same_uuid=1 tank=1 pad=9 signs=2 players=0 published_ports=0 release=0 cleanup=1")
        else:
            OWNED_ACTIVE=None
            print("Labo spatial local prêt pour essai joueur : 127.0.0.1:25582. Aucun test joueur n'est encore revendiqué.")
if __name__=="__main__":
    try:main()
    except (Refused,OSError,ValueError,TypeError,AttributeError,KeyError,tarfile.TarError,zipfile.BadZipFile,subprocess.SubprocessError,EOFError,KeyboardInterrupt):
        if len(sys.argv)==2 and sys.argv[1]=="smoke":
            # Never signal a personal container in this branch.
            cleanup="unconfirmed"
            try:
                cleanup_failed_smoke();cleanup="verified_owned_only"
            except Exception:pass
            if STOP_WITNESS is not None:
                print("TLC_ADASTRA_STOCK_STOP_WITNESS stop="+str(STOP_WITNESS[0])+" saves="+str(STOP_WITNESS[1])+" after="+str(STOP_WITNESS[2]),file=sys.stderr,flush=True)
            print("TLC_ADASTRA_STOCK_SMOKE_FAILURE phase="+STAGE+" cleanup="+cleanup,file=sys.stderr,flush=True)
        else:
            try:
                if OWNED_ACTIVE is not None:
                    x=inspect_owned(OWNED_ACTIVE)
                    if x["State"]["Running"]:run(["docker","stop","-t","60",OWNED_ACTIVE],timeout=90,ok=False)
            except Exception:pass
            print("Lancement spatial non confirmé, étape "+STAGE+". Volume conservé.",file=sys.stderr)
        raise SystemExit(2)

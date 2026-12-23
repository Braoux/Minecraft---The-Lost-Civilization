#!/usr/bin/env python3
"""Windows/Docker Desktop naval lab candidate. No runtime until exact package + Docker path are independently prequalified."""
import argparse,contextlib,hashlib,io,json,os,re,secrets,stat,subprocess,sys,tarfile,zipfile,tempfile,time,urllib.request,uuid
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
PROJECT="tlc-playlab-naval294-v1"
NAME=PROJECT
PORT=25578
WORLD="tlc-naval294-station"
IMAGE="docker.io/itzg/minecraft-server:2026.12.0-java21@sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456"
CORE_PACK="adb9d53938bed3c10d082704b958e490312c1f638bb6378abc2335879a97fb12"
CORE={"create-1.21.1-6.0.10.jar":("https://cdn.modrinth.com/data/LNytGWDc/versions/UjX6dr61/create-1.21.1-6.0.10.jar","ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a"),"sable-neoforge-1.21.1-2.0.6.jar":("https://cdn.modrinth.com/data/T9PomCSv/versions/fg9dTRz9/sable-neoforge-1.21.1-2.0.6.jar","9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2"),"create-aeronautics-bundled-1.21.1-1.3.3.jar":("https://cdn.modrinth.com/data/oWaK0Q19/versions/demX2roU/create-aeronautics-bundled-1.21.1-1.3.3.jar","f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f"),"create_submarine-3.4.8.jar":("https://cdn.modrinth.com/data/mva5q4qZ/versions/ZL3n46XL/create_submarine-3.4.8.jar","fbba14e1fd94420903f6515820378fd76eba935edef6914f36faa42db84816ef")}
INSTALLER=("https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar","6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff")
HOST="tlc-naval294-seed-host.jar"
# Release assembler may populate these only after actual matching hosted closed Docker smoke.
ARCHIVE_SHA256="30c8834d90844548cffbf5cb4757099cb84f4f7054ed7f4419b55b8ff8e8c43a"
DOCKER_PATH_QUALIFIED=False
SOURCE_READY=False
HOST_JAR_SHA256='8ef4d649b5010b7fe33f6d84a58ba4134d5c77db38aabc2565e6dde3e6c4cadd'
INPUTS_SHA256='923d3bf81ab227f1bb41955e0746b17f5350540526c7091ee91136321311c2f6'
QUALIFICATION_SHA256='UNSEALED'
RECEIPT_SHA256='1882dcc357f010fd30b55cb65496258b51cf2ee24df06597062737689fc075a7'
SEED_NONCE=None
DOCKER_ENDPOINT=None
MAX_ARCHIVE=128<<20
MAX_EXPANDED=256<<20
MAX_FILES=4096
HEX=re.compile(r"[a-f0-9]{64}")
NONCE=re.compile(r"[a-f0-9]{32}")
STAGE="guard"
OWNED_ACTIVE=None
IMAGE_VALIDATED=False
HOST_SOURCE='fac74b2a55e1447f11451bd47cde54928601afb3730f80326d087dcfbb550293'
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
        need(os.name=="posix" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization" and os.environ.get("GITHUB_RUN_ATTEMPT")=="1" and os.environ.get("TLC_NAVAL294_SMOKE_ARMED")=="yes","smoke hors périmètre")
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
    root=Path(os.environ["LOCALAPPDATA"]).resolve()/"TLC-Naval294"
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
    need(type(index) is dict and len(index)==30 and "level.dat" in index,"index exact du monde absent")
    seen=set();total=0
    for name,rec in index.items():
        p=safe_member(name);need(name.lower() not in seen and not any(x.lower() in ("playerdata","advancements","stats","session.lock","uid.dat") for x in p.parts),"membre monde interdit")
        seen.add(name.lower());need(type(rec) is dict and set(rec)=={"bytes","sha256"} and type(rec["bytes"]) is int and 0<=rec["bytes"]<=64<<20 and HEX.fullmatch(rec["sha256"]),"index invalide")
        total+=rec["bytes"]
    need(total==3753375,"taille totale inattendue")
    return index
def seed_members(raw,index):
    need(sha(raw)==ARCHIVE_SHA256,"archive native divergente");index=validate_index(index);data={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist();need(len(infos)==33 and len({m.filename.lower() for m in infos})==33,"index ZIP divergent")
        for m in infos:
            safe_member(m.filename)
            need(not m.is_dir() and m.create_system==3 and stat.S_ISREG(m.external_attr>>16) and not m.flag_bits&1 and m.file_size<=64<<20,"membre ZIP inattendu")
        need(set(z.namelist())=={"manifest.json","host/"+HOST,"seed-proof.txt"}|{"world/"+n for n in index},"membres ZIP divergents")
        prov=json.loads(z.read("manifest.json"))
        need(prov["schema"]==1 and prov["kind"]=="checked synthetic candidate, not playable" and prov["world_files"]==index
            and prov["cold_same_uuid"] is True and prov["source_unchanged"] is True and prov["player_release"] is False
            and prov["players"]==0 and prov["native_driving"] is False and prov["same_path_docker"] is False
            and len(prov["sable_canonicalization"])==2 and prov["omitted_recreated_defaults"]=={},"preuve native divergente")
        host=z.read("host/"+HOST);proof=z.read("seed-proof.txt")
        need(sha(host)==HOST_JAR_SHA256 and len(host)==27827 and prov["host"]=={"bytes":len(host),"sha256":sha(host)},"hôte divergent")
        need(sha(proof)==RECEIPT_SHA256 and len(proof)==124 and prov["proof"]=={"bytes":len(proof),"sha256":sha(proof)},"reçu divergent")
        identity=seed_receipt(proof)
        need(prov["seed_nonce"]==identity[0] and prov["native_uuid"]==identity[1],"identité native divergente")
        for name,rec in index.items():
            info=z.getinfo("world/"+name);need(info.file_size==rec["bytes"],"taille ZIP divergente")
            b=z.read(info);need(len(b)==rec["bytes"] and sha(b)==rec["sha256"],"empreinte ZIP divergente");data[name]=b
        need(set(data)==set(index) and z.testzip() is None,"membre ZIP absent")
    return data,host,proof,identity
def unpack_seed(raw,index,dest):
    data,host,proof,identity=seed_members(raw,index)
    need(not dest.exists() and not dest.is_symlink(),"destination déjà présente");dest.mkdir()
    for name,b in data.items():
        out=dest.joinpath(*safe_member(name).parts);out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb') as f:f.write(b)
    return host,proof,identity
def seed_receipt(raw):
    need(sha(raw)==RECEIPT_SHA256,"reçu natif divergent")
    parts=raw.decode("ascii").splitlines()
    need(len(parts)==4 and parts[0]=="TLC_NAVAL294_SEED_PROOF_V1" and NONCE.fullmatch(parts[1]) and raw.endswith(b"\n"),"reçu natif invalide")
    u=str(uuid.UUID(parts[2]));need(u==parts[2] and uuid.UUID(u).int!=0,"identité native invalide")
    need(re.fullmatch(r"-?\d{1,3}\.\d{5},-?\d{1,3}\.\d{5},-?\d{1,3}\.\d{5}",parts[3]),"pose native invalide")
    return parts[1],u
def inputs():
    raw=check_bytes(HERE/"NAVAL294-INPUTS.json",2<<20,INPUTS_SHA256);m=json.loads(raw)
    need(set(m)=={"world","runtime"},"manifest invalide");validate_index(m["world"])
    rt=m["runtime"];need(rt["minecraft"]=="1.21.1" and rt["neoforge"]=="21.1.268" and rt["java"]==21 and rt["client_core_mrpack_sha256"]==CORE_PACK and rt["installer_url"]==INSTALLER[0] and rt["installer_sha256"]==INSTALLER[1],"versions divergentes")
    need(set(rt["core_artifacts"])==set(CORE),"Core divergent")
    for n,rec in rt["core_artifacts"].items():need(rec["sha256"]==CORE[n][1] and type(rec["bytes"]) is int and 0<rec["bytes"]<=64<<20 and re.fullmatch(r"[a-f0-9]{40}",rec["sha1"]) and re.fullmatch(r"[a-f0-9]{128}",rec["sha512"]),"empreintes Core invalides")
    library_checks(rt);return m
def source_guard(player):
    global SEED_NONCE
    need(SOURCE_READY and (DOCKER_PATH_QUALIFIED or not player) and HEX.fullmatch(HOST_SOURCE) and HEX.fullmatch(HOST_JAR_SHA256),"hôte non qualifié; lancement bloqué")
    m=inputs()
    check_bytes(HERE/"tlc-naval294.mrpack",2<<20,CORE_PACK)
    raw=check_bytes(HERE/"naval294-checked-seed-not-playable.zip",MAX_ARCHIVE,ARCHIVE_SHA256)
    _,_,_,identity=seed_members(raw,m["world"])
    SEED_NONCE=identity[0];m["uuid"]=identity[1]
    if player:qualification()
    return m
def qualification():
    need(DOCKER_PATH_QUALIFIED and HEX.fullmatch(QUALIFICATION_SHA256),"qualification Docker absente")
    raw=check_bytes(HERE/'player-qualification.txt',512,QUALIFICATION_SHA256)
    expected=("schema=1\narchive_sha256="+ARCHIVE_SHA256+"\nhost_jar_sha256="+HOST_JAR_SHA256+"\nsmoke=1\nsame_path_docker=1\n").encode('ascii')
    need(raw==expected,"qualification Docker divergente");return raw
def java_args(nonce,mode):
    need(mode in ("player","smoke") and NONCE.fullmatch(SEED_NONCE or ""),"mode inconnu")
    root=root_path(nonce)
    p="-Dtlc.playerlab.naval294."
    return ["-Xms1G","-Xmx3G",p+"armed=true",p+"mode="+("PLAYER" if mode=="player" else "COLD"),p+"root="+root,p+"nonce="+SEED_NONCE,
            "@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt","nogui"]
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
    need(NONCE.fullmatch(nonce) and NONCE.fullmatch(SEED_NONCE or ""),"nonce invalide");return "/data/"+WORLD+"-"+SEED_NONCE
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
         and cfg.get("Entrypoint")==["java"] and cfg.get("Cmd")==java_args(nonce,labels.get('com.tlc.mode'))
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
        def exact(cid):
            need(HEX.fullmatch(cid),"helper identifiant invalide")
            rows=json.loads(run(["docker","inspect",cid]).stdout)
            need(len(rows)==1,"helper ambigu");x=rows[0];c=x["Config"];h=x["HostConfig"]
            need(x["Id"]==cid and x["Name"]=="/"+name and (c.get("Labels") or {}).get("com.tlc.helper")==token
                 and c["Image"]==IMAGE and c["User"]==user and c["WorkingDir"]==work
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
                x=exact(cid)
                if x["State"]["Running"]:
                    run(["docker","stop","-t","10",cid],timeout=30,ok=False)
                    x=exact(cid)
                need(not x["State"]["Running"],"helper encore actif; arrêt refusé")
                run(["docker","rm",cid],timeout=30)
def helper(nonce,body,staging=None,network="none",timeout=120,readonly=False):
    return owned_helper(volume_name(nonce),root_path(nonce),body,PROJECT,staging,network,timeout,readonly)
def props(mode):
    need(mode in ("player","smoke"),"mode inconnu")
    player=mode=="player"
    generator=json.dumps({"biome":"minecraft:plains","layers":[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:dirt","height":1},{"block":"minecraft:grass_block","height":1}],"structure_overrides":[]},separators=(",",":"))
    return {"server-ip":"0.0.0.0" if player else "127.0.0.1","server-port":"25565" if player else "0","online-mode":"true","white-list":"true","enforce-whitelist":"true","max-players":"4" if player else "1",
      "enable-rcon":"false","enable-query":"false","enable-status":"false","enable-jmx-monitoring":"false","level-name":WORLD,"level-seed":"2942026","level-type":"minecraft:flat","generate-structures":"false","generator-settings":generator,"gamemode":"creative","force-gamemode":"true","difficulty":"peaceful","spawn-animals":"false","spawn-monsters":"false","spawn-npcs":"false","spawn-protection":"0","view-distance":"4","simulation-distance":"4"}
def mode_seal(mode,m):
    stem="player" if mode=="player" else "cold"
    return ".naval-"+stem+"-seal",f"TLC_NAVAL294_{'PLAYER' if mode=='player' else 'COLD'}_V1\n{SEED_NONCE}\n{m['uuid']}\n".encode("ascii")
def prepare_fresh(staging,m,entries,mode):
    nonce=m["nonce"];root=root_path(nonce)
    host,proof,identity=unpack_seed(check_bytes(HERE/"naval294-checked-seed-not-playable.zip",MAX_ARCHIVE,ARCHIVE_SHA256),m["world"],staging/WORLD)
    need(identity==(SEED_NONCE,m["uuid"]),"identité de clone divergente")
    (staging/"mods").mkdir()
    for name,(url,digest) in CORE.items():
        path=staging/"mods"/name;fetch(url,digest,path)
        b=regular(path,64<<20);rec=m["runtime"]["core_artifacts"][name]
        need(len(b)==rec["bytes"] and hashlib.sha1(b).hexdigest()==rec["sha1"] and hashlib.sha512(b).hexdigest()==rec["sha512"],"empreintes Core complémentaires divergentes")
    fetch(*INSTALLER,staging/"installer.jar")
    (staging/"mods"/HOST).write_bytes(host)
    (staging/"whitelist.json").write_bytes(json.dumps(entries).encode("ascii"));(staging/"ops.json").write_bytes(b"[]")
    (staging/"eula.txt").write_bytes(b"eula=true\n")
    (staging/"server.properties").write_bytes("".join(f"{k}={v}\n" for k,v in props(mode).items()).encode("ascii"))
    (staging/".naval-seed-proof").write_bytes(proof)
    (staging/".naval-seed-attempt").write_bytes(b"ONE EXACT NAVAL294 INSTALL ATTEMPT\n")
    seal,seal_bytes=mode_seal(mode,m);(staging/seal).write_bytes(seal_bytes)
    if mode=="player":(staging/".tlc-player-qualification").write_bytes(qualification())
    (staging/".tlc-local-release").write_bytes((ARCHIVE_SHA256+"\n").encode("ascii"))
    (staging/".tlc-libraries.sha256").write_bytes(library_checks(m["runtime"]))
    files=[WORLD,"mods","installer.jar","whitelist.json","ops.json","eula.txt","server.properties",".tlc-local-release",".tlc-libraries.sha256",".naval-seed-proof",".naval-seed-attempt",seal]
    if mode=="player":files.append(".tlc-player-qualification")
    checks="\n".join(f"{r['sha256']}  {WORLD}/{p}" for p,r in sorted(m["world"].items()))
    checks+="\n"+"\n".join(f"{h}  mods/{n}" for n,(_,h) in sorted(CORE.items()))+"\n"+HOST_JAR_SHA256+"  mods/"+HOST+"\n"+INSTALLER[1]+"  installer.jar\n"
    checks+="".join(f"{sha(regular(staging/n,65536))}  {n}\n" for n in files if n not in (WORLD,"mods","installer.jar"))
    source_checks=checks.encode("ascii");(staging/".tlc-source-checks").write_bytes(source_checks)
    script=f"""set -euo pipefail
existing=$(ls -A /data)\ntest -z "$existing"
cd /fixture
source_hash=$(sha256sum .tlc-source-checks | cut -d ' ' -f1)\ntest "$source_hash" = '{sha(source_checks)}'
sha256sum -c .tlc-source-checks
mkdir {root}
cp -R {' '.join(files)} {root}/
chown -R 1000:1000 {root}
"""
    helper(nonce,script,staging,timeout=180)
    helper(nonce,f"set -eu\ncd {root}\njava -jar installer.jar --installServer\ntest -f libraries/net/neoforged/neoforge/21.1.268/unix_args.txt",network="bridge",timeout=900)
def verify_root(m,entries,mode,allow_reset=False,fresh=False):
    nonce=m["nonce"];root=root_path(nonce);checks="".join(f"{h}  mods/{n}\n" for n,(_,h) in sorted(CORE.items()))+HOST_JAR_SHA256+"  mods/"+HOST+"\n"
    seal,seal_bytes=mode_seal(mode,m)
    checks+=sha((ARCHIVE_SHA256+"\n").encode())+"  .tlc-local-release\n"+RECEIPT_SHA256+"  .naval-seed-proof\n"+sha(library_checks(m["runtime"]))+"  .tlc-libraries.sha256\n"
    checks+=sha(b"ONE EXACT NAVAL294 INSTALL ATTEMPT\n")+"  .naval-seed-attempt\n"+sha(seal_bytes)+"  "+seal+"\n"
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
for n in .naval-seed-proof .naval-seed-attempt {seal} .tlc-local-release .tlc-libraries.sha256 whitelist.json ops.json server.properties; do test -f "$n"; test ! -L "$n"; done
unexpected=$(find mods -mindepth 1 -maxdepth 1 ! -type f -print -quit)\ntest -z "$unexpected"
count=$(find mods -mindepth 1 -maxdepth 1 -type f -printf '.\\n' | wc -l)\ntest "$count" = 5
unexpected=$(find libraries ! -type d ! -type f -print -quit)\ntest -z "$unexpected"
count=$(find libraries -type f -printf '.\\n' | wc -l)\ntest "$count" = {lib_count}
sha256sum -c .tlc-libraries.sha256
sha256sum -c - <<'CHECKS'
{checks}CHECKS
test ! -e .naval-seed-arm
test ! -L .naval-seed-arm
test ! -e .naval-host-disabled
test ! -L .naval-host-disabled
"""
    other=".naval-cold-seal" if mode=="player" else ".naval-player-seal"
    script+=f"test ! -e {other}\ntest ! -L {other}\n"
    if not allow_reset:script+="test ! -e .naval-reset-request\ntest ! -L .naval-reset-request\n"
    if fresh:
        script+="test ! -e .naval-cold-complete\ntest ! -L .naval-cold-complete\n"
        script+=f"count=$(find {WORLD} -type f -printf '.\\n' | wc -l)\ntest \"$count\" = {len(m['world'])}\nunexpected=$(find {WORLD} ! -type d ! -type f -print -quit)\ntest -z \"$unexpected\"\n"
        checks2="".join(f"{rec['sha256']}  {WORLD}/{name}\n" for name,rec in sorted(m["world"].items()))
        script+="sha256sum -c - <<'WORLD_CHECKS'\n"+checks2+"WORLD_CHECKS\n"
    for key,value in props(mode).items():
        if key in ("level-type","generator-settings"):continue
        script+=f"test \"$(grep -Fxc -- '{key}={value}' server.properties)\" = 1\ntest \"$(grep -c '^{key}=' server.properties)\" = 1\n"
    helper(nonce,script,timeout=60,readonly=True)
    out=helper(nonce,"set -euo pipefail; cat whitelist.json; printf '\\n'; cat ops.json",readonly=True).stdout
    dec=json.JSONDecoder();wl,i=dec.raw_decode(out.lstrip());tail=out.lstrip()[i:].lstrip();ops,j=dec.raw_decode(tail)
    need(isinstance(wl,list) and sorted((e["uuid"],e["name"].lower()) for e in wl)==sorted((e["uuid"],e["name"].lower()) for e in entries) and ops==[] and not tail[j:].strip(),"identités persistées divergentes")
def create(m,player):
    # Never construct an armed launch from an unsealed package.
    need(SOURCE_READY and (DOCKER_PATH_QUALIFIED or not player) and HEX.fullmatch(ARCHIVE_SHA256) and IMAGE_VALIDATED,"hôte ou image non qualifié; armement refusé")
    nonce=m["nonce"];root=root_path(nonce)
    attached(nonce)
    args=["docker","create","--name",NAME,"--label","com.tlc.project="+PROJECT,"--label","com.tlc.nonce="+nonce,
          "--label","com.tlc.mode="+("player" if player else "smoke"),"--network","bridge" if player else "none","--restart","no","--no-healthcheck","--interactive","--log-driver","json-file","--log-opt","max-size=8m","--log-opt","max-file=1","--user","1000:1000","--cap-drop","ALL",
          "--security-opt","no-new-privileges","--mount",f"type=volume,source={volume_name(nonce)},target=/data,volume-nocopy",
          "--workdir",root]
    if player:args+=["--publish",f"127.0.0.1:{PORT}:25565"]
    args+=["--entrypoint","java",IMAGE,*java_args(nonce,"player" if player else "smoke")]
    # Only the id returned by this exact docker create is ours. No broad label lookup for rollback.
    cid=run(args,timeout=120).stdout.strip()
    need(HEX.fullmatch(cid),"identifiant création ambigu")
    x=inspect_owned(cid,nonce);need(not x["State"]["Running"],"création non confirmée");bindings(x,player);attached(nonce,cid)
    return cid
def clean_stop(cid):
    # Host forbids RCON. Write the genuine console command on an asynchronous attach.
    # Discard both output streams (no unbounded buffers/raw logs), and keep stdin open until
    # the exact Java container exits. Detaching/killing this local CLI never signals the server.
    p=subprocess.Popen(docker_args(["docker","attach","--sig-proxy=false",cid]),cwd=HERE,
                       stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,text=True)
    try:
        need(p.stdin is not None,"console serveur indisponible")
        p.stdin.write("stop\n");p.stdin.flush()
        end=time.monotonic()+120
        while time.monotonic()<end:
            x=inspect_owned(cid)
            need(x["Id"]==cid,"conteneur changé pendant arrêt")
            rc=p.poll()
            need(rc is None or rc==0,"console serveur non confirmée")
            if not x["State"]["Running"]:
                need(x["State"]["ExitCode"]==0,"arrêt serveur non propre")
                # The CLI must also exit successfully, not merely detach while Java continues.
                need(p.wait(timeout=10)==0,"sortie console non confirmée")
                return
            time.sleep(2)
        raise Refused("arrêt propre non confirmé")
    finally:
        if p.stdin is not None:
            try:p.stdin.close()
            except OSError:pass
        if p.poll() is None:
            p.terminate()
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill();p.wait(timeout=5)
def ready(cid,mode,ident):
    end=time.monotonic()+600
    mark=(f"TLC_NAVAL294_PLAYER_READY uuid={ident} players=0" if mode=="player" else f"TLC_NAVAL294_COLD_PASS uuid={ident} idle=20 players=0")
    while time.monotonic()<end:
        x=inspect_owned(cid);need(mode=="smoke" or x["State"]["Running"],"serveur arrêté avant préparation")
        p=run(["docker","logs","--tail","300",cid]);logs=p.stdout+"\n"+p.stderr
        need("TLC_NAVAL294_HOST_REFUSED" not in logs,"hôte naval a refusé la qualification")
        if sum(line.strip()==mark or line.rstrip().endswith("]: "+mark) for line in logs.splitlines())==1:
            if mode=="player" or not x["State"]["Running"]:return
        need(x["State"]["Running"],"serveur arrêté avant préparation")
        time.sleep(3)
    raise Refused("serveur non prêt")
def check_closed(cid):
    x=inspect_owned(cid);need(not x["State"]["Running"] and not x["State"].get("Restarting") and not x["State"].get("Dead") and not x["State"].get("OOMKilled") and x["State"].get("Pid")==0 and x["State"]["ExitCode"]==0,"arrêt non confirmé")
    p=run(["docker","logs","--tail","1200",cid]);lines=(p.stdout+"\n"+p.stderr).splitlines()
    stop=[i for i,l in enumerate(lines) if "Stopping server" in l];save=[i for i,l in enumerate(lines) if "All dimensions are saved" in l]
    need(len(stop)==1 and len([i for i in save if i>stop[0]])==1,"arrêt/sauvegarde non observés")
    attached(x["Config"]["Labels"]["com.tlc.nonce"],cid)
    return x
def reset_requested(cid,m):
    check_closed(cid)
    raw=helper(m["nonce"],"set -euo pipefail; if test -f .naval-reset-request && test ! -L .naval-reset-request; then cat .naval-reset-request; else test ! -e .naval-reset-request; test ! -L .naval-reset-request; fi",readonly=True).stdout
    if not raw:return False
    need(raw==f"TLC_NAVAL294_PLAYER_RESET_V1\n{SEED_NONCE}\n{m['uuid']}\n","reçu reset divergent")
    return True
def create_volume(nonce):
    need(not volume(nonce),"génération déjà présente")
    run(["docker","volume","create","--label","com.tlc.project="+PROJECT,"--label","com.tlc.nonce="+nonce,volume_name(nonce)])
    need(volume(nonce),"création volume refusée")
@contextlib.contextmanager
def project_lock(smoke):
    root=(HERE if smoke else Path(os.environ["LOCALAPPDATA"]).resolve()/"TLC-Naval294")
    root.mkdir(exist_ok=True)
    need(root.resolve()==root and not root.is_symlink() and not getattr(root.lstat(),'st_file_attributes',0)&0x400,"dossier local non sûr")
    path=root/".launcher.lock"
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);before=path.lstat()
    try:yield
    finally:
        os.close(fd);after=path.lstat()
        need((before.st_dev,before.st_ino)==(after.st_dev,after.st_ino) and after.st_nlink==1 and not path.is_symlink(),"verrou remplacé; refus suppression")
        path.unlink()
def main():
    global OWNED_ACTIVE
    parser=argparse.ArgumentParser();parser.add_argument("action",nargs="?",choices=("start","stop","status","smoke"),default="start");args=parser.parse_args()
    smoke=args.action=="smoke"
    # Public launch cannot be armed by env or command line. The hosted smoke
    # path also needs separate immutable source review and exact wrapper.
    need(SOURCE_READY and (DOCKER_PATH_QUALIFIED or smoke),"hôte et chemin Docker non qualifiés")
    stage("sealed_artifacts");m=source_guard(not smoke)
    stage("local_engine");local_engine(smoke)
    with project_lock(smoke):
        current=container()
        if args.action=="status":
            print("Labo naval : "+("démarré" if current and current["State"]["Running"] else "arrêté"));return
        if args.action=="stop":
            if current and current["State"]["Running"]:
                stage("stop");OWNED_ACTIVE=current["Id"];clean_stop(OWNED_ACTIVE);check_closed(OWNED_ACTIVE);OWNED_ACTIVE=None
            print("Labo naval arrêté. Volume conservé.");return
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
            with tempfile.TemporaryDirectory(prefix="tlc-naval294-") as td:
                stage("prefetch");prepare_fresh(Path(td).resolve(),m,entries,mode)
            stage("verified_root");verify_root(m,entries,mode,fresh=True)
        if current:
            oldid=current["Id"];need(not inspect_owned(oldid)["State"]["Running"],"ancien conteneur relancé")
            run(["docker","rm",oldid]) # deliberately NO -v; old volume retained
            need(volume(old),"ancien volume non confirmé")
        stage("create");cid=create(m,not smoke)
        stage("boot");OWNED_ACTIVE=cid;run(["docker","start",cid]);ready(cid,mode,m["uuid"])
        if smoke:
            stage("closed_stop");check_closed(cid);OWNED_ACTIVE=None;verify_root(m,entries,mode)
            logs=run(["docker","logs","--tail","1200",cid]);need(not re.search(r"joined the game|logged in with entity id",logs.stdout+"\n"+logs.stderr,re.I),"joueur pendant smoke")
            proof=helper(m["nonce"],"test -f .naval-cold-complete && test ! -L .naval-cold-complete && cat .naval-cold-complete",readonly=True).stdout
            need(proof==f"TLC_NAVAL294_COLD_PASS\n{SEED_NONCE}\n{m['uuid']}\n","preuve froide divergente")
            run(["docker","rm",cid]);attached(m["nonce"]);need(volume(m["nonce"]),"fixture volume divergent")
            run(["docker","volume","rm",volume_name(m["nonce"])]);need(not volume(m["nonce"]),"nettoyage smoke non confirmé")
            print("TLC_NAVAL294_DOCKER_CLOSED_PASS same_uuid=1 players=0 published_ports=0 release=0 cleanup=1")
        else:
            OWNED_ACTIVE=None
            print("Labo naval local prêt pour essai joueur : 127.0.0.1:25578. Aucun test joueur n'est encore revendiqué.")
if __name__=="__main__":
    try:main()
    except (Refused,OSError,ValueError,TypeError,AttributeError,KeyError,tarfile.TarError,zipfile.BadZipFile,subprocess.SubprocessError,EOFError,KeyboardInterrupt):
        try:
            if OWNED_ACTIVE is not None:
                x=inspect_owned(OWNED_ACTIVE)
                if x["State"]["Running"]:run(["docker","stop","-t","60",OWNED_ACTIVE],timeout=90,ok=False)
        except Exception:pass
        print("Lancement naval non confirmé, étape "+STAGE+". Volume conservé.",file=sys.stderr)
        raise SystemExit(2)

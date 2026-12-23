#!/usr/bin/env python3
"""Windows/Docker Desktop ground lab candidate. No runtime until exact package + Docker path are independently prequalified."""
import argparse,contextlib,hashlib,io,json,os,re,secrets,stat,subprocess,sys,tarfile,tempfile,time,urllib.request,uuid
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
PROJECT="tlc-playlab-ground-289-v2"
NAME=PROJECT
PORT=25579
WORLD="tlc-ground-station-289"
IMAGE="docker.io/itzg/minecraft-server:2026.12.0-java21@sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456"
CORE_PACK="bb131536dd0024e3bed59836cab048b29adf9150ece062279c9b8d2209fb539e"
CORE={
"create-1.21.1-6.0.10.jar":("https://cdn.modrinth.com/data/LNytGWDc/versions/UjX6dr61/create-1.21.1-6.0.10.jar","ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a"),
"sable-neoforge-1.21.1-2.0.6.jar":("https://cdn.modrinth.com/data/T9PomCSv/versions/fg9dTRz9/sable-neoforge-1.21.1-2.0.6.jar","9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2"),
"create-aeronautics-bundled-1.21.1-1.3.3.jar":("https://cdn.modrinth.com/data/oWaK0Q19/versions/demX2roU/create-aeronautics-bundled-1.21.1-1.3.3.jar","f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f"),
}
INSTALLER=("https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar","6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff")
HOST="tlc-ground-player-host.jar"
# Release assembler may populate these only after actual matching hosted closed Docker smoke.
ARCHIVE_SHA256="7ea7ef01c202cd5e6d89723a2768d10698e4e81a62ed57b6f5f695dddf2923d0"
DOCKER_PATH_QUALIFIED=False
SOURCE_READY=False
HOST_JAR_SHA256='UNSEALED'
INPUTS_SHA256='185c5c3643ce4fda984784795d16ad2779ed14ea8c5d765ff22de19b42ec4816'
QUALIFICATION_SHA256='UNSEALED'
RECEIPT_SHA256='16cd82382f8e47e5042b475928e9a176523d6c787a68ae6729353a75e2dc2004'
DOCKER_ENDPOINT=None
MAX_ARCHIVE=128<<20
MAX_EXPANDED=256<<20
MAX_FILES=4096
HEX=re.compile(r"[a-f0-9]{64}")
NONCE=re.compile(r"[a-f0-9]{32}")
STAGE="guard"
OWNED_ACTIVE=None
SMOKE_NONCE=None
SMOKE_CID=None
BOOT_STEP='not_started'
IMAGE_VALIDATED=False
HOST_SOURCE='UNSEALED'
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
        need(os.name=="posix" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization" and os.environ.get("GITHUB_RUN_ATTEMPT")=="1" and os.environ.get("TLC_GROUND_SMOKE_ARMED")=="yes","smoke hors périmètre")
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
    root=Path(os.environ["LOCALAPPDATA"]).resolve()/"TLC-Ground-289-v2"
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
    need(total==3613838,"taille totale inattendue")
    return index
def seed_members(raw,index):
    need(sha(raw)==ARCHIVE_SHA256,"archive native divergente");index=validate_index(index);data={}
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as t:
        seen=set()
        for m in t:
            p=safe_member(m.name);need(m.name in index and m.name not in seen and m.isreg() and not m.pax_headers and not m.linkname,"membre TAR inattendu")
            rec=index[m.name];need(m.size==rec["bytes"],"taille TAR divergente")
            with t.extractfile(m) as f:b=f.read(m.size+1)
            need(len(b)==m.size and sha(b)==rec["sha256"],"empreinte TAR divergente")
            data[m.name]=b;seen.add(m.name)
        need(seen==set(index),"membre TAR absent")
    return data
def unpack_seed(raw,index,dest):
    data=seed_members(raw,index)
    need(not dest.exists() and not dest.is_symlink(),"destination déjà présente");dest.mkdir()
    for name,b in data.items():
        out=dest.joinpath(*safe_member(name).parts);out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb') as f:f.write(b)
def seed_receipt(raw):
    m=re.fullmatch(rb"schema=1\narchive_sha256=([a-f0-9]{64})\nuuid=([a-f0-9-]{36})\n",raw)
    need(m and m[1].decode()==ARCHIVE_SHA256 and sha(raw)==RECEIPT_SHA256,"reçu natif divergent")
    u=str(uuid.UUID(m[2].decode()));need(u==m[2].decode() and uuid.UUID(u).int!=0,"identité native invalide")
    return u
def inputs():
    raw=check_bytes(HERE/"GROUND-INPUTS.json",2<<20,INPUTS_SHA256);m=json.loads(raw)
    need(set(m)=={"world","runtime"},"manifest invalide");validate_index(m["world"])
    rt=m["runtime"];need(rt["minecraft"]=="1.21.1" and rt["neoforge"]=="21.1.268" and rt["java"]==21 and rt["client_core_mrpack_sha256"]==CORE_PACK and rt["installer_url"]==INSTALLER[0] and rt["installer_sha256"]==INSTALLER[1],"versions divergentes")
    need(set(rt["core_artifacts"])==set(CORE),"Core divergent")
    for n,rec in rt["core_artifacts"].items():need(rec["sha256"]==CORE[n][1] and type(rec["bytes"]) is int and 0<rec["bytes"]<=64<<20 and re.fullmatch(r"[a-f0-9]{40}",rec["sha1"]) and re.fullmatch(r"[a-f0-9]{128}",rec["sha512"]),"empreintes Core invalides")
    library_checks(rt);return m
def source_guard(player):
    need(SOURCE_READY and (DOCKER_PATH_QUALIFIED or not player) and HEX.fullmatch(HOST_SOURCE) and HEX.fullmatch(HOST_JAR_SHA256),"hôte non qualifié; lancement bloqué")
    m=inputs()
    check_bytes(HERE/"tlc-lab-core.mrpack",2<<20,CORE_PACK)
    check_bytes(HERE/"candidate-world.tar.gz",MAX_ARCHIVE,ARCHIVE_SHA256)
    check_bytes(HERE/HOST,8<<20,HOST_JAR_SHA256)
    m["uuid"]=seed_receipt(check_bytes(HERE/"sealed-seed.txt",256,RECEIPT_SHA256))
    if player:qualification()
    return m
def qualification():
    need(DOCKER_PATH_QUALIFIED and HEX.fullmatch(QUALIFICATION_SHA256),"qualification Docker absente")
    raw=check_bytes(HERE/'player-qualification.txt',512,QUALIFICATION_SHA256)
    expected=("schema=1\narchive_sha256="+ARCHIVE_SHA256+"\nhost_jar_sha256="+HOST_JAR_SHA256+"\nsmoke=1\nsame_path_docker=1\n").encode('ascii')
    need(raw==expected,"qualification Docker divergente");return raw
def java_args(nonce,mode):
    need(mode in ("player","smoke"),"mode inconnu")
    root=root_path(nonce)
    uid=seed_receipt(check_bytes(HERE/"sealed-seed.txt",256,RECEIPT_SHA256))
    p="-Dtlc.playerlab.ground289."
    return ["-Xms1G","-Xmx4G",p+"armed=true",p+"mode="+mode,p+"root="+root+"/"+WORLD,
            p+"control="+root+"/control",p+"receiptSha256="+RECEIPT_SHA256,p+"archiveSha256="+ARCHIVE_SHA256,p+"uuid="+uid,
            p+"hostJarSha256="+HOST_JAR_SHA256,p+"qualificationSha256="+(QUALIFICATION_SHA256 if mode=="player" else "0"*64),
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
    return {"server-ip":"0.0.0.0" if player else "127.0.0.1","server-port":"25565" if player else "0","online-mode":"true","white-list":"true","enforce-whitelist":"true","max-players":"4" if player else "1",
      "enable-rcon":"false","enable-query":"false","enable-status":"false","enable-jmx-monitoring":"false","level-name":WORLD,"level-seed":"2892026","level-type":"minecraft:flat","generate-structures":"false","gamemode":"adventure","force-gamemode":"true","difficulty":"peaceful","spawn-protection":"0","view-distance":"8","simulation-distance":"6"}
def prepare_fresh(staging,m,entries,mode):
    nonce=m["nonce"];root=root_path(nonce)
    unpack_seed(check_bytes(HERE/"candidate-world.tar.gz",MAX_ARCHIVE,ARCHIVE_SHA256),m["world"],staging/WORLD)
    (staging/"mods").mkdir(); (staging/"control").mkdir()
    for name,(url,digest) in CORE.items():
        path=staging/"mods"/name;fetch(url,digest,path)
        b=regular(path,64<<20);rec=m["runtime"]["core_artifacts"][name]
        need(len(b)==rec["bytes"] and hashlib.sha1(b).hexdigest()==rec["sha1"] and hashlib.sha512(b).hexdigest()==rec["sha512"],"empreintes Core complémentaires divergentes")
    fetch(*INSTALLER,staging/"installer.jar")
    (staging/"mods"/HOST).write_bytes(check_bytes(HERE/HOST,8<<20,HOST_JAR_SHA256))
    (staging/"whitelist.json").write_bytes(json.dumps(entries).encode("ascii"));(staging/"ops.json").write_bytes(b"[]")
    (staging/"eula.txt").write_bytes(b"eula=true\n")
    (staging/"server.properties").write_bytes("".join(f"{k}={v}\n" for k,v in props(mode).items()).encode("ascii"))
    (staging/"control"/"sealed-seed.txt").write_bytes(check_bytes(HERE/"sealed-seed.txt",256,RECEIPT_SHA256))
    if mode=="player":(staging/"control"/"player-qualification.txt").write_bytes(qualification())
    (staging/".tlc-local-release").write_bytes((ARCHIVE_SHA256+"\n").encode("ascii"))
    (staging/".tlc-libraries.sha256").write_bytes(library_checks(m["runtime"]))
    files=[WORLD,"control","mods","installer.jar","whitelist.json","ops.json","eula.txt","server.properties",".tlc-local-release",".tlc-libraries.sha256"]
    checks="\n".join(f"{r['sha256']}  {WORLD}/{p}" for p,r in sorted(m["world"].items()))
    checks+="\n"+"\n".join(f"{h}  mods/{n}" for n,(_,h) in sorted(CORE.items()))+"\n"+HOST_JAR_SHA256+"  mods/"+HOST+"\n"+INSTALLER[1]+"  installer.jar\n"+RECEIPT_SHA256+"  control/sealed-seed.txt\n"
    if mode=="player":checks+=QUALIFICATION_SHA256+"  control/player-qualification.txt\n"
    checks+="".join(f"{sha(regular(staging/n,65536))}  {n}\n" for n in ("server.properties","whitelist.json","ops.json","eula.txt",".tlc-local-release",".tlc-libraries.sha256"))
    source_checks=checks.encode("ascii");(staging/".tlc-source-checks").write_bytes(source_checks)
    script=f"""set -euo pipefail
test -z "$(ls -A /data)"
cd /fixture
test "$(sha256sum .tlc-source-checks | cut -d ' ' -f1)" = '{sha(source_checks)}'
sha256sum -c .tlc-source-checks
mkdir {root}
cp -R {' '.join(files)} {root}/
chown -R 1000:1000 {root}
"""
    helper(nonce,script,staging,timeout=180)
    helper(nonce,f"set -eu\ncd {root}\njava -jar installer.jar --installServer\ntest -f libraries/net/neoforged/neoforge/21.1.268/unix_args.txt",network="bridge",timeout=900)
def verify_root(m,entries,mode,allow_reset=False,fresh=False):
    nonce=m["nonce"];root=root_path(nonce);checks="".join(f"{h}  mods/{n}\n" for n,(_,h) in sorted(CORE.items()))+HOST_JAR_SHA256+"  mods/"+HOST+"\n"
    checks+=sha((ARCHIVE_SHA256+"\n").encode())+"  .tlc-local-release\n"+RECEIPT_SHA256+"  control/sealed-seed.txt\n"+sha(library_checks(m["runtime"]))+"  .tlc-libraries.sha256\n"
    if mode=="player":checks+=QUALIFICATION_SHA256+"  control/player-qualification.txt\n"
    lib_count=len(m["runtime"]["libraries_sha256"])
    script=f"""set -euo pipefail
cd {root}
test -d {WORLD}
test ! -L {WORLD}
test -f {WORLD}/level.dat
test ! -L {WORLD}/level.dat
test -d control
test ! -L control
test -d mods
test ! -L mods
test -d libraries
test ! -L libraries
for n in control/sealed-seed.txt .tlc-local-release .tlc-libraries.sha256 whitelist.json ops.json server.properties; do test -f "$n"; test ! -L "$n"; done
test -z "$(find mods -mindepth 1 -maxdepth 1 ! -type f -print -quit)"
test "$(find mods -mindepth 1 -maxdepth 1 -type f -printf '.\\n' | wc -l)" = 4
test -z "$(find libraries ! -type d ! -type f -print -quit)"
test "$(find libraries -type f -printf '.\\n' | wc -l)" = {lib_count}
sha256sum -c .tlc-libraries.sha256
sha256sum -c - <<'CHECKS'
{checks}CHECKS
"""
    if not allow_reset:script+="test ! -e control/reset.request\ntest ! -L control/reset.request\n"
    if fresh:
        script+=f"test \"$(find control -mindepth 1 -maxdepth 1 -printf '.\\n' | wc -l)\" = {2 if mode=='player' else 1}\ntest ! -e control/player-init.started\ntest ! -e control/player-init.ready\ntest ! -e control/closed-smoke.ready\n"
    script+="""test ! -L control/player-init.started
test ! -L control/player-init.ready
if test -e control/player-init.started; then test -f control/player-init.ready; else test ! -e control/player-init.ready; fi
"""
    for key,value in props(mode).items():
        if key in ("level-type",):continue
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
def ready(cid,mode):
    global BOOT_STEP
    end=time.monotonic()+600;mark="TLC_GROUND_PLAYER_HOST_READY mode="+mode+" coal=8 stable_ticks=20 player=0 author=0"
    while time.monotonic()<end:
        BOOT_STEP='inspect';x=inspect_owned(cid);need(mode=="smoke" or x["State"]["Running"],"serveur arrêté avant préparation")
        BOOT_STEP='logs';p=run(["docker","logs","--tail","300",cid]);logs=p.stdout+"\n"+p.stderr
        BOOT_STEP='native_marker';need("TLC_GROUND_PLAYER_HOST refused" not in logs,"hôte sol a refusé la qualification")
        if sum(line.strip()==mark or line.rstrip().endswith("]: "+mark) for line in logs.splitlines())==1:
            if mode=="player" or not x["State"]["Running"]:BOOT_STEP="ready_observed";return
        need(x["State"]["Running"],"serveur arrêté avant préparation")
        BOOT_STEP="wait";time.sleep(3)
    raise Refused("serveur non prêt")

BOOT_MARK="TLC_GROUND_PLAYER_HOST_READY mode=smoke coal=8 stable_ticks=20 player=0 author=0"
BOOT_STAGES={'not_started','start_call','start_returned','inspect','logs','native_marker','wait','ready_observed'}
BOOT_ERRORS={
  'activation':'ground player host is not released',
  'jvm_entry':'Could not find or load main class',
  'jvm_args':'Error: could not open',
  'jvm_option':'Unrecognized VM option',
  'mod_loading':'ModLoadingException',
  'linkage':'NoClassDefFoundError',
  'jni':'UnsatisfiedLinkError',
  'server_start':'Failed to start the minecraft server',
  'bind':'Failed to bind to port',
  'server_tick':'Exception in server tick loop',
  'world_lock':'already locked',
  'access_denied':'AccessDeniedException',
}
def boot_fields(state,raw,step):
    # Fixed allowlist only; never output paths, coordinates, stack trace,
    # account identity, synthetic UUID or actual Docker container id.
    need(step in BOOT_STAGES,"phase inconnue")
    st='unknown';ec='unknown';pid='unknown'
    if type(state) is dict:
        if state.get('OOMKilled'):st='oom'
        elif state.get('Dead'):st='dead'
        elif state.get('Restarting'):st='restarting'
        elif state.get('Running') is True:st='running'
        elif state.get('Running') is False:st='exited'
        v=state.get('ExitCode');ec='zero' if type(v) is int and v==0 else 'nonzero' if type(v) is int else 'unknown'
        v=state.get('Pid');pid='zero' if type(v) is int and v==0 else 'positive' if type(v) is int and v>0 else 'unknown'
    if raw is None:return f"step={step} state={st} exit={ec} pid={pid} log=unavailable"
    if len(raw.encode('utf-8','replace'))>8<<20:return f"step={step} state={st} exit={ec} pid={pid} log=oversize"
    lines=raw.splitlines()
    def exact(l,mark):return l.strip()==mark or l.rstrip().endswith("]: "+mark)
    stages=('scope_or_seed_receipt','initialize','idle')
    refusals=[name for l in lines for name in stages if exact(l,'TLC_GROUND_PLAYER_HOST refused stage='+name)]
    mentions=sum('TLC_GROUND_PLAYER_HOST refused' in l for l in lines)
    refusal=refusals[0] if len(refusals)==mentions==1 else 'ambiguous' if mentions else 'none'
    ready_count=min(2,sum(exact(l,BOOT_MARK) for l in lines))
    stop_count=min(2,sum('Stopping server' in l for l in lines))
    save_count=min(2,sum('All dimensions are saved' in l for l in lines))
    done=int(any(re.search(r'Done \([0-9.]+s\)! For help, type "help"',l) for l in lines))
    joined=int(any(re.search(r'joined the game|logged in with entity id',l,re.I) for l in lines))
    cats=','.join(k for k,v in BOOT_ERRORS.items() if v in raw) or 'none'
    return f"step={step} state={st} exit={ec} pid={pid} log=bounded host_refusal={refusal} ready={ready_count} done={done} stop={stop_count} save={save_count} join={joined} categories={cats}"
IDLE_DIAG=re.compile(r'TLC_GROUND_PLAYER_IDLE_DIAG step=(?:scope|body|brake|bounds|handle|linear|angular|pose|sample|people|ready_body|ready_signs|ready_chest|ready_spawn|ready_marker) reason=(?:unknown|abi|brake|bounds|nonfinite|horizontal_speed|vertical_speed|angular_speed|first_sample|orientation_drift|horizontal_drift|vertical_drift|window_horizontal|window_vertical|window_orientation|stable|people) attempts=(?:0|[1-9][0-9]?|1[0-9]{2}|2[0-3][0-9]|24[01]) streak=(?:[0-9]|1[0-9]|20) max_streak=(?:[0-9]|1[0-9]|20) horizontal_speed_mm_s=(?:-1|0|[1-9][0-9]{0,5}) vertical_speed_mm_s=(?:-1|0|[1-9][0-9]{0,5}) angular_millirad_s=(?:-1|0|[1-9][0-9]{0,5}) horizontal_mm=(?:-1|0|[1-9][0-9]{0,5}) vertical_mm=(?:-1|0|[1-9][0-9]{0,5}) angle_millirad=(?:-1|0|[1-9][0-9]{0,5}) window_horizontal_mm=(?:-1|0|[1-9][0-9]{0,5}) window_vertical_mm=(?:-1|0|[1-9][0-9]{0,5}) window_angle_millirad=(?:-1|0|[1-9][0-9]{0,5})')
def idle_witness(raw,summary):
    # Only one exact native witness in the actual idle-refusal branch.
    if raw is None or 'host_refusal=idle ' not in summary or len(raw.encode('utf-8','replace'))>8<<20:return None
    mentions=[l for l in raw.splitlines() if 'TLC_GROUND_PLAYER_IDLE_DIAG' in l]
    if len(mentions)!=1:return None
    l=mentions[0].strip();m=IDLE_DIAG.fullmatch(l)
    if not m and ']: ' in l:m=IDLE_DIAG.fullmatch(l.rsplit(']: ',1)[1])
    return m[0] if m else None
def boot_diagnostic(cid):
    state=None;raw=None
    try:
        # Exact owned inspect before any log read; unknown identity does not
        # authorize inspection of another container.
        state=inspect_owned(cid)["State"]
        p=run(["docker","logs","--tail","1200",cid],timeout=30)
        raw=p.stdout+"\n"+p.stderr
    except Exception:pass
    summary=boot_fields(state,raw,BOOT_STEP)
    print("TLC_GROUND_BOOT_DIAG "+summary,flush=True)
    witness=idle_witness(raw,summary)
    if witness is not None:print(witness,flush=True)
def smoke_dispose_failed():
    # Only a volume created explicitly in the current hosted smoke branch.
    # This never runs for player mode. If ownership/stop cannot be proven,
    # preserve scratch for disposable worker teardown instead of deleting it.
    nonce=SMOKE_NONCE;cid=SMOKE_CID
    if nonce is None:return
    try:
        need(DOCKER_ENDPOINT=='unix:///var/run/docker.sock' and os.environ.get('TLC_GROUND_SMOKE_ARMED')=='yes' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and NONCE.fullmatch(nonce) and volume(nonce),"volume smoke divergent")
        if cid is not None:
            x=inspect_owned(cid,nonce);need(x['Config']['Labels']['com.tlc.mode']=='smoke',"mode divergent")
            attached(nonce,cid)
            if x['State']['Running']:
                try:clean_stop(cid)
                except Exception:
                    x=inspect_owned(cid,nonce)
                    if x['State']['Running']:run(["docker","stop","-t","30",cid],timeout=45,ok=False)
            x=inspect_owned(cid,nonce);state=x['State']
            need(not state['Running'] and state.get('Pid')==0 and not state.get('Restarting') and not state.get('Dead'),"arrêt smoke inconnu")
            run(["docker","rm",cid]);attached(nonce)
        else:
            attached(nonce)
        need(volume(nonce),"volume smoke divergent")
        run(["docker","volume","rm",volume_name(nonce)])
        need(not volume(nonce),"volume smoke encore présent")
        print("TLC_GROUND_SMOKE_DISPOSAL result=pass",flush=True)
    except Exception:
        print("TLC_GROUND_SMOKE_DISPOSAL result=refused",flush=True)

def check_closed(cid):
    x=inspect_owned(cid);need(not x["State"]["Running"] and not x["State"].get("Restarting") and not x["State"].get("Dead") and not x["State"].get("OOMKilled") and x["State"].get("Pid")==0 and x["State"]["ExitCode"]==0,"arrêt non confirmé")
    p=run(["docker","logs","--tail","1200",cid]);lines=(p.stdout+"\n"+p.stderr).splitlines()
    stop=[i for i,l in enumerate(lines) if "Stopping server" in l];save=[i for i,l in enumerate(lines) if "All dimensions are saved" in l]
    need(len(stop)==1 and any(i>stop[0] for i in save),"arrêt/sauvegarde non observés")
    attached(x["Config"]["Labels"]["com.tlc.nonce"],cid)
    return x
def reset_receipt(nonce):
    p=helper(nonce,"set -eu; if test -e control/reset.request; then test ! -L control/reset.request; test -f control/reset.request; test \"$(stat -c %h control/reset.request)\" = 1; test \"$(stat -c %s control/reset.request)\" -le 256; cat control/reset.request; else test ! -L control/reset.request; printf ABSENT; fi",readonly=True)
    need(len(p.stdout)<=256,"reçu reset trop grand")
    return p.stdout

def reset_requested(cid,m):
    x=check_closed(cid);nonce=x["Config"]["Labels"]["com.tlc.nonce"]
    need(nonce==m["nonce"],"génération reset divergente")
    raw=reset_receipt(nonce)
    if raw=="ABSENT":return False
    expected=("schema=2\narchive_sha256="+ARCHIVE_SHA256+"\nuuid="+m["uuid"]+"\nnonce="+nonce+"\n")
    need(raw==expected,"reçu reset divergent")
    logs=run(["docker","logs","--tail","1200",cid]);lines=(logs.stdout+"\n"+logs.stderr).splitlines()
    marker="TLC_GROUND_RESET_V2_COMMITTED";seen=[i for i,l in enumerate(lines) if l.strip()==marker or l.rstrip().endswith("]: "+marker)]
    stop=[i for i,l in enumerate(lines) if "Stopping server" in l];save=[i for i,l in enumerate(lines) if "All dimensions are saved" in l]
    need(len(seen)==len(stop)==1 and seen[0]<stop[0] and len([i for i in save if i>stop[0]])==1,"reset non confirmé par arrêt sauvegardé")
    return True

def create_volume(nonce):
    need(not volume(nonce),"génération déjà présente")
    run(["docker","volume","create","--label","com.tlc.project="+PROJECT,"--label","com.tlc.nonce="+nonce,volume_name(nonce)])
    need(volume(nonce),"création volume refusée")
@contextlib.contextmanager
def project_lock(smoke):
    root=(HERE if smoke else Path(os.environ["LOCALAPPDATA"]).resolve()/"TLC-Ground-289-v2")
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
    global OWNED_ACTIVE,SMOKE_NONCE,SMOKE_CID,BOOT_STEP
    parser=argparse.ArgumentParser();parser.add_argument("action",nargs="?",choices=("start","stop","status","smoke"),default="start");args=parser.parse_args()
    smoke=args.action=="smoke"
    # Public launch cannot be armed by env or command line. The hosted smoke
    # path also needs separate immutable source review and exact wrapper.
    need(SOURCE_READY and (DOCKER_PATH_QUALIFIED or smoke),"hôte et chemin Docker non qualifiés")
    stage("local_engine");local_engine(smoke)
    with project_lock(smoke):
        current=container()
        if args.action=="status":
            print("Labo sol : "+("démarré" if current and current["State"]["Running"] else "arrêté"));return
        if args.action=="stop":
            if current and current["State"]["Running"]:
                stage("stop");OWNED_ACTIVE=current["Id"];clean_stop(OWNED_ACTIVE);check_closed(OWNED_ACTIVE);OWNED_ACTIVE=None
            print("Labo sol arrêté. Volume conservé.");return
        need(not(current and current["State"]["Running"]),"labo déjà démarré")
        stage("sealed_artifacts");m=source_guard(not smoke);entries=[] if smoke else config()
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
            if smoke:SMOKE_NONCE=m["nonce"]
            with tempfile.TemporaryDirectory(prefix="tlc-ground289-v2-") as td:
                stage("prefetch");prepare_fresh(Path(td).resolve(),m,entries,mode)
            stage("verified_root");verify_root(m,entries,mode,fresh=True)
        if current:
            oldid=current["Id"];need(not inspect_owned(oldid)["State"]["Running"],"ancien conteneur relancé")
            run(["docker","rm",oldid]) # deliberately NO -v; old volume retained
            need(volume(old),"ancien volume non confirmé")
        stage("create");cid=create(m,not smoke)
        if smoke:SMOKE_CID=cid
        stage("boot");OWNED_ACTIVE=cid;BOOT_STEP="start_call";run(["docker","start",cid]);BOOT_STEP="start_returned";ready(cid,mode)
        if smoke:
            stage("closed_stop");check_closed(cid);OWNED_ACTIVE=None;verify_root(m,entries,mode)
            logs=run(["docker","logs","--tail","1200",cid]);need(not re.search(r"joined the game|logged in with entity id",logs.stdout+"\n"+logs.stderr,re.I),"joueur pendant smoke")
            helper(m["nonce"],"test -f control/closed-smoke.ready && test ! -L control/closed-smoke.ready",readonly=True)
            run(["docker","rm",cid]);SMOKE_CID=None;attached(m["nonce"]);need(volume(m["nonce"]),"fixture volume divergent")
            run(["docker","volume","rm",volume_name(m["nonce"])]);need(not volume(m["nonce"]),"nettoyage smoke non confirmé")
            SMOKE_NONCE=None;SMOKE_CID=None
            print("TLC_GROUND_DOCKER_CLOSED_PASS players=0 published_ports=0 release=0 cleanup=1")
        else:
            OWNED_ACTIVE=None
            print("Labo sol local prêt pour essai joueur : 127.0.0.1:25579. Aucun test joueur n'est encore revendiqué.")
if __name__=="__main__":
    try:main()
    except (Refused,OSError,ValueError,TypeError,AttributeError,KeyError,tarfile.TarError,subprocess.SubprocessError,EOFError,KeyboardInterrupt):
        if SMOKE_NONCE is not None:
            if STAGE=="boot" and SMOKE_CID is not None:boot_diagnostic(SMOKE_CID)
            smoke_dispose_failed()
        else:
            try:
                if OWNED_ACTIVE is not None:
                    x=inspect_owned(OWNED_ACTIVE)
                    if x["State"]["Running"]:run(["docker","stop","-t","60",OWNED_ACTIVE],timeout=90,ok=False)
            except Exception:pass
        print("Lancement sol non confirmé, étape "+STAGE+". Volume conservé.",file=sys.stderr)
        raise SystemExit(2)

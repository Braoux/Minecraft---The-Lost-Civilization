#!/usr/bin/env python3
"""Windows/Docker Desktop rail lab candidate. No runtime until exact package + Docker path are independently prequalified."""
import argparse,hashlib,io,json,os,re,secrets,stat,subprocess,sys,tempfile,time,urllib.request,uuid,zipfile
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
PROJECT="tlc-playlab-rail-318-v1"
VOLUME=PROJECT+"-data"
NAME=PROJECT
PORT=25577
WORLD="tlc-rail-station-290"
IMAGE="docker.io/itzg/minecraft-server:2026.12.0-java21@sha256:b3f2444c7103216e6786d4bc4803881263e56a6820e2177db903fd2d7425a456"
CORE_PACK="bb131536dd0024e3bed59836cab048b29adf9150ece062279c9b8d2209fb539e"
CORE={
"create-1.21.1-6.0.10.jar":("https://cdn.modrinth.com/data/LNytGWDc/versions/UjX6dr61/create-1.21.1-6.0.10.jar","ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a"),
"sable-neoforge-1.21.1-2.0.6.jar":("https://cdn.modrinth.com/data/T9PomCSv/versions/fg9dTRz9/sable-neoforge-1.21.1-2.0.6.jar","9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2"),
"create-aeronautics-bundled-1.21.1-1.3.3.jar":("https://cdn.modrinth.com/data/oWaK0Q19/versions/demX2roU/create-aeronautics-bundled-1.21.1-1.3.3.jar","f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f"),
}
INSTALLER=("https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar","6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff")
HOST="tlc-rail-player-host.jar"
# Release assembler may populate these only after actual matching hosted closed Docker smoke.
ARCHIVE_SHA256="UNSEALED"
DOCKER_PATH_QUALIFIED=False
MAX_ARCHIVE=128<<20
MAX_EXPANDED=256<<20
MAX_FILES=4096
HEX=re.compile(r"[a-f0-9]{64}")
NONCE=re.compile(r"[a-f0-9]{32}")
STAGE="guard"
OWNED_ACTIVE=None
IMAGE_VALIDATED=False
PROOF_RUNNER="679c163fc6586efa371f28ecb9de6d7ee1afac08e2c51081bf7099ff22c2f116"
PROOF_JAVA="b39a0700f7a3a6fc9a9cc568397f23c25aecc19a162b60c4403bb290fd8413cb"
HOST_SOURCE="5ab4ed74cb7fbc18579ffc4b6010518c317eb276e2947b8670d12ea2c22101a3"
class Refused(Exception):pass
def need(test,msg):
    if not test:raise Refused(msg)
def stage(name):
    global STAGE
    STAGE=name
def run(args,timeout=60,ok=True,input_text=None):
    kw={"input":input_text} if input_text is not None else {"stdin":subprocess.DEVNULL}
    p=subprocess.run(args,cwd=HERE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=timeout,**kw)
    if ok:need(p.returncode==0,"commande Docker refusée")
    return p
def sha(data):return hashlib.sha256(data).hexdigest()
def regular(path,maximum):
    st=path.lstat()
    need(stat.S_ISREG(st.st_mode) and not path.is_symlink() and path.resolve()==path and st.st_size<=maximum,"fichier local inattendu")
    with path.open("rb") as f:b=f.read(maximum+1)
    need(len(b)==st.st_size,"taille modifiée")
    return b
def check_bytes(path,maximum,digest):
    b=regular(path,maximum);need(HEX.fullmatch(digest) and sha(b)==digest,"empreinte divergente");return b
def names(raw):
    n=raw.split(",")
    need(1<=len(n)<=4 and all(re.fullmatch(r"[A-Za-z0-9_]{3,16}",x) for x in n)
         and len({x.lower() for x in n})==len(n),"pseudos invalides")
    return n
def local_engine():
    need(os.name=="nt","candidat réservé à Windows/Docker Desktop")
    need(not os.environ.get("DOCKER_HOST"),"moteur Docker distant refusé")
    endpoint=json.loads(run(["docker","context","inspect","--format","{{json .Endpoints.docker.Host}}"]).stdout)
    need(isinstance(endpoint,str) and endpoint.startswith("npipe:////./pipe/"),"contexte Docker non local")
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
    root=Path(os.environ["LOCALAPPDATA"]).resolve()/"TLC-Rail-318"
    root.mkdir(exist_ok=True)
    need(root.resolve()==root and root.is_dir() and not root.is_symlink(),"configuration locale non sûre")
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
def validate_manifest(m):
    need(type(m) is dict,"provenance JSON non objet")
    need(set(m)=={"schema","kind","nonce","cart_uuid","host_source_sha256","host_jar_sha256","source_payload","members","source_run","historical_native_proof","proof_runner_sha256","proof_java_sha256","smoke","player_qualification","runtime_modrinth_reference_only","runtime"}
         and type(m["schema"]) is int and m["schema"]==1 and m["kind"]=="rail290-prequalification-candidate"
         and type(m["nonce"]) is str and NONCE.fullmatch(m["nonce"])
         and type(m["cart_uuid"]) is str and str(uuid.UUID(m["cart_uuid"]))==m["cart_uuid"]
         and uuid.UUID(m["cart_uuid"]).int!=0
         and m["host_source_sha256"]==HOST_SOURCE and HEX.fullmatch(m["host_jar_sha256"])
         and type(m["source_run"]) is str and re.fullmatch(r"\d{1,14}",m["source_run"]) and int(m["source_run"])>0 and m["historical_native_proof"]=="51307288555"
         and m["proof_runner_sha256"]==PROOF_RUNNER and m["proof_java_sha256"]==PROOF_JAVA
         and m["smoke"]=="closed_no_player_clone_pass" and m["player_qualification"]=="unverified"
         and m["runtime_modrinth_reference_only"] is True,"provenance non qualifiée")
    runtime=m["runtime"]
    need(type(runtime) is dict and set(runtime)=={"minecraft","neoforge","java","installer_url","installer_sha256","client_core_mrpack_sha256","libraries_sha256","core_artifacts"}
         and runtime["minecraft"]=="1.21.1" and runtime["neoforge"]=="21.1.268" and type(runtime["java"]) is int and runtime["java"]==21
         and runtime["installer_url"]==INSTALLER[0] and runtime["installer_sha256"]==INSTALLER[1]
         and runtime["client_core_mrpack_sha256"]==CORE_PACK,"runtime provenance divergente")
    artifacts=runtime["core_artifacts"]
    need(type(artifacts) is dict and set(artifacts)==set(CORE),"Core provenance divergente")
    for name,rec in artifacts.items():
        need(type(rec) is dict and set(rec)=={"bytes","sha1","sha512","sha256"} and type(rec["bytes"])==int and 0<rec["bytes"]<=64<<20
             and re.fullmatch(r"[a-f0-9]{40}",rec["sha1"]) and re.fullmatch(r"[a-f0-9]{128}",rec["sha512"])
             and rec["sha256"]==CORE[name][1],"artefact Core provenance divergente")
    library_checks(runtime)
    files=m["members"]
    need(type(files) is dict and 1<=len(files)<=MAX_FILES
         and {WORLD+"/level.dat",HOST,".tlc-rail-station-290-proof",".attempt-consumed"}.issubset(files),"liste monde divergente")
    need(type(m["source_payload"]) is dict and m["source_payload"]=={k:v for k,v in files.items() if k!=HOST},"source payload diffère des membres attestés")
    for n,rec in files.items():
        p=safe_member(n)
        need(n in (HOST,".tlc-rail-station-290-proof",".attempt-consumed")
             or (p.parts[0]==WORLD and len(p.parts)>1
                    and not any(part.lower() in ("playerdata","advancements","stats","session.lock","uid.dat") for part in p.parts)),"membre source interdit")
        need(type(rec) is dict and set(rec)=={"bytes","sha256"} and type(rec["bytes"])==int
             and 0<=rec["bytes"]<=64<<20 and HEX.fullmatch(rec["sha256"]),"attestation membre invalide")
    need(files[HOST]["sha256"]==m["host_jar_sha256"],"empreinte hôte provenance divergente")
    return files
def zip_regular(info):
    return not info.is_dir() and stat.S_IFMT(info.external_attr>>16) in (0,stat.S_IFREG) and not info.flag_bits&1
def extract_stage(staging):
    need(DOCKER_PATH_QUALIFIED and HEX.fullmatch(ARCHIVE_SHA256),"archive et chemin Docker Stage A/B non qualifiés; lancement bloqué")
    raw=check_bytes(HERE/"rail290-source-host.zip",MAX_ARCHIVE,ARCHIVE_SHA256)
    check_bytes(HERE/"tlc-lab-core.mrpack",2<<20,CORE_PACK)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        need(len(infos)<=MAX_FILES+1 and len(infos)==len({i.filename for i in infos}),"membres ZIP divergents")
        manifest=z.getinfo("RAIL-PROVENANCE.json")
        need(manifest.file_size<=1<<20,"provenance trop volumineuse")
        m=json.loads(z.read(manifest))
        files=validate_manifest(m)
        need(set(files)=={i.filename for i in infos}-{"RAIL-PROVENANCE.json"},"liste ZIP divergente")
        total=0;seen=set()
        for i in infos:
            p=safe_member(i.filename);n=p.as_posix()
            need(n.lower() not in seen and zip_regular(i),"membre ZIP non ordinaire")
            seen.add(n.lower())
            need(n in ("RAIL-PROVENANCE.json",HOST,".tlc-rail-station-290-proof",".attempt-consumed")
                 or (p.parts[0]==WORLD and len(p.parts)>1
                    and not any(part.lower() in ("playerdata","advancements","stats","session.lock","uid.dat") for part in p.parts)),"membre monde interdit")
            total+=i.file_size
            need(total<=MAX_EXPANDED and i.file_size<=64<<20,"archive trop volumineuse")
            with z.open(i) as f:b=f.read(i.file_size+1)
            need(len(b)==i.file_size,"membre tronqué")
            if n!="RAIL-PROVENANCE.json":
                rec=files[n];need(set(rec)=={"bytes","sha256"} and rec["bytes"]==len(b)
                    and HEX.fullmatch(rec["sha256"]) and sha(b)==rec["sha256"],"membre divergente")
            out=staging.joinpath(*p.parts);out.parent.mkdir(parents=True,exist_ok=True)
            with out.open("xb") as f:f.write(b)
    need(sha(regular(staging/HOST,8<<20))==m["host_jar_sha256"]
         and regular(staging/".tlc-rail-station-290-proof",96)==("TLC_RAIL_STATION_290_V1\n"+m["nonce"]+"\n").encode()
         and regular(staging/".attempt-consumed",64)==b"ONE EXACT RAIL INSTALL ATTEMPT\n","preuves source divergentes")
    return m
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
    p=run(["docker","volume","inspect",VOLUME],ok=False)
    if p.returncode:return False
    x=json.loads(p.stdout);need(len(x)==1,"volume ambigu");v=x[0];labels=v.get("Labels") or {}
    need(v.get("Name")==VOLUME and v.get("Driver")=="local" and not v.get("Options")
         and labels.get("com.tlc.project")==PROJECT and labels.get("com.tlc.nonce")==nonce,"volume existant étranger; refus")
    return True
def java_args(nonce):
    root=root_path(nonce)
    return ["-Xms1G","-Xmx4G","-Dtlc.playerlab.rail290.armed=true",
            "-Dtlc.playerlab.rail290.nonce="+nonce,"-Dtlc.playerlab.rail290.root="+root,
            "@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt","nogui"]
def inspect_owned(cid,expected_nonce=None):
    need(HEX.fullmatch(cid),"identifiant conteneur invalide")
    rows=json.loads(run(["docker","inspect",cid]).stdout)
    need(isinstance(rows,list) and len(rows)==1,"conteneur ambigu")
    x=rows[0];cfg=x["Config"];host=x["HostConfig"];labels=cfg.get("Labels") or {}
    nonce=labels.get("com.tlc.nonce","")
    need(NONCE.fullmatch(nonce) and (expected_nonce is None or expected_nonce==nonce),"nonce conteneur divergent")
    need(x["Id"]==cid and x["Name"]=="/"+NAME and labels.get("com.tlc.project")==PROJECT
         and cfg["Image"]==IMAGE and cfg["WorkingDir"]==root_path(nonce) and cfg["User"]=="1000:1000"
         and cfg.get("Entrypoint")==["java"] and cfg.get("Cmd")==java_args(nonce)
         and cfg.get("OpenStdin") is True and not cfg.get("Tty") and (cfg.get("Healthcheck") or {}).get("Test")==["NONE"],"conteneur étranger")
    need(not host.get("Privileged") and not host.get("CapAdd") and set(host.get("CapDrop") or [])=={"ALL"}
         and set(host.get("SecurityOpt") or []) in ({"no-new-privileges"},{"no-new-privileges:true"})
         and host.get("PidMode") in ("",None) and host.get("RestartPolicy",{}).get("Name")=="no"
         and host.get("RestartPolicy",{}).get("MaximumRetryCount")==0 and host.get("LogConfig")=={"Type":"json-file","Config":{"max-size":"8m","max-file":"1"}},"garde conteneur divergente")
    mounts=x["Mounts"];need(len(mounts)==1 and mounts[0]["Destination"]=="/data"
         and mounts[0]["Type"]=="volume" and mounts[0]["Name"]==VOLUME and mounts[0].get("RW") is True
         and volume(nonce),"montages non dédiés")
    mode=host.get("NetworkMode")
    need(mode in ("none","bridge"),"réseau conteneur divergent")
    bindings(x,mode=="bridge")
    return x
def container():
    p=run(["docker","ps","-a","--no-trunc","--filter","label=com.tlc.project="+PROJECT,"--format","{{.ID}}"])
    ids=p.stdout.split();need(len(ids)<=1 and all(HEX.fullmatch(i) for i in ids),"projet ambigu")
    return inspect_owned(ids[0]) if ids else None
def attached(expected=None):
    ids=run(["docker","ps","-a","--no-trunc","--filter","volume="+VOLUME,"--format","{{.ID}}"]).stdout.split()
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
                run(["docker","rm","-v",cid],timeout=30)
def helper(nonce,body,staging=None,network="none",timeout=120,readonly=False):
    return owned_helper(VOLUME,root_path(nonce),body,PROJECT,staging,network,timeout,readonly)
def props():
    return ("server-ip=0.0.0.0\nserver-port=25565\nonline-mode=true\nwhite-list=true\nenforce-whitelist=true\n"
      "enable-rcon=false\nenable-query=false\nmax-players=4\nlevel-name="+WORLD+"\nlevel-type=minecraft:flat\n"
      "generate-structures=false\ngamemode=adventure\nforce-gamemode=true\ndifficulty=peaceful\nspawn-protection=0\n"
      "view-distance=8\nsimulation-distance=6\n")
def prepare_fresh(staging,m,entries):
    nonce=m["nonce"];root=root_path(nonce)
    (staging/"mods").mkdir()
    for name,(url,digest) in CORE.items():
        path=staging/"mods"/name
        fetch(url,digest,path)
        b=regular(path,64<<20);rec=m["runtime"]["core_artifacts"][name]
        need(len(b)==rec["bytes"] and hashlib.sha1(b).hexdigest()==rec["sha1"]
             and hashlib.sha512(b).hexdigest()==rec["sha512"],"empreintes Core complémentaires divergentes")
    fetch(*INSTALLER,staging/"installer.jar")
    (staging/"mods"/HOST).write_bytes(regular(staging/HOST,8<<20))
    (staging/"whitelist.json").write_bytes(json.dumps(entries).encode("ascii"))
    (staging/"ops.json").write_bytes(b"[]")
    (staging/"eula.txt").write_bytes(b"eula=true\n")
    (staging/"server.properties").write_bytes(props().encode("ascii"))
    (staging/".rail-player-host-seal").write_bytes(("TLC_RAIL_PLAYER_HOST_V1\n"+nonce+"\n"+m["cart_uuid"]+"\n").encode("ascii"))
    (staging/".tlc-local-release").write_bytes((ARCHIVE_SHA256+"\n").encode("ascii"))
    (staging/".tlc-libraries.sha256").write_bytes(library_checks(m["runtime"]))
    # No preexisting save is overwritten. No root proof host JAR duplicated into runtime root.
    files=[WORLD,".tlc-rail-station-290-proof",".attempt-consumed","RAIL-PROVENANCE.json","mods","installer.jar","whitelist.json","ops.json","eula.txt","server.properties",".rail-player-host-seal",".tlc-local-release",".tlc-libraries.sha256"]
    checks="\n".join(f"{r['sha256']}  {p}" for p,r in sorted(m["members"].items()))
    checks+="\n"+"\n".join(f"{h}  mods/{n}" for n,(_,h) in sorted(CORE.items()))+"\n"+m["host_jar_sha256"]+"  mods/"+HOST+"\n"+INSTALLER[1]+"  installer.jar\n"
    # Avoid Windows command-line limit for a large exact archive manifest.
    source_checks=checks.encode("ascii")
    (staging/".tlc-source-checks").write_bytes(source_checks)
    body=f"""set -euo pipefail
test -z "$(ls -A /data)"
cd /fixture
test "$(sha256sum .tlc-source-checks | cut -d ' ' -f1)" = '{sha(source_checks)}'
sha256sum -c .tlc-source-checks
mkdir {root}
cp -R {' '.join(files)} {root}/
chown -R 1000:1000 {root}
"""
    helper(nonce,body,staging,timeout=180)
    # Official installer prefetch only; actual host server never starts in this container.
    helper(nonce,f"set -eu\ncd {root}\njava -jar installer.jar --installServer\ntest -f libraries/net/neoforged/neoforge/21.1.268/unix_args.txt",network="bridge",timeout=900)
def verify_root(m,entries):
    nonce=m["nonce"];root=root_path(nonce)
    checks="\n".join(f"{h}  mods/{n}" for n,(_,h) in sorted(CORE.items()))+"\n"+m["host_jar_sha256"]+"  mods/"+HOST+"\n"
    # Local whitelist is already resolved; compare canonical bytes written by this launcher, never add players via an admin command.
    marker=sha((ARCHIVE_SHA256+"\n").encode("ascii"))
    seal=sha(("TLC_RAIL_PLAYER_HOST_V1\n"+nonce+"\n"+m["cart_uuid"]+"\n").encode("ascii"))
    lib=sha(library_checks(m["runtime"]));lib_count=len(m["runtime"]["libraries_sha256"])
    body=f"""set -euo pipefail
test -d {root}
test ! -L {root}
cd {root}
test -d {WORLD}
test -f {WORLD}/level.dat
test ! -L {WORLD}/level.dat
test ! -L {WORLD}
test ! -e .host-disabled
test ! -L .host-disabled
test ! -e .hub-pending
test ! -L .hub-pending
test ! -e .safety-pending
test ! -L .safety-pending
test ! -e .reset-pending
test ! -L .reset-pending
test ! -e .smoke-complete
test ! -L .smoke-complete
test ! -e .rail-player-host-smoke-seal
test ! -L .rail-player-host-smoke-seal
test -d libraries
test ! -L libraries
test -f libraries/net/neoforged/neoforge/21.1.268/unix_args.txt
test -f server.properties
test ! -L server.properties
test -f whitelist.json
test ! -L whitelist.json
test -f ops.json
test ! -L ops.json
test -f .tlc-local-release
test ! -L .tlc-local-release
test -f .rail-player-host-seal
test ! -L .rail-player-host-seal
test -f .tlc-libraries.sha256
test ! -L .tlc-libraries.sha256
test -f .tlc-rail-station-290-proof
test ! -L .tlc-rail-station-290-proof
test -f .attempt-consumed
test ! -L .attempt-consumed
test -d mods
test ! -L mods
mods_count=$(find mods -mindepth 1 -maxdepth 1 -printf '.\\n' | wc -l)
test "$mods_count" = 4
mods_bad=$(find mods -mindepth 1 -maxdepth 1 ! -type f -print -quit)
test -z "$mods_bad"
mods_jars=$(find mods -mindepth 1 -maxdepth 1 -type f -name '*.jar' -printf '.\\n' | wc -l)
test "$mods_jars" = 4
sha256sum -c - <<'CHECKS'
{checks}{marker}  .tlc-local-release
{seal}  .rail-player-host-seal
{lib}  .tlc-libraries.sha256
{m["source_payload"][".tlc-rail-station-290-proof"]["sha256"]}  .tlc-rail-station-290-proof
{m["source_payload"][".attempt-consumed"]["sha256"]}  .attempt-consumed
CHECKS
lib_links=$(find libraries -type l -print -quit)
test -z "$lib_links"
lib_bad=$(find libraries ! -type d ! -type f -print -quit)
test -z "$lib_bad"
lib_files=$(find libraries -type f -printf '.\\n' | wc -l)
test "$lib_files" = {lib_count}
sha256sum -c .tlc-libraries.sha256
"""
    # On a restart Minecraft may rewrite whitelist formatting. Read structured entries separately, no names printed.
    # Server may rewrite defaults/escape resource locations; verify critical access values only.
    required={"server-ip":"0.0.0.0","server-port":"25565","online-mode":"true","white-list":"true",
              "enforce-whitelist":"true","enable-rcon":"false","enable-query":"false","max-players":"4","level-name":WORLD}
    body+="\n"+"\n".join(
        "value_count=$(grep -Fxc -- '"+key+"="+value+"' server.properties)\n"
        "key_count=$(grep -c '^"+key+"=' server.properties)\n"
        'test "$value_count" = 1\ntest "$key_count" = 1'
        for key,value in required.items())+"\n"
    helper(nonce,body,timeout=60,readonly=True)
    # Read actual persisted whitelist and ops using a dedicated no-network helper.
    out=helper(nonce,"set -euo pipefail; cat whitelist.json; printf '\\n'; cat ops.json",readonly=True).stdout
    dec=json.JSONDecoder();wl,i=dec.raw_decode(out.lstrip());tail=out.lstrip()[i:].lstrip();ops,j=dec.raw_decode(tail)
    need(isinstance(wl,list) and sorted((e["uuid"],e["name"].lower()) for e in wl)==sorted((e["uuid"],e["name"].lower()) for e in entries)
         and ops==[] and not tail[j:].strip(),"identités persistées divergentes")
def create(m,player):
    # Never construct an armed launch from an unsealed package.
    need(DOCKER_PATH_QUALIFIED and HEX.fullmatch(ARCHIVE_SHA256) and IMAGE_VALIDATED,"hôte ou image non qualifié; armement refusé")
    nonce=m["nonce"];root=root_path(nonce)
    attached()
    args=["docker","create","--name",NAME,"--label","com.tlc.project="+PROJECT,"--label","com.tlc.nonce="+nonce,
          "--network","bridge" if player else "none","--restart","no","--no-healthcheck","--interactive","--log-driver","json-file","--log-opt","max-size=8m","--log-opt","max-file=1","--user","1000:1000","--cap-drop","ALL",
          "--security-opt","no-new-privileges","--mount",f"type=volume,source={VOLUME},target=/data,volume-nocopy",
          "--workdir",root]
    if player:args+=["--publish",f"127.0.0.1:{PORT}:25565"]
    args+=["--entrypoint","java",IMAGE,*java_args(nonce)]
    # Only the id returned by this exact docker create is ours. No broad label lookup for rollback.
    cid=run(args,timeout=120).stdout.strip()
    need(HEX.fullmatch(cid),"identifiant création ambigu")
    x=inspect_owned(cid,nonce);need(not x["State"]["Running"],"création non confirmée");bindings(x,player);attached(cid)
    return cid
def ready(cid):
    end=time.monotonic()+600
    while time.monotonic()<end:
        x=inspect_owned(cid);need(x["State"]["Running"],"serveur arrêté avant préparation")
        p=run(["docker","logs","--tail","300",cid]);logs=p.stdout+"\n"+p.stderr
        need("TLC_RAIL_PLAYER_HOST_UNAVAILABLE" not in logs,"hôte rail a refusé la qualification")
        if any(line.strip()=="TLC_RAIL_PLAYER_HOST_READY" or line.rstrip().endswith("]: TLC_RAIL_PLAYER_HOST_READY") for line in logs.splitlines()):return
        time.sleep(3)
    raise Refused("serveur non prêt")
def clean_stop(cid):
    # Host forbids RCON. Write the genuine console command on an asynchronous attach.
    # Discard both output streams (no unbounded buffers/raw logs), and keep stdin open until
    # the exact Java container exits. Detaching/killing this local CLI never signals the server.
    p=subprocess.Popen(["docker","attach","--sig-proxy=false",cid],cwd=HERE,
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
def main():
    global OWNED_ACTIVE
    parser=argparse.ArgumentParser()
    parser.add_argument("action",nargs="?",choices=("start","stop","status"),default="start")
    args=parser.parse_args()
    stage("local_engine");local_engine()
    current=container()
    if args.action=="status":
        print("Labo rail : "+("démarré" if current and current["State"]["Running"] else "arrêté"));return
    if args.action=="stop":
        if current and current["State"]["Running"]:
            stage("stop");OWNED_ACTIVE=current["Id"];clean_stop(OWNED_ACTIVE);OWNED_ACTIVE=None
        print("Labo rail arrêté. Volume conservé.");return
    need(not(current and current["State"]["Running"]),"labo déjà démarré")
    stage("sealed_artifacts")
    with tempfile.TemporaryDirectory(prefix="tlc-rail318-") as tmpname:
        staging=Path(tmpname).resolve();m=extract_stage(staging)
        stage("local_config");entries=config()
        stage("image_guard");image_guard()
        stage("volume_guard");was_present=volume(m["nonce"])
        if current:
            need(was_present,"conteneur sans volume dédié");attached(current["Id"])
            need(not inspect_owned(current["Id"],m["nonce"])["State"]["Running"],"conteneur relancé; refus")
            run(["docker","rm",current["Id"]])
        attached()
        if not was_present:
            run(["docker","volume","create","--label","com.tlc.project="+PROJECT,"--label","com.tlc.nonce="+m["nonce"],VOLUME])
            need(volume(m["nonce"]),"création volume refusée")
            stage("prefetch");prepare_fresh(staging,m,entries)
        stage("verified_root");verify_root(m,entries)
        stage("closed_create");cid=create(m,False)
        stage("closed_boot");OWNED_ACTIVE=cid;run(["docker","start",cid]);ready(cid)
        stage("closed_clean_stop");clean_stop(cid);OWNED_ACTIVE=None
        stage("closed_recheck");need(not inspect_owned(cid,m["nonce"])["State"]["Running"],"conteneur relancé; refus");run(["docker","rm",cid]);attached();verify_root(m,entries)
        stage("player_create");cid=create(m,True)
        stage("player_boot");OWNED_ACTIVE=cid;run(["docker","start",cid]);ready(cid);OWNED_ACTIVE=None
    print("Labo rail local prêt pour essai joueur : 127.0.0.1:25577. Aucun test joueur n'est encore revendiqué.")
if __name__=="__main__":
    try:main()
    except (Refused,OSError,ValueError,TypeError,AttributeError,KeyError,zipfile.BadZipFile,subprocess.SubprocessError,EOFError,KeyboardInterrupt):
        # Best effort fail-closed; never remove a volume or another container.
        try:
            if OWNED_ACTIVE is not None:
                x=inspect_owned(OWNED_ACTIVE)
                if x["State"]["Running"]:run(["docker","stop","-t","60",OWNED_ACTIVE],timeout=90,ok=False)
        except Exception:pass
        print("Lancement rail non confirmé, étape "+STAGE+". Volume conservé.",file=sys.stderr)
        raise SystemExit(2)

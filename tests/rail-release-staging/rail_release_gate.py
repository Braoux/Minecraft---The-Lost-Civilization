#!/usr/bin/env python3
"""Rail #318 two-stage release gate, candidate; no execution by import.
No synthetic state is release-ready without exact hosted #317 rerun and #324
closed smoke PASS. This module has no CLI accepting user-provided proof logs.
"""
import base64, hashlib, io, json, os, re, stat, importlib.util, math, zipfile
from pathlib import Path, PurePosixPath
WORLD="tlc-rail-station-290"
PROOF_RUNNER="679c163fc6586efa371f28ecb9de6d7ee1afac08e2c51081bf7099ff22c2f116"
PROOF_JAVA="b39a0700f7a3a6fc9a9cc568397f23c25aecc19a162b60c4403bb290fd8413cb"
PACK={
"datapacks/tlc_rail_lab/data/tlc_rail_lab/function/install.mcfunction":"2f4b889b9e72c65ba7ed071fcfeea6cfd1655944133c209f7785083823c79a86",
"datapacks/tlc_rail_lab/pack.mcmeta":"8b11b6b59e1761f962b52f58bb3fb39533f8c5c970279c9592b4488d255d8abf"}
CORE={
"create-1.21.1-6.0.10.jar":(19123767,"0e97e49837bed766e6f28a4c95b04885d6acc353","11cc8fc049d2f67f6548c7abfada6b82a3adb5c7ca410a742de04bbca76e03862c518721b88d806f6e6d768a4d68531fdb903a85859b25d1484d550cc7bafd4b","ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a"),
"sable-neoforge-1.21.1-2.0.6.jar":(12986135,"cf46f7e8c1511f170abcdbee739944f0540549bf","76d293ce751a01cb9c095a3659b0a41e03e005480bc9d76dfdc73ec7c2eabf7923740c7b077921d42616673c496cd5143569f2085ddcebe174fd91d81e2a04b8","9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2"),
"create-aeronautics-bundled-1.21.1-1.3.3.jar":(33133981,"fc2757dad6ac888fc7624865d8ad2d2e02fad8f3","e28026fd6447b997f2c9b81c1d939094cf26c5c8572c6194b65282106f17257729efaecec670d0f2c84c6d7b2160102b08abb4e5822cf0fc01a4f4c74e5640a8","f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f")}
UID=r"([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})"
NUM=r"(-?\d{1,8}\.\d{1,8})"
PROOFMARK=[
"TLC_RAILSTATION290_PREFLIGHT guards=525 halo=1914 entities=0 attempt=1",
r"TLC_RAILSTATION290_INSTALL uuid="+UID+r" blocks=204 signs=3 halo=1914 outside=1",
r"TLC_RAILSTATION290_IDLE uuid="+UID+r" samples=21 span_ticks=20 cart_tick_span=20 cart_post_span=20",
r"TLC_RAILSTATION290_STIMULUS lever=1 signal=[01] rail=[01] actor=0",
r"TLC_RAILSTATION290_START_POWERED uuid="+UID+r" lever=1 signal=1 rail=1",
r"TLC_RAILSTATION290_TRAVEL uuid="+UID+r" signed="+NUM+r" terminal_x="+NUM+r" midpoint=1 stable=21 span_ticks=20 cart_tick_span=20 cart_post_span=20 ticks=(\d{1,3})",
r"TLC_RAILSTATION290_FOREIGN_REFUSAL uuid="+UID+r" foreign="+UID+r" preserved=1",
r"TLC_RAILSTATION290_RESET uuid="+UID+r" disarmed=1 admin_reposition=1",
r"TLC_RAILSTATION290_PASS uuid="+UID+r" park_ticks=45 cart_tick_span=44 cart_post_span=44 same_uuid=1 outside=1 players=0 continuous_return=0"]
PROOF_NS="TLC_RAILSTATION290_NAMESPACE_LOOPBACK_ONLY"
SMOKE_NS="TLC_RAIL_PLAYER_HOST_SMOKE_NAMESPACE_LOOPBACK_ONLY"
SMOKE_READY="TLC_RAIL_PLAYER_HOST_SMOKE_READY"
SMOKE_PASS="TLC_RAIL_PLAYER_HOST_SMOKE_PASS"
CAP=256<<20
# Exact UTF-8 constant from NeoForge 21.1.268 universal JAR ServerLifecycleHooks.
SERVERCONFIG_NOTICE="serverconfig/readme.txt"
SERVERCONFIG_NOTICE_BYTES=469
SERVERCONFIG_NOTICE_SHA="b1022ab932f8f0ea0cf78d9f312e95b85a4f96f59ca430e63f9a435e512d1186"
# Empty Sable 2.0.6 index pages witnessed on separate closed Core fixtures.
# Permit only this exact synthetic-origin set; never distribute the pages.
EMPTY_SABLE_PAGE_PATHS=frozenset(f"sublevels/r.{x}.{z}.slvlr" for x in (-1,0) for z in (-1,0))
EMPTY_SABLE_PAGE_BYTES=4096
EMPTY_SABLE_PAGE_SHA="ad7facb2586fc6e966c004d7d1d16b024f5805ff7cb47c7a85dabd8b48892ca7"
class Refused(ValueError):pass
DIAG_STAGES=frozenset(["entry","A_HOST_GUARD","A_PACK_CHECK","A_PREFETCH","A_COMPILE","A_CREATE_SOURCE","A_NATIVE","A_POST_MOD_PINS","A_POST_LIBRARY_PINS","A_POST_ORIGINAL_DIGEST","A_POST_PARSE","A_POST_PAYLOAD","A_POST_REREAD","OUTPUT_GUARD","B_HOST_BUILD","B_CLONE_SETUP","B_NATIVE","B_POST_PINS","B_RELEASE_GATE","B_ARCHIVE"])
DIAG_STAGE="entry"
def phase(label):
 global DIAG_STAGE
 if type(label) is not str or label not in DIAG_STAGES:raise Refused("GUARD_REFUSED")
 DIAG_STAGE=label
 # Only source-defined fixed stage literals; never paths, raw logs or identifiers.
 print("TLC_RAIL318_STAGE "+label,flush=True)
def unknown_world_reason(rel):
 # Classification only: the allowlist decision stays exactly the same.
 root=rel.split("/",1)[0]
 return {"data":"WORLD_UNKNOWN_DATA","serverconfig":"WORLD_UNKNOWN_SERVERCONFIG",
         "dimensions":"WORLD_UNKNOWN_DIMENSION","DIM-1":"WORLD_UNKNOWN_NETHER",
         "DIM1":"WORLD_UNKNOWN_END","datapacks":"WORLD_UNKNOWN_DATAPACK",
         "region":"WORLD_UNKNOWN_REGION","entities":"WORLD_UNKNOWN_ENTITY",
         "poi":"WORLD_UNKNOWN_POI","sublevels":"WORLD_UNKNOWN_SUBLEVELS"}.get(root,"WORLD_UNKNOWN_OTHER")
def need(v,reason="GUARD_REFUSED"):
 if not v:raise Refused(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(o):return (json.dumps(o,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()
def proper_uuid(s):return bool(re.fullmatch(UID,s)) and s!="00000000-0000-0000-0000-000000000000"
def nonce_ok(s):return bool(re.fullmatch(r"[a-f0-9]{32}",s))
def parse_proof(raw,rc,aborted=False):
 need(type(raw) is bytes and len(raw)<=8<<20 and rc==0 and aborted is False,"PROOF_PROCESS")
 text=raw.decode("utf-8","replace");lines=text.splitlines()
 need(lines.count(PROOF_NS)==1 and not re.search(r"joined the game|logged in with entity id",text,re.I),"PROOF_ISOLATION")
 marks=[l[l.index("TLC_RAILSTATION290_"):].strip() for l in lines if "TLC_RAILSTATION290_" in l and l!=PROOF_NS]
 need(len(marks)==len(PROOFMARK) and lines.index(PROOF_NS)<next(i for i,l in enumerate(lines) if "TLC_RAILSTATION290_" in l and l!=PROOF_NS),"PROOF_MARKERS")
 need(all(re.fullmatch(p,m) for p,m in zip(PROOFMARK,marks,strict=True)),"PROOF_MARKERS")
 g=[re.fullmatch(p,m).groups() for p,m in zip(PROOFMARK,marks,strict=True)]
 ident=g[1][0];foreign=g[6][1];signed=float(g[5][1]);end=float(g[5][2]);ticks=int(g[5][3])
 need(proper_uuid(ident) and proper_uuid(foreign) and foreign!=ident and all(g[n][0]==ident for n in (2,4,5,6,7,8)),"PROOF_IDENTITY")
 need(math.isfinite(signed) and math.isfinite(end) and signed>=15.0 and 219.0<=end<=224.0 and abs((end-201.5)-signed)<0.00003 and 21<=ticks<=180,"PROOF_TRAVEL")
 return ident
def parse_smoke(raw,rc,identity,aborted=False):
 need(type(raw) is bytes and len(raw)<=8<<20 and rc==0 and aborted is False and proper_uuid(identity),"SMOKE_PROCESS")
 text=raw.decode("utf-8","replace");lines=text.splitlines()
 need(lines.count(SMOKE_NS)==1 and not re.search(r"joined the game|logged in with entity id",text,re.I),"SMOKE_ISOLATION")
 marks=[l[l.index("TLC_RAIL_PLAYER_HOST_"):].strip() for l in lines if "TLC_RAIL_PLAYER_HOST_" in l]
 need(marks==[SMOKE_NS,
   f"{SMOKE_READY} uuid={identity} safety=739 hub=1 players=0",
   f"{SMOKE_PASS} uuid={identity} idle_samples=21 game_span=20 entity_tick_span=20 entity_post_span=20 clean_saved=1 players=0 player_dispatch=0"],"SMOKE_MARKERS")
 need(any("Stopping server" in l for l in lines[ max(i for i,l in enumerate(lines) if SMOKE_PASS in l)+1:]),"SMOKE_SHUTDOWN")
 return True
def safe_name(name):
 need(type(name) is str and 1<=len(name)<=240 and bool(re.fullmatch(r"[A-Za-z0-9._/-]+",name)),"UNSAFE_PATH")
 parts=name.split("/")
 need(all(p not in ("",".","..") and not p.endswith(".") and p.split(".")[0].upper() not in {"CON","PRN","AUX","NUL",*[f"COM{i}" for i in range(1,10)],*[f"LPT{i}" for i in range(1,10)]} for p in parts),"UNSAFE_PATH")
 need(not any(p.casefold() in {"playerdata","advancements","stats","logs","crash-reports","usercache.json","ops.json","whitelist.json","banned-players.json","banned-ips.json"} for p in parts),"PLAYER_OR_LOG_PATH")
 return parts
def world_allowed(name):
 # Conservative synthetic world families only. Unknown actual path => HOLD
 # and separate independent review, not dynamic wildcard extension.
 parts=safe_name(name)
 if name in {"level.dat","level.dat_old","session.lock",SERVERCONFIG_NOTICE} or name in PACK or name in EMPTY_SABLE_PAGE_PATHS:return True
 prefix=""
 p=name
 if parts[0] in ("DIM-1","DIM1") and len(parts)>1:p="/".join(parts[1:])
 elif parts[0]=="dimensions" and len(parts)>=5:
  # Only known synthetic Core dimensions after exact review; no arbitrary
  # mod dimension admitted until explicit allowlist. This candidate refuses.
  return False
 if re.fullmatch(r"(?:region|entities|poi)/r\.-?\d{1,8}\.-?\d{1,8}\.mca",p):return True
 if re.fullmatch(r"data/[A-Za-z0-9_.-]+\.dat",p) and not re.search(r"player|secret|token|password|session|usercache",p,re.I):return True
 # All per-world config overrides are refused; fresh exact loader defaults are global.
 return False
def secure_read(path,cap=64<<20):
 need(path.resolve()==path and not path.is_symlink(),"FILE_LINK")
 st=path.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=cap,"FILE_TYPE_SIZE")
 fd=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
 with os.fdopen(fd,"rb") as f:
  x=os.fstat(f.fileno());need((st.st_dev,st.st_ino,st.st_size)==(x.st_dev,x.st_ino,x.st_size),"FILE_RACE")
  data=f.read(cap+1);need(len(data)==st.st_size,"FILE_RACE")
 after=path.lstat();need((st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns),"FILE_RACE")
 return data
MAX_WORLD_ENTRIES=4096
MAX_WORLD_FILE=64<<20
def walk_error(_exc):
 raise Refused("WORLD_TRAVERSAL")
def bounded_world_walk(world):
 """Batched metadata only during smoke; fwalk and dir-fd no-follow stat.
 Do not ignore traversal errors or transient disappearance: fail closed.
 """
 need(world.is_absolute() and world.resolve()==world and world.is_dir() and not world.is_symlink(),"WORLD_PATH")
 total=count=0
 # fwalk never follows symlink dirs. Every dir/file entry must also be
 # independently no-follow stat'ed against the open directory fd.
 try:
  for parent,dirs,names,fd in os.fwalk(world,topdown=True,onerror=walk_error,follow_symlinks=False):
   current=Path(parent);need(current.is_relative_to(world) and current.resolve()==current,"WORLD_LINK")
   for d in dirs:
    count+=1;need(count<=MAX_WORLD_ENTRIES,"WORLD_COUNT")
    st=os.stat(d,dir_fd=fd,follow_symlinks=False)
    p=current/d
    need(stat.S_ISDIR(st.st_mode) and not p.is_symlink() and p.resolve()==p,"WORLD_LINK")
   for n in names:
    count+=1;need(count<=MAX_WORLD_ENTRIES,"WORLD_COUNT")
    st=os.stat(n,dir_fd=fd,follow_symlinks=False)
    p=current/n
    need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and p.resolve()==p,"WORLD_LINK")
    need(st.st_size<=MAX_WORLD_FILE,"WORLD_FILE_SIZE")
    total+=st.st_size;need(total<=CAP,"WORLD_SIZE")
    yield p,st
 except OSError as exc:raise Refused("WORLD_TRAVERSAL") from None
def world_budget(world):
 # Runtime poll intentionally checks only bounded storage/link scope.
 # Transient unapproved filenames are examined strictly after clean stop.
 return sum(1 for _p,_st in bounded_world_walk(world))
def verify_world_member(name,raw):
 # Exact generated public notice is inert and may be retained byte-for-byte.
 # No generalized text exception, no arbitrary config filename added.
 need(world_allowed(name),unknown_world_reason(name))
 if name==SERVERCONFIG_NOTICE:
  need(type(raw) is bytes and len(raw)==SERVERCONFIG_NOTICE_BYTES and sha(raw)==SERVERCONFIG_NOTICE_SHA,"WORLD_README_PIN")
 if name in EMPTY_SABLE_PAGE_PATHS:
  need(type(raw) is bytes and len(raw)==EMPTY_SABLE_PAGE_BYTES and raw==bytes(EMPTY_SABLE_PAGE_BYTES)
       and sha(raw)==EMPTY_SABLE_PAGE_SHA,"WORLD_UNKNOWN_SUBLEVELS")
 return True
def collect_world(world):
 out={};fold=set();total=0
 for p,st in bounded_world_walk(world):
  rel=p.relative_to(world).as_posix()
  need(world_allowed(rel),unknown_world_reason(rel))
  need(rel.casefold() not in fold,"WORLD_CASE_COLLISION");fold.add(rel.casefold())
  # Fail on size before opening an otherwise named Sable page.
  if rel in EMPTY_SABLE_PAGE_PATHS:need(st.st_size==EMPTY_SABLE_PAGE_BYTES,"WORLD_UNKNOWN_SUBLEVELS")
  raw=secure_read(p,EMPTY_SABLE_PAGE_BYTES if rel in EMPTY_SABLE_PAGE_PATHS else MAX_WORLD_FILE);total+=len(raw);need(total<=CAP,"WORLD_SIZE")
  verify_world_member(rel,raw)
  out[rel]=raw
 need("level.dat" in out and all(sha(out.get(k,b""))==v for k,v in PACK.items()),"WORLD_PACK")
 need({k for k in out if k.startswith("datapacks/")}==set(PACK),"WORLD_DATAPACKS")
 return out
def manifest_hashes(files):return {k:{"bytes":len(v),"sha256":sha(v)} for k,v in sorted(files.items())}
def proof_markers(root,nonce):
 need(nonce_ok(nonce) and root.name==WORLD+"-"+nonce and root.resolve()==root,"SOURCE_SCOPE")
 out={".tlc-rail-station-290-proof":secure_read(root/".tlc-rail-station-290-proof",96),
      ".attempt-consumed":secure_read(root/".attempt-consumed",64)}
 need(out[".tlc-rail-station-290-proof"]==f"TLC_RAIL_STATION_290_V1\n{nonce}\n".encode() and out[".attempt-consumed"]==b"ONE EXACT RAIL INSTALL ATTEMPT\n","PROOF_MARKER")
 for n in (".rail-player-host-seal",".rail-player-host-smoke-seal",".hub-ready",".safety-ready",".hub-pending",".safety-pending",".reset-pending",".host-disabled",".smoke-complete"):
  need(not (root/n).exists() and not (root/n).is_symlink(),"SOURCE_ALREADY_HOSTED")
 return out
def source_payload(root,nonce):
 marks=proof_markers(root,nonce)
 world=collect_world(root/WORLD)
 world.pop('session.lock',None) # transient stale lock never copied or exported
 # collect_world already strictly verified the pages; the full independent
 # closed-source inventory still pins them. The seed contains no Sable region.
 for name in EMPTY_SABLE_PAGE_PATHS:world.pop(name,None)
 return {**marks,**{WORLD+"/"+n:v for n,v in world.items()}}
def exclusive(path,data):
 with path.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
def sync_dir(path):
 fd=os.open(path,os.O_RDONLY|getattr(os,"O_DIRECTORY",0)|getattr(os,"O_NOFOLLOW",0))
 try:os.fsync(fd)
 finally:os.close(fd)
def clone_to_new(payload,parent,nonce):
 need(parent.is_absolute() and parent.resolve()==parent and parent.is_dir() and not parent.is_symlink() and nonce_ok(nonce),"CLONE_PARENT")
 root=parent/(WORLD+"-"+nonce);root.mkdir(mode=0o700)
 for name,raw in sorted(payload.items()):
  safe_name(name);p=root.joinpath(*PurePosixPath(name).parts);p.parent.mkdir(parents=True,exist_ok=True)
  need(p.parent.resolve()==p.parent and p.is_relative_to(root),"CLONE_PATH")
  exclusive(p,raw)
 for d in sorted({root,*[p for p in root.rglob("*") if p.is_dir()]},key=lambda p:-len(p.parts)):sync_dir(d)
 need(source_payload(root,nonce)==payload,"CLONE_DIGEST")
 return root
def smoke_seal(root,nonce,ident):
 need(proper_uuid(ident),"CART_ID")
 proof_markers(root,nonce)
 p=root/".rail-player-host-smoke-seal";exclusive(p,f"TLC_RAIL_PLAYER_HOST_SMOKE_V1\n{nonce}\n{ident}\n".encode());sync_dir(root)
 return p
def verify_source_mod_set(stage):
 mods=stage['source']/'mods';pins={Path(k):v for k,v in stage['source_mod_pins'].items()}
 need(mods.resolve()==mods and mods.is_dir() and not mods.is_symlink(),'SOURCE_MOD_SET')
 need(all(p.parent==mods for p in pins) and {p.name for p in mods.iterdir()}=={p.name for p in pins},'SOURCE_MOD_SET')
 for p,h in pins.items():need(sha(secure_read(p))==h,'SOURCE_MOD_CHANGED')
 return True
def verify_core(root):
 need(root.is_dir() and not root.is_symlink() and {p.name for p in root.iterdir()}==set(CORE),"CORE_SET")
 for name,(size,h1,h512,h256) in CORE.items():
  raw=secure_read(root/name);need(len(raw)==size and hashlib.sha1(raw).hexdigest()==h1 and hashlib.sha512(raw).hexdigest()==h512 and sha(raw)==h256,"CORE_HASH")
def stage_a_from_pinned_runner(source_dir,lab,java):
 # Sole orchestration path, no CLI taking arbitrary raw logs as proof.
 phase("A_HOST_GUARD")
 need(os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization" and os.environ.get("GITHUB_RUN_ATTEMPT")=="1" and os.environ.get("TLC_RAIL318_ARMED")=="yes" and os.getuid()!=0,"HOSTED_GUARD")
 need(lab.is_absolute() and lab.resolve()==lab and lab.is_dir() and not list(lab.iterdir()),"LAB_SCOPE")
 p=source_dir/"tests/rail-station-native/run.py";j=p.with_name("RailStationNativeProof.java")
 need(sha(secure_read(p))==PROOF_RUNNER and sha(secure_read(j))==PROOF_JAVA,"SOURCE_PIN")
 spec=importlib.util.spec_from_file_location("exact_proof_317",p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 phase("A_PACK_CHECK")
 (lab/"home").mkdir();mod.pack_ok(mod.PACK)
 phase("A_PREFETCH");d,mods=mod.prefetch(lab,java);verify_core(mods)
 phase("A_COMPILE");proof=mod.build(lab,java,d)
 phase("A_CREATE_SOURCE");lib=mod.index(d/"libraries",900<<20)
 src,nonce,pins=mod.mk(lab,d,mods,proof)
 need(mod.index(src/"libraries",900<<20)==lib,"LIBRARY_COPY")
 phase("A_NATIVE");mod.run(src,nonce,java) # returns only after exact #317 strict parser and rc=0
 phase("A_POST_MOD_PINS");mod.verified(pins)
 phase("A_POST_LIBRARY_PINS");need(mod.index(src/"libraries",900<<20)==lib,"LIBRARY_CHANGED")
 phase("A_POST_ORIGINAL_DIGEST");mod.digest(src);mod.pack_ok(mod.PACK)
 phase("A_POST_PARSE");ident=parse_proof(secure_read(src/"proof-private.log",8<<20),0,False)
 phase("A_POST_PAYLOAD");payload=source_payload(src,nonce);full=manifest_hashes(collect_world(src/WORLD))
 phase("A_POST_REREAD");need(source_payload(src,nonce)==payload and manifest_hashes(collect_world(src/WORLD))==full,"SOURCE_CHANGED")
 return {"source":src,"nonce":nonce,"identity":ident,"payload":payload,"source_full_world":full,"library_index":lib,"source_mod_pins":{str(k):v for k,v in pins.items()},"installed":d,"core":mods}
def validate_host_jar(data):
 need(type(data) is bytes and len(data)<=2<<20,"HOST_JAR_SIZE")
 with zipfile.ZipFile(io.BytesIO(data)) as z:
  names=z.namelist();need(len(names)==len(set(names)) and z.testzip() is None,"HOST_JAR_CRC")
  need("META-INF/neoforge.mods.toml" in names and "fr/tlc/playlab/RailStationPlayerHost.class" in names and "fr/tlc/playlab/ResetWindow.class" in names,"HOST_JAR_CLASSES")
  for i in z.infolist():
   need(not i.flag_bits&1 and i.file_size<=1<<20 and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG),"HOST_JAR_FORMAT")
   n=i.filename;need(n=="META-INF/neoforge.mods.toml" or re.fullmatch(r"fr/tlc/playlab/(?:RailStationPlayerHost|ResetWindow)(?:\$[A-Za-z0-9_$]+)?\.class",n),"HOST_JAR_MEMBER")
  for n in names:
   if n.endswith('.class'):
    raw=z.read(n);need(len(raw)>=10 and raw[:4]==bytes.fromhex('cafebabe') and int.from_bytes(raw[6:8],'big')==65,'HOST_CLASS_FORMAT')
  raw_meta=z.read('META-INF/neoforge.mods.toml');need(sha(raw_meta)=='41a7fe45e5cb9a70e65833c30d6890696bbf64a5be23491d6b527c654e7eb16b','HOST_TOML_PIN')
  meta=raw_meta.decode("utf-8","strict")
  need('modId="tlc_rail_player_host"' in meta and 'modId="tlc_rail_station_native_proof"' not in meta,"HOST_JAR_ID")
 return sha(data)
def archive_bytes(files):
 out=io.BytesIO()
 with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for name,raw in sorted(files.items()):
   safe_name(name);i=zipfile.ZipInfo(name);i.create_system=3;i.external_attr=0o600<<16
   z.writestr(i,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
 return out.getvalue()
def verify_archive(blob,expected):
 with zipfile.ZipFile(io.BytesIO(blob)) as z:
  names=z.namelist();need(names==sorted(expected) and len(names)==len(set(names)) and len({n.casefold() for n in names})==len(names),"ZIP_MEMBERS")
  need(z.testzip() is None,"ZIP_CRC")
  total=0
  for i in z.infolist():
   safe_name(i.filename);need(not i.flag_bits&1 and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG),"ZIP_ENTRY")
   raw=expected[i.filename];total+=i.file_size
   need(total<=CAP+(8<<20) and i.file_size==len(raw) and z.read(i)==raw,"ZIP_CONTENT")
 return True
def refuse_smoke_pending(root):
 need(not any((root/n).exists() or (root/n).is_symlink() for n in (".rail-player-host-seal",".host-disabled",".hub-pending",".safety-pending",".reset-pending")),"SMOKE_PENDING")
 return True
def release_payload(stage,smoke_root,smoke_raw,smoke_rc,host_jar,run_id,host_source_sha):
 # To be called exclusively after actual hosted smoke process returns clean.
 # Parent orchestrator must pin exact approved source, runner and host SHA.
 nonce=stage["nonce"];ident=stage["identity"];payload=stage["payload"]
 need(parse_smoke(smoke_raw,smoke_rc,ident,False),"SMOKE_PROCESS")
 need(smoke_root.resolve()==smoke_root and smoke_root.name==WORLD+"-"+nonce and smoke_root!=stage["source"],"SMOKE_SCOPE")
 need(secure_read(smoke_root/".rail-player-host-smoke-seal",160)==f"TLC_RAIL_PLAYER_HOST_SMOKE_V1\n{nonce}\n{ident}\n".encode(),"SMOKE_SEAL")
 refuse_smoke_pending(smoke_root)
 # Normal host marker names/bytes pinned to reviewed #324 final source before
 # activation; current contract requires presence and independent host PASS.
 need(secure_read(smoke_root/".hub-ready",32)==b"HUB V1\n" and secure_read(smoke_root/".safety-ready",32)==b"SAFETY V1\n" and secure_read(smoke_root/".smoke-complete",80)==f"SMOKE {ident}\n".encode(),"SMOKE_JOURNAL")
 need(source_payload(stage["source"],nonce)==payload and manifest_hashes(collect_world(stage["source"]/WORLD))==stage["source_full_world"],"SOURCE_CHANGED")
 verify_source_mod_set(stage)
 need(re.fullmatch(r"\d{1,14}",run_id) and host_source_sha=="5ab4ed74cb7fbc18579ffc4b6010518c317eb276e2947b8670d12ea2c22101a3","RELEASE_PROVENANCE")
 host_hash=validate_host_jar(host_jar)
 # Crucial: use untouched Stage A bytes, never copy mutated smoke world,
 # smoke seal, ready journals, logs, prefetched library JARs or identity.
 files={**payload,"tlc-rail-player-host.jar":host_jar}
 manifest={"schema":1,"kind":"rail290-prequalification-candidate","source_run":run_id,
    "historical_native_proof":"51307288555","proof_runner_sha256":PROOF_RUNNER,"proof_java_sha256":PROOF_JAVA,
    "host_source_sha256":host_source_sha,"host_jar_sha256":host_hash,
    "nonce":nonce,"cart_uuid":ident,"source_payload":manifest_hashes(payload),
    "members":manifest_hashes(files),"smoke":"closed_no_player_clone_pass",
    "player_qualification":"unverified","runtime_modrinth_reference_only":True,
    "runtime":{"minecraft":"1.21.1","neoforge":"21.1.268","java":21,
       "installer_url":"https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar",
       "installer_sha256":"6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff",
       "client_core_mrpack_sha256":"bb131536dd0024e3bed59836cab048b29adf9150ece062279c9b8d2209fb539e",
       "libraries_sha256":stage["library_index"],"core_artifacts":{k:{"bytes":v[0],"sha1":v[1],"sha512":v[2],"sha256":v[3]} for k,v in CORE.items()}}}
 files["RAIL-PROVENANCE.json"]=canon(manifest)
 blob=archive_bytes(files);need(blob==archive_bytes(files));verify_archive(blob,files)
 return blob,manifest

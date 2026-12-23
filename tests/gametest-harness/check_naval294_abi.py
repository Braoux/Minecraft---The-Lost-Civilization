#!/usr/bin/env python3
"""Naval294 (assembly/settled pose only): exact published JAR bytes + javap ABI.
No class loading, game launch, download, private reflection, or fallback.
"""
import hashlib,io,json,os,re,subprocess,sys,tempfile,zipfile,shutil
from pathlib import Path
# (size, SHA-1, SHA-512, SHA-256), exact published profile independently pinned.
PIN={
"create-1.21.1-6.0.10.jar":(19123767,"0e97e49837bed766e6f28a4c95b04885d6acc353","11cc8fc049d2f67f6548c7abfada6b82a3adb5c7ca410a742de04bbca76e03862c518721b88d806f6e6d768a4d68531fdb903a85859b25d1484d550cc7bafd4b","ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a"),
"sable-neoforge-1.21.1-2.0.6.jar":(12986135,"cf46f7e8c1511f170abcdbee739944f0540549bf","76d293ce751a01cb9c095a3659b0a41e03e005480bc9d76dfdc73ec7c2eabf7923740c7b077921d42616673c496cd5143569f2085ddcebe174fd91d81e2a04b8","9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2"),
"create-aeronautics-bundled-1.21.1-1.3.3.jar":(33133981,"fc2757dad6ac888fc7624865d8ad2d2e02fad8f3","e28026fd6447b997f2c9b81c1d939094cf26c5c8572c6194b65282106f17257729efaecec670d0f2c84c6d7b2160102b08abb4e5822cf0fc01a4f4c74e5640a8","f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f"),
"create_submarine-3.2.0.jar":(8108420,"19f86e4bfa8f4df16bdb7c54d6b033255600b507","8204e67f7df63433eab0094390aa7ca4826811e39c06be98d9b027f2e69ff081116a7c84d226b13cbba84cbdb6488bb2e72f8f17499fa7cfa1ddac981c310e2f","49d636ba12047ccdf7f1ddd06e28ca86ad9650fe3ebb414ad39657f663b76a87")}
# Same publicly documented method signatures used by exact #320 source.
CHECKS={
"dev.ryanhcode.sable.api.sublevel.SubLevelContainer":(
 r"public static dev\.ryanhcode\.sable\.api\.sublevel\.ServerSubLevelContainer getContainer\(net\.minecraft\.server\.level\.ServerLevel\);",
 r"public java\.util\.BitSet getOccupancy\(\);",r"public java\.util\.List(?:<.*>)? getAllSubLevels\(\);"),
"dev.ryanhcode.sable.api.sublevel.ServerSubLevelContainer":(
 r"public java\.util\.List<dev\.ryanhcode\.sable\.sublevel\.ServerSubLevel> getAllSubLevels\(\);",
 r"public net\.minecraft\.server\.level\.ServerLevel getLevel\(\);"),
"dev.ryanhcode.sable.api.SubLevelAssemblyHelper":(
 r"public static .*ServerSubLevel assembleBlocks\(net\.minecraft\.server\.level\.ServerLevel, net\.minecraft\.core\.BlockPos, java\.lang\.Iterable<.*BlockPos>, .*BoundingBox3ic\);",),
"dev.ryanhcode.sable.companion.math.BoundingBox3i":(
 r"public dev\.ryanhcode\.sable\.companion\.math\.BoundingBox3i\(int, int, int, int, int, int\);",),
"dev.ryanhcode.sable.sublevel.SubLevel":(
 r"public (?:final )?boolean isRemoved\(\);",r"public (?:final )?dev\.ryanhcode\.sable\.companion\.math\.Pose3d logicalPose\(\);",
 r"public .* getPlot\(\);",r"public .* getLevel\(\);",r"public java\.util\.UUID getUniqueId\(\);"),
"dev.ryanhcode.sable.companion.math.Pose3d":(r"public (?:final )?org\.joml\.Vector3d position\(\);",),
"dev.ryanhcode.sable.sublevel.plot.LevelPlot":(r"public .* getCenterBlock\(\);",),
"com.maxenonyme.highseas.block.BoatEngineBlock":(
 r"public static final net\.minecraft\.world\.level\.block\.state\.properties\.DirectionProperty FACING;",
 r"public static final net\.minecraft\.world\.level\.block\.state\.properties\.BooleanProperty POWERED;"),
"com.maxenonyme.highseas.block.entity.BoatEngineBlockEntity":(
 r"public net\.minecraft\.world\.SimpleContainer getFuelSlot\(\);",
 r"public boolean hasDriver\(\);",r"public boolean hasFuel\(\);",
 r"public float getThrottle\(\);",r"public float getSteer\(\);"),
}
MAX_JAR=80<<20
def need(v,reason='ABI_GUARD'):
 if not v:raise ValueError(reason)
def pinned(path,name):
 size,s1,s512,s256=PIN[name]
 need(path.is_file() and not path.is_symlink() and path.stat().st_size==size,'ARTIFACT_SIZE')
 raw=path.read_bytes()
 need(len(raw)==size and hashlib.sha1(raw).hexdigest()==s1 and hashlib.sha512(raw).hexdigest()==s512 and hashlib.sha256(raw).hexdigest()==s256,'ARTIFACT_HASH')
 return raw
def validate_profile(core,optional):
 # Public exact immutable profile JSON independently pinned; check again
 # caller's artifact metadata, not URLs taken from dynamic untrusted input.
 need(hashlib.sha256(core.read_bytes()).hexdigest()=="83038ec01b92dce0f2504f4563b18e4a4845063b7d9505627d150d9cdb31b80e")
 need(hashlib.sha256(optional.read_bytes()).hexdigest()=="6d6ca6b2c6c89ad9705c085d0317f025ddb9c5a880734ae654fb73368017720d")
 c=json.loads(core.read_bytes());o=json.loads(optional.read_bytes())
 need(c['dependencies']=={'minecraft':'1.21.1','neoforge':'21.1.268'})
 items=[*c['files'],o['deep-seas']];need(len(items)==4)
 seen=set()
 for f in items:
  name=f['path'].split('/')[-1];need(name in PIN and name not in seen and f['path']=="mods/"+name and f["env"]=={"client":"required","server":"required"})
  seen.add(name);size,s1,s512,_=PIN[name]
  need(f['fileSize']==size and f['hashes']['sha1']==s1 and f['hashes']['sha512']==s512)
 need(seen==set(PIN))
def collect(data,directory,staged,total,seen,depth=0):
 total[0]+=len(data)
 need(depth<=3 and len(staged)<40 and len(data)<=MAX_JAR and total[0]<=512<<20)
 digest=hashlib.sha256(data).hexdigest()
 if digest in seen:return # only identical nested artifact bytes; no class-level fallback
 seen.add(digest)
 path=directory/f"{len(staged):02d}.jar"
 with path.open('xb') as f:f.write(data)
 staged.append(path)
 with zipfile.ZipFile(io.BytesIO(data)) as archive:
  names=archive.namelist();need(len(names)<=50000)
  manifest="META-INF/jarjar/metadata.json"
  if manifest not in names:return
  need(names.count(manifest)==1 and archive.getinfo(manifest).file_size<=64<<10)
  nested=set()
  for entry in json.loads(archive.read(manifest))["jars"]:
   name=entry["path"]
   need(re.fullmatch(r"META-INF/jarjar/[\w.+-]+\.jar",name,re.ASCII) and name not in nested)
   nested.add(name);need(names.count(name)==1 and archive.getinfo(name).file_size<=MAX_JAR)
   collect(archive.read(name),directory,staged,total,seen,depth+1)
def abi(source,java):
 need(source.is_dir() and not source.is_symlink() and {p.name for p in source.iterdir()}==set(PIN),'SOURCE_SET')
 with tempfile.TemporaryDirectory(prefix="tlc-naval294-abi-") as work:
  staged=[];total=[0];seen=set()
  for name in PIN:collect(pinned(source/name,name),Path(work),staged,total,seen)
  for cls,patterns in CHECKS.items():
   member=cls.replace(".","/")+".class";hits=[]
   for f in staged:
    with zipfile.ZipFile(f) as z:
     hits.extend([f]*z.namelist().count(member))
   need(len(hits)==1,'CLASS_UNIQUENESS')
   out=subprocess.run([str(java/'bin/javap'),'-public','-classpath',os.pathsep.join(map(str,staged)),cls],
      check=True,capture_output=True,text=True,timeout=20).stdout
   for pattern in patterns:
    need(sum(bool(re.fullmatch(pattern,line.strip())) for line in out.splitlines())==1,'EXPECTED_METHOD_ABSENT')
 print(f"TLC_NAVAL294_ABI_OK classes={len(CHECKS)} noarg_input=1")
def stage(source,game):
 # Exclusively create fresh mod directory and files, no prior saves, no other mods.
 need(source.is_dir() and not source.is_symlink() and {p.name for p in source.iterdir()}==set(PIN),'SOURCE_SET')
 need(not game.exists(),'GAME_DIR_EXISTS')
 game.mkdir();mods=game/'mods';mods.mkdir()
 for name in PIN:
  data=pinned(source/name,name)
  with (mods/name).open('xb') as f:f.write(data)
  pinned(mods/name,name)
 need({x.name for x in mods.iterdir()}==set(PIN),'STAGED_SET')
 print('TLC_NAVAL294_EXACT_4_MODS_STAGED')
if __name__=="__main__":
 try:
  need(len(sys.argv)==6)
  mode,source,other,core,opt=sys.argv[1:]
  validate_profile(Path(core),Path(opt))
  if mode=='abi':abi(Path(source),Path(other))
  elif mode=='stage':stage(Path(source),Path(other))
  elif mode=='verify-stage':
   mods=Path(other)/'mods';need(mods.is_dir() and not mods.is_symlink() and {x.name for x in mods.iterdir()}==set(PIN),'STAGED_SET')
   for name in PIN:pinned(mods/name,name)
   print('TLC_NAVAL294_EXACT_4_MODS_REVERIFIED')
  else:need(False)
 except Exception as e:
  allowed={"ARTIFACT_SIZE","ARTIFACT_HASH","SOURCE_SET","CLASS_UNIQUENESS","EXPECTED_METHOD_ABSENT","GAME_DIR_EXISTS","STAGED_SET"}
  reason=str(e) if isinstance(e,ValueError) and str(e) in allowed else "GUARD_OR_OTHER"
  print("TLC_NAVAL294_ABI_OR_STAGE_REFUSED reason="+reason,file=sys.stderr);raise SystemExit(2)

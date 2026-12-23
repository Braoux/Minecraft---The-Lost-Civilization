#!/usr/bin/env python3
"""Ground289: inspect verified Core classfiles via javap only. No class loading/runtime."""
import hashlib,io,json,os,re,stat,subprocess,sys,tempfile,zipfile
from pathlib import Path
CHECKS = {
    "dev.ryanhcode.sable.api.sublevel.SubLevelContainer": (
        r"public static dev\.ryanhcode\.sable\.api\.sublevel\.ServerSubLevelContainer getContainer\(net\.minecraft\.server\.level\.ServerLevel\);",
        r"public java\.util\.BitSet getOccupancy\(\);",
        r"public java\.util\.List(?:<.*>)? getAllSubLevels\(\);",
    ),
    "dev.ryanhcode.sable.api.sublevel.ServerSubLevelContainer": (
        r"public java\.util\.List<dev\.ryanhcode\.sable\.sublevel\.ServerSubLevel> getAllSubLevels\(\);",
        r"public net\.minecraft\.server\.level\.ServerLevel getLevel\(\);",
    ),
    "dev.ryanhcode.sable.api.SubLevelAssemblyHelper": (
        r"public static .*ServerSubLevel assembleBlocks\(net\.minecraft\.server\.level\.ServerLevel, net\.minecraft\.core\.BlockPos, java\.lang\.Iterable<.*BlockPos>, .*BoundingBox3ic\);",
    ),
    "dev.ryanhcode.sable.companion.math.BoundingBox3i": (
        r"public dev\.ryanhcode\.sable\.companion\.math\.BoundingBox3i\(int, int, int, int, int, int\);",
    ),
    "dev.ryanhcode.sable.sublevel.SubLevel": (
        r"public (?:final )?boolean isRemoved\(\);",
        r"public (?:final )?dev\.ryanhcode\.sable\.companion\.math\.Pose3d logicalPose\(\);", r"public .* getPlot\(\);",
        r"public .* getLevel\(\);", r"public java\.util\.UUID getUniqueId\(\);",
    ),
    "dev.ryanhcode.sable.companion.math.Pose3d": (r"public (?:final )?org\.joml\.Vector3d position\(\);",),
    "dev.ryanhcode.sable.sublevel.plot.LevelPlot": (r"public .* getCenterBlock\(\);",),
    "dev.simulated_team.simulated.content.blocks.portable_engine.PortableEngineBlockEntity": (
        r"public int getCurrentBurnTime\(\);", r"public float getGeneratedSpeed\(\);",
    ),
    "dev.ryanhcode.offroad.content.blocks.wheel_mount.WheelMountBlockEntity": (
        r"public net\.minecraft\.world\.item\.ItemStack getHeldItem\(\);",
        r"public .*SingleSlotContainer getInventory\(\);", r"public void onStackChanged\(\);",
        r"public double getLerpedExtension\(float\);",
    ),
    "dev.simulated_team.simulated.multiloader.inventory.SingleSlotContainer": (
        r"public .*ContainerSlot slot;",
    ),
    "dev.simulated_team.simulated.multiloader.inventory.ContainerSlot": (
        r"public void setStack\(net\.minecraft\.world\.item\.ItemStack\);",
    ),
    "dev.ryanhcode.offroad.index.OffroadDataComponents": (r"public .* TIRE;",),
    "com.simibubi.create.content.kinetics.base.KineticBlockEntity": (r"public float getSpeed\(\);",),
}

PIN={
 "create-1.21.1-6.0.10.jar":"ef87fe5709f1ba1f5b8bb20a2925b5afb4669e178fd6d8bf10c167759eefe37a",
 "sable-neoforge-1.21.1-2.0.6.jar":"9c199157843bf953a47dff625fc5bb41c01a90538d35ad18e6996bbcb8a617c2",
 "create-aeronautics-bundled-1.21.1-1.3.3.jar":"f430c52eedc1a20f7458c9f5b07cc212fe90869bd302c69c6dedf7b75a2a5c9f",
}
MAX_JAR=80<<20
def need(v):
 if not v:raise ValueError("ground289 ABI guard refused")
def collect(data, directory, staged, total, depth=0):
 total[0]+=len(data)
 need(depth<=3 and len(staged)<32 and len(data)<=MAX_JAR and total[0]<=384<<20)
 path=directory/f"{len(staged):02d}.jar"
 with path.open('xb') as f:f.write(data)
 staged.append(path)
 with zipfile.ZipFile(io.BytesIO(data)) as archive:
  names=archive.namelist();need(len(names)<=50000)
  manifest="META-INF/jarjar/metadata.json"
  if manifest not in names:return
  need(names.count(manifest)==1 and archive.getinfo(manifest).file_size<=64<<10)
  seen=set()
  for entry in json.loads(archive.read(manifest))["jars"]:
   name=entry["path"]
   need(re.fullmatch(r"META-INF/jarjar/[\w.+-]+\.jar",name,re.ASCII) and name not in seen)
   seen.add(name);need(names.count(name)==1 and archive.getinfo(name).file_size<=MAX_JAR)
   collect(archive.read(name),directory,staged,total,depth+1)
def main(source,java):
 need(source.is_dir() and not source.is_symlink() and {p.name for p in source.iterdir()}==set(PIN))
 with tempfile.TemporaryDirectory(prefix="tlc-ground289-abi-") as work:
  staged=[];total=[0]
  for name,pin in PIN.items():
   f=source/name
   need(f.is_file() and not f.is_symlink() and f.stat().st_size<=64<<20)
   raw=f.read_bytes();need(hashlib.sha256(raw).hexdigest()==pin)
   collect(raw,Path(work),staged,total)
  for cls,patterns in CHECKS.items():
   member=cls.replace(".","/")+".class"
   hits=0
   for f in staged:
    with zipfile.ZipFile(f) as z:hits+=z.namelist().count(member)
   need(hits==1)
   result=subprocess.run([str(java/'bin/javap'),'-public','-classpath',os.pathsep.join(map(str,staged)),cls],
      check=True,capture_output=True,text=True,timeout=20).stdout
   for pattern in patterns:
    need(sum(bool(re.fullmatch(pattern,line.strip())) for line in result.splitlines())==1)
 print(f"TLC_GROUND289_ABI_OK classes={len(CHECKS)} includes_extension=1")
if __name__=="__main__":
 try:
  need(len(sys.argv)==3);main(Path(sys.argv[1]),Path(sys.argv[2]))
 except Exception:
  print("TLC_GROUND289_ABI_REFUSED",file=sys.stderr);raise SystemExit(2)

#!/usr/bin/env python3
"""Naval world gate synthetic format/path/clone tests; no game."""
import copy,gzip,hashlib,struct,tempfile
from pathlib import Path
import naval_world_gate as g
NBT=gzip.compress(b"\x0a\x00\x00\x00",mtime=0)
NOTICE=(b"synthetic loader notice\n"*30)[:469].ljust(469,b" ")
def page(sector,stale=False):
 raw=bytearray(4096+sector);start=4096//sector
 struct.pack_into(">I",raw,0,(start<<8)|1)
 struct.pack_into(">I",raw,4096,len(NBT)+1);raw[4100]=0;raw[4101:4101+len(NBT)]=NBT
 if stale:raw[-1]=1
 return bytes(raw)
def pure():
 n=0
 def yes(v):
  nonlocal n;assert v;n+=1
 def no(f):
  nonlocal n
  try:f()
  except g.Refused:n+=1
  else:raise AssertionError("guard accepted")
 yes(g.verify_member("session.lock",g.LOCK_BYTES)==("lock",0,None))
 no(lambda:g.verify_member("session.lock",b"123"))
 yes(g.verify_member("level.dat",NBT)==("nbt",0,None))
 no(lambda:g.verify_member("level.dat",NBT+b"tail"))
 no(lambda:g.verify_member("level.dat",gzip.compress(b"not nbt")))
 yes(g.verify_member("data/sable_sub_level_occupancy.dat",NBT)[0]=="nbt")
 yes(g.verify_member("DIM-1/data/sable_sub_level_force_load_tickets.dat",NBT)[0]=="nbt")
 yes(g.verify_member("data/create_submarine_breaches.dat",NBT)[0]=="nbt")
 yes(g.verify_member("data/plant_physics_registry.dat",NBT)[0]=="nbt")
 for name in ("data/unknown.dat","data/command_storage_any.dat","data/usercache.json","Playerdata","playerdata","playerdata/x.dat","DIM1/playerdata/x.dat","PlayerData/x.dat","logs/x.txt","datapacks/private.zip","dimensions/unknown/moon/region/r.0.0.mca","Region/r.0.0.mca","region/r.00.0.mca","region/r.-0.0.mca","region/r.99999.0.mca","sublevels/r.1.0.slvlr","sublevels/r.0.0.000.slvls","sublevels/r.0.0.1024.slvls","sublevels/r.0.0.0.s/0.slvl","serverconfig/unknown.toml","world/readme.txt","../level.dat","region/CON.mca"):
  no(lambda:g.family(name))
 yes(g.allowed_dir("playerdata"));yes(g.allowed_dir("DIM1/sublevels"));yes(g.allowed_dir("sublevels/r.0.0.0.s"))
 no(lambda:g.allowed_dir("Playerdata"))
 yes(not g.allowed_dir("unexpected"));no(lambda:g.allowed_dir("dimensions"))
 for fam,sector,name in (("slvlr",128,"sublevels/r.0.0.slvlr"),("slvls",4096,"sublevels/r.0.0.0.slvls")):
  valid=page(sector);yes(g.verify_member(name,valid)==(fam,1,None))
  yes(g.verify_member(name,page(sector,True))==(fam,1,"WORLD_SABLE_STALE_PRIVATE_ONLY"))
  yes(g.verify_member(name,bytes(4096))==(fam,0,None))
  no(lambda:g.verify_member(name,valid[:-1]))
  mutations=[]
  x=bytearray(valid);x[4100]=16;mutations.append(x)
  x=bytearray(valid);struct.pack_into(">I",x,4,struct.unpack_from(">I",x,0)[0]);mutations.append(x)
  x=bytearray(valid);struct.pack_into(">I",x,0,1);mutations.append(x)
  x=bytearray(valid);struct.pack_into(">I",x,4096,sector);mutations.append(x)
  x=bytearray(valid);x[4101]=0;mutations.append(x)
  for x in mutations:no(lambda:g.verify_member(name,bytes(x)))
 raw=bytearray(12288);struct.pack_into(">I",raw,0,(2<<8)|1);struct.pack_into(">I",raw,8192,len(NBT)+1);raw[8196]=1;raw[8197:8197+len(NBT)]=NBT
 yes(g.verify_member("region/r.-1.0.mca",bytes(raw))[0]=="mca")
 yes(g.verify_member("DIM1/entities/r.0.0.mca",bytes(8192))[0]=="mca")
 raw[8196]=129;no(lambda:g.verify_member("region/r.-1.0.mca",bytes(raw)))
 for name in ("entities/r.0.0.mca","poi/r.-1.0.mca","DIM1/entities/r.0.0.mca","DIM-1/poi/r.0.-1.mca"):
  yes(g.verify_member(name,b"")==("mca",0,None))
  for bad in (b"x",bytes(4096),bytes(8191),bytes(8193)):
   no(lambda:g.verify_member(name,bad))
 for name in ("region/r.0.0.mca","DIM1/region/r.0.0.mca","entities/r.00.0.mca","Entities/r.0.0.mca"):
  no(lambda:g.verify_member(name,b""))
 for name in g.PRIVATE_TOML:
  yes(g.verify_member(name,b'[physics]\nvalue=1\nids=["minecraft:water"]\n')[2]=="WORLD_CONFIG_PRIVATE_ONLY")
  for bad in (b'token="foo"',b'password="x"',b'api_key="abc"',b'foo="secret_token"',b'X=1\nx=2',b'invalid',b'v=inf'):
   no(lambda:g.verify_member(name,bad))
 real=g.NOTICE_HASH
 no(lambda:g.verify_member(g.NOTICE,NOTICE)) # real exact pin refuses synthetic bytes
 try:
  g.NOTICE_HASH=hashlib.sha256(NOTICE).hexdigest()
  yes(g.verify_member(g.NOTICE,NOTICE)==("notice",0,None))
  no(lambda:g.verify_member(g.NOTICE,NOTICE[:-1]+b"x"))
  no(lambda:g.verify_member(g.NOTICE,b'x'*469))
 finally:g.NOTICE_HASH=real
 lock={"bytes":3,"sha256":g.sha(g.LOCK_BYTES)}
 snap={"files":{"level.dat":{"bytes":len(NBT),"sha256":g.sha(NBT)},g.LOCK:lock},"dirs":["playerdata"],"export_hold":[]}
 yes(g.without_lock(snap)["files"]==g.export_index(snap))
 yes(g.LOCK in snap["files"] and g.LOCK not in g.export_index(snap))
 no(lambda:g.export_index(snap|{"export_hold":["WORLD_CONFIG_PRIVATE_ONLY"]}))
 no(lambda:g.export_index(snap|{"export_hold":["WORLD_SABLE_STALE_PRIVATE_ONLY"]}))
 no(lambda:g.without_lock(snap|{"files":{}}))
 print(f"Naval world pure format/path cases={n} passed")
 return n
def filesystem():
 real=g.NOTICE_HASH
 try:
  g.NOTICE_HASH=hashlib.sha256(NOTICE).hexdigest()
  filesystem_mock_notice()
 finally:g.NOTICE_HASH=real
def filesystem_mock_notice():
 # Only CI temporary synthetic files; never use a real world or write into
 # a source snapshot. This function is not run in read-only source review.
 with tempfile.TemporaryDirectory(prefix="tlc-naval-world-gate-") as tmp:
  root=Path(tmp).resolve();src=root/"seed";src.mkdir();(src/"data").mkdir();(src/"sublevels").mkdir();(src/"playerdata").mkdir()
  (src/"sublevels/r.0.0.0.s").mkdir();(src/"serverconfig").mkdir();(src/g.NOTICE).write_bytes(NOTICE)
  (src/"level.dat").write_bytes(NBT);(src/"data/sable_sub_level_occupancy.dat").write_bytes(NBT)
  (src/"sublevels/r.0.0.slvlr").write_bytes(page(128));(src/"sublevels/r.0.0.0.slvls").write_bytes(page(4096));(src/g.LOCK).write_bytes(g.LOCK_BYTES)
  (src/"entities").mkdir();(src/"poi").mkdir()
  (src/"entities/r.0.0.mca").write_bytes(b"");(src/"poi/r.-1.0.mca").write_bytes(b"")
  before=g.snapshot(src,True);cold=root/"cold"
  assert g.clone_without_lock(src,cold,before)
  assert (src/g.LOCK).read_bytes()==g.LOCK_BYTES and not (cold/g.LOCK).exists()
  assert g.snapshot(src,True)==before and g.snapshot(cold,False)==g.without_lock(before)
  for name in ("entities/r.0.0.mca","poi/r.-1.0.mca"):
   assert before["files"][name]=={"bytes":0,"sha256":g.sha(b"")} and (cold/name).read_bytes()==b"" and g.export_index(before)[name]==before["files"][name]
  assert "playerdata" in before["dirs"] and not any(x.startswith("playerdata/") for x in g.export_index(before))
  def reject(add,remove):
   add()
   try:
    try:g.snapshot(cold,False)
    except g.Refused:pass
    else:raise AssertionError("bad clone accepted")
   finally:remove()
  bad=cold/"playerdata/x.dat";reject(lambda:bad.write_bytes(NBT),lambda:bad.unlink())
  bad=cold/"Playerdata";reject(lambda:bad.mkdir(),lambda:bad.rmdir())
  bad=cold/"unknown";reject(lambda:bad.write_bytes(b"x"),lambda:bad.unlink())
  bad=cold/"region";reject(lambda:bad.symlink_to(src, target_is_directory=True),lambda:bad.unlink())
  bad=cold/"sublevels/r.0.0.0.s/0.slvl";reject(lambda:bad.write_bytes(NBT),lambda:bad.unlink())
  bad=cold/"sublevels/r.0.0.1.s";reject(lambda:bad.mkdir(),lambda:bad.rmdir())
  bad=cold/g.LOCK;reject(lambda:bad.write_bytes(g.LOCK_BYTES),lambda:bad.unlink())
  bad=cold/"entities/r.0.1.mca";bad.write_bytes(bytes(4096))
  try:
   try:g.snapshot(cold,False)
   except g.Refused as exc:
    assert str(exc)=="WORLD_MCA_LENGTH" and exc.mca_length==("entities",4096,g.sha(bytes(4096)),g.sha(b"entities/r.0.1.mca"))
   else:raise AssertionError("truncated MCA accepted")
  finally:bad.unlink()
  assert g.snapshot(src,True)==before
 print("Naval world filesystem clone cases=8 negative plus source retention and exact zero MCA passed")
if __name__=="__main__":pure();filesystem()

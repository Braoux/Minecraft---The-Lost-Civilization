#!/usr/bin/env python3
"""Crew120 bounded read-only offline identity witness for exact synthetic seed.
Not semantic proof of a player's controls or motion."""
import json,math,struct,zlib,hashlib,tarfile
from pathlib import Path
import train_world_gate as w
ARCHIVE_SHA="dcce947f50e1f306480e0301af0b91ed310d0e7d9355b11a729d4df9ad452572"
ARCHIVE_BYTES=286777
RECEIPT_SHA="3471ac1dd74fca2b928a6cb8db7f67fd08be834115c92421967002a9a319ef3a"
MAX_NBT=8<<20
class Refused(ValueError):pass
def need(v,reason):
 if not v:raise Refused(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def nbt(raw):
 need(type(raw) is bytes and 0<len(raw)<=1<<20,"NBT_SIZE")
 try:
  d=zlib.decompressobj(31);plain=d.decompress(raw,MAX_NBT+1)
 except zlib.error:raise Refused("NBT_GZIP") from None
 need(d.eof and not d.unused_data and not d.unconsumed_tail and len(plain)<=MAX_NBT,"NBT_GZIP")
 off=0;nodes=0
 def read(n):
  nonlocal off
  need(type(n) is int and n>=0 and off+n<=len(plain),"NBT_TRUNCATED")
  b=plain[off:off+n];off+=n;return b
 def integer(n,signed=True):return int.from_bytes(read(n),"big",signed=signed)
 def text():
  try:return read(integer(2,False)).decode("utf8","strict")
  except UnicodeError:raise Refused("NBT_UTF8") from None
 def value(tag,depth):
  nonlocal nodes
  nodes+=1;need(nodes<=100000 and depth<=64 and 1<=tag<=12,"NBT_BOUND")
  if 1<=tag<=4:return (tag,integer(1<<(tag-1)))
  if tag in (5,6):
   q=struct.unpack(">f" if tag==5 else ">d",read(4 if tag==5 else 8))[0];need(math.isfinite(q),"NBT_FLOAT")
   return (tag,q)
  if tag==8:return (tag,text())
  if tag in (7,11,12):
   count=integer(4);need(0<=count<=MAX_NBT,"NBT_ARRAY")
   if tag==7:return (tag,read(count).hex())
   need(count<=(MAX_NBT//4),"NBT_ARRAY")
   return (tag,tuple(integer(4 if tag==11 else 8) for _ in range(count)))
  if tag==9:
   kind=integer(1,False);count=integer(4);need(0<=count<=100000 and (1<=kind<=12 or kind==0 and count==0),"NBT_LIST")
   return (tag,(kind,tuple(value(kind,depth+1) for _ in range(count))))
  if tag==10:
   out={}
   while (kind:=integer(1,False))!=0:
    name=text();need(name not in out,"NBT_DUPLICATE")
    out[name]=value(kind,depth+1)
   return (tag,out)
  raise Refused("NBT_TYPE")
 need(integer(1,False)==10 and text()=="","NBT_ROOT");root=value(10,0)
 need(off==len(plain),"NBT_TRAILING");return root[1]
def field(compound,key,tag):
 need(type(compound) is dict and key in compound and compound[key][0]==tag,"NBT_FIELD")
 return compound[key][1]
def list_of(compound,key,kind,count):
 et,items=field(compound,key,9);need(et==kind and len(items)==count,"NBT_LIST_COUNT")
 return [x[1] for x in items]
def identifier(compound,key):
 v=field(compound,key,11);need(len(v)==4 and any(v),"NBT_UUID");return v
def inspect_train(raw):
 top=nbt(raw);data=field(top,"data",10)
 graph=list_of(data,"RailGraphs",10,1)[0];train=list_of(data,"Trains",10,1)[0]
 gid=identifier(graph,"Id");tid=identifier(train,"Id");sid=identifier(train,"Station")
 need(identifier(train,"Graph")==gid and field(train,"DoubleEnded",1)==1 and field(train,"Derailed",1)==0,"TRAIN_GRAPH")
 need(field(train,"Speed",6)==0.0 and field(train,"TargetSpeed",6)==0.0 and field(train,"Fuel",3)==0,"TRAIN_PARKED")
 points=field(graph,"Points",10);stations=list_of(points,"create:station",10,3)
 station_ids=[identifier(x,"Id") for x in stations]
 need(len(set(station_ids))==3 and sid in station_ids,"TRAIN_STATIONS")
 carriage=list_of(train,"Carriages",10,1)[0]
 need(bool(field(carriage,"FirstBogey",10)) and bool(field(carriage,"SecondBogey",10)) and not field(carriage,"Passengers",10),"TRAIN_BOGEYS")
 e=field(carriage,"Entity",10)
 need(field(e,"id",8)=="create:carriage_contraption" and identifier(e,"TrainId")==tid,"TRAIN_ENTITY")
 contr=field(e,"Contraption",10)
 need(field(contr,"FrontControls",1)==field(contr,"BackControls",1)==1,"TRAIN_CONTROLS")
 seats=list_of(contr,"Seats",10,4)
 blocks=field(contr,"Blocks",10);entries=list_of(blocks,"BlockList",10,25);palette=list_of(blocks,"Palette",10,9)
 need({field(p,"Name",8) for p in palette}=={"create:small_bogey","create:controls","create:red_seat","create:blue_seat","create:yellow_seat","create:green_seat","minecraft:barrel","minecraft:spruce_planks"},"TRAIN_BLOCKS")
 # Exact stable authored blocks/seats/graph/station identities; never print them.
 geometry=sha(json.dumps({"blocks":blocks,"seats":seats},sort_keys=True,separators=(",",":")).encode())
 # Create 6.0.10 Carriage.DimensionalCarriageEntity serializes actual mounted
 # storage in EntityPositioning.items, verified against the exact exported seed.
 positioning=list_of(carriage,"EntityPositioning",10,1)[0]
 need("fluids" not in positioning,"TRAIN_UNEXPECTED_FLUID")
 stocks=list_of(positioning,"items",10,2);by_pos={}
 for entry in stocks:
  need(set(entry)=={"pos","storage"},"TRAIN_STORAGE_ENTRY")
  pos=field(entry,"pos",11);need(pos not in by_pos,"TRAIN_STORAGE_DUPLICATE")
  storage=field(entry,"storage",10);need(set(storage)=={"type","value"} and field(storage,"type",8)=="create:simple","TRAIN_STORAGE_TYPE")
  value=field(storage,"value",10);need(set(value)=={"size","items"} and field(value,"size",3)==27,"TRAIN_STORAGE_SIZE")
  by_pos[pos]=field(value,"items",10)
 need(by_pos=={(0,2,-1):{},(0,2,1):{"0":(10,{"count":(3,3),"id":(8,"minecraft:iron_ingot")})}},"TRAIN_MOUNTED_STOCK")
 return {"train":tid,"graph":gid,"parked_station":sid,"stations":sorted(station_ids),"geometry_sha256":geometry,"fuel":0,"cargo":3,"mounted_storages":2}
def inspect_level(raw):
 level=field(nbt(raw),"Data",10);packs=field(level,"DataPacks",10)
 enabled=list_of(packs,"Enabled",8,3)
 need(set(enabled)=={"create:dynamic_data","vanilla","mod_data"},"LEVEL_PACKS")
 rules=field(level,"GameRules",10);need(field(rules,"doMobSpawning",8)=="false","LEVEL_RULE")
 need([field(level,k,3) for k in ("SpawnX","SpawnY","SpawnZ")]==[0,-60,7],"LEVEL_SPAWN")
 need(field(field(level,"WorldGenSettings",10),"seed",4)==2902026,"LEVEL_SEED")
 return True
def archive_members(path,receipt):
 need(path.resolve()==path and path.is_file() and not path.is_symlink() and path.stat().st_nlink==1 and path.stat().st_size==ARCHIVE_BYTES,"ARCHIVE_PATH")
 raw=path.read_bytes();need(sha(raw)==ARCHIVE_SHA,"ARCHIVE_PIN")
 need(type(receipt) is bytes and len(receipt)<=1024 and sha(receipt)==RECEIPT_SHA,"RECEIPT_PIN")
 d=json.loads(receipt);need(d["archive_sha256"]==ARCHIVE_SHA and d["world_files"]==32 and d["same_uuid"] is True and d["players"]==0 and d["playable"] is False and d["four_actor_proof"] is False and d["probe_consumed_fuel"] is True and d["probe_cargo_transferred"] is True and d["source_unchanged"] is True and d["cold_unchanged"] is True,"RECEIPT")
 files={};fold=set();total=0
 with tarfile.open(path,"r:gz") as tar:
  for m in tar:
   need(m.isreg() and m.name.casefold() not in fold and 0<=m.size<=w.MAX_FILE and len(files)<d["world_files"],"ARCHIVE_MEMBER")
   fold.add(m.name.casefold());need(w.family(m.name)!="lock","ARCHIVE_LOCK")
   with tar.extractfile(m) as f:b=f.read(w.MAX_FILE+1)
   need(len(b)==m.size,"ARCHIVE_BYTES")
   fam,active,hold=w.verify_member(m.name,b)
   need(fam not in ("lock","private_toml") and active==0 and hold is None,"ARCHIVE_SCOPE")
   total+=len(b);need(total<=w.CAP,"ARCHIVE_CAP");files[m.name]=b
 need(len(files)==d["world_files"] and "level.dat" in files and "data/create_tracks.dat" in files,"ARCHIVE_REQUIRED")
 inspect_level(files["level.dat"]);ident=inspect_train(files["data/create_tracks.dat"])
 need(sha(path.read_bytes())==ARCHIVE_SHA,"ARCHIVE_CHANGED")
 return files,ident
def restore(files,target):
 need(target.is_absolute() and target.resolve()==target and not target.exists() and not target.is_symlink(),"TARGET")
 target.mkdir(mode=0o700)
 for n,b in sorted(files.items()):
  w.family(n);need(n!="session.lock","ARCHIVE_LOCK");p=target/n;p.parent.mkdir(parents=True,exist_ok=True)
  with p.open("xb") as f:f.write(b)
 snap=w.snapshot(target,False);need(snap["files"]=={n:{"bytes":len(b),"sha256":sha(b)} for n,b in sorted(files.items())},"RESTORE_CHANGED")
 return snap

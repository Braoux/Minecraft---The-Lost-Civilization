"""Exact closed submarine seed gate; no runtime or player data. Never print UUID."""
import argparse,hashlib,io,json,os,re,stat,struct,tarfile,uuid,zlib
from pathlib import Path,PurePosixPath
EXPECTED='5d0c58a9173349f8f1bc39fbe118b19d3327e51ff7027af80716a80ac381d0a6'
INDEX='e310a2180f572735d18576c56bf24bf6ccc424351f36f8f94f315a19fe1e36bf'
AGG='699fc06e0d6ddc94162f54bd1e433c00ea9b6edb7a521cc16cc919432260d020'
def require(v):
 if not v:raise ValueError('seed gate refused')
def sha(b):return hashlib.sha256(b).hexdigest()
def read(path,maximum,pin):
 require(path.is_absolute() and path.resolve()==path and not path.is_symlink())
 pre=path.lstat();require(stat.S_ISREG(pre.st_mode) and pre.st_nlink==1 and 0<pre.st_size<=maximum)
 with path.open('rb') as f:raw=f.read(maximum+1)
 post=path.lstat();require((pre.st_dev,pre.st_ino,pre.st_size,pre.st_mtime_ns)==(post.st_dev,post.st_ino,post.st_size,post.st_mtime_ns) and len(raw)==pre.st_size and sha(raw)==pin)
 return raw
def unzip(raw,limit):
 d=zlib.decompressobj(31);plain=d.decompress(raw,limit+1)
 require(d.eof and not d.unused_data and not d.unconsumed_tail and len(plain)<=limit);return plain
def canonical_page(raw,sector,require_zero=True):
 require(sector in (128,4096) and 4096<=len(raw)<=1<<20 and len(raw)%sector==0)
 slots=[];used=bytearray(len(raw));used[:4096]=b'\x01'*4096
 for slot,(span,) in enumerate(struct.iter_unpack('>I',raw[:4096])):
  if not span:continue
  start,count=span>>8,span&255;off=start*sector;end=off+count*sector
  require(off>=4096 and count>0 and end<=len(raw) and not any(used[off:end]))
  size,codec=struct.unpack_from('>IB',raw,off);require(codec==0 and 1<size<=end-off-4)
  if require_zero:require(not any(raw[off+4+size:end]))
  used[off:end]=b'\x01'*(end-off)
  slots.append((slot,unzip(raw[off+5:off+4+size],1<<20)))
 if require_zero:require(not any(v and not m for v,m in zip(raw,used)))
 return slots
def nbt_uuid(data):
 f=io.BytesIO(data)
 def read(n):
  require(0<=n<=1<<20);b=f.read(n);require(len(b)==n);return b
 def i():return struct.unpack('>i',read(4))[0]
 def u():return struct.unpack('>H',read(2))[0]
 def byte():return read(1)[0]
 def name():return read(u()).decode('utf-8')
 def skip(t,depth):
  require(depth<=32)
  if t in (1,2,3,4,5,6):read({1:1,2:2,3:4,4:8,5:4,6:8}[t])
  elif t in (7,11,12):n=i();require(0<=n<=65536);read(n*{7:1,11:4,12:8}[t])
  elif t==8:read(u())
  elif t==9:
   k=byte();n=i();require(0<=n<=65536)
   for _ in range(n):skip(k,depth+1)
  elif t==10:
   for _ in range(65536):
    k=byte()
    if k==0:return
    name();skip(k,depth+1)
   raise ValueError('compound limit')
  else:raise ValueError('tag refused')
 require(byte()==10);name();found=[]
 for _ in range(65536):
  t=byte()
  if t==0:break
  k=name()
  if k=='uuid':
   require(t==11 and i()==4);found.append(uuid.UUID(bytes=read(16)))
  else:skip(t,1)
 require(len(found)==1 and f.read()==b'')
 return found[0]
def inventory(raw,index):
 require(sha(raw)==EXPECTED and len(raw)==280182 and type(index) is dict and len(index)==30)
 data={};aliases=set();total=0
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
  for i in t:
   p=PurePosixPath(i.name);require(p.as_posix()==i.name and not p.is_absolute() and all(re.fullmatch(r'[A-Za-z0-9_.-]+',x) and x not in ('.','..') for x in p.parts))
   require(i.name in index and i.name.casefold() not in aliases and i.isreg() and not i.pax_headers and not i.linkname and not any(x.casefold() in ('playerdata','advancements','stats','session.lock','uid.dat') or x.lower().endswith('.jar') for x in p.parts))
   aliases.add(i.name.casefold());rec=index[i.name];require(type(rec)==dict and set(rec)=={'bytes','sha256'} and type(rec['bytes'])==int and i.size==rec['bytes'] and 0<=i.size<=64<<20)
   with t.extractfile(i) as f:b=f.read(i.size+1)
   require(len(b)==i.size and sha(b)==rec['sha256']);data[i.name]=b;total+=len(b)
 require(set(data)==set(index) and total==3749054)
 return data
def verify(data):
 pages={n:canonical_page(b,4096 if n.endswith('.slvls') else 128) for n,b in data.items() if n.endswith(('.slvlr','.slvls'))}
 require(set(pages)=={'sublevels/r.-1.-1.slvlr','sublevels/r.-1.0.slvlr','sublevels/r.0.-1.0.slvls','sublevels/r.0.-1.slvlr','sublevels/r.0.0.slvlr'})
 for n in ('sublevels/r.-1.-1.slvlr','sublevels/r.-1.0.slvlr','sublevels/r.0.0.slvlr'):require(pages[n]==[])
 pointers=pages['sublevels/r.0.-1.slvlr'];storage=pages['sublevels/r.0.-1.0.slvls'];require(len(pointers)==len(storage)==1)
 require(pointers[0][1]==bytes.fromhex('0a00000b0008706f696e74657273000000010000000000'))
 ident=nbt_uuid(storage[0][1]);require(ident.int!=0)
 tickets=bytes.fromhex('0a00000a0004646174610900077469636b65747300000000000003000b4461746156657273696f6e00000f7300')
 require(all(unzip(data[p+'data/sable_sub_level_force_load_tickets.dat'],1024)==tickets for p in ('','DIM1/','DIM-1/')))
 require(unzip(data['data/sable_sub_level_occupancy.dat'],1024)==bytes.fromhex('0a00000a0004646174610c00137375625f6c6576656c5f6f63637570616e63790000000100000000000000010003000b4461746156657273696f6e00000f7300'))
 require(all(b==b'' for n,b in data.items() if n.startswith('entities/')))
 return f'schema=1\narchive_sha256={EXPECTED}\nuuid={ident}\n'.encode('ascii')
def main():
 p=argparse.ArgumentParser();p.add_argument('seed',type=Path);p.add_argument('index',type=Path);p.add_argument('aggregate',type=Path);p.add_argument('receipt',type=Path);a=p.parse_args()
 raw=read(a.seed,280182,EXPECTED);idx=json.loads(read(a.index,1<<20,INDEX));agg=json.loads(read(a.aggregate,4096,AGG))
 require(agg=={'archive_bytes':280182,'archive_host_absent':True,'archive_sha256':EXPECTED,'clean_saved':True,'cold_runtime_probe_present':True,'cold_verified':True,'dive':False,'files':30,'kind':'synthetic closed submarine seed, NOT release','player_release':False,'players':0,'same_uuid':True,'schema':1,'source_unchanged':True,'storage_water':17383})
 receipt=verify(inventory(raw,idx['world']));require(read(a.seed,280182,EXPECTED)==raw)
 out=a.receipt;require(out.is_absolute() and out.parent.resolve()==out.parent and not out.exists() and not out.is_symlink())
 fd=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'wb') as f:f.write(receipt);f.flush();os.fsync(f.fileno())
 print('TLC_SUB415_SEED_GATE_PASS files=30 storage=1 canonical=1 tickets=0 playerfiles=0 receipt_sha256='+sha(receipt))
if __name__=='__main__':
 try:main()
 except Exception:
  print('TLC_SUB415_SEED_GATE_REFUSED');raise SystemExit(2)

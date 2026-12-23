"""Private preparation helper: exact synthetic seed only. Never print UUID."""
import gzip,hashlib,io,struct,sys,tarfile,uuid
from pathlib import Path
EXPECTED='7ea7ef01c202cd5e6d89723a2768d10698e4e81a62ed57b6f5f695dddf2923d0'
def require(v):
 if not v:raise ValueError('identity refused')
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
def main():
 require(len(sys.argv)==3)
 SEED=Path(sys.argv[1]);out=Path(sys.argv[2])
 require(SEED.is_absolute() and SEED.resolve()==SEED and SEED.is_file() and not SEED.is_symlink())
 require(out.is_absolute() and out.parent.resolve()==out.parent and out.parent.is_dir() and out!=SEED and not out.exists() and not out.is_symlink())
 with SEED.open('rb') as f:require(hashlib.file_digest(f,'sha256').hexdigest()==EXPECTED)
 with tarfile.open(SEED,'r:gz') as tar:
  members=[m for m in tar if m.name.endswith('.slvls')]
  require(len(members)==1 and members[0].name=='sublevels/r.0.0.0.slvls' and members[0].isreg() and members[0].size<=1<<20)
  raw=tar.extractfile(members[0]).read(1<<20)
 require(len(raw)>=8192 and len(raw)%4096==0)
 spans=[x for (x,) in struct.iter_unpack('>I',raw[:4096]) if x]
 require(len(spans)==1);start=spans[0]>>8;count=spans[0]&255
 require(start>=1 and count>0 and (start+count)*4096<=len(raw))
 off=start*4096;size,codec=struct.unpack_from('>IB',raw,off)
 require(codec==0 and 1<size<=count*4096-4)
 with gzip.GzipFile(fileobj=io.BytesIO(raw[off+5:off+4+size])) as f:tag=f.read((1<<20)+1)
 require(len(tag)<=1<<20)
 ident=nbt_uuid(tag)
 content=f'schema=1\narchive_sha256={EXPECTED}\nuuid={ident}\n'.encode('ascii')
 require(hashlib.sha256(content).hexdigest()=='16cd82382f8e47e5042b475928e9a176523d6c787a68ae6729353a75e2dc2004')
 with out.open('xb') as f:f.write(content)
 print('TLC_GROUND_SEED_RECEIPT typed_uuid=1 pin_match=1')
if __name__=='__main__':
 try:main()
 except Exception:
  print('TLC_GROUND_SEED_RECEIPT refused')
  raise SystemExit(2)

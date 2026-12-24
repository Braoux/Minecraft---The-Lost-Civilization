"""Private stopped-world active logical Sable roster; no raw identifiers or paths exported."""
import hashlib,importlib.util,re,struct,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PARSER=ROOT/'tests/adastra-stock/stock_world_gate.py'
PARSER_SHA='2d7c55c341ed9766fd9b63331addb47ec201d000289eac83a274f45c0813e61d'
DIMS=('','DIM-1/','DIM1/','dimensions/create_aeronauten/erdorbit/','dimensions/create_aeronauten/mond/','dimensions/create_aeronauten/mondorbit/')
ORBIT=DIMS[3]
OCC='data/sable_sub_level_occupancy.dat'
SHARED='shared_containers/shared_sublevel_container.dat'
REG=r'(?:0|-?[1-9][0-9]{0,4})'
HOLD=re.compile(r'sublevels/r\.('+REG+r')\.('+REG+r')\.slvlr')
STORE=re.compile(r'sublevels/r\.('+REG+r')\.('+REG+r')\.(0|[1-9][0-9]{0,3})\.slvls')
class Refused(ValueError):pass
def need(v,stage):
    if not v:raise Refused(stage)
def parser():
    need(hashlib.sha256(PARSER.read_bytes()).hexdigest()==PARSER_SHA,'parser_pin');s=importlib.util.spec_from_file_location('ship_pinned_nbt',PARSER);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def records(raw,family,p):
    # Active span headers are authoritative. Nonreferenced stale sectors are not
    # records. This private cold copy is not a forensic-clean export.
    sector=128 if family=='holding' else 4096
    need(type(raw) is bytes and 4096<=len(raw)<=64<<20 and len(raw)%sector==0,'page_size')
    start_floor=4096//sector;total=len(raw)//sector;used=set(range(start_floor));out=[]
    for i in range(1024):
        span=struct.unpack_from('>I',raw,i*4)[0]
        if not span:continue
        start,n=span>>8,span&255
        need(start>=start_floor and n>0 and start+n<=total and not any(k in used for k in range(start,start+n)),'page_span')
        used.update(range(start,start+n));off=start*sector;size=struct.unpack_from('>I',raw,off)[0]
        need(2<=size<=n*sector-4 and raw[off+4]==0,'page_record')
        out.append((i,p.nbt(p.inflate(raw[off+5:off+4+size],31))))
    return out

def tag(doc,key,t):
    v=doc.get(key);need(type(v) is tuple and len(v)==2 and v[0]==t,'tag');return v[1]
def slots(words):
    need(type(words) is list and len(words)<=256 and (not words or words[-1]!=0),'occupancy_words');out=set()
    for i,w in enumerate(words):
        need(type(w) is int and -(1<<63)<=w<1<<63,'occupancy_word');bits=w&((1<<64)-1)
        while bits:
            j=(bits&-bits).bit_length()-1;out.add(64*i+j);bits&=bits-1;need(len(out)<=1,'occupancy_duplicate')
    return out

def scope(n):
    for d in DIMS[1:]:
        if n.startswith(d):return d,n[len(d):]
    need(not n.startswith(('DIM','dimensions/')),'dimension');return '',n

def scan(world,index,expected,dimension):
    need(dimension in ('',ORBIT) and isinstance(expected,uuid.UUID) and expected.int!=0,'scope');p=parser()
    holding={};storage={};local={};shared=None
    for n in index:
        if n==SHARED:
            d=p.nbt(p.inflate(p.read(world/n,65536),31));need(set(d)=={'occupancy'},'shared_format');shared=slots(tag(d,'occupancy',12));continue
        if n.startswith('shared_containers/'):
            # Native safeReplaceFile backup is historical, not the current active roster.
            need(n==SHARED+'_old','shared_unknown');continue
        if '/sublevels/' not in '/'+n and not n.endswith('/'+OCC) and n!=OCC:continue
        dim,rel=scope(n)
        if rel==OCC:
            raw=p.read(world/n,65536);d=p.nbt(p.inflate(raw,31));need(set(d)=={'data','DataVersion'} and d['DataVersion']==(3,3955),'occ_format');payload=tag(d,'data',10);need(set(payload)=={'sub_level_occupancy'},'occ_format');local[dim]=slots(tag(payload,'sub_level_occupancy',12));continue
        h=HOLD.fullmatch(rel);s=STORE.fullmatch(rel);need(h is not None or s is not None,'unknown_storage_file');m=h or s;region=(int(m[1]),int(m[2]));family='holding' if h else 'storage'
        for i,doc in records(p.read(world/n),family,p):
            if h:
                need(set(doc)=={'pointers'},'holding_format');ptrs=tag(doc,'pointers',11);need(type(ptrs) is list and len(ptrs)==1,'pointer_roster');ptr=ptrs[0];page=ptr>>16;record=ptr&0xffff;need(0<=page<=1023 and 0<=record<=1023,'pointer_bounds');key=(dim,region,page,record);need(key not in holding and not holding,'holding_duplicate');holding[key]=i
            else:
                page=int(s[3]);key=(dim,region,page,i);need(0<=page<=1023 and not storage,'storage_duplicate');ints=tag(doc,'uuid',11);need(type(ints) is list and len(ints)==4,'uuid_format');ident=uuid.UUID(bytes=struct.pack('>4i',*ints));plot=tag(doc,'plot',10);x=tag(plot,'plot_x',3);z=tag(plot,'plot_z',3);need(type(x) is type(z) is int and 0<=x<128 and 0<=z<128,'plot');storage[key]=(ident,x+(z<<7))
    need(len(storage)==len(holding)==1 and set(storage)==set(holding),'pointer_roster');key,(ident,slot)=next(iter(storage.items()));need(key[0]==dimension and ident==expected,'logical_identity');need(shared=={slot},'shared_occupancy');need(local.get(dimension)=={slot} and all(not v for k,v in local.items() if k!=dimension),'local_occupancy');return slot

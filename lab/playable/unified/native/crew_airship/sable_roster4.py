"""Exact four-body Sable 2.0.6 disk roster for #407 common seed; no game, paths, or mutation.
The logical holding-region coordinate is NOT the plot allocation slot.
Existing scanner validates framing/staleness before invoking this observer.
"""
import re
import struct
import uuid

# Source: exact pinned Sable 2.0.6 bytecode, SubLevelContainer.DEFAULT_LOG_SIZE_LENGTH
# =7; plot/container ServerLevelMixin passes that default, getIndex x+(z<<7).
# ServerLevelPlot.save uses relative plot_x/plot_z; SubLevelOccupancySavedData
# writes BitSet.toLongArray. Holding record pointer is storageIndex <<16 |
# subLevelIndex & 0xFFFF; storage record UUID is compound int array.
PLOT_SIDE=128
BODY_MARKERS=('.ground-stock','.naval-stock','.sub415-stock','.crew-airship-stock')
# These are holding region bounds derived from the exact mapped native fixture
# geometry, not allocation slots or hypothetical plot coordinate mapping.
BODY_REGIONS=(frozenset(((1,-1),(1,0))),frozenset(((1,-3),(1,-2))),frozenset(((3,-3),(3,-2))),frozenset(((8,0),(9,0))))
REG=r'(?:0|-?[1-9][0-9]{0,4})'
HOLD=re.compile(r'sublevels/r\.('+REG+r')\.('+REG+r')\.slvlr')
STORE=re.compile(r'sublevels/r\.('+REG+r')\.('+REG+r')\.(0|[1-9][0-9]{0,3})\.slvls')
OCCUPANCY='data/sable_sub_level_occupancy.dat'
class Refused(ValueError):pass
def need(test,gate):
    if not test:raise Refused(gate)
def marker_roster(data):
    """Call only after exact marker format/identity and seed/cold equality."""
    need(type(data) is dict and all(n in data for n in BODY_MARKERS),'sable_marker_roster')
    out={}
    for name in BODY_MARKERS:
        try:
            a=data[name].split() if name=='.crew-airship-stock' else data[name].splitlines()
            if name=='.crew-airship-stock':need(len(a)==3 and a[2]==b'91' and data[name]==b' '.join(a)+b'\n','sable_marker_roster')
            ident=uuid.UUID(a[0].decode('ascii'));slot=int(a[1])
            need(str(ident).encode('ascii')==a[0] and ident.int!=0 and str(slot).encode('ascii')==a[1]
                 and 0<=slot<PLOT_SIDE*PLOT_SIDE,'sable_marker_roster')
        except (ValueError,TypeError,IndexError,UnicodeError):raise Refused('sable_marker_roster') from None
        need(ident not in out and slot not in {x[1] for x in out.values()},'sable_marker_roster')
        out[ident]=(name,slot)
    need(len(out)==4,'sable_marker_roster')
    return out

class Observer:
    def __init__(self,markers,parser):
        self.expected=marker_roster(markers)
        self.parser=parser
        self.holding={}
        self.storage={}
        self.occupied=None
    def doc(self,raw):
        try:return self.parser.nbt(self.parser.inflate(raw,31))
        except self.parser.Refusal:raise Refused('sable_roster_nbt') from None
    def value(self,obj,key,t):
        need(type(obj) is dict and key in obj and type(obj[key]) is tuple and len(obj[key])==2 and obj[key][0]==t,'sable_roster_tag')
        return obj[key][1]
    def observe(self,n,family,raw):
        if n==OCCUPANCY:
            need(self.occupied is None,'sable_occupancy_duplicate')
            doc=self.doc(raw)
            need(set(doc)=={'data','DataVersion'} and doc['DataVersion']==(3,3955),'sable_occupancy_format')
            body=self.value(doc,'data',10)
            need(type(body) is dict and set(body)=={'sub_level_occupancy'},'sable_occupancy_format')
            words=self.value(body,'sub_level_occupancy',12)
            need(type(words) is list and 0<len(words)<=PLOT_SIDE*PLOT_SIDE//64 and words[-1]!=0,'sable_occupancy_format')
            slots=set()
            for i,word in enumerate(words):
                need(type(word) is int and -(1<<63)<=word<1<<63,'sable_occupancy_format')
                bits=word&((1<<64)-1)
                while bits:
                    bit=(bits&-bits).bit_length()-1;slots.add(64*i+bit);bits&=bits-1
                    need(len(slots)<=4,'sable_occupancy_roster')
            self.occupied=slots
            return
        if family not in ('slvlr','slvls'):return
        match=(HOLD if family=='slvlr' else STORE).fullmatch(n)
        need(match is not None,'sable_roster_page')
        region=(int(match[1]),int(match[2]));sector=128 if family=='slvlr' else 4096
        # Called after pinned verify_page; still validate offsets before reading.
        need(isinstance(raw,bytes) and len(raw)>=4096 and len(raw)%sector==0,'sable_roster_page')
        for index in range(1024):
            span=struct.unpack_from('>I',raw,index*4)[0]
            if not span:continue
            start=span>>8;length=span&255
            need(start>=4096//sector and length>0 and (start+length)*sector<=len(raw),'sable_roster_page')
            off=start*sector;size=struct.unpack_from('>I',raw,off)[0]
            need(2<=size<=length*sector-4 and raw[off+4]==0,'sable_roster_page')
            doc=self.doc(raw[off+5:off+4+size])
            if family=='slvlr':
                # Exact native holding record: one pointer for each closed fixture's distinct holding chunk.
                need(set(doc)=={'pointers'},'sable_holding_format')
                pointers=self.value(doc,'pointers',11)
                need(type(pointers) is list and len(pointers)==1 and type(pointers[0]) is int,'sable_holding_format')
                pointer=pointers[0];storage=pointer>>16;record=pointer&0xffff
                need(0<=storage<=1023 and 0<=record<=1023,'sable_pointer_bounds')
                key=(region,storage,record)
                need(key not in self.holding and len(self.holding)<4,'sable_pointer_roster')
                self.holding[key]=(region,index)
            else:
                storage=int(match[3]);key=(region,storage,index)
                need(0<=storage<=1023 and key not in self.storage and len(self.storage)<4,'sable_record_roster')
                ints=self.value(doc,'uuid',11)
                need(type(ints) is list and len(ints)==4 and all(type(x) is int and -(1<<31)<=x<1<<31 for x in ints),'sable_body_uuid')
                ident=uuid.UUID(bytes=struct.pack('>4i',*ints))
                plot=self.value(doc,'plot',10);x=self.value(plot,'plot_x',3);z=self.value(plot,'plot_z',3)
                need(type(x) is type(z) is int and 0<=x<PLOT_SIDE and 0<=z<PLOT_SIDE,'sable_body_plot')
                slot=x+(z<<7)
                need(ident in self.expected and self.expected[ident][1]==slot,'sable_body_slot')
                name=self.expected[ident][0]
                need(region in BODY_REGIONS[BODY_MARKERS.index(name)],'sable_body_region')
                self.storage[key]=(ident,slot)
    def finish(self):
        slots={slot for _,slot in self.expected.values()}
        need(self.occupied==slots,'sable_occupancy_roster')
        need(len(self.holding)==len(self.storage)==4 and set(self.holding)==set(self.storage),'sable_pointer_roster')
        need({ident:slot for ident,slot in self.storage.values()}=={ident:slot for ident,(_,slot) in self.expected.items()},'sable_body_roster')
        return True

"""Bounded NBT subset reader for the synthetic seam fixture, no world writes.
Reject malformed, ambiguous or non-UTF8-subset strings rather than guessing.
"""
import struct
MAX_BYTES=4*1024**2
MAX_ITEMS=500000
MAX_DEPTH=64

def need(ok):
 if not ok:raise ValueError('invalid fixture NBT')

def loads(raw):
 need(type(raw) is bytes and 0<len(raw)<=MAX_BYTES)
 offset=0;items=0
 def take(n):
  nonlocal offset
  need(type(n) is int and n>=0 and offset+n<=len(raw))
  part=raw[offset:offset+n];offset+=n;return part
 def num(fmt):return struct.unpack('>'+fmt,take(struct.calcsize(fmt)))[0]
 def string():return take(num('H')).decode('utf-8','strict')
 def val(tag,depth):
  nonlocal items
  items+=1;need(depth<=MAX_DEPTH and items<=MAX_ITEMS)
  if tag in (1,2,3,4,5,6):return num({1:'b',2:'h',3:'i',4:'q',5:'f',6:'d'}[tag])
  if tag==7:
   count=num('i');need(0<=count<=MAX_BYTES);return take(count)
  if tag==8:return string()
  if tag==9:
   kind=num('B');count=num('i');need(0<=count<=MAX_ITEMS and (kind in range(1,13) or kind==0 and count==0));return [val(kind,depth+1) for _ in range(count)]
  if tag==10:
   out={}
   while (kind:=num('B'))!=0:
    need(kind in range(1,13));name=string();need(name not in out);out[name]=val(kind,depth+1)
   return out
  if tag in (11,12):
   count=num('i');need(0<=count<=MAX_ITEMS);fmt='i' if tag==11 else 'q';return struct.unpack('>'+str(count)+fmt,take(count*(4 if tag==11 else 8)))
  raise ValueError('invalid fixture NBT')
 need(num('B')==10);string();result=val(10,0);need(offset==len(raw));return result

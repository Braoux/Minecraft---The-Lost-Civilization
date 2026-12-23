#!/usr/bin/env python3
"""Bounded #289 independent geometry observation parser, never traction/contact acceptance."""
import math,re,sys
from pathlib import Path
F=r"(-?\d{1,5}\.\d{5})"
H=re.compile(r"TLC_GROUND289_GEOMETRY_HULL tick=(20|40|60|140) role=(candidate|control) cubemin_clearance="+F)
W=re.compile(r"TLC_GROUND289_GEOMETRY_WHEEL tick=(20|40|60|140) role=(candidate|control) wheel=([0-3]) rpm="+F+r" brake=(\d{1,2}) radius="+F+r" tire_min_friction="+F+r" extension="+F+r" centre_x="+F+r" centre_y="+F+r" centre_z="+F+r" nominal_rays=([0-3]) in_range=([0-3]) min_gap="+F+r" floor_friction="+F)
C=re.compile(r"TLC_GROUND289_GEOMETRY_CONVENTION role=(candidate|control) corners=56 roundtrip=56")
R=re.compile(r"TLC_GROUND289_GEOMETRY_REFUSED tick=(20|40|60|140) role=(candidate|control) cause=(?:NO_METHOD|ACCESS|INVOCATION|CLASS_MISSING|NO_CLASS_DEF|LINKAGE|TYPE|WRONG_METHOD_TYPE|ILLEGAL_ARGUMENT|INACCESSIBLE_OBJECT|NULL_VALUE|GUARD_OR_OTHER)")
MAX_LOG=16<<20
TICKS=(20,40,60,140)
ROLES=("candidate","control")
class Refused(Exception):pass
def need(test,reason):
 if not test:raise Refused(reason)
def parse(data):
 need(len(data)<=MAX_LOG,"LOG_LIMIT")
 lines=data.decode("utf-8","replace").splitlines()
 need(not any(re.search(r"joined the game|logged in with entity id",x,re.I) for x in lines),"PLAYER_INTERFERENCE")
 need(lines.count("TLC_GROUND289_NETPID_LOOPBACK_ONLY")==1,"ISOLATION_MARKER_INVALID")
 hull={};wheel={};out=[];refused=[];conventions=[]
 for line in lines:
  p=line.find("TLC_GROUND289_GEOMETRY_")
  if p<0:continue
  mark=line[p:]
  if m:=C.fullmatch(mark):
   need(not hull and not wheel and len(conventions)<2 and m[1]==ROLES[len(conventions)],"CONVENTION_ORDER")
   conventions.append(m[1]);out.append(mark)
  elif m:=H.fullmatch(mark):
   need(tuple(conventions)==ROLES,"CONVENTION_MISSING")
   t,role,val=m.groups();k=(int(t),role);v=float(val)
   need(k not in hull and math.isfinite(v) and abs(v)<=8.00001,"HULL_INVALID")
   hull[k]=v;out.append(mark)
  elif m:=W.fullmatch(mark):
   need(tuple(conventions)==ROLES,"CONVENTION_MISSING")
   t,role,i,rpm,brake,radius,friction,ext,cx,cy,cz,rays,reach,gap,ff=m.groups()
   k=(int(t),role,int(i));rpm,radius,friction,ext,cx,cy,cz,gap,ff=map(float,(rpm,radius,friction,ext,cx,cy,cz,gap,ff))
   rays,reach,brake=map(int,(rays,reach,brake))
   need(k not in wheel and all(map(math.isfinite,(rpm,radius,friction,ext,cx,cy,cz,gap,ff))),"WHEEL_DUPLICATE_OR_NONFINITE")
   need(abs(rpm)<=4096.00001 and 0<=brake<=15 and 0<radius<=4.00001 and abs(friction)<=16.00001 and abs(ext)<=8.00001
       and abs(cx)<=16.00001 and abs(cy)<=8.00001 and abs(cz)<=16.00001 and 0<=reach<=rays<=3,"WHEEL_BOUNDS")
   need((rays==0 and reach==0 and gap==-1 and ff==-1) or
        (rays>0 and 0.04999<=gap<=5.00001 and abs(ff)<=16.00001 and
          (reach==0 or gap<=radius+0.90002) and (reach>0 or gap>=radius+0.89998)),"GEOMETRY_CONSISTENCY")
   wheel[k]=True;out.append(mark)
  elif R.fullmatch(mark):refused.append(mark)
  else:raise Refused("UNEXPECTED_OR_MALFORMED_MARKER")
 expected_h={(t,r) for t in TICKS for r in ROLES}
 expected_w={(t,r,i) for t in TICKS for r in ROLES for i in range(4)}
 complete=(tuple(conventions)==ROLES and set(hull)==expected_h and set(wheel)==expected_w and not refused)
 return complete,len(conventions),len(hull),len(wheel),out,refused
def main(path,rc):
 with path.open("rb") as f:raw=f.read(MAX_LOG+1)
 try:
  complete,conventions,hull,wheels,out,refused=parse(raw)
  print(f"TLC_GROUND289_GEOMETRY_RESULT={'COMPLETE' if complete else 'PARTIAL'} conventions={conventions} hull={hull} wheels={wheels} game_exit={rc} actual_contact_proof=0 traction_proof=0")
  for mark in out:print("TLC_GROUND289_DIAGNOSTIC_ONLY "+mark)
  for mark in refused[:8]:print("TLC_GROUND289_DIAGNOSTIC_ONLY "+mark)
  if not complete:raise SystemExit(3)
 except Refused as e:
  print(f"TLC_GROUND289_GEOMETRY_RESULT=REFUSED reason={e} game_exit={rc} actual_contact_proof=0 traction_proof=0")
  raise SystemExit(3)
if __name__=="__main__":
 if len(sys.argv)!=3:raise SystemExit(2)
 main(Path(sys.argv[1]),int(sys.argv[2]))

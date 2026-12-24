"""Locked twin stock propeller bearing geometry; no runtime or native actuator writes."""
import hashlib,json,math,sys
from pathlib import Path
from collections import Counter,deque
BASE_SHA='127bf13f533179e39631dc0d0176e6d3c33c7412f451eb8cca34654a52982182'
RPM=128
SAILS=12
ROTOR_X=(-9,9)

def neighbors(p):
 for i in range(3):
  for d in (-1,1):q=list(p);q[i]+=d;yield tuple(q)
def mass(block):
 s=block.split('[')[0]
 return .25 if s in ('aeronautics:white_envelope','create:white_sail') else .5 if s in ('minecraft:spruce_planks','minecraft:barrel') else 1.
def estimate(c):
 m=sum(map(mass,c.values()));com=[sum(mass(v)*(p[i]+.5) for p,v in c.items())/m for i in range(3)]
 return {'mass_estimate':m,'com_estimate':[round(x,6) for x in com],'arm_estimate':round(math.hypot(com[0]-.5,com[1]-5.5),6)}
def build(base):
 raw=Path(base).read_bytes();assert hashlib.sha256(raw).hexdigest()==BASE_SHA
 data=json.loads(raw);old={(r['x'],r['y'],r['z']):r['state'] for r in data['cells']};assert len(old)==687
 cells=dict(old);rotor_sets=[]
 def add(x,y,z,state='minecraft:spruce_planks'):
  p=(x,y,z);assert p not in cells,p;cells[p]=state
 def remove(x,y,z,state):
  p=(x,y,z);assert cells[p]==state,p;del cells[p]
 for side in (-1,1):
  x=7*side;X=9*side
  for y,z,state in [(5,-1,'aeronautics:wooden_propeller[facing=north,reversed=true]'),(5,0,'create:clutch[axis=z,powered=true]'),(5,1,'create:creative_motor[facing=north]'),(4,0,'minecraft:lever[face=ceiling,facing=north,powered=true]')]:remove(x,y,z,state)
  remove(x,3,1,'minecraft:spruce_planks')
  for a in (8,9):
   for z in (0,1,2):add(a*side,2,z)
   for z in (0,2):add(a*side,3,z)
  add(X,3,1)
  for a in (7,8):add(a*side,5,0)
  add(X,5,-1,'aeronautics:propeller_bearing[facing=north]');add(X,5,0,'create:clutch[axis=z,powered=true]');add(X,5,1,'create:creative_motor[facing=north]');add(X,4,0,'minecraft:lever[face=ceiling,facing=north,powered=true]')
  # Native bearing faces the 13-cell rotor: four radial arms of 3 actual sail blocks
  # and non-sail root. Parent hull/catwalk stays fixed while this Create rotor turns.
  rotor={(X,5,-2)};add(X,5,-2)
  for d in range(1,4):
   for dx,dy in ((d,0),(-d,0),(0,d),(0,-d)):
    p=(X+dx,5+dy,-2);add(*p,'create:white_sail[facing=north]');rotor.add(p)
  assert len(rotor)==13
  rotor_sets.append(rotor)
 # Exact one block-connected parent before native rotor assembly.
 points=set(cells);seen={next(iter(points))};todo=deque(seen)
 while todo:
  for q in neighbors(todo.popleft()):
   if q in points and q not in seen:seen.add(q);todo.append(q)
 assert seen==points
 # After each native rotor takes its own 13 cells the parent must remain continuous.
 fixed=points-rotor_sets[0]-rotor_sets[1];seen={next(iter(fixed))};todo=deque(seen)
 while todo:
  for q in neighbors(todo.popleft()):
   if q in fixed and q not in seen:seen.add(q);todo.append(q)
 assert seen==fixed
 stations={k:tuple(v) for k,v in data['stations'].items()};assert all(cells[p]==old[p] for p in stations.values())
 accessible={(x,1,z) for x in range(-2,3) for z in range(-5,6) if (x,1,z) not in points and (x,2,z) not in points and (x,0,z) in points};assert len(accessible)==51
 interior={(x,y,z) for x in range(-3,4) for y in range(6,11) for z in range(-6,7)};assert len(interior)==455 and not interior&points and all(q in interior or q in points for p in interior for q in neighbors(p))
 assert {p:v for p,v in old.items() if v.startswith('aeronautics:white_envelope') or v.startswith('aeronautics:adjustable_burner')}=={p:v for p,v in cells.items() if v.startswith('aeronautics:white_envelope') or v.startswith('aeronautics:adjustable_burner')}
 # Swept radius reaches sail box corner; use conservative full-cylinder guard.
 radius=math.hypot(3.5,.5);minimum_clearance=100;operator_cells=[]
 for side,rotor in zip((-1,1),rotor_sets):
  X=side*9
  for p in fixed:
   if p[2]!=-2:continue
   distance=math.hypot(max(abs(p[0]-X)-.5,0),max(abs(p[1]-5)-.5,0));minimum_clearance=min(minimum_clearance,distance-radius)
   assert distance>radius,p
  # Nothing else directly touches rotor except the bearing's intended hub.
  contacts={(p,q) for p in rotor for q in neighbors(p) if q in fixed};assert contacts=={((X,5,-2),(X,5,-1))},contacts
  route=[(2*side,1,1),(3*side,1,1),(4*side,2,1)]+[(a*side,3,1) for a in range(5,9)]
  for p in route:assert p not in points and (p[0],p[1]+1,p[2]) not in points and (p[0],p[1]-1,p[2]) in points
  assert math.dist((8*side+.5,4.62,1.5),(9*side+.5,4.5,.5))<2.5;operator_cells.append(route[-1])
 before=estimate(cells);after=estimate({p:cells[p] for p in fixed});assert before['arm_estimate']<.5 and after['arm_estimate']<.5
 force=.2*SAILS**1.5*RPM;airflow=.05*math.sqrt(SAILS)*RPM
 return {'schema':1,'activation':False,'status':'twin-bearing-geometry-only-no-runtime','prior_balanced_sha256':BASE_SHA,'pins':data['pins'],'blocks':len(points),'fixed_parent_cells_after_native_rotor_assembly':len(fixed),'rotor_cells_each':13,'native_sail_power_each_expected':SAILS,'candidate_stock_rpm_each':RPM,'estimated_raw_thrust_each':round(force,6),'estimated_airflow_each':round(airflow,6),'minimum_swept_clearance':round(minimum_clearance,6),'clear_deck_cells':len(accessible),'closed_envelope_cells':len(interior),'stations':stations,'operator_cells':operator_cells,'balance_before_rotor_assembly':before,'balance_after_rotor_assembly':after,'rotor_cells':[sorted(r) for r in rotor_sets],'counts':dict(sorted(Counter(s.split('[')[0] for s in cells.values()).items())),'cells':[{'x':x,'y':y,'z':z,'state':cells[x,y,z]} for x,y,z in sorted(points)]}
if __name__=='__main__':assert len(sys.argv)==2;print(json.dumps(build(sys.argv[1]),sort_keys=True,indent=2))

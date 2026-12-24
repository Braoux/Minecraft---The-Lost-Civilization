"""Separate locked stock fixture revision: elevated balanced propulsion, no runtime."""
from collections import Counter,deque
import hashlib,json,math,sys
from pathlib import Path
BASE_SHA='cf665530da60d0a3ef0a6a5434ee5d6f036d7c3d6a8b9c18e2b83ccf52019db7'
PROP_X=(-7,7)
PROP_Y=5
BASE_BLOCKS=649

def neighbors(p):
    for i in range(3):
        for d in (-1,1):q=list(p);q[i]+=d;yield tuple(q)
def mass(block):
    s=block.split('[')[0]
    return .25 if s=='aeronautics:white_envelope' else .5 if s in ('minecraft:spruce_planks','minecraft:barrel') else 1.
def estimate(cells):
    total=sum(map(mass,cells.values()));com=[sum(mass(v)*(p[i]+.5) for p,v in cells.items())/total for i in range(3)]
    return {'mass_estimate':total,'com_estimate':[round(x,6) for x in com],'propulsion_line':[.5,PROP_Y+.5], 'transverse_offset_estimate':round(math.hypot(com[0]-.5,com[1]-(PROP_Y+.5)),6)}
def build(base):
    raw=Path(base).read_bytes();assert hashlib.sha256(raw).hexdigest()==BASE_SHA,'historical fixture differs'
    data=json.loads(raw);old={(r['x'],r['y'],r['z']):r['state'] for r in data['cells']};assert len(old)==BASE_BLOCKS
    cells=dict(old)
    def add(x,y,z,state='minecraft:spruce_planks'):
        p=(x,y,z);assert p not in cells,p;cells[p]=state
    def remove(x,y,z,state):
        p=(x,y,z);assert cells[p]==state,p;del cells[p]
    for side in (-1,1):
        x=4*side;X=7*side
        for y,z,state in [(1,-1,'aeronautics:wooden_propeller[facing=north,reversed=true]'),(1,0,'create:clutch[axis=z,powered=true]'),(1,1,'create:creative_motor[facing=north]'),(2,0,'minecraft:lever[face=floor,facing=north,powered=true]')]:remove(x,y,z,state)
        # A two-rise maintenance entrance replaces only the short side rail at z1.
        # Old outboard plank base remains; new low catwalk leaves two clear height cells.
        remove(3*side,1,1,'minecraft:spruce_planks')
        add(4*side,1,1);add(5*side,1,1)
        for a in range(5,8):
            for z in (0,1,2):add(a*side,2,z)
            for z in (0,2):add(a*side,3,z)
        add(X,3,1) # outer rail, operator stands one cell inboard
        # Native propulsion near estimated vertical COM. Beam to envelope side; no
        # rotor intersects shell; same parent, no separate hinge/moving child.
        for a in (5,6):add(a*side,PROP_Y,0)
        add(X,PROP_Y,-1,'aeronautics:wooden_propeller[facing=north,reversed=true]')
        add(X,PROP_Y,0,'create:clutch[axis=z,powered=true]')
        add(X,PROP_Y,1,'create:creative_motor[facing=north]')
        # Stock ceiling lever on the clutch underside, reachable from guarded catwalk.
        add(X,PROP_Y-1,0,'minecraft:lever[face=ceiling,facing=north,powered=true]')
    points=set(cells);seen={next(iter(points))};todo=deque(seen)
    while todo:
        for q in neighbors(todo.popleft()):
            if q in points and q not in seen:seen.add(q);todo.append(q)
    assert seen==points,'same parent not connected'
    stations={k:tuple(v) for k,v in data['stations'].items()}
    for p in stations.values():assert cells[p]==old[p]
    accessible={(x,1,z) for x in range(-2,3) for z in range(-5,6) if (x,1,z) not in points and (x,2,z) not in points and (x,0,z) in points}
    visited={(0,1,0)};todo=deque(visited)
    while todo:
        for q in neighbors(todo.popleft()):
            if q in accessible and q not in visited:visited.add(q);todo.append(q)
    assert len(visited)==len(accessible)==data['clear_deck_cells']==51 and all(any(q in visited for q in neighbors(p)) for p in stations.values())
    interior={(x,y,z) for x in range(-3,4) for y in range(6,11) for z in range(-6,7)}
    assert len(interior)==455 and not interior&points and all(q in interior or q in points for p in interior for q in neighbors(p))
    # All original lift cells identical, not just same quantity.
    assert {p:v for p,v in old.items() if v.startswith('aeronautics:white_envelope') or v.startswith('aeronautics:adjustable_burner')}=={p:v for p,v in cells.items() if v.startswith('aeronautics:white_envelope') or v.startswith('aeronautics:adjustable_burner')}
    operator_cells=[]
    for side in (-1,1):
        # Block-clear sequential foot cells from aisle to guarded catwalk;
        # steps are one high and head/body cells stay empty (no forced seat).
        route=[(2*side,1,1),(3*side,1,1),(4*side,2,1),(5*side,3,1),(6*side,3,1)]
        for p in route:assert p not in points and (p[0],p[1]+1,p[2]) not in points and (p[0],p[1]-1,p[2]) in points
        assert all(abs(q[0]-p[0])==1 and abs(q[1]-p[1])<=1 and q[2]==p[2] for p,q in zip(route,route[1:]))
        eye=(6*side+.5,4.62,1.5);lever=(7*side+.5,4.5,.5)
        assert math.dist(eye,lever)<2.5
        # Rotor disk plane z=-1: bounding cylinder radius 1.5 stays clear
        # of solid fixture blocks other than the propeller itself.
        rotor=(7*side,PROP_Y,-1)
        for x in range(rotor[0]-2,rotor[0]+3):
            for y in range(PROP_Y-2,PROP_Y+3):
                p=(x,y,-1)
                if p==rotor:continue
                if math.hypot(max(abs(x-rotor[0])-.5,0),max(abs(y-PROP_Y)-.5,0))<1.5:assert p not in points,p
        operator_cells.append(route[-1])
    est=estimate(cells);oldest=estimate(old);old_offset=math.hypot(oldest['com_estimate'][0]-.5,oldest['com_estimate'][1]-1.5)
    assert est['transverse_offset_estimate']<.5 and est['transverse_offset_estimate']<old_offset/5
    return {'schema':2,'activation':False,'status':'balanced-geometry-only-no-runtime','prior_fixture_sha256':BASE_SHA,'pins':data['pins'],'blocks':len(points),'clear_deck_cells':len(visited),'closed_envelope_cells':len(interior),'stations':stations,'operator_cells':operator_cells,'propulsion_balance':est,'previous_offset_estimate':round(old_offset,6),'counts':dict(sorted(Counter(s.split('[')[0] for s in cells.values()).items())),'cells':[{'x':x,'y':y,'z':z,'state':cells[x,y,z]} for x,y,z in sorted(points)]}
if __name__=='__main__':
    assert len(sys.argv)==2
    print(json.dumps(build(sys.argv[1]),sort_keys=True,indent=2))

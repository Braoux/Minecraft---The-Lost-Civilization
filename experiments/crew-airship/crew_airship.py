"""Deterministic Minecraft-only habitable airship stock proposal; no runtime/activation."""
from collections import Counter, deque
import json
from pathlib import Path

LOCKED = True
STATIONS = {'navigation':(-2,1,-5), 'lift':(2,1,-5), 'power':(-2,1,5), 'expedition':(2,1,5)}
PINS={'minecraft':'1.21.1','neoforge':'21.1.268','create':'6.0.10','sable':'2.0.6','aeronautics_bundled':'1.3.3'}

def fixture():
    cells={}
    def add(x,y,z,state):
        p=(x,y,z)
        if p in cells: raise ValueError(f'duplicate {p}')
        cells[p]=state
    # Seven by thirteen accessible floor, open central three-block aisle, full headroom.
    for x in range(-3,4):
        for z in range(-6,7):add(x,0,z,'minecraft:spruce_planks')
    for z in range(-6,7):
        for x in (-3,3):add(x,1,z,'minecraft:spruce_planks')
    for x in range(-2,3):
        for z in (-6,6):add(x,1,z,'minecraft:spruce_planks')
    # Four corner support columns above rails; same connected Sable parent as envelope.
    for x in (-3,3):
        for z in (-5,5):
            for y in range(2,5):add(x,y,z,'minecraft:spruce_planks')
    for name,(x,y,z) in STATIONS.items():
        # Distinct station marker below head level; stand adjacent, never mount mandatory seat.
        add(x,y,z, {'navigation':'minecraft:cartography_table','lift':'minecraft:lectern[facing=west,has_book=false,powered=false]','power':'minecraft:barrel[facing=up,open=false]','expedition':'minecraft:crafting_table'}[name])
    # Symmetric pair of same-parent native propeller stock rigs (facing + clutch per #407).
    for x in (-4,4):
        for z in (-1,0,1):add(x,0,z,'minecraft:spruce_planks')
        add(x,1,-1,'aeronautics:wooden_propeller[facing=north,reversed=true]')
        add(x,1,0,'create:clutch[axis=z,powered=true]')
        add(x,1,1,'create:creative_motor[facing=north]')
        add(x,2,0,'minecraft:lever[face=floor,facing=north,powered=true]')
    # The envelope is deliberately entirely closed stock geometry; two burners make gas
    # output measurable. Whether this release recognizes the air volume is a native gate.
    for x in range(-4,5):
        for y in range(5,12):
            for z in range(-7,8):
                if x in (-4,4) or y in (5,11) or z in (-7,7):
                    if y==5 and x==0 and z in (-3,3):
                        add(x,y,z,'aeronautics:adjustable_burner[powered=false,variant=fire]')
                    else:add(x,y,z,'aeronautics:white_envelope')
    # Real adjacent redstone switch below each burner; source sightline clear from deck.
    # Native readback must prove each switch reaches the burner, not just visual toggling.
    for z in (-3,3):add(0,4,z,'minecraft:lever[face=ceiling,facing=north,powered=false]')
    return cells

def neighbors(p):
    for axis in range(3):
        for d in (-1,1):
            q=list(p);q[axis]+=d;yield tuple(q)

def report(cells):
    points=set(cells); seen={next(iter(points))}; todo=deque(seen)
    while todo:
        for q in neighbors(todo.popleft()):
            if q in points and q not in seen:seen.add(q);todo.append(q)
    assert seen==points,'same-parent connectedness'
    accessible={(x,1,z) for x in range(-2,3) for z in range(-5,6)
                if (x,1,z) not in points and (x,2,z) not in points and (x,0,z) in points}
    visited={(0,1,0)};todo=deque(visited)
    while todo:
        for q in neighbors(todo.popleft()):
            if q in accessible and q not in visited: visited.add(q);todo.append(q)
    assert visited==accessible and all(any(q in visited for q in neighbors(p)) for p in STATIONS.values())
    interior={(x,y,z) for x in range(-3,4) for y in range(6,11) for z in range(-6,7)}
    assert not interior&points and all(q in interior or q in points for p in interior for q in neighbors(p))
    counts=Counter(s.split('[')[0] for s in cells.values())
    return {'schema':1,'activation':False,'status':'geometry-only-no-runtime','pins':PINS,'blocks':len(points),'clear_deck_cells':len(visited),'closed_envelope_cells':len(interior),'stations':STATIONS,'counts':dict(sorted(counts.items())),'cells':[{'x':x,'y':y,'z':z,'state':cells[x,y,z]} for x,y,z in sorted(points)]}

if __name__=='__main__':
    if not LOCKED:raise SystemExit('REFUSED: source is geometry-only')
    print(json.dumps(report(fixture()),sort_keys=True,indent=2))

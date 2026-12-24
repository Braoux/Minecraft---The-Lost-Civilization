"""Deterministic, inactive relocation of the proven #407 stock into civilair.
No world writing, route activation, or import of a separate save.
"""
import argparse,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
BASE='127bf13f533179e39631dc0d0176e6d3c33c7412f451eb8cca34654a52982182'
UNIFIED='a0245af7a570ed58d2ab5004f06e2e58e413ad802399b0f50537880bb404f1ab'
WITNESS='4c3a97ea704256b73337a3452f24489570037f33a13104476b9ff93e787ad59f'
ANCHOR=(4608,80,40)
SEED_MIN=(-10,-1,-10);SEED_MAX=(10,15,15)
ARENA_MIN=(4573,79,-100);ARENA_MAX=(4643,155,100)
SIGNS=(("DIRIGEABLE","Monte les marches","Saute le vide","A bord : 2 leviers"),("DEPLOIEMENT","2 chauffages","2 moteurs : avance","1 moteur : tourne"))

def need(ok):
    if not ok:raise ValueError('airship plan refused')
def pinned(path,sha):
    need(path.is_file() and not path.is_symlink() and path.resolve()==path and path.stat().st_nlink==1)
    raw=path.read_bytes();need(len(raw)<200000 and hashlib.sha256(raw).hexdigest()==sha);return raw
def inside(p,lo,hi):return all(a<=v<=b for v,a,b in zip(p,lo,hi))
def overlap(a,b,c,d):return all(x<=w and z<=y for x,y,z,w in zip(a,b,c,d))
def place(p):return tuple(a+v for a,v in zip(ANCHOR,p))
def build(root=ROOT):
    base=json.loads(pinned(root/'experiments/crew-airship/balanced/crew-airship-balanced-fixture.json',BASE));u=json.loads(pinned(root/'lab/playable/unified/plan.json',UNIFIED));pinned(root/'tests/airship-pilot407-native/src/fr/tlc/crewair/CrewAirshipDockNative.java',WITNESS)
    need(base['schema']==2 and base['activation'] is False and base['blocks']==687 and len(base['cells'])==687)
    hull={(v['x'],v['y'],v['z']):v['state'] for v in base['cells']};need(len(hull)==687)
    def add(p,s):need(p not in hull);hull[p]=s
    for x in (-1,0,1):add((x,12,0),'minecraft:spruce_planks')
    add((0,13,0),'simulated:docking_connector[facing=up,powered=false]');add((1,13,0),'minecraft:lever[face=floor,facing=north,powered=false]')
    for side in (-1,1):
        inv=(side*7,4,0);need(hull[inv]=='minecraft:lever[face=ceiling,facing=north,powered=true]');hull[inv]='minecraft:redstone_torch[lit=true]'
        add((side,1,-5),'minecraft:lever[face=wall,facing=south,powered=false]')
        add((side,1,-7),'create:redstone_link[facing=north,powered=false,receiver=false]')
        add((side*7,3,-1),'create:redstone_link[facing=north,powered=false,receiver=true]')
    need(len(hull)==698 and all(inside(p,(-7,0,-7),(7,13,7)) for p in hull))
    quay={(0,y,z):'minecraft:spruce_planks' for z in range(8,11) for y in (0,1)}
    quay[(0,0,11)]='minecraft:spruce_planks'
    stair='minecraft:spruce_stairs[facing=north,half=bottom,shape=straight,waterlogged=false]'
    quay[(0,1,11)]=quay[(0,0,12)]=stair
    for i in range(2):quay[(1,0,12+i)]='minecraft:oak_sign[rotation=0,waterlogged=false]'
    need(len(quay)==11 and not (hull.keys()&quay.keys()) and all(inside(p,SEED_MIN,SEED_MAX) for p in (*hull,*quay)))
    need((0,1,6) in hull and (0,1,7) not in hull and (0,1,7) not in quay and (0,1,8) in quay)
    entries=[place((0,0,14)),place((-2,0,14))];need(all(inside(p,place(SEED_MIN),place(SEED_MAX)) for p in entries))
    slots=[s for s in u['stations'] if s['id']=='civilair'];need(len(slots)==1);slot=slots[0];need(slot['dimension']=='minecraft:overworld' and inside(ARENA_MIN,slot['min'],slot['max']) and inside(ARENA_MAX,slot['min'],slot['max']))
    for s in u['stations']:
        if s['id']!='civilair' and s['dimension']=='minecraft:overworld':need(not overlap(ARENA_MIN,ARENA_MAX,s['min'],s['max']))
    # Existing real civilian stocks at x4046..4145. No overlap with their room or tickets.
    need(not overlap(ARENA_MIN,ARENA_MAX,(4046,69,-22),(4145,90,33)))
    lo,hi=place(SEED_MIN),place(SEED_MAX);chunks=[[x,z] for x in range(lo[0]//16,hi[0]//16+1) for z in range(lo[2]//16,hi[2]//16+1)];need(len(chunks)==6)
    def rows(m):return [{'x':p[0],'y':p[1],'z':p[2],'state':m[p]} for p in sorted(m)]
    return {'schema':1,'activation':False,'station':'civilair','variant':'crew-airship','source_base_sha256':BASE,'source_witness_sha256':WITNESS,'unified_plan_sha256':UNIFIED,'anchor':list(ANCHOR),'seed_min':list(lo),'seed_max':list(hi),'arena_min':list(ARENA_MIN),'arena_max':list(ARENA_MAX),'chunks':chunks,'entry':list(entries[0]),'return':list(entries[1]),'hull':rows(hull),'quay':rows(quay),'signs':[list(q) for q in SIGNS],'motor_rpm':256,'heat_knob':91,'ledger_before':3,'ledger_after':4}
def output(root=ROOT):return (json.dumps(build(root),ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--check',type=Path);a.add_argument('--out',type=Path);ns=a.parse_args();need((ns.check is None)!=(ns.out is None));raw=output();
    if ns.check:need(ns.check.read_bytes()==raw)
    else:
        with ns.out.open('xb') as f:f.write(raw)
    print('TLC_CREW_AIRSHIP_PLAN_OK hull=698 quay=11 chunks=6 ledger=3_to_4 routes=0 activation=0 sha256='+hashlib.sha256(raw).hexdigest())

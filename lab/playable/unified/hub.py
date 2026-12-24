"""Compile an inert Minecraft 1.21.1 hub candidate; no launch or authorization."""
import argparse, io, json, re, zipfile
from itertools import combinations
from pathlib import Path
from audit import ROOT, need, load_json

HERE=Path(__file__).parent
NS='tlc_unified'
STATE=NS+':state'
OVERWORLD='minecraft:overworld'


def point(p):
    return isinstance(p,list) and len(p)==3 and all(type(v) is int for v in p)


def contains(box,p):
    return all(a<=v<=b for a,v,b in zip(box['min'],p,box['max']))


def disjoint(a,b):
    # Inclusive boxes: touching cells also conflict.
    return any(x<y or z<w for w,x,y,z in zip(a['min'],a['max'],b['min'],b['max']))


def validate(plan,catalog):
    need(plan['schema']==1 and plan['scope']=='synthetic-unified-lab-source-only','scope')
    hub=plan['hub'];stations=plan['stations']
    need(hub=={'min':[-30,70,-30],'max':[30,76,30],'arrival':[0,71,5]},'hub pin')
    need(1<=len(stations)<=24,'station count')
    # Landing floor must be plain stone and headroom clear, never a station's
    # pad/sign cell, perimeter, or an adjacent protruding fence.
    hx,hy,hz=hub['arrival']
    pads={(-20+10*(n%5),-20+10*(n//5)) for n in range(len(stations))}
    occupied=pads|{(x,z-1) for x,z in pads}
    need(-29<hx<29 and -29<hz<29 and (hx,hz) not in occupied,'hub arrival overlaps pad, sign or perimeter')
    ids=[s['id'] for s in stations]
    need(len(ids)==len(set(ids)) and all(re.fullmatch(r'[a-z][a-z0-9-]{0,20}',p) for p in ids),'station ids')
    covers={c for s in stations for c in s['covers']}
    need(covers=={c['id'] for c in catalog['stations']},'catalog coverage')
    for s in stations:
        need(point(s['min']) and point(s['max']) and all(a<=b for a,b in zip(s['min'],s['max'])),'box')
        need(all(-8192<=v<=8192 for v in s['min']+s['max']) and -64<=s['min'][1]<=s['max'][1]<=319,'bounds')
        need(re.fullmatch(r'[a-z0-9_]+:[a-z0-9_/]+',s['dimension']),'dimension')
        need(isinstance(s['label'],str) and 1<=len(s['label'])<=20 and '\n' not in s['label'],'label')
        need(s['issues'] and all(type(i) is int and i>0 for i in s['issues']),'issues')
        need(('arrival' in s)==('return' in s),'route pair')
        if 'arrival' in s:
            need(s['id'] in {'create','rail'} and s['dimension']==OVERWORLD,'unreviewed route')
            for k in ('arrival','return'):
                need(point(s[k]) and all(contains(s,[s[k][0],s[k][1]+dy,s[k][2]]) for dy in (-1,0,1)),'route bounds')
            need(s['arrival']!=s['return'],'return collision')
        need(s['dimension']!=OVERWORLD or disjoint(s,hub),'hub overlap')
    for a,b in combinations(stations,2):
        need(a['dimension']!=b['dimension'] or disjoint(a,b),'station overlap '+a['id']+'/'+b['id'])
    return True


def xyz(p):return ' '.join(map(str,p))


def selector(p):
    x,y,z=p
    return f'@s[x={x},y={y},z={z},dx=0,dy=2,dz=0,type=minecraft:player]'


def sign(p,label):
    # JSON inside native SNBT strings; ensure_ascii avoids encoding issues.
    messages=[label,'Banc en attente','Preuve requise','']
    snbt=','.join("'"+json.dumps({'text':t},ensure_ascii=False,separators=(',',':')).replace('\\','\\\\').replace("'","\\'")+"'" for t in messages)
    return f'setblock {xyz(p)} minecraft:oak_sign[rotation=0]{{front_text:{{messages:[{snbt}]}}}}'


def route(source,target,id,returning=False):
    # A host must first prove the exact native destination, bounds, identity,
    # no riders and AABB clearance. The datapack itself is not that host.
    floor=[target[0],target[1]-1,target[2]];head=[target[0],target[1]+1,target[2]]
    expected='minecraft:smooth_stone'
    return '\n'.join([
        f'execute unless dimension {OVERWORLD} run return 0',
        f'execute unless data storage {STATE} {{authorized:1b,revision:1,hub_built:1b,armed:1b,ready:{{{id}:1b}}}} run return 0',
        f'execute unless entity {selector(source)} run return 0',
        f'execute unless block {xyz(floor)} {expected} run return 0',
        f'execute unless block {xyz(target)} minecraft:air run return 0',
        f'execute unless block {xyz(head)} minecraft:air run return 0',
        # Secondary selector check only. Native host must enforce full AABB.
        f'execute if entity @e[x={target[0]},y={target[1]},z={target[2]},dx=0,dy=2,dz=0] run return 0',
        f'tp @s {target[0]+0.5} {target[1]} {target[2]+0.5}',
    ])+'\n'


def compile_hub(plan,catalog):
    validate(plan,catalog)
    files={'pack.mcmeta':json.dumps({'pack':{'pack_format':48,'description':'TLC hub candidate - not player-qualified'}})+'\n'}
    base='data/'+NS+'/function/'
    install=[f'execute unless dimension {OVERWORLD} run return 0',
             f'execute unless data storage {STATE} {{authorized:1b,revision:1}} run return 0',
             f'execute if data storage {STATE} {{hub_attempted:1b}} run return 0',
             'execute if entity @a run return 0',
             'execute if entity @e[x=-30,y=70,z=-30,dx=60,dy=6,dz=60] run return 0']
    # Never overwrite previously placed blocks, and consume attempt before writes.
    for x in range(-30,31):
        for z in range(-30,31):
            for y in range(70,74):
                install.append(f'execute unless block {x} {y} {z} minecraft:air run return 0')
    install += [f'data modify storage {STATE} hub_attempted set value 1b',
                'fill -30 70 -30 30 70 30 minecraft:smooth_stone']
    for edge in ['-30 71 -30 30 71 -30','-30 71 30 30 71 30','-30 71 -30 -30 71 30','30 71 -30 30 71 30']:
        install.append('fill '+edge+' minecraft:oak_fence')
    ticks=[]
    for n,s in enumerate(plan['stations']):
        x=-20+10*(n%5);z=-20+10*(n//5);p=[x,71,z]
        # All stations start visibly closed. The future host independently
        # verifies fixtures and updates marker, signs and pads before enabling.
        install.append(f'setblock {x} 70 {z} minecraft:gray_concrete')
        install.append(sign([x,71,z-1],s['label']))
        if 'arrival' in s:
            id=s['id'];key=id.replace('-','_')
            for direction,src,dst in [('enter',p,s['arrival']),('return',s['return'],plan['hub']['arrival'])]:
                fn=f'{direction}_{key}'
                files[base+fn+'.mcfunction']=route(src,dst,key,direction=='return')
                ticks.append(f'execute as @a at @s if dimension {OVERWORLD} if entity {selector(src)} run function {NS}:{fn}')
    # Completion marker intentionally NOT called 'ready' and never arm here.
    install.append(f'data modify storage {STATE} hub_built set value 1b')
    files[base+'install_hub.mcfunction']='\n'.join(install)+'\n'
    files[base+'tick.mcfunction']=f'execute unless data storage {STATE} {{authorized:1b,revision:1,hub_built:1b,armed:1b}} run return 0\n'+'\n'.join(ticks)+'\n'
    files['data/minecraft/tags/function/tick.json']=json.dumps({'values':[NS+':tick']})+'\n'
    return files


def build(plan,catalog):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as archive:
        for name,content in sorted(compile_hub(plan,catalog).items()):
            member=zipfile.ZipInfo(name);member.create_system=3;member.external_attr=0o100644<<16
            archive.writestr(member,content.encode('utf-8'),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return out.getvalue()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);args=p.parse_args()
    plan=load_json(HERE/'plan.json');catalog=load_json(ROOT/'lab/playable/stations.json')
    result=build(plan,catalog)
    if args.out:
        with args.out.open('xb') as f:f.write(result)
    print(f'TLC_UNIFIED_HUB_SOURCE_PASS stations={len(plan["stations"])} routes=2 armed=0 native=0 bytes={len(result)}')

if __name__=='__main__':main()

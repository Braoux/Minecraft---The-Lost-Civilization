#!/usr/bin/env python3
"""Project two bounded author drainage windows over one full aligned seam; off-game only."""
import importlib.util
import json
from pathlib import Path
import sys

SPEC=importlib.util.spec_from_file_location('atlas_drainage_review',
                                           Path(__file__).with_name('atlas-drainage-review.py'))
D=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(D)
MAX_INPUT=2*D.MAX_INPUT+16384

def composition(doc):
    D.fields(doc,'version axis retained addition joins')
    D.need(D.integer(doc['version'],1,1) and doc['axis'] in ('east','south'))
    axis=doc['axis']
    windows={}
    for role in ('retained','addition'):
        item=doc[role];D.fields(item,'expected_evidence diagram')
        diagram=item['diagram']; verdict=D.review(diagram)
        D.need(verdict['evidence']==item['expected_evidence'])
        windows[role]=(diagram,verdict)
    a,va=windows['retained']; b,vb=windows['addition']
    D.need(all(a['context'][k]==b['context'][k] for k in ('world_pin','dimension','revision'))
           and a['sea_level']==b['sea_level'])
    aw,ah=a['grid']['width'],a['grid']['height']
    bw,bh=b['grid']['width'],b['grid']['height']
    if axis=='east':
        D.need(ah==bh and aw+bw<=D.MAX_SIDE)
        w,h,delta,length=aw+bw,ah,(aw,0),ah
        faces=('east','west')
    else:
        D.need(aw==bw and ah+bh<=D.MAX_SIDE)
        w,h,delta,length=aw,ah+bh,(0,ah),aw
        faces=('south','north')
    side=('retained','addition')
    paired=[]
    for n in range(length):
        if axis=='east':
            paired.append(((aw-1,n),(0,n)))
        else:
            paired.append(((n,ah-1),(n,0)))
    local=[{tuple(row['at']):row for row in d['tiles']} for d in (a,b)]
    internal={}
    for n,coords in enumerate(paired):
        for i in (0,1):
            row=local[i][coords[i]]
            if row['face']==faces[i]:
                internal[(i,n)]=row
    joins=doc['joins'];D.need(type(joins) is list and len(joins)<=length*2)
    selected={}
    def unique(i,x):return ('r-' if i==0 else 'a-')+x
    # #229 IDs are capped at 32. Prefixing to prevent accidental name alias holds overly long inputs.
    for d in (a,b):
        D.need(all(len(row['id'])<=30 and (row['basin'] is None or len(row['basin'])<=30)
                   for row in d['tiles']))
    for j in joins:
        D.fields(j,'from_side slot')
        D.need(j['from_side'] in side and D.integer(j['slot'],0,length-1))
        i=side.index(j['from_side']);n=j['slot'];key=(i,n)
        D.need(key in internal and key not in selected and internal[key]['kind']=='extension-exit')
        start=internal[key];dest=local[1-i][paired[n][1-i]]
        D.need(dest['height']<=start['height'])
        selected[key]=unique(1-i,dest['id'])
    unjoined=set(internal)-set(selected)
    seal=D.digest({'version':1,'axis':axis,'retained':va['evidence'],'addition':vb['evidence'],
                   'joins':sorted([[i,n] for i,n in selected])})
    if unjoined:
        # A terminal facing an internal seam is never silently interpreted as coastal or closed.
        return {'version':1,'status':'held-unpaired-seam','tiles':w*h,'joins':len(selected),
                'unpaired_internal_outlets':len(unjoined),'evidence':seal,'authority':'none'}
    replacement={(i,internal[(i,n)]['id']):target for (i,n),target in selected.items()}
    combined=[]
    for i,d in enumerate((a,b)):
        dx,dz=(0,0) if i==0 else delta
        for row in d['tiles']:
            target=replacement.get((i,row['id']))
            r=dict(row,id=unique(i,row['id']),at=[row['at'][0]+dx,row['at'][1]+dz])
            if target is not None:
                r.update(kind='flow',receiver=target,face=None)
            elif r['receiver'] is not None:
                r['receiver']=unique(i,r['receiver'])
            if r['basin'] is not None:
                r['basin']=unique(i,r['basin'])
            combined.append(r)
    ctx=dict(a['context'],relief_pin=D.digest([a['context']['relief_pin'],b['context']['relief_pin']]))
    joined=D.review(dict(version=1,context=ctx,grid=dict(width=w,height=h),sea_level=a['sea_level'],tiles=combined))
    return {'version':1,'status':joined['status'],'tiles':w*h,'joins':len(selected),
            'held_tiles':joined['held_tiles'],'unpaired_internal_outlets':0,
            'evidence':seal,'authority':'none'}

if __name__=='__main__':
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);D.need(len(raw)<=MAX_INPUT)
        print(json.dumps(composition(json.loads(raw.decode('utf-8'),object_pairs_hook=D.pairs)),sort_keys=True))
    except (ValueError,TypeError,RecursionError):
        print('drainage seam refused',file=sys.stderr)
        raise SystemExit(2)

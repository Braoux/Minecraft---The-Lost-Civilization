"""Bounded off-game consistency check for an author-declared drainage diagram."""
import hashlib
import json
import re
import sys
from collections import Counter

ID=re.compile(r"[a-z][a-z0-9-]{0,31}")
PIN=re.compile(r"[0-9a-f]{64}")
DIM=re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+")
MAX_INPUT,MAX_SIDE=262144,32
FACES=("north","east","south","west")
TERMINALS=("ocean","closed-lake","closed-sink","unknown-exit","extension-exit")


def need(ok):
    if not ok: raise ValueError("invalid drainage author diagram")


def fields(x,names):
    need(type(x) is dict and x.keys()==set(names.split()))


def valid(x,pattern):
    return type(x) is str and pattern.fullmatch(x) is not None


def integer(x,low,high):
    return type(x) is int and low<=x<=high


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,
                                     allow_nan=False).encode()).hexdigest()


def outward(face,x,z,w,h):
    return (face=="north" and z==0 or face=="east" and x==w-1
         or face=="south" and z==h-1 or face=="west" and x==0)


def review(d):
    fields(d,"version context grid sea_level tiles")
    need(integer(d["version"],1,1) and integer(d["sea_level"],-4096,4096))
    context=d["context"];fields(context,"world_pin relief_pin dimension revision")
    need(valid(context["world_pin"],PIN) and valid(context["relief_pin"],PIN)
         and type(context["dimension"]) is str and len(context["dimension"])<=128
         and valid(context["dimension"],DIM) and integer(context["revision"],0,2147483647))
    grid=d["grid"];fields(grid,"width height")
    w,h=grid["width"],grid["height"]
    need(integer(w,2,MAX_SIDE) and integer(h,2,MAX_SIDE))
    rows=d["tiles"];need(type(rows) is list and len(rows)==w*h)
    by_id={}; positions=set();closed_names=set()
    for r in rows:
        fields(r,"id at height kind receiver face basin")
        i,pos,height,kind,target,face,label=(r[k] for k in ("id","at","height","kind","receiver","face","basin"))
        need(valid(i,ID) and i not in by_id and integer(height,-4096,4096)
             and type(pos) is list and len(pos)==2 and integer(pos[0],0,w-1) and integer(pos[1],0,h-1)
             and tuple(pos) not in positions)
        positions.add(tuple(pos));by_id[i]=r
        if kind=="flow":
            need(valid(target,ID) and target!=i and face is None and label is None)
        elif kind in ("ocean","unknown-exit","extension-exit"):
            need(target is None and label is None and face in FACES and outward(face,*pos,w,h))
            if kind=="ocean":need(height==d["sea_level"])
        elif kind in ("closed-lake","closed-sink"):
            need(target is None and face is None and valid(label,ID) and label not in closed_names)
            closed_names.add(label)
        else:
            need(False)
    for r in by_id.values():
        dest=r["receiver"]
        if dest is not None:
            need(dest in by_id)
            down=by_id[dest]
            x,z=r["at"];u,v=down["at"]
            need(abs(u-x)+abs(v-z)==1 and down["height"]<=r["height"])
    resolved={}
    for start in by_id:
        path=[];visiting=set();at=start
        while at not in resolved:
            need(at not in visiting)
            visiting.add(at);path.append(at)
            dest=by_id[at]["receiver"]
            if dest is None:
                resolved[at]=at
                break
            at=dest
        terminal=resolved[at]
        for q in path:resolved[q]=terminal
    counts=Counter(resolved.values())
    groups={k:dict(terminals=0,contributing_tiles=0,largest=None) for k in TERMINALS}
    for terminal,count in counts.items():
        g=groups[by_id[terminal]["kind"]]
        g["terminals"]+=1;g["contributing_tiles"]+=count
        g["largest"]=count if g["largest"] is None else max(g["largest"],count)
    held=groups["unknown-exit"]["contributing_tiles"]+groups["extension-exit"]["contributing_tiles"]
    return dict(version=1,status="held-open-drainage" if held else "diagram-consistent",
                tiles=len(by_id),groups=groups,held_tiles=held,authority="none",
                evidence=digest(dict(d,tiles=sorted(rows,key=lambda x:x["id"]))))


def pairs(items):
    result={}
    for k,v in items:
        need(k not in result)
        result[k]=v
    return result


if __name__=="__main__":
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        print(json.dumps(review(json.loads(raw.decode("utf-8"),object_pairs_hook=pairs)),sort_keys=True))
    except (ValueError,TypeError,RecursionError):
        print("invalid drainage author diagram",file=sys.stderr)
        raise SystemExit(2)

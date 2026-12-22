"""Compile scoped synthetic observations to an atlas-network-plan v1 graph."""
import hashlib
import json
import re
import sys

LAYERS = ("relief","hydrology","protection","exposure")
COSTS = ("length","earthwork","structures","exposure")
MAX_ROWS, MAX_STEPS, MAX_ROUTE_SAMPLES, MAX_INPUT = 4096, 257, 16384, 1048576
IDENT = re.compile(r"[a-z][a-z0-9-]{0,31}")
PIN = re.compile(r"[0-9a-f]{64}")
DIM = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+")


def need(ok):
    if not ok:
        raise ValueError("invalid observed profile input")


def fields(x, keys):
    need(type(x) is dict and x.keys() == set(keys.split()))


def valid(x, pattern):
    return type(x) is str and pattern.fullmatch(x) is not None


def integer(x, low, high):
    return type(x) is int and low <= x <= high


def position(x):
    need(type(x) is list and len(x) == 2 and all(integer(v,-30000000,30000000) for v in x))
    return tuple(x)


def pin(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",",":"), ensure_ascii=True,
                                     allow_nan=False).encode()).hexdigest()


def layer_pins(scope, cols):
    """Fixture constructor helper. A matching pin is coherence, not provenance."""
    return {k:pin({"scope":scope,"layer":k,"values":[[list(p),row[k]] for p,row in sorted(cols.items())]})
            for k in LAYERS}


def compile_profiles(doc):
    fields(doc,"version scope layers observations nodes routes origin destination profile")
    need(integer(doc["version"],1,2))
    directional_costs=doc["version"]==2
    scope=doc["scope"]; fields(scope,"world dimension")
    need(valid(scope["world"],PIN) and type(scope["dimension"]) is str
         and len(scope["dimension"])<=128 and valid(scope["dimension"],DIM))
    received=doc["layers"];fields(received," ".join(LAYERS))
    rows=doc["observations"];need(type(rows) is list and 1<=len(rows)<=MAX_ROWS)
    cols={}
    for row in rows:
        fields(row,"at "+" ".join(LAYERS))
        pos=position(row["at"])
        need(pos not in cols and (row["relief"] is None or integer(row["relief"],-64,319))
             and row["hydrology"] in ("dry","wet","unknown")
             and row["protection"] in ("clear","protected","unknown")
             and (row["exposure"] is None or integer(row["exposure"],0,255)))
        cols[pos]=row
    need(received==layer_pins(scope,cols))
    nodes=doc["nodes"];need(type(nodes) is list and 2<=len(nodes)<=64)
    by_name={}
    for n in nodes:
        fields(n,"id at y")
        name, pos=n["id"],position(n["at"])
        need(valid(name,IDENT) and name not in by_name and pos in cols and integer(n["y"],-64,319))
        by_name[name]=(pos,n["y"])
    need(len({p for p,y in by_name.values()})==len(by_name))
    first,last=doc["origin"],doc["destination"]
    need(valid(first,IDENT) and valid(last,IDENT) and first in by_name and last in by_name and first!=last)
    profile=doc["profile"];fields(profile,"id priority max_link max_up max_down max_cut max_fill")
    priority=profile["priority"]; ceilings=profile["max_link"];fields(ceilings," ".join(COSTS))
    need(valid(profile["id"],IDENT) and type(priority) is list and len(priority)==4
         and all(type(k) is str and k in COSTS for k in priority) and len(set(priority))==4
         and all(integer(v,0,100000) for v in ceilings.values())
         and all(integer(profile[k],0,383) for k in ("max_up","max_down","max_cut","max_fill")))
    routes=doc["routes"];need(type(routes) is list and len(routes)<=256)
    ids=set(); links=[]; diagnostics=[]; geometry=[]; samples=0
    for route in routes:
        fields(route,"id from to trace")
        rid,a,b=route["id"],route["from"],route["to"]
        need(valid(rid,IDENT) and rid not in ids and valid(a,IDENT) and valid(b,IDENT)
             and a in by_name and b in by_name and a!=b)
        ids.add(rid)
        trace=route["trace"];need(type(trace) is list and 2<=len(trace)<=MAX_STEPS)
        samples+=len(trace);need(samples<=MAX_ROUTE_SAMPLES)
        path=[]; used=set()
        for step in trace:
            fields(step,"at y")
            pos,y=position(step["at"]),step["y"]
            need(pos in cols and pos not in used and integer(y,-64,319))
            if path:
                old,_=path[-1]
                need(abs(old[0]-pos[0])+abs(old[1]-pos[1])==1)
            path.append((pos,y));used.add(pos)
        need(path[0]==by_name[a] and path[-1]==by_name[b])
        layers=[cols[pos] for pos,_ in path]
        deltas=[j-i for (_,i),(_,j) in zip(path,path[1:])]
        up=max(0,max(deltas));down=max(0,-min(deltas))
        heights=[y-row["relief"] for (_,y),row in zip(path,layers) if row["relief"] is not None]
        cut=sum(-h for h in heights if h<0);fill=sum(h for h in heights if h>0)
        peak_cut=max((max(0,-h) for h in heights),default=0)
        peak_fill=max((max(0,h) for h in heights),default=0)
        wet=[row["hydrology"]=="wet" for row in layers]
        spans=sum(v and (i==0 or not wet[i-1]) for i,v in enumerate(wet))
        # v1 includes both endpoints for historical reproducibility. v2 prices
        # directed steps on arrival and hence never counts a split point twice.
        if directional_costs:
            arrivals=[y-row["relief"] for (_,y),row in zip(path[1:],layers[1:]) if row["relief"] is not None]
            charged_cut=sum(-h for h in arrivals if h<0)
            charged_fill=sum(h for h in arrivals if h>0)
            wet_entries=sum(a["hydrology"]=="dry" and b["hydrology"]=="wet"
                            for a,b in zip(layers,layers[1:]))
            exposure=sum(row["exposure"] or 0 for row in layers[1:])
        else:
            charged_cut,charged_fill,wet_entries=cut,fill,spans
            exposure=sum(row["exposure"] or 0 for row in layers)
        protections={row["protection"] for row in layers}
        water={row["hydrology"] for row in layers}
        unknown_geometry=len(heights)!=len(path) or any(row["exposure"] is None for row in layers)
        protection="protected" if "protected" in protections else "unknown" if "unknown" in protections else "clear"
        hydrology="unknown" if "unknown" in water else "unreviewed" if "wet" in water else "clear"
        steep=up>profile["max_up"] or down>profile["max_down"]
        deep=peak_cut>profile["max_cut"] or peak_fill>profile["max_fill"]
        over=steep or deep
        metrics=dict(length=len(path)-1,earthwork=charged_cut+charged_fill,structures=wet_entries,exposure=exposure)
        reasons=[]
        if unknown_geometry: reasons.append("unknown-relief-or-exposure")
        if protection!="clear": reasons.append("protection-"+protection)
        if hydrology!="clear": reasons.append("hydrology-"+hydrology)
        if steep: reasons.append("directional-slope")
        if deep: reasons.append("column-height-threshold")
        if any(metrics[k]>ceilings[k] for k in COSTS): reasons.append("cost-threshold")
        links.append(dict(id=rid, **{"from":a,"to":b},
            ground="unknown" if unknown_geometry else "span-review" if spans else "ground-profile-candidate",
            protection=protection,hydrology=hydrology,profile=profile["id"],
            compatibility="unknown" if unknown_geometry else "incompatible" if over else "compatible",costs=metrics))
        diagnostics.append(dict(id=rid,cut=cut,fill=fill,climb=sum(max(v,0) for v in deltas),
            descent=sum(max(-v,0) for v in deltas),max_up=up,max_down=down,
            peak_cut=peak_cut,peak_fill=peak_fill,wet_runs=spans,
            metrics_complete=not unknown_geometry and "unknown" not in water,reasons=reasons))
        if directional_costs:
            diagnostics[-1].update(charged_cut=charged_cut,charged_fill=charged_fill,wet_entries=wet_entries)
        geometry.append(dict(id=rid, **{"from":a,"to":b}, path=path))
    graph=dict(version=1,nodes=sorted(by_name),links=sorted(links,key=lambda x:x["id"]),origin=first,destination=last,
               profile=dict(id=profile["id"],priority=priority.copy(),max_link=dict(ceilings)))
    evidence=dict(scope=scope,layers=received,profile=profile,nodes=sorted(by_name.items()),
                  routes=sorted(geometry,key=lambda x:x["id"]),graph=graph)
    meta={}
    if directional_costs:
        meta=dict(version=2,cost_model="directed-arrival")
        evidence.update(meta)
    return dict(graph=graph,evidence=pin(evidence),diagnostics=sorted(diagnostics,key=lambda x:x["id"]),**meta)


def unique(items):
    result={}
    for k,v in items:
        need(k not in result)
        result[k]=v
    return result


if __name__=="__main__":
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        print(json.dumps(compile_profiles(json.loads(raw.decode("utf-8"), object_pairs_hook=unique)),sort_keys=True))
    except (ValueError,RecursionError):
        print("invalid observed profile input",file=sys.stderr)
        raise SystemExit(2)

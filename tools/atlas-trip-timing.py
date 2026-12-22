"""Bounded off-game evidence matrix for excursion timing; never predicts durations."""
import hashlib
import json
import re
import sys

PHASES=("outbound","stop","return")
TIERS=("geometry-only","synthetic-fixture","native-no-player","human-observed")
IDENT=re.compile(r"[a-z][a-z0-9-]{0,31}")
DIGEST=re.compile(r"[0-9a-f]{64}")
MAX_MS=14_400_000
MAX_RUNS=64
MAX_INPUT=65536


def need(ok):
    if not ok:
        raise ValueError("invalid or incomparable timing evidence")


def fields(x, keys):
    need(type(x) is dict and x.keys()==set(keys.split()))


def valid(x, pattern):
    return type(x) is str and pattern.fullmatch(x) is not None


def integer(x, low, high):
    return type(x) is int and low<=x<=high


def pin(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,
                                     allow_nan=False).encode()).hexdigest()


def summary(values):
    if not values:
        return {"n":0,"min_ms":None,"median_ms_x2":None,"max_ms":None}
    a=sorted(values)
    i=len(a)//2
    twice=a[i]*2 if len(a)%2 else a[i-1]+a[i]
    return {"n":len(a),"min_ms":a[0],"median_ms_x2":twice,"max_ms":a[-1]}


def matrix(doc):
    fields(doc,"version context runs")
    need(integer(doc["version"],1,1))
    context=doc["context"];fields(context,"world_pin route_pin protocol medium variant party_size")
    need(valid(context["world_pin"],DIGEST) and valid(context["route_pin"],DIGEST)
         and all(valid(context[k],IDENT) for k in ("protocol","medium","variant"))
         and integer(context["party_size"],1,8))
    context_pin=pin(context)
    runs=doc["runs"];need(type(runs) is list and len(runs)<=MAX_RUNS)
    seen=set()
    stats={k:dict(runs=0,missing={p:0 for p in PHASES},not_contiguous=0,
                  durations={p:[] for p in PHASES},totals=[],deltas=[]) for k in TIERS}
    for run in runs:
        fields(run,"id context_pin tier intervals")
        id,tier=run["id"],run["tier"]
        need(valid(id,IDENT) and id not in seen and run["context_pin"]==context_pin and tier in TIERS)
        seen.add(id)
        intervals=run["intervals"];fields(intervals," ".join(PHASES))
        item=stats[tier];item["runs"]+=1
        previous_end=None
        complete=True
        contiguous=True
        for phase in PHASES:
            v=intervals[phase]
            if v is None:
                item["missing"][phase]+=1
                complete=False
                continue
            need(tier!="geometry-only" and type(v) is list and len(v)==2 and
                 all(integer(ms,0,MAX_MS) for ms in v) and v[0]<v[1])
            begin,end=v
            if previous_end is not None:
                need(previous_end<=begin)
                contiguous=contiguous and previous_end==begin
            previous_end=end
            item["durations"][phase].append(end-begin)
        if complete and contiguous:
            start,out_end=intervals["outbound"]
            back_start,end=intervals["return"]
            item["totals"].append(end-start)
            item["deltas"].append((end-back_start)-(out_end-start))
        elif complete:
            item["not_contiguous"]+=1
    output={}
    for tier,item in stats.items():
        moments={p:summary(v) for p,v in item["durations"].items()}
        output[tier]=dict(runs=item["runs"],missing=item["missing"],not_contiguous=item["not_contiguous"],
                          phase_ms=moments,whole_trip_ms=summary(item["totals"]),
                          return_minus_outbound_ms=summary(item["deltas"]))
    return dict(version=1,context_pin=context_pin,tiers=output,authority="none")


def unique(items):
    result={}
    for k,v in items:
        need(k not in result)
        result[k]=v
    return result


if __name__=="__main__":
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        print(json.dumps(matrix(json.loads(raw.decode("utf-8"), object_pairs_hook=unique)),sort_keys=True))
    except (ValueError,TypeError,RecursionError):
        print("invalid or incomparable timing evidence",file=sys.stderr)
        raise SystemExit(2)

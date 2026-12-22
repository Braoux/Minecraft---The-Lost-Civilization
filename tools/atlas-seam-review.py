"""Bounded off-game review of a full lisière between two small synthetic windows."""
import hashlib
import json
import re
import sys

LAYERS=("relief","hydrology","resources","structures")
DIGEST=re.compile(r"[0-9a-f]{64}")
DIM=re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+")
MAX_INPUT=131072
MAX_SIDE=8
MAX_ARCHIVE=268435456


def need(ok):
    if not ok:
        raise ValueError("invalid seam review input")


def fields(x,names):
    need(type(x) is dict and x.keys()==set(names.split()))


def valid(x,pattern):
    return type(x) is str and pattern.fullmatch(x) is not None


def integer(x,low,high):
    return type(x) is int and low<=x<=high


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,
                                     allow_nan=False).encode()).hexdigest()


def validate_manifest(m):
    fields(m,"world dimension production window revision archive archive_bytes layers")
    need(all(valid(m[k],DIGEST) for k in ("world","production","archive"))
         and type(m["dimension"]) is str and len(m["dimension"])<=128 and valid(m["dimension"],DIM)
         and integer(m["revision"],0,2147483647) and integer(m["archive_bytes"],1,MAX_ARCHIVE))
    rect=m["window"]
    need(type(rect) is list and len(rect)==4 and all(integer(v,-1875000,1874999) for v in rect[:2])
         and all(integer(v,1,MAX_SIDE) for v in rect[2:]))
    need(rect[0]+rect[2]<=1875000 and rect[1]+rect[3]<=1875000)
    fields(m["layers"]," ".join(LAYERS))
    need(all(valid(v,DIGEST) for v in m["layers"].values()))


def seam_bounds(a,b):
    # v1 admits a whole shared side only; no overlap, corner, partial edge or gap.
    ax,az,aw,ah=(v*16 for v in a)
    bx,bz,bw,bh=(v*16 for v in b)
    if az==bz and ah==bh and (ax+aw==bx or bx+bw==ax):
        pa,pb=(bx-1,bx) if ax+aw==bx else (ax,ax-1)
        return [((pa,z),(pb,z)) for z in range(az,az+ah)]
    if ax==bx and aw==bw and (az+ah==bz or bz+bh==az):
        pa,pb=(bz-1,bz) if az+ah==bz else (az,az-1)
        return [((x,pa),(x,pb)) for x in range(ax,ax+aw)]
    raise ValueError("invalid seam review input")


def layer_pins(manifest, observations):
    # Include complete source context, not only layer payload or generic recipe pin.
    context={k:manifest[k] for k in ("world","dimension","production","window","revision","archive","archive_bytes")}
    return {k:digest({"context":context,"layer":k,"samples":[[list(p),row[k]]
                     for p,row in sorted(observations.items())]}) for k in LAYERS}


def side(side_doc, expected):
    fields(side_doc,"manifest observations")
    m=side_doc["manifest"];validate_manifest(m)
    contents=side_doc["observations"]
    need(type(contents) is list and len(contents)==len(expected))
    allowed=set(expected)
    out={}
    for row in contents:
        fields(row,"at "+" ".join(LAYERS))
        p=row["at"]
        need(type(p) is list and len(p)==2 and all(integer(v,-30000000,29999999) for v in p))
        p=tuple(p)
        need(p in allowed and p not in out
             and (row["relief"] is None or integer(row["relief"],-64,319))
             and row["hydrology"] in ("dry","wet","unknown")
             and all(row[k] in ("present","absent","unknown") for k in ("resources","structures")))
        out[p]=row
    need(m["layers"]==layer_pins(m,out))
    return out


def review(d):
    fields(d,"version base expected_base_pin retained addition thresholds")
    need(integer(d["version"],1,1))
    base=d["base"];validate_manifest(base)
    need(valid(d["expected_base_pin"],DIGEST) and digest(base)==d["expected_base_pin"])
    old,new=d["retained"],d["addition"]
    for s in (old,new):fields(s,"manifest observations");validate_manifest(s["manifest"])
    a,b=old["manifest"],new["manifest"]
    # Revisions are per window; identical bytes and layers do not establish matching scope.
    need(all(a[k]==b[k]==base[k] for k in ("world","dimension","production")))
    need(a["window"]==base["window"])
    expected=seam_bounds(a["window"],b["window"])
    left=side(old,[p for p,q in expected]);right=side(new,[q for p,q in expected])
    thresholds=d["thresholds"];fields(thresholds,"max_step max_chunks max_archive_bytes")
    need(integer(thresholds["max_step"],0,383) and integer(thresholds["max_chunks"],1,2*MAX_SIDE**2)
         and integer(thresholds["max_archive_bytes"],1,2*MAX_ARCHIVE))
    preserved=a==base
    unknown_height,steps,water=0,[],{"dry_dry":0,"wet":0,"unknown":0}
    witnesses={k:dict(retained_present=0,addition_present=0,unknown_pairs=0) for k in ("resources","structures")}
    for p,q in expected:
        x,y=left[p],right[q]
        if x["relief"] is None or y["relief"] is None:unknown_height+=1
        else:steps.append(abs(x["relief"]-y["relief"]))
        hydro=(x["hydrology"],y["hydrology"])
        water["unknown" if "unknown" in hydro else "wet" if "wet" in hydro else "dry_dry"]+=1
        for k,r in witnesses.items():
            r["retained_present"]+=x[k]=="present"
            r["addition_present"]+=y[k]=="present"
            r["unknown_pairs"]+=x[k]=="unknown" or y[k]=="unknown"
    bad_steps=sum(v>thresholds["max_step"] for v in steps)
    chunks=sum(m["window"][2]*m["window"][3] for m in (a,b))
    nbytes=a["archive_bytes"]+b["archive_bytes"]
    over=chunks>thresholds["max_chunks"] or nbytes>thresholds["max_archive_bytes"]
    if (not preserved or unknown_height or bad_steps or water["wet"] or water["unknown"] or over
        or any(r["unknown_pairs"] for r in witnesses.values())):
        status="held-for-review"
    else:
        status="ready-for-targeted-review"
    return dict(version=1,status=status,authority="none",paired_columns=len(expected),
        input_digest=digest(dict(base=d["expected_base_pin"],retained=a,addition=b,thresholds=thresholds)),
        retained_manifest_equal=preserved,
        relief=dict(unknown_pairs=unknown_height,over_limit_pairs=bad_steps,largest_known_step=max(steps,default=None)),
        hydrology=water,declared_witnesses=witnesses,
        budget=dict(chunks=chunks,declared_archive_bytes=nbytes,over_limit=over,time="unmeasured",ram="unmeasured"),
        archive_bytes_verified=False,native_parity_proven=False)


def pairs(items):
    result={}
    for k,v in items:
        need(k not in result)
        result[k]=v
    return result


if __name__=="__main__":
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        print(json.dumps(review(json.loads(raw.decode("utf-8"), object_pairs_hook=pairs)),sort_keys=True))
    except (ValueError,TypeError,RecursionError):
        print("invalid seam review input",file=sys.stderr)
        raise SystemExit(2)

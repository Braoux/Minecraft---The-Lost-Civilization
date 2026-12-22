"""Author-only compiler for bounded, non-executable campaign text assets.
Only synthetic examples belong in the repository. Never send private input to CI.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import unicodedata

MAX_BYTES=131072
ID=re.compile(r"[a-z][a-z0-9_-]{0,63}")
LOCALE=re.compile(r"[a-z]{2}-[A-Z]{2}")
TYPES={"minecraft:wall_sign","minecraft:written_book","environmental_prop","text_ui_private"}


def need(ok,reason):
    if not ok: raise ValueError(reason)


def shape(obj,keys):
    need(type(obj) is dict and obj.keys()==set(keys.split()),"shape")


def identifier(v):
    return type(v) is str and ID.fullmatch(v) is not None


def text(v,limit,*,newlines=False):
    if type(v) is not str or not v.strip() or len(v)>limit:return False
    return all((c=="\n" and newlines) or unicodedata.category(c) not in {"Cc","Cf","Cs","Zl","Zp"} for c in v)


def unique(items):
    result={}
    for k,v in items:
        need(k not in result,"duplicate-key")
        result[k]=v
    return result


def normalized(raw):
    shape(raw,"schema locale status scope requirements assets limits")
    need(type(raw["schema"]) is int and raw["schema"]==1,"schema")
    need(type(raw["locale"]) is str and LOCALE.fullmatch(raw["locale"]) is not None,"locale")
    need(raw["status"]=="candidate-private","status")
    need(text(raw["scope"],240),"scope")
    limits=raw["limits"]
    need(type(limits) is list and 1<=len(limits)<=32 and all(text(x,500) for x in limits),"limits")
    reqs=raw["requirements"];assets=raw["assets"]
    need(type(reqs) is list and len(reqs)<=256,"requirement-count")
    need(type(assets) is list and 1<=len(assets)<=128,"asset-count")
    requirements={}
    for r in reqs:
        shape(r,"id description state")
        rid=r["id"]
        need(identifier(rid) and rid not in requirements,"requirement-id")
        need(text(r["description"],500) and r["state"]=="unverified","requirement-state")
        requirements[rid]=r
    entries={}
    for a in assets:
        shape(a,"id type interface text condition requires")
        aid=a["id"];kind=a["type"];body=a["text"];req=a["requires"]
        need(identifier(aid) and aid not in requirements and aid not in entries,"asset-id")
        need(type(kind) is str and kind in TYPES,"asset-type")
        need(text(a["interface"],240) and text(a["condition"],500),"author-description")
        need(type(req) is list and len(req)<=20 and all(identifier(x) for x in req)
             and len(set(req))==len(req),"dependencies-shape")
        need(type(body) is list,"text-shape")
        # Conservative authoring caps, not claims about exact Minecraft font widths.
        if kind=="minecraft:wall_sign":
            need(len(body)==4 and all(text(v,18) for v in body),"sign-length")
        elif kind=="minecraft:written_book":
            need(1<=len(body)<=12 and all(text(v,240,newlines=True) and v.count("\n")<=12 for v in body),"book-length")
        elif kind=="text_ui_private":
            need(1<=len(body)<=8 and all(text(v,96) for v in body),"ui-length")
        else:
            need(len(body)==1 and text(body[0],320),"prop-length")
        entries[aid]=a
    declared=set(requirements)|set(entries)
    edges={}
    for aid,a in entries.items():
        need(set(a["requires"])<=declared,"missing-reference")
        edges[aid]=set(a["requires"])&set(entries)
    visited=set()
    while len(visited)<len(entries):
        ready={aid for aid,deps in edges.items() if aid not in visited and deps<=visited}
        need(ready,"asset-cycle");visited|=ready
    return requirements,entries


def compile_pack(raw):
    requirements,entries=normalized(raw)
    ordered=[]
    for aid,a in sorted(entries.items()):
        # Metadata is never automatically rendered, interpreted or executed.
        item={k:a[k] for k in ("id","type","interface","condition","requires")}
        if a["type"]=="environmental_prop":
            item["author_description"]=a["text"][0]
        else:
            item["plain_components"]=[{"text":v} for v in a["text"]]
        ordered.append(item)
    canonical=json.dumps(raw,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8")
    bundle=dict(schema=1,locale=raw["locale"],status="candidate-private-not-installed",
                source_digest=hashlib.sha256(canonical).hexdigest(),
                scope=raw["scope"],requirements=[requirements[x] for x in sorted(requirements)],
                assets=ordered,limits=list(raw["limits"]))
    summary=dict(status="candidate-content-validated",assets=len(entries),
        unresolved_requirements=len(requirements),signs=sum(a["type"]=="minecraft:wall_sign" for a in entries.values()),
        books=sum(a["type"]=="minecraft:written_book" for a in entries.values()),
        author_props=sum(a["type"]=="environmental_prop" for a in entries.values()),
        private_ui=sum(a["type"]=="text_ui_private" for a in entries.values()),installed=False)
    return bundle,summary


class PrivateArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2,"CONTENT_INVALID_OR_OUTPUT_REFUSED\n")


def main():
    parser=PrivateArgumentParser(description="Local authoring validator. Stdout aggregate only.")
    parser.add_argument("--output",type=Path,help="new local private JSON file; no overwrite")
    args=parser.parse_args()
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        need(len(raw)<=MAX_BYTES,"input-limit")
        bundle,summary=compile_pack(json.loads(raw.decode("utf-8"),object_pairs_hook=unique))
        if args.output is not None:
            data=json.dumps(bundle,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n"
            fd=os.open(args.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,"w",encoding="utf-8",newline="\n") as f:f.write(data)
        print(json.dumps(summary,sort_keys=True))
    except (ValueError,TypeError,UnicodeError,RecursionError,OSError) as exc:
        # Never echo text, filenames, IDs, JSON fragments or exception arguments.
        print("CONTENT_INVALID_OR_OUTPUT_REFUSED",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())

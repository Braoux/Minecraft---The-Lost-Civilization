"""Private author diagram of an independently pinned sparse structure source.

Existing structure compiler schema/allowlist, no NBT/pack generation,
Minecraft, world access, collision, visibility or safety qualification.
Approximate SVG only; geometry is confidential, not for reports or GitHub.
"""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import types

COMPILER = "build-author-structure-pack.py"
COMPILER_SHA256 = "00f5e009838110ea39b99973e4a68790a39881f602edf4c87ddf0f69012f541e"
MAX_COMPILER = 128 * 1024
MAX_SVG = 8 * 1024 * 1024
HEX = re.compile(r"[0-9a-f]{64}")
PANEL_W, PANEL_H = 710, 650
MARGIN = 28


def require(ok):
    if not ok:
        raise ValueError("author preview refused")


def pinned_validators():
    # Only the existing trusted compiler at this exact digest is loaded.
    # No user input is executed, no compile_pack/main call, no module cache
    # file, no dynamic dependency discovery or replacement compiler.
    p = Path(__file__).absolute().with_name(COMPILER)
    before = p.lstat()
    require(stat.S_ISREG(before.st_mode) and 0 < before.st_size <= MAX_COMPILER)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(p, flags)
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        require(stat.S_ISREG(opened.st_mode) and os.path.samestat(before, opened))
        raw = stream.read(MAX_COMPILER + 1)
        require(len(raw) == before.st_size <= MAX_COMPILER
                and os.path.samestat(opened, os.fstat(stream.fileno())))
    require(hmac.compare_digest(hashlib.sha256(raw).hexdigest(), COMPILER_SHA256))
    module = types.ModuleType("_tlc_pinned_author_structure_validators")
    module.__file__ = str(p)
    exec(compile(raw, COMPILER, "exec"), module.__dict__)
    return module


def load_source(raw, pin, schema):
    require(type(pin) is str and HEX.fullmatch(pin) is not None
            and 0 < len(raw) <= schema.MAX_SOURCE
            and hmac.compare_digest(hashlib.sha256(raw).hexdigest(), pin))
    value = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=schema.pairs,
                       parse_constant=lambda _: require(False))
    schema.shape(value, "schema namespace structures")
    require(type(value["schema"]) is int and value["schema"] == 1
            and type(value["namespace"]) is str
            and schema.NAMESPACE.fullmatch(value["namespace"]) is not None)
    structures = value["structures"]
    require(type(structures) is list and 1 <= len(structures) <= schema.MAX_ASSETS)
    seen, total, result = set(), 0, []
    for asset in structures:
        schema.shape(asset, "key size cells")
        key = asset["key"]
        require(type(key) is str and schema.KEY.fullmatch(key) is not None and key not in seen)
        seen.add(key)
        size = schema.vec(asset["size"], 1, 32)
        values = asset["cells"]
        require(type(values) is list and 1 <= len(values) <= schema.MAX_CELLS - total)
        cells, positions = [], set()
        for cell in values:
            schema.shape(cell, "pos state")
            pos = schema.vec(cell["pos"], 0, 31)
            require(all(x < n for x, n in zip(pos, size)) and pos not in positions)
            positions.add(pos)
            cells.append((pos, schema.block(cell["state"])))
        total += len(cells)
        result.append((size, tuple(cells)))
    return result


# Approximate schematic swatches, not Minecraft textures or lighting.
WOOD_COLORS = {"oak": (160,128,83), "spruce": (114,81,51), "birch": (207,190,157),
               "jungle": (165,110,88), "acacia": (166,106,65), "dark_oak": (83,59,39),
               "mangrove": (142,72,61), "cherry": (214,165,165)}


def color(state):
    full, props = state
    name = full.removeprefix("minecraft:")
    bare = name.removeprefix("stripped_")
    for wood, rgb in WOOD_COLORS.items():
        if bare in (wood+"_log", wood+"_wood", wood+"_planks", wood+"_slab"):
            base = rgb
            break
    else:
        if "copper" in name:
            base = ((89,151,134) if "oxidized" in name or "weathered" in name else (183,107,79))
        elif "sandstone" in name:
            base = (192,154,112) if "red_" not in name else (177,111,64)
        elif "deepslate" in name or "blackstone" in name or "basalt" in name:
            base = (80,82,88)
        elif "quartz" in name or name.startswith("white_") or name == "calcite":
            base = (222,221,210)
        elif "bricks" in name and not any(x in name for x in ("stone","tuff","deepslate")) or name == "brick_slab":
            base = (165,97,85)
        elif "mossy" in name or "tuff" in name:
            base = (130,139,112)
        elif name == "glass":
            base = (164,202,209)
        elif name == "iron_block":
            base = (189,192,185)
        elif name == "terracotta":
            base = (166,107,86)
        else:
            base = (151,151,151)
    # Stable small variation helps distinguish materials, not textures.
    shift = hashlib.sha256(name.encode("ascii")).digest()[0] % 19 - 9
    return tuple(max(0, min(255, v + shift)) for v in base)


def shade(rgb, factor):
    return "#" + "".join(f"{max(0,min(255,round(v*factor))):02x}" for v in rgb)


def height(y, state):
    props = dict(state[1])
    typ = props.get("type")
    if typ == "bottom":
        return y, y + 0.5
    if typ == "top":
        return y + 0.5, y + 1
    return y, y+1


def polygon(points, fill):
    pairs = " ".join(f"{x:.2f},{y:.2f}" for x,y in points)
    return f'<polygon points="{pairs}" fill="{fill}" stroke="#262b31" stroke-width="0.55" stroke-linejoin="round"/>'


def oblique(size, cells, reverse, panel):
    sx, sy, sz = size
    # Project full declared volume, not guessed site or placement; fit panel.
    def raw(u,v,y):
        return u-v, (u+v)*0.46-y
    ext = [raw(u,v,y) for u in (0,sx) for v in (0,sz) for y in (0,sy)]
    minx,maxx = min(a for a,b in ext),max(a for a,b in ext)
    miny,maxy = min(b for a,b in ext),max(b for a,b in ext)
    scale = min((PANEL_W-2*MARGIN)/(maxx-minx), (PANEL_H-2*MARGIN-32)/(maxy-miny))
    ox = panel*PANEL_W + (PANEL_W-(maxx-minx)*scale)/2-minx*scale
    oy = 44+(PANEL_H-44-(maxy-miny)*scale)/2-miny*scale
    def point(u,v,y):
        a,b = raw(u,v,y);return ox+a*scale,oy+b*scale
    transformed=[]
    for (x,y,z),state in cells:
        u,v=(sx-1-x,sz-1-z) if reverse else (x,z)
        low,high=height(y,state)
        transformed.append((u,v,low,high,state))
    # Approximate painter order only, not a visibility/collision algorithm.
    out=[]
    for u,v,low,high,state in sorted(transformed,key=lambda t:(t[0]+t[1],t[2],t[0],t[1])):
        rgb=color(state)
        p0,p1,p2,p3 = point(u,v,high),point(u+1,v,high),point(u+1,v+1,high),point(u,v+1,high)
        q1,q2,q3 = point(u+1,v,low),point(u+1,v+1,low),point(u,v+1,low)
        out.append(polygon([p1,p2,q2,q1],shade(rgb,0.70)))
        out.append(polygon([p2,p3,q3,q2],shade(rgb,0.82)))
        out.append(polygon([p0,p1,p2,p3],shade(rgb,1.08)))
    return out


def top_view(size,cells,panel):
    sx,_,sz=size
    scale=min((PANEL_W-2*MARGIN)/sx,(PANEL_H-2*MARGIN-32)/sz)
    ox=panel*PANEL_W+(PANEL_W-sx*scale)/2
    oy=44+(PANEL_H-44-sz*scale)/2
    columns={}
    for (x,y,z),state in cells:
        _,high=height(y,state)
        if (x,z) not in columns or high>columns[(x,z)][0]:
            columns[(x,z)]=(high,state)
    out=[f'<rect x="{ox:.2f}" y="{oy:.2f}" width="{sx*scale:.2f}" height="{sz*scale:.2f}" fill="#f3f0e9" stroke="#82868c"/>']
    for (x,z),(_,state) in sorted(columns.items()):
        fill=shade(color(state),1)
        out.append(f'<rect x="{ox+x*scale:.2f}" y="{oy+z*scale:.2f}" width="{scale:.2f}" height="{scale:.2f}" fill="{fill}" stroke="#262b31" stroke-width="0.55"/>')
    return out


def diagram(size,cells):
    width=PANEL_W*3
    labels=("Vue oblique A","Vue oblique B","Vue de dessus (cellule haute)")
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{PANEL_H+30}" viewBox="0 0 {width} {PANEL_H+30}">',
         '<rect width="100%" height="100%" fill="#f8f6f1"/>']
    for i,label in enumerate(labels):
        svg.append(f'<rect x="{i*PANEL_W+8}" y="8" width="{PANEL_W-16}" height="{PANEL_H-16}" fill="none" stroke="#a9a49c"/>')
        svg.append(f'<text x="{i*PANEL_W+25}" y="30" fill="#262b31" font-family="sans-serif" font-size="16">{label}</text>')
    svg += oblique(size,cells,False,0)
    svg += oblique(size,cells,True,1)
    svg += top_view(size,cells,2)
    svg.append(f'<text x="20" y="{PANEL_H+18}" fill="#3c444b" font-family="sans-serif" font-size="14">Schéma auteur privé • couleurs et occultations approximatives • aucun rendu ou contrôle Minecraft</text>')
    svg.append("</svg>")
    raw=("\n".join(svg)+"\n").encode("utf-8")
    require(len(raw)<=MAX_SVG)
    return raw


class QuietParser(argparse.ArgumentParser):
    def error(self, _message):
        raise ValueError("author preview refused")


def main():
    parser=QuietParser(description=__doc__)
    parser.add_argument("--source-sha256",required=True)
    parser.add_argument("--asset",type=int,default=1,help="1-based ordinal; no private key in output")
    args=parser.parse_args()
    require(os.name=="posix")
    schema=pinned_validators()
    raw=sys.stdin.buffer.read(schema.MAX_SOURCE+1)
    assets=load_source(raw,args.source_sha256,schema)
    require(1<=args.asset<=len(assets))
    size,cells=assets[args.asset-1]
    result=diagram(size,cells)
    parent=Path(tempfile.mkdtemp(prefix="tlc-author-preview-",dir="/tmp")).absolute()
    require(parent.parent==Path("/tmp") and parent.resolve(strict=True)==parent)
    before=parent.lstat()
    require(stat.S_ISDIR(before.st_mode) and before.st_uid==os.getuid()
            and stat.S_IMODE(before.st_mode)==0o700)
    target=parent/"preview.svg"
    flags=os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0)
    fd=os.open(target,flags,0o600)
    with os.fdopen(fd,"wb") as stream:
        st=os.fstat(stream.fileno())
        require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==os.getuid()
                and stat.S_IMODE(st.st_mode)==0o600 and os.path.samestat(st,target.lstat())
                and os.path.samestat(before,parent.lstat()))
        stream.write(result);stream.flush();os.fsync(stream.fileno())
        require(os.path.samestat(st,target.lstat()) and os.path.samestat(before,parent.lstat()))
    # Generic private receipt; path is for the local author, not publication.
    print(f"TLC_AUTHOR_PREVIEW_CREATED cells={len(cells)} bytes={len(result)} installed=0 stage={parent.name}")


if __name__=="__main__":
    try:
        main()
    except (ValueError,TypeError,UnicodeError,OSError,RecursionError,OverflowError):
        print("TLC_AUTHOR_PREVIEW_REFUSED",file=sys.stderr)
        raise SystemExit(2)

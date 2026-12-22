"""Local deterministic SVG preview of a validated atlas observation document."""
import json
import os
from pathlib import Path
import runpy
import sys

TOOLS=Path(__file__).resolve().parent
COMPILER=runpy.run_path(str(TOOLS/"atlas-observed-network.py"))
compile_profiles,unique=(COMPILER[k] for k in ("compile_profiles","unique"))
solve=runpy.run_path(str(TOOLS/"atlas-network-plan.py"))["plan"]
MAX_INPUT=COMPILER["MAX_INPUT"]
MAX_SIDE,MAX_AREA=128,8192
CELL=6
HOLE="#d7dce2"
UNKNOWN="#66516d"
OFF="#f4f4f4"
PASS="#14734d"
REFUSE="#b52232"
RELIEF=("#d5ead6","#9ac69f","#5d9b72","#326343")
WATER={"dry":"#efe8d9","wet":"#339abf","unknown":UNKNOWN}
PROTECTION={"clear":"#e7ebd8","protected":"#b44c64","unknown":UNKNOWN}
EXPOSURE=("#eceda8","#edb46d","#c46845","#783645")
PANELS=("Relief relatif","Hydrologie","Protection","Exposition","Traces candidates","Traces refusées")


def need(ok):
    if not ok: raise ValueError("invalid or oversized preview")


# Fixed local tiles; count includes empty tiles to preserve continuity across holes.
TILE_SIDE, MAX_TILES = 64, 32


def shade(row, panel, low, high):
    if panel==0:
        value=row["relief"]
        if value is None:return UNKNOWN
        return RELIEF[1 if low==high else min(3,(value-low)*4//(high-low+1))]
    if panel==1:return WATER[row["hydrology"]]
    if panel==2:return PROTECTION[row["protection"]]
    if panel==3:return UNKNOWN if row["exposure"] is None else EXPOSURE[row["exposure"]//64]
    return OFF


def tiled_preview(doc):
    from collections import defaultdict

    compiled=compile_profiles(doc)
    solution=solve(compiled["graph"])
    points={tuple(r["at"]):r for r in doc["observations"]}
    x0,z0=(min(p[i] for p in points) for i in (0,1))
    w=max(p[0] for p in points)-x0+1
    h=max(p[1] for p in points)-z0+1
    nx=(w+TILE_SIDE-1)//TILE_SIDE
    nz=(h+TILE_SIDE-1)//TILE_SIDE
    need(nx*nz<=MAX_TILES)
    heights=[r["relief"] for r in points.values() if r["relief"] is not None]
    low=min(heights,default=0);high=max(heights,default=0)

    def relative(p):return p[0]-x0,p[1]-z0
    def tile(p):return p[0]//TILE_SIDE,p[1]//TILE_SIDE
    cells=defaultdict(list)
    for p,r in sorted(points.items()):
        q=relative(p);cells[tile(q)].append((q,r))

    # Each source edge is one cardinal step. Same-tile edges draw whole;
    # across a boundary, each tile gets its own unique half and boundary dot.
    # Per class the geometric union is drawn, never links between unrelated endpoints.
    edges=(set(),set())
    for r in doc["routes"]:
        held=r["id"] in solution["refused"]
        q=[relative(s["at"]) for s in r["trace"]]
        for a,b in zip(q,q[1:]):edges[held].add(tuple(sorted((a,b))))
    segments=defaultdict(list)
    for held,bucket in enumerate(edges):
        for a,b in sorted(bucket):
            ta,tb=tile(a),tile(b)
            ca=(a[0]*CELL+CELL//2,a[1]*CELL+CELL//2)
            cb=(b[0]*CELL+CELL//2,b[1]*CELL+CELL//2)
            if ta==tb:
                segments[held,ta].append((ca,cb,False))
            else:
                half=((ca[0]+cb[0])//2,(ca[1]+cb[1])//2)
                segments[held,ta].append((ca,half,True))
                segments[held,tb].append((cb,half,True))

    side=TILE_SIDE*CELL
    pitch_x=side+24;pitch_y=side+30
    section=2*pitch_y+38
    vw=3*pitch_x+16;vh=nx*nz*section+110
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw} {vh}" role="img">',
         '<title>Aperçu local tuilé de couches observées</title>',
         '<desc>Les pastilles de bord délimitent deux moitiés de la même arête. Pas une autorisation de construire.</desc>']
    def rect(x,y,w,h,color):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')
    def label(x,y,t):
        svg.append(f'<text x="{x}" y="{y}" fill="#202327" font-size="12">{t}</text>')
    rect(0,0,vw,vh,"#ffffff")
    for iz in range(nz):
        for ix in range(nx):
            base=(iz*nx+ix)*section
            label(12,base+15,f"Tuile locale {ix+1} / {iz+1}")
            key=(ix,iz)
            for k,title in enumerate(PANELS):
                bx=12+(k%3)*pitch_x;by=base+42+(k//3)*pitch_y
                label(bx,by-7,title)
                rect(bx,by,side,side,HOLE)
                ox,oz=ix*side,iz*side
                for (x,z),r in cells[key]:
                    rect(bx+x*CELL-ox,by+z*CELL-oz,CELL,CELL,shade(r,k,low,high))
                if k in (4,5):
                    held=k-4
                    stroke=REFUSE if held else PASS
                    dash=' stroke-dasharray="3 3"' if held else ''
                    for a,b,seam in segments[held,key]:
                        x1,y1=bx+a[0]-ox,by+a[1]-oz
                        x2,y2=bx+b[0]-ox,by+b[1]-oz
                        kind="border" if seam else "whole"
                        svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}"'
                                   f' stroke-width="2" data-edge="{kind}"{dash}/>')
                        if seam:svg.append(f'<circle cx="{x2}" cy="{y2}" r="2" fill="{stroke}"/>')
    y=nx*nz*section+12
    rect(12,y-10,10,10,HOLE);label(26,y,"Non observé / trou")
    rect(170,y-10,10,10,UNKNOWN);label(184,y,"Observé mais inconnu")
    y+=18
    rect(12,y-10,10,10,WATER["dry"]);label(26,y,"Sec")
    rect(105,y-10,10,10,WATER["wet"]);label(119,y,"Humide")
    rect(205,y-10,10,10,PROTECTION["clear"]);label(219,y,"Sans protection observée")
    rect(395,y-10,10,10,PROTECTION["protected"]);label(409,y,"Protégé")
    y+=18
    for i,c in enumerate(RELIEF):rect(12+i*9,y-10,9,10,c)
    label(52,y,"Relief relatif, bas vers haut (échelle commune)")
    for i,c in enumerate(EXPOSURE):rect(390+i*9,y-10,9,10,c)
    label(430,y,"Exposition basse vers haute")
    y+=18
    rect(12,y-10,10,10,PASS);label(26,y,"Candidat au calcul")
    rect(170,y-10,10,10,REFUSE);label(184,y,"Refus (trait discontinu)")
    label(12,y+18,"Pastilles de bord : même arête entre tuiles adjacentes, pas de passage interpolé.")
    label(12,y+36,"Pas une carte de circulation ou une autorisation de pose.")
    svg.append("</svg>")
    return ("\n".join(svg)+"\n").encode("utf-8")


def preview(doc):
    compiled=compile_profiles(doc)
    solution=solve(compiled["graph"])
    points={tuple(r["at"]):r for r in doc["observations"]}
    x0,z0=(min(p[i] for p in points) for i in (0,1))
    w=max(p[0] for p in points)-x0+1
    h=max(p[1] for p in points)-z0+1
    need(w<=MAX_SIDE and h<=MAX_SIDE and w*h<=MAX_AREA)
    heights=[r["relief"] for r in points.values() if r["relief"] is not None]
    low=min(heights,default=0);high=max(heights,default=0)
    width,height=w*CELL,h*CELL
    pitch_x=max(width+22,168);pitch_y=height+40
    vw,vh=3*pitch_x+16,2*pitch_y+112
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw} {vh}" role="img">',
         '<title>Aperçu local de couches observées</title>',
         '<desc>Les trous sont non observés. Traces candidates et refusées, aucune autorisation de construire.</desc>']
    def rect(x,y,w,h,color):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')
    def label(x,y,t):
        svg.append(f'<text x="{x}" y="{y}" fill="#202327" font-size="12">{t}</text>')
    def pixel(p,bx,by):
        return bx+(p[0]-x0)*CELL,by+(p[1]-z0)*CELL
    rect(0,0,vw,vh,"#ffffff")
    for k,title in enumerate(PANELS):
        bx=12+(k%3)*pitch_x;by=24+(k//3)*pitch_y
        label(bx,by-7,title)
        rect(bx,by,width,height,HOLE)
        for p,row in sorted(points.items()):
            x,y=pixel(p,bx,by)
            rect(x,y,CELL,CELL,shade(row,k,low,high))
        if k in (4,5):
            # Separate panels so a refused direction cannot hide a candidate on the same axis.
            refused=solution["refused"]
            for route in sorted(doc["routes"],key=lambda r:r["id"]):
                held=route["id"] in refused
                if held!=(k==5): continue
                local=[]
                for step in route["trace"]:
                    x,y=pixel(step["at"],bx,by);local.append(f"{x+CELL//2},{y+CELL//2}")
                coords=" ".join(local)
                stroke=REFUSE if held else PASS
                dash=' stroke-dasharray="3 3"' if held else ''
                svg.append(f'<polyline points="{coords}" fill="none" stroke="{stroke}" stroke-width="2"{dash}/>')
    y=2*pitch_y+7
    rect(12,y-10,10,10,HOLE);label(26,y,"Non observé / trou")
    rect(170,y-10,10,10,UNKNOWN);label(184,y,"Observé mais inconnu")
    y+=18
    rect(12,y-10,10,10,WATER["dry"]);label(26,y,"Sec")
    rect(105,y-10,10,10,WATER["wet"]);label(119,y,"Humide")
    rect(205,y-10,10,10,PROTECTION["clear"]);label(219,y,"Sans protection observée")
    rect(395,y-10,10,10,PROTECTION["protected"]);label(409,y,"Protégé")
    y+=18
    for i,c in enumerate(RELIEF):rect(12+i*9,y-10,9,10,c)
    label(52,y,"Relief relatif, bas vers haut")
    for i,c in enumerate(EXPOSURE):rect(270+i*9,y-10,9,10,c)
    label(310,y,"Exposition basse vers haute")
    y+=18
    rect(12,y-10,10,10,PASS);label(26,y,"Candidat au calcul")
    rect(170,y-10,10,10,REFUSE);label(184,y,"Refus (trait discontinu)")
    label(12,y+18,"Pas une carte de circulation ou une autorisation de pose.")
    svg.append("</svg>")
    return ("\n".join(svg)+"\n").encode("utf-8")


def main(argv):
    try:
        tiled=bool(argv and argv[0]=="--tiled")
        if tiled:argv=argv[1:]
        need(len(argv)==2 and argv[0]=="--output" and bool(argv[1]))
        raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
        doc=json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        svg=tiled_preview(doc) if tiled else preview(doc)
        # Render completely before creating the destination. Never follow final symlinks or overwrite.
        fd=os.open(argv[1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"wb") as file:
            os.fchmod(file.fileno(),0o600)
            file.write(svg)
    except (ValueError,TypeError,RecursionError,OSError):
        print("aperçu refusé : données, dimensions ou destination invalides",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:]))

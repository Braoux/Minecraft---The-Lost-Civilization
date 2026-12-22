"""Compare exact native samples of the public, synthetic A/B fixture, not a played world."""
import argparse
import csv
import json
import re
import statistics
from collections import Counter
from pathlib import Path

HEADER = 'x z floor surface surfaceBiome surfaceBlock floorBlock biomeY0 biomeY40 biomeY80 biomeY120 blockY0 blockY40 blockY80 blockY120 waterSurface'.split()
EXPECTED = {(x,z) for x in range(48,224) for z in range(32,112)}
RID = re.compile(r'[a-z0-9_.-]+:[a-z0-9_./-]+')
INT = re.compile(r'0|-?[1-9][0-9]{0,5}')
BANDS = ('all','axis','core','edge','outside')

def read(path):
    path = Path(path)
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 16_000_000:
        raise ValueError('ordinary bounded CSV required')
    out = {}
    with path.open(encoding='ascii', newline='') as f:
        rows = csv.reader(f, strict=True)
        if next(rows,None) != HEADER:
            raise ValueError('wrong header')
        for n,row in enumerate(rows,2):
            if (len(row) != len(HEADER) or not all(INT.fullmatch(v) for v in row[:4])
                or not all(len(v)<=128 and RID.fullmatch(v) for v in row[4:-1])
                or row[-1] not in ('true','false')):
                raise ValueError(f'line {n}: invalid row')
            x,z,floor,surface = map(int,row[:4])
            point = (x,z)
            if point not in EXPECTED or point in out or not -65<=floor<=surface<=319:
                raise ValueError(f'line {n}: bad coordinate, duplicate or heights')
            out[point] = (floor,surface,*row[4:-1],row[-1]=='true')
    if set(out) != EXPECTED:
        raise ValueError(f'missing {len(EXPECTED-out.keys())} columns')
    return out

def bands(x,z):
    u,d = x-64,abs(z-64)
    if not (0<u<128 and d<15):
        return ('all','outside')
    labels = ('all','core' if 16<=u<=112 and d<=3 else 'edge')
    return (*labels,'axis') if d==0 else labels

def describe(xs):
    xs=sorted(xs); n=len(xs)
    return {'n':n,'min':xs[0],'p05':xs[(5*n+99)//100-1],
            'p50':statistics.median(xs),'p95':xs[(95*n+99)//100-1],
            'max':xs[-1],'mean':round(statistics.fmean(xs),6)}

def summarize(rows):
    return {'n':len(rows),
        'heights':{HEADER[i+2]:{
            'control':describe([a[i] for a,b in rows]),
            'candidate':describe([b[i] for a,b in rows]),
            'delta':describe([b[i]-a[i] for a,b in rows]),
            'meanAbsDelta':round(statistics.fmean(abs(b[i]-a[i]) for a,b in rows),6)}
            for i in (0,1)},
        'changed':{label:sum(a[i]!=b[i] for a,b in rows) for i,label in enumerate(HEADER[2:])},
        'water':dict(sorted(Counter(f'{int(a[-1])}->{int(b[-1])}' for a,b in rows).items()))}

def compare(control,candidate):
    if set(control)!=EXPECTED or set(candidate)!=EXPECTED:
        raise ValueError('paired full coverage required')
    groups={g:[] for g in BANDS}
    for point in sorted(EXPECTED):
        for g in bands(*point):
            groups[g].append((control[point],candidate[point]))
    return {g:summarize(rows) for g,rows in groups.items()}

def profile_shape(control,candidate):
    # Heightmap roughness along the fictive axis and perpendicular to it,
    # paired longitudinal/transverse edge sets wholly inside horizontal support.
    along=[((x,64),(x+1,64)) for x in range(65,191)]
    across=[((x,z),(x,z+1)) for x in range(65,192) for z in range(50,78)]
    def grade(field,edges):
        return describe([abs(field[a][0]-field[b][0]) for a,b in edges])
    return {name:{'control':grade(control,edges),'candidate':grade(candidate,edges)}
        for name,edges in [('axisFloorNeighborDelta',along),('transverseFloorNeighborDelta',across)]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('control',type=Path)
    parser.add_argument('candidate',type=Path)
    args=parser.parse_args()
    control,candidate=read(args.control),read(args.candidate)
    print(json.dumps({'schema':1,'kind':'public synthetic native sample comparison',
        'profiles':compare(control,candidate),'shape':profile_shape(control,candidate),
        'limits':'Horizontal potential support only; axis overlaps core and edge. Samples at fixed Y, not all depths. No global parity, movement, player or campaign proof. No threshold-based acceptance inferred.'},
        sort_keys=True,allow_nan=False,indent=2))

if __name__=='__main__':
    main()

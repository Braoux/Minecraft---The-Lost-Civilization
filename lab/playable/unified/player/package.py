#!/usr/bin/env python3
"""Build a self-contained source + download-index ZIP; no third-party JARs."""
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(HERE.parent/'client'))
import client_candidate as c

FILES=['Dockerfile','DEMARRER.bat','ARRETER.bat','Demarrer.ps1','Arreter.ps1','README_FR.md']

def stage(dest):
    dest.mkdir(parents=True,exist_ok=False)
    for line in (HERE/'source-pins.sha256').read_text().splitlines():
        sha,name=line.split('  ',1)
        p=ROOT/name;raw=p.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==sha,name
        target=dest/'source'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    for f in ('lab.py','source-pins.sha256','test_player.py'):
        path=dest/'source'/HERE.relative_to(ROOT)/f
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((HERE/f).read_bytes())
    for name in FILES:(dest/name).write_bytes((HERE/name).read_bytes())
    server,_=c.profile()
    sodium={'path':'mods/'+c.FILENAME,'fileSize':c.PUBLISHED_SIZE,'hashes':c.PUBLISHED_HASHES,
        'env':{'client':'required','server':'unsupported'},'downloads':[c.URL]}
    i=c.lock(server,sodium)
    i.update(name='TLC — Laboratoire unifié (préqualification)',versionId='tlc-unified-player-0.1.0',summary='10 stations natives; client à qualifier')
    (dest/'TLC-Lab-Unifie.mrpack').write_bytes(c.pack_bytes(i))
    manifest={str(p.relative_to(dest)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(dest.rglob('*')) if p.is_file()}
    (dest/'SHA256SUMS.txt').write_text(''.join(f'{v}  {k}\n' for k,v in manifest.items()))

def archive(dest,path):
    with ZipFile(path,'x',compression=ZIP_DEFLATED) as z:
        for p in sorted(dest.rglob('*')):
            if p.is_file():
                name=str(p.relative_to(dest))
                z.writestr(ZipInfo(name,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
    with ZipFile(path) as z:
        assert z.testzip() is None
        names=set(z.namelist());assert set(FILES)<=names and 'TLC-Lab-Unifie.mrpack' in names
        assert not any(n.endswith('.jar') for n in names)
        for line in z.read('SHA256SUMS.txt').decode().splitlines():
            sha,n=line.split('  ',1);assert hashlib.sha256(z.read(n)).hexdigest()==sha
    print(hashlib.sha256(path.read_bytes()).hexdigest(),path)

if __name__=='__main__':
    dest=Path(sys.argv[1]).resolve();stage(dest)
    if len(sys.argv)>2:archive(dest,Path(sys.argv[2]).resolve())

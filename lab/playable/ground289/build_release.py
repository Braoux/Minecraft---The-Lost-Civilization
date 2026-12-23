#!/usr/bin/env python3
"""Build a deterministic local-player trial ZIP ONLY after an exact matching smoke seal."""
import hashlib,importlib.util,json,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def need(b):
    if not b:raise ValueError("release non qualifiée")
def main():
    need(len(sys.argv)==2)
    spec=importlib.util.spec_from_file_location('ground',ROOT/'ground-launch.py')
    g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    g.source_guard(True)
    need(g.SOURCE_READY is True and g.DOCKER_PATH_QUALIFIED is True)
    source=['Lancer-labo-sol.cmd','Arreter-labo-sol.cmd','README.md','ground-launch.py','GROUND-INPUTS.json','candidate-world.tar.gz','sealed-seed.txt','player-qualification.txt','tlc-ground-player-host.jar','tlc-lab-core.mrpack']
    names={n:g.regular(ROOT/n,128<<20) for n in source}
    receipt={'schema':1,'kind':'ground289 local-player trial, client unverified','native_seed-run':'51406178591',
             'seed_sha256':g.ARCHIVE_SHA256,'host_sha256':g.HOST_JAR_SHA256,'same_path_docker':True,'windows_trial':False,'player_driving_verified':False,
             'files':{n:{'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for n,b in sorted(names.items())}}
    names['GROUND-RELEASE.json']=(json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode()
    target=Path(sys.argv[1]);need(not target.exists() and not target.is_symlink())
    with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for n,b in sorted(names.items()):
            i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o600<<16;z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(target) as z:
        need(z.testzip() is None and set(z.namelist())==set(names))
        need(all(z.read(n)==b for n,b in names.items()))
    print("ZIP candidat joueur qualifié pour essai local, SHA256="+hashlib.sha256(target.read_bytes()).hexdigest())
if __name__=="__main__":
    try:main()
    except Exception:print("Construction refusée.",file=sys.stderr);raise SystemExit(2)

"""Produce only the exact reviewed fixture functions for the closed common world.
No installer auto-run, old hub/tick/reset, routing functions, or capability for players."""
import hashlib
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from hub import compile_hub, load_json, ROOT, need

PINNED={
    'lab/playable/datapack/data/tlc_playlab/function/build_station.mcfunction':'edcfbe00fb9d26a5bd4f74ca6c2c334a8b7f407fc40a221a3c06444cada3b960',
    'lab/playable/datapack/data/tlc_playlab/function/smoke.mcfunction':'dafc2950263547ec04ba8569dcf3779a5d8f0e09e84930a19baed1224483c532',
    'lab/playable/candidates/rail290/datapack/data/tlc_rail_lab/function/install.mcfunction':'2f4b889b9e72c65ba7ed071fcfeea6cfd1655944133c209f7785083823c79a86',
}
def build(root=ROOT):
    hub=compile_hub(load_json(root/'lab/playable/unified/plan.json'),load_json(root/'lab/playable/stations.json'))
    out={n:hub[n].encode('utf-8') for n in ('pack.mcmeta','data/tlc_unified/function/install_hub.mcfunction')}
    for path,sha in PINNED.items():
        p=root/path;need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1,'fixture file')
        data=p.read_bytes()
        need(hashlib.sha256(data).hexdigest()==sha,'fixture pin')
        name='data/'+path.split('/data/',1)[1]
        need(name not in out,'duplicate destination');out[name]=data
    need(len(out)==5,'closed pack file count')
    return out

def install(destination,root=ROOT):
    need(not destination.exists(),'already present')
    for name,data in build(root).items():
        p=destination/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(data)

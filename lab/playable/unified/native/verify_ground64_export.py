"""Independent schema5 importer verification on a fresh disposable child path.
No Minecraft launch, user data, upload, old schema4 import or authority changes.
"""
import os
import re
import stat
import sys
import tempfile
from pathlib import Path
import seed_export as e
sys.path.insert(0,str(Path(__file__).resolve().parent/'player'))
import seed_import_ground64 as imp
def need(v):
    if not v:raise ValueError('ground64_import_hold')
def main(lab,source,run):
    need(lab.is_absolute() and lab.resolve()==lab and lab.is_dir() and re.fullmatch(r'tlc-unified-core\.[A-Za-z0-9]{8}',lab.name))
    need(lab.parent==Path(os.environ['RUNNER_TEMP']).resolve() and lab.stat().st_uid==os.getuid() and stat.S_IMODE(lab.stat().st_mode)==0o700)
    need(os.environ.get('TLC_UNIFIED_GROUND64_EXPORT')=='yes' and source==os.environ.get('TLC_UNIFIED_CORE_SOURCE') and run==os.environ.get('GITHUB_RUN_ID'))
    need(not any(os.environ.get(k) for k in ('TLC_UNIFIED_CORE_EXPORT','TLC_UNIFIED_ELEVEN_EXPORT','TLC_UNIFIED_JOINT_EXPORT','GH_TOKEN','GITHUB_TOKEN')))
    dest=lab/'seed-export';need(dest.resolve()==dest and dest.is_dir() and {p.name for p in dest.iterdir()}=={'proof.json','seed.tar.gz'})
    proof=e.secure_read(dest/'proof.json',16384);archive=dest/'seed.tar.gz'
    expected={'proof_sha256':e.sha(proof),'source_commit':source,'source_run':run,'schema':5,'stations':11}
    p=imp.proof_receipt(proof,expected)
    need(p['inventory_run']==run and p['inventory_source']==source and p['third_cold_inventory']==p['cold_inventory'])
    with tempfile.TemporaryDirectory(prefix='ground64-import-check.',dir=lab) as temp:
        target=Path(temp)/'world';_,checked=imp.extract_seed(archive,proof,target,expected)
        need(checked==p and target.is_dir() and not (target/'session.lock').exists()
             and not any((target/n).exists() for n in ('playerdata','advancements','stats')))
    need(e.secure_read(dest/'proof.json',16384)==proof and imp.historical.digest(archive)==p['archive_sha256'])
    print('TLC_GROUND64_IMPORT_VERIFIED schema=5 stations=11 archive_sha256='+p['archive_sha256']+' proof_sha256='+expected['proof_sha256']+' players=0 release=0',flush=True)
if __name__=='__main__':
    try:need(len(sys.argv)==4);main(Path(sys.argv[1]),sys.argv[2],sys.argv[3])
    except Exception:
        print('TLC_GROUND64_IMPORT_REFUSED gate=import_hold',flush=True);raise SystemExit(2)

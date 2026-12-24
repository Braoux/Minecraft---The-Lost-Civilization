"""Actual cold proof of the strictly imported schema6 candidate, no player/export.
New isolated runtime only; no source world or launcher/production mutation.
"""
import argparse,json,os,shutil,sys,tempfile
from pathlib import Path
import run_joint_local as q
seed=q.module(q.HERE/'import_seed6.py','819ce2bbfa988a1ca73074586e4335113d352364d9143bc65f1286663a4569ad','seed6_exact_import')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path,required=True);p.add_argument('--proof',type=Path,required=True);p.add_argument('--provenance',type=Path,required=True);p.add_argument('--runtime',type=Path,required=True);p.add_argument('--union-cache',type=Path,required=True);p.add_argument('--java-home',type=Path,required=True);p.add_argument('--accept-eula',action='store_true',required=True);a=p.parse_args();q.need(a.accept_eula)
    runtime=a.runtime.resolve();mods=a.union_cache.resolve();jdk=a.java_home.resolve();common=q.module(q.ROOT/'tests/crew-checkpoint-native/run_local.py',q.COMMON,'import6_common');cleanup=q.module(q.ROOT/'tests/ground-motion-e-native/parse_result.py',q.CLEANUP,'import6_cleanup');cpath=q.ROOT/'tests/camp-home519-520/native_camp.py';sys.path.insert(0,str(cpath.parent));budget=q.module(cpath,q.CAMP,'import6_budget')
    manifest={e['path']:e for e in json.loads(q.pinned(q.ROOT/'tests/crew-checkpoint-native/inputs.json',q.INPUT))['files']};actual=common.files(runtime);q.need(len(manifest)==105 and set(actual)==set(manifest) and all(p.stat().st_size==manifest[n]['bytes'] and q.sha(p)==manifest[n]['sha256'] for n,p in actual.items()))
    entries,_=q.union_profile.profile(q.ROOT);q.need(len(entries)==9 and set(entries)=={p.name for p in mods.iterdir()});union_hashes={}
    for n,e in entries.items():p=mods/n;q.need(p.is_file() and not p.is_symlink());q.union_profile.verify_bytes(n,e,p.read_bytes());union_hashes[n]=q.sha(p)
    common.enable_isolated_loopback();base=Path(tempfile.mkdtemp(prefix='tlc-import6-cold-')).resolve();ok=False
    try:
        imported=base/'imported';seed.extract_seed(a.archive.absolute(),a.proof.absolute(),a.provenance.absolute(),imported);original=q.inventory(imported/q.WORLD);markers=q.receipts(imported);print('TLC_CREW_SEED6_IMPORT_NATIVE_INPUT_PASS files=173 receipts=10 release=0',flush=True)
        jar=q.compile_host(base,runtime,mods,entries,jdk,common);root,nonce=q.prepare(base,runtime,manifest,mods,entries,jar,'cold',common);shutil.copytree(imported/q.WORLD,root/q.WORLD);q.need(q.inventory(root/q.WORLD)==original)
        for n,v in markers.items():
            with (root/n).open('xb') as f:f.write(v)
        q.run(root,nonce,'cold',jdk,common,cleanup,budget)
        q.need(q.inventory(imported/q.WORLD)==original and q.receipts(imported)==q.receipts(root)==markers and q.sha(a.archive.resolve())==seed.ARCHIVE_SHA and q.sha(a.proof.resolve())==seed.PROOF_SHA and q.sha(a.provenance.resolve())==seed.PROVENANCE_SHA)
        q.need(all(p.stat().st_size==manifest[n]['bytes'] and q.sha(p)==manifest[n]['sha256'] for n,p in actual.items()) and all(q.sha(mods/n)==h for n,h in union_hashes.items()));q.inventory(root/q.WORLD);ok=True;print('TLC_CREW_SEED6_IMPORT_COLD_PASS source_archive_unchanged=1 extracted_world_unchanged=1 stock_fixtures=12 sable_bodies=4 points=29 players=0 routes=0 release=0',flush=True)
    finally:
        if ok:shutil.rmtree(base)
        else:print('TLC_CREW_SEED6_IMPORT_COLD_DIAGNOSTIC retained=1',flush=True)
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,RuntimeError,KeyError):print('TLC_CREW_SEED6_IMPORT_COLD_REFUSED',flush=True);raise SystemExit(2)

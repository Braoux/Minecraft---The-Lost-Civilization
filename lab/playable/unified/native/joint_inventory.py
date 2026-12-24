"""Read-only inventory diagnostic for a stopped, synthetic common-lab proof.

No path additions are granted. A bounded finite mask for the four *reviewed
projection candidates* is diagnostic; only actual observations can drive a
later new export lineage. Never print raw paths, slots, UUIDs, contents or logs.
"""
import os
from pathlib import Path
import re
import stat
import seed_export as e

# Existing exact 24 allowlisted pairs plus 4 computed joint projection differences.
EXTRA=((0,1),(0,2),(2,1),(2,2))
PAIRS=tuple(sorted(e.ELEVEN_REGIONS|set(EXTRA)))
TYPES=('hold','slot','region_dir','slot_dir')
def need(ok):
    if not ok: raise ValueError('inventory_hold')

def classify(name,is_dir):
    # Test full scope before parsing. Only fixed owned Overworld sublevel paths
    # may be observed in the additional finite candidates.
    dim,rel=e.scoped(name)
    if not dim:
        m=(e.EXTDIR.fullmatch(rel) if is_dir else e.SLVR.fullmatch(rel) or e.SLVS.fullmatch(rel))
        if m:
            pair=(int(m[1]),int(m[2]))
            need(pair in PAIRS and (m.lastindex==2 or m[3] is None or int(m[3])<=1023))
            return pair,('slot_dir' if m[3] is not None else 'region_dir') if is_dir else ('slot' if m.lastindex==3 else 'hold')
    # Preserve historical path classification for all unrelated entries.
    e.family(name,is_dir,schema=2)
    return None

def inspect(world):
    need(world.is_absolute() and world.resolve()==world and world.is_dir())
    counts={pair:{t:0 for t in TYPES} for pair in PAIRS}
    seen=set();files=dirs=0;total=0
    def err(_):raise ValueError('inventory_hold')
    for parent,subdirs,names in os.walk(world,onerror=err,followlinks=False):
        for is_dir,children in ((True,subdirs),(False,names)):
            for child in children:
                path=Path(parent)/child;name=path.relative_to(world).as_posix()
                need(path.resolve()==path and len(seen)<e.MAX_ENTRIES and name.casefold() not in seen)
                seen.add(name.casefold())
                st=path.lstat()
                need(stat.S_ISDIR(st.st_mode) if is_dir else stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=e.MAX_FILE)
                if is_dir: dirs+=1
                else:
                    files+=1;total+=st.st_size
                    need(total<=e.CAP and name.split('/')[0] not in ('playerdata','advancements','stats'))
                try: result=classify(name,is_dir)
                except e.Refused: raise ValueError('inventory_hold') from None
                if result:
                    pair,kind=result;counts[pair][kind]+=1
                    need(counts[pair][kind]<=1024 if kind in ('slot','slot_dir') else counts[pair][kind]<=1)
    # masks enumerate PAIRS in sorted order, not actual names, allocation IDs or content.
    masks={t:sum(1<<i for i,pair in enumerate(PAIRS) if counts[pair][t]) for t in TYPES}
    # Additional region candidates do not imply a new Sable body. Slot material
    # on an extra pair is unexpected and stops the later lineage review.
    need(all(counts[p]['slot']==counts[p]['slot_dir']==0 for p in EXTRA))
    return files,dirs,masks

def summary(mode,world,expected_files):
    files,dirs,masks=inspect(world)
    need(mode in ('seed','cold') and (expected_files is None or files==expected_files))
    return 'TLC_JOINT_INVENTORY mode='+mode+' files='+str(files)+' dirs='+str(dirs)+' '+ ' '.join(t+'='+format(masks[t],'07x') for t in TYPES)+' players=0 export=0 release=0'

def main(lab,expected_files):
    # This never runs Minecraft. Called only after exact hosted runner's native
    # seed/cold receipt succeeded and all child processes stopped.
    need(lab.is_absolute() and lab.resolve()==lab and lab.is_dir() and re.fullmatch(r'tlc-unified-core\.[A-Za-z0-9]{8}',lab.name))
    need(lab.parent==Path(os.environ['RUNNER_TEMP']).resolve() and lab.stat().st_uid==os.getuid() and stat.S_IMODE(lab.stat().st_mode)==0o700)
    roots=[p for p in lab.iterdir() if re.fullmatch(r'tlc-unified-core-[a-f0-9]{32}',p.name)]
    need(len(roots)==1 and (lab/'cold').resolve()==lab/'cold')
    seed=roots[0];cold=lab/'cold'/seed.name
    need(seed.resolve()==seed and cold.resolve()==cold and seed.is_dir() and cold.is_dir())
    nonce=seed.name.rsplit('-',1)[1]
    for mode,root in (('seed',seed),('cold',cold)):
        need(e.secure_read(root/'.tlc-unified-seal',128)==f'TLC_UNIFIED_CORE {mode} {nonce} union\n'.encode('ascii'))
    # Compute both before any public output.
    lines=(summary('seed',seed/e.WORLD,expected_files),summary('cold',cold/e.WORLD,None))
    print(*lines,sep='\n',flush=True)

if __name__=='__main__':
    import sys
    try:
        need(len(sys.argv)==3 and re.fullmatch(r'[1-9][0-9]{0,3}',sys.argv[2]))
        main(Path(sys.argv[1]),int(sys.argv[2]))
    except Exception:
        print('TLC_JOINT_INVENTORY_REFUSED gate=inventory_hold',flush=True)
        raise SystemExit(2)

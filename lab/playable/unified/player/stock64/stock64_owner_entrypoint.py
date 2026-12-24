"""Reviewed native image entrypoint contract. Locked until final package review."""
import os,sys
from pathlib import Path
import stock64_local_owner as owner
s=owner.s
PREP=Path('/opt/tlc/prepared')
RELEASE=Path('/opt/tlc/release')
JAVA=Path(os.environ.get('JAVA_HOME','/opt/java/openjdk')).resolve()
# Set in final reviewed source only; never from an image/user/env variable.
ENTRY_ACTIVE=False

def main():
    owner.need(ENTRY_ACTIVE and owner.LOCAL_ACTIVE and owner.STOCK_LOCAL_ACTIVE and owner.sb.STOCK_BUILD_ARMED and s.ARMED,'activation')
    # Immutable reviewed build stage creates these exact artifacts with
    # same-run q.c.prefetch, s.compile_candidate and library inventory.
    receipt=owner.checked_json(PREP/'prepared-receipt.json',2<<20)
    lib=receipt['libraries'];build=receipt['build'];entries,_=s.union_profile.profile()
    d=PREP/'installed';mods=PREP/'core';host=PREP/'player-build'/s.HOST
    owner.need(s.r.index(d/'libraries',900<<20)==lib and s.digest(host)==build['jar_sha256'],'prepared')
    s.union_profile.check(mods,entries)
    proof_path=RELEASE/'proof.json';owner.need(proof_path.is_file() and proof_path.resolve()==proof_path and 0<proof_path.stat().st_size<=1<<20,'proof_file');proof=proof_path.read_bytes()
    owner.joint.proof_receipt(proof,owner.sb.approved_export())
    return owner.run_owner(Path('/data'),RELEASE/'seed.tar.gz',proof,RELEASE/'TLC-Lab-Unifie.mrpack',
      host,build,d,mods,entries,lib,JAVA,os.environ.get('TLC_SESSION_UUID',''),owner.names_input(os.environ.get('TLC_PLAYERS','')))

if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception:print('TLC_LOCAL_OWNER_REFUSED',flush=True);raise SystemExit(2)

"""Reviewed local image preparation candidate, no runtime on import."""
from pathlib import Path
import os,sys
import stock64_local_owner as owner
s=owner.s
PREP=Path('/opt/tlc/prepared')
RELEASE=Path('/opt/tlc/release')
JAVA=Path(os.environ.get('JAVA_HOME','/opt/java/openjdk')).resolve()
BUILD_ACTIVE=False

def prepare():
    owner.need(BUILD_ACTIVE and owner.LOCAL_ACTIVE and owner.STOCK_LOCAL_ACTIVE and owner.sb.STOCK_BUILD_ARMED and s.ARMED,'activation')
    expected=owner.sb.approved_export()
    owner.need(os.getuid()==10000 and PREP.parent.resolve()==PREP.parent and not PREP.exists(),'build_scope')
    proof_path=RELEASE/'proof.json';owner.need(proof_path.is_file() and proof_path.resolve()==proof_path and 0<proof_path.stat().st_size<=1<<20,'proof_file');proof=proof_path.read_bytes();receipt=owner.joint.proof_receipt(proof,expected)
    owner.need(s.digest(RELEASE/'seed.tar.gz')==receipt['archive_sha256'] and s.digest(RELEASE/'TLC-Lab-Unifie.mrpack')==s.PROFILE,'release')
    PREP.mkdir(mode=0o700);(PREP/'home').mkdir(mode=0o700)
    # Exact same reviewed prefetch path; no game boot or credential.
    installed,mods=s.q.c.prefetch(PREP,JAVA);entries,_=s.union_profile.prefetch(PREP/'hold',s.r,mods)
    lib=s.r.index(installed/'libraries',900<<20)
    host,build=owner.sb.compile_candidate(PREP/'player-build',JAVA,installed,mods,entries,lib,active=True)
    owner.need(s.digest(host)==build['jar_sha256'],'build')
    owner.exclusive(PREP/'prepared-receipt.json',s.canonical({'libraries':lib,'build':build}))
    print('TLC_NATIVE_IMAGE_PREPARED',flush=True)

if __name__=='__main__':
    try:prepare()
    except Exception:print('TLC_NATIVE_IMAGE_REFUSED',flush=True);raise SystemExit(2)

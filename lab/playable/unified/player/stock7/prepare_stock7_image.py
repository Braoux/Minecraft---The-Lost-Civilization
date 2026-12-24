"""Future exact Docker image build stage. Source locked; never starts game.
No first launch/world in the image. Only exact official inputs plus reviewed
first-party JAR from the private release.
"""
import os,shutil,sys,tempfile
from pathlib import Path
import owner_inputs as i
BUILD_ACTIVE=False

def prepare():
    i.need(BUILD_ACTIVE and os.getuid()==10000 and i.PREP.parent.resolve()==i.PREP.parent and not i.PREP.exists())
    i.release_inputs(i.RELEASE)
    # Prefetch helper reviewed previously; its installer and Modrinth pins
    # remain unchanged. No server boot or account lookup.
    q=i.q;camp=q.ROOT/'tests/camp-home519-520/native_camp.py'
    sys.path.insert(0,str(camp.parent))
    c=q.module(camp,q.CAMP,'stock7_image_prefetch')
    java=Path(os.environ.get('JAVA_HOME','/opt/java/openjdk')).resolve()
    # Build uses root-owned image filesystem, never the player volume.
    with tempfile.TemporaryDirectory(prefix='.stock7-prefetch-',dir=i.PREP.parent) as temp:
        lab=Path(temp);(lab/'home').mkdir(mode=0o700)
        installed,mods=c.prefetch(lab,java)
        # Preserve the three core artifacts before union prefetch adds six.
        runtime=lab/'runtime';runtime.mkdir(mode=0o700);shutil.copytree(installed/'libraries',runtime/'libraries')
        shutil.copytree(mods,runtime/'mods')
        entries,_=q.union_profile.prefetch(lab/'hold',c.r,mods,q.ROOT)
        _,build=i.release_inputs(i.RELEASE)
        common,manifest,expected,hashes=i.verify_cache(runtime,mods,build)
        i.need(entries==expected)
        i.PREP.mkdir(mode=0o700);(i.PREP/'runtime').mkdir(mode=0o700);(i.PREP/'union').mkdir(mode=0o700)
        common.copy_runtime(i.PREP/'runtime',runtime,manifest)
        for n in entries:i.stage.exclusive(i.PREP/'union'/n,(mods/n).read_bytes())
        i.write_prepared_receipt(i.PREP,i.RELEASE)
    print('TLC_NATIVE_IMAGE_PREPARED',flush=True)

if __name__=='__main__':
    try:prepare()
    except Exception:print('TLC_NATIVE_IMAGE_REFUSED',flush=True);raise SystemExit(2)

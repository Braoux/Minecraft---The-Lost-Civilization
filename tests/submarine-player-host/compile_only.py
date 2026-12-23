#!/usr/bin/env python3
"""Separate exact submarine setup host compile/packaging. No Minecraft runtime."""
import hashlib,importlib.util,os,subprocess,sys,tempfile
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
B=Path(__file__).resolve().parent
REPO=B.parent.parent
HELPER=B.parent/'rail-station-native/run.py'
if hashlib.sha256(HELPER.read_bytes()).hexdigest()!='679c163fc6586efa371f28ecb9de6d7ee1afac08e2c51081bf7099ff22c2f116':
    raise RuntimeError('exact reviewed helper refused')
spec=importlib.util.spec_from_file_location('rail_native_compile_helpers',HELPER)
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
SRC=B/'Submarine415StationEntry.java'
META=B/'neoforge.mods.toml'
FIXTURE=REPO/'lab/playable/candidates/submarine415/submarine415-candidate.json'
PLAN=B/'submarine415_station.py'
TEST=B/'test_submarine415_station_host.py'
PINS={SRC:'34799c458b44d4082827baa9e21980501c12e43e0471e1f3441aba36961ebdbd',
      META:'4c8cddc33d75795af971bf71046f57efc54be4c2420d1d51699356d1ab354fa9',
      FIXTURE:'cf2cc88ecfe2386d1225b23a0282a5bd9ddaa1f217d57413429abd9b0ebd0e63',
      PLAN:'852b45ec5bf46066167bfcef14d19f5f426c5c3dd3c25d1a3d95b3ffee6a9fba',
      TEST:'34c2595a48c4f02891023a8d12d99b8e4a4f59553c727b31197d76d6bf6e5964'}
def build(root,java,install):
    r.verified(PINS);r.need(FIXTURE.stat().st_size<65536)
    lines=(install/r.ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='))
    fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar',
          'libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
    refs=[install/x for x in fixed+(module+':'+legacy).split(':')]
    r.need(all(p.is_file() and p.resolve().is_relative_to(install) for p in refs))
    out=root/'submarine-host-classes';out.mkdir()
    with (root/'submarine-compile-private.log').open('xb') as f:
        q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(out),str(SRC)],
                         stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=120,
                         env={"HOME":str(root/"home"),"JAVA_HOME":str(java),"PATH":f"{java}/bin:/usr/bin:/bin","LANG":"C.UTF-8"})
    if q.returncode!=0:
        with (root/'submarine-compile-private.log').open('rb') as f:raw=f.read(16384)
        # Only public source diagnostics and no absolute paths.
        print(raw.decode('utf8','replace').replace(str(B),'tests/submarine-player-host').replace(str(root),'[temp]')[:12000],file=sys.stderr)
    r.need(q.returncode==0)
    cs=r.files(out,8<<20)
    prefix='fr/tlc/playlab/Submarine415StationEntry'
    r.need(set(cs)=={prefix+'.class',prefix+'$Box.class',prefix+'$Cell.class',prefix+'$Board.class'})
    jar=root/'tlc-sub415-station-host.jar'
    with ZipFile(jar,'x',compression=ZIP_DEFLATED) as z:
        for n,p in sorted(cs.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),META.read_bytes(),compress_type=ZIP_DEFLATED)
    with ZipFile(jar) as z:
        r.need(z.testzip() is None and set(z.namelist())==set(cs)|{'META-INF/neoforge.mods.toml'} and hashlib.sha256(z.read('META-INF/neoforge.mods.toml')).hexdigest()==PINS[META])
    return jar
def main():
    r.need(os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization")
    r.verified(PINS)
    java=Path(os.environ["JAVA_HOME_21_X64"]).resolve()
    r.need((java/"bin/javac").is_file())
    with tempfile.TemporaryDirectory(prefix="tlc-submarine-host-compile-",dir=os.environ["RUNNER_TEMP"]) as t:
        root=Path(t);(root/"home").mkdir();install=root/"installed";install.mkdir();jar=install/"installer.jar"
        r.exclusive(jar,r.fetch(r.INSTALLER,"maven.neoforged.net",32<<20));r.need(r.sha(jar)==r.INSTALLER_HASH)
        with (root/"installer.log").open("xb") as f:
            q=subprocess.run([str(java/"bin/java"),"-jar","installer.jar","--installServer"],cwd=install,stdin=subprocess.DEVNULL,
                  stdout=f,stderr=subprocess.STDOUT,timeout=420,
                  env={"HOME":str(root/"home"),"JAVA_HOME":str(java),"PATH":f"{java}/bin:/usr/bin:/bin","LANG":"C.UTF-8"})
        r.need(q.returncode==0 and (install/r.ARGS).is_file() and r.sha(jar)==r.INSTALLER_HASH)
        build(root,java,install)
        print("TLC_SUB415_HOST_COMPILE_PASS minecraft=0 mods_downloaded=0")
if __name__=="__main__":
    try:main()
    except Exception:
        print("TLC_SUB415_HOST_COMPILE_REFUSED",file=sys.stderr)
        raise SystemExit(2)

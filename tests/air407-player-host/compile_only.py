#!/usr/bin/env python3
"""Compile exact player lab host against dedicated server API. Never launch Minecraft."""
import hashlib,importlib.util,os,subprocess,sys,tempfile
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
B=Path(__file__).resolve().parent
helper=B.parent/'rail-station-native/run.py'
if helper.resolve()!=helper or helper.is_symlink() or hashlib.sha256(helper.read_bytes()).hexdigest()!="679c163fc6586efa371f28ecb9de6d7ee1afac08e2c51081bf7099ff22c2f116":raise SystemExit("helper pin refused")
spec=importlib.util.spec_from_file_location('rail_native_compile_helpers',helper)
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

def main():
    r.need(os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization")
    java=Path(os.environ["JAVA_HOME_21_X64"]).resolve()
    r.need((java/"bin/javac").is_file())
    with tempfile.TemporaryDirectory(prefix="tlc-air407-player-compile-",dir=os.environ["RUNNER_TEMP"]) as t:
        root=Path(t);(root/"home").mkdir()
        install=root/"installed";install.mkdir();jar=install/"installer.jar"
        r.exclusive(jar,r.fetch(r.INSTALLER,"maven.neoforged.net",32<<20))
        r.need(r.sha(jar)==r.INSTALLER_HASH)
        with (root/"installer.log").open("xb") as f:
            q=subprocess.run([str(java/"bin/java"),"-jar","installer.jar","--installServer"],cwd=install,stdin=subprocess.DEVNULL,
                  stdout=f,stderr=subprocess.STDOUT,timeout=420,
                  env={"HOME":str(root/"home"),"JAVA_HOME":str(java),"PATH":f"{java}/bin:/usr/bin:/bin","LANG":"C.UTF-8"})
        r.need(q.returncode==0 and (install/r.ARGS).is_file() and r.sha(jar)==r.INSTALLER_HASH)
        lines=(install/r.ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith('-p '));legacy=next(l.split('=',1)[1] for l in lines if l.startswith('-DlegacyClassPath='))
        fixed=['libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar','libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar',
          'libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
        refs=[install/x for x in fixed+(module+':'+legacy).split(':')]
        r.need(all(p.is_file() and p.resolve().is_relative_to(install) for p in refs))
        out=root/'classes';out.mkdir()
        q=subprocess.run([str(java/'bin/javac'),'-proc:none','--release','21','-classpath',':'.join(map(str,refs)),'-d',str(out),
              str(B/'Air407PlayerHost.java')],timeout=120,capture_output=True,text=True)
        if q.returncode!=0:
            # Compile errors in exclusively public source, no raw runner paths.
            errors=q.stderr.replace(str(B),'tests/air407-player-host').replace(str(root),'[temp]')
            print(errors[:12000],file=sys.stderr)
        r.need(q.returncode==0)
        files=r.files(out,8<<20)
        r.need(set(files)=={'fr/tlc/playlab/Air407PlayerHost.class','fr/tlc/playlab/Air407PlayerHost$Cell.class','fr/tlc/playlab/Air407PlayerHost$Observed.class'})
        with ZipFile(root/'air407-player-host.jar','x',compression=ZIP_DEFLATED) as z:
            for n,p in sorted(files.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
            z.writestr(ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),(B/'neoforge.mods.toml').read_bytes(),compress_type=ZIP_DEFLATED)
        print('TLC_AIR407_PLAYER_HOST_COMPILE_PASS minecraft=0 mods_downloaded=0')
if __name__=="__main__":
    try:main()
    except Exception:
        print("TLC_AIR407_PLAYER_HOST_COMPILE_REFUSED",file=sys.stderr)
        raise SystemExit(2)

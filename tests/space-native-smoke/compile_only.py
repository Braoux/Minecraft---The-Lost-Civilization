#!/usr/bin/env python3
"""Dedicated server API compile check only; no mod downloads or server execution."""
import os,subprocess,sys,tempfile
from pathlib import Path
import run as r

def main():
    r.need(os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization")
    java=Path(os.environ["JAVA_HOME_21_X64"]).resolve()
    r.need((java/"bin/javac").is_file())
    with tempfile.TemporaryDirectory(prefix="tlc-space-dedicated-compile-",dir=os.environ["RUNNER_TEMP"]) as t:
        root=Path(t)
        (root/"home").mkdir()
        install=root/"installed";install.mkdir();jar=install/"installer.jar"
        r.exclusive(jar,r.fetch(r.INSTALLER,"maven.neoforged.net",32<<20))
        r.need(r.sha(jar)==r.INSTALLER_HASH)
        with (root/"installer.log").open("xb") as f:
            q=subprocess.run([str(java/"bin/java"),"-jar","installer.jar","--installServer"],cwd=install,stdin=subprocess.DEVNULL,
                  stdout=f,stderr=subprocess.STDOUT,timeout=420,
                  env={"HOME":str(root/"home"),"JAVA_HOME":str(java),"PATH":f"{java}/bin:/usr/bin:/bin","LANG":"C.UTF-8"})
        r.need(q.returncode==0 and (install/r.ARGS).is_file() and r.sha(jar)==r.INSTALLER_HASH)
        subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('check_fml_gamedir.py')),str(install),str(java/'bin/java')],check=True,timeout=60)
        proof=r.build(root,java,install)
        r.need(proof.is_file() and not (root/r.WORLD).exists())
        print("TLC_264_DEDICATED_COMPILE_ONLY_PASS mods_downloaded=0 minecraft=0")

if __name__=="__main__":
    try:main()
    except Exception:
        print("TLC_264_DEDICATED_COMPILE_ONLY_REFUSED",file=sys.stderr)
        raise SystemExit(2)

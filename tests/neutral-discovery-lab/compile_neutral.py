#!/usr/bin/env python3
"""Compile neutral lab against reviewed exact installed NeoForge; no game, no downloads."""
import argparse,pathlib,subprocess,sys
BASE=pathlib.Path(__file__).resolve().parents[2]
def need(v):
    if not v:raise RuntimeError("neutral compile preflight refused")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--installed",type=pathlib.Path,required=True)
    p.add_argument("--output",type=pathlib.Path,required=True)
    a=p.parse_args()
    root=a.installed.resolve(strict=True);out=a.output.absolute()
    need(root.is_dir() and out.parent.resolve()==out.parent and not out.exists() and not out.is_symlink())
    out.mkdir(mode=0o700)
    # Existing exact compile-only host including all model/roster tests.
    subprocess.run([sys.executable,"-B",str(BASE/"tests/authored-trial-host/compile_and_test.py"),"--installed",str(root),"--output",str(out/"core")],check=True)
    args=root/"libraries/net/neoforged/neoforge/21.1.268/unix_args.txt"
    need(args.resolve()==args and args.is_file())
    lines=args.read_text().splitlines();module=next(l[3:] for l in lines if l.startswith("-p "))
    legacy=next(l.split("=",1)[1] for l in lines if l.startswith("-DlegacyClassPath="))
    fixed=["libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar","libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar","libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar"]
    refs=[root/v for v in fixed+(module+":"+legacy).split(":")]
    need(all(x.is_file() and x.resolve()==x and x.is_relative_to(root/"libraries") for x in refs))
    cp=":".join(map(str,[out/"core",*refs]))
    src=BASE/"tests/neutral-discovery-lab/src/main/java/fr/tlc/discovery/lab"
    paths=[src/(n+".java") for n in ("NeutralDiscoveryLab","NeutralDiscoveryFixture","NeutralDiscoveryLabMod")]
    need(all(x.is_file() and x.resolve()==x for x in paths));(out/"lab").mkdir()
    subprocess.run(["java","-m","jdk.compiler/com.sun.tools.javac.Main","-proc:none","-source","21","-target","21","-classpath",cp,"-d",str(out/"lab"),*map(str,paths)],check=True)
    print("TLC_NEUTRAL_DISCOVERY_COMPILE_PASS minecraft_runtime=0 actors=0")
if __name__=="__main__":main()

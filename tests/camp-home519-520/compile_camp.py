#!/usr/bin/env python3
"""Compile camp lab against reviewed exact installed NeoForge; no game, no downloads."""
import argparse,pathlib,subprocess,sys,hashlib,shutil
sys.dont_write_bytecode=True
BASE=pathlib.Path(__file__).resolve().parents[2]
def need(v):
    if not v:raise RuntimeError("camp compile preflight refused")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--installed",type=pathlib.Path,required=True)
    p.add_argument("--output",type=pathlib.Path,required=True)
    a=p.parse_args()
    root=a.installed.resolve(strict=True);out=a.output.absolute()
    need(root.is_dir() and out.parent.resolve()==out.parent and not out.exists() and not out.is_symlink())
    out.mkdir(mode=0o700)
    args=root/"libraries/net/neoforged/neoforge/21.1.268/unix_args.txt"
    need(args.resolve()==args and args.is_file())
    lines=args.read_text().splitlines();module=next(l[3:] for l in lines if l.startswith("-p "))
    legacy=next(l.split("=",1)[1] for l in lines if l.startswith("-DlegacyClassPath="))
    fixed=["libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar","libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar","libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar"]
    refs=[root/v for v in fixed+(module+":"+legacy).split(":")]
    need(all(x.is_file() and x.resolve()==x and x.is_relative_to(root/"libraries") for x in refs))
    cp=":".join(map(str,refs))
    src=BASE/"tests/camp-home519-520/src/main/java/fr/tlc/camp/lab"
    paths=[src/(n+".java") for n in ("CampFixture","CampHomeHost")]
    need(all(x.is_file() and x.resolve()==x for x in paths));(out/"lab").mkdir()
    subprocess.run(["java","-m","jdk.compiler/com.sun.tools.javac.Main","-proc:none","-source","21","-target","21","-classpath",cp,"-d",str(out/"lab"),*map(str,paths)],check=True)
    # Exact original reviewed author source, deterministic resource; no arbitrary plan.
    author=BASE/"tests/camp-home519-520/camp_fixture.py"
    need(hashlib.sha256(author.read_bytes()).hexdigest()=="900c45e83f2de0ee9ca538d77a4f9f9c529f758ae9dab8549b71174b2c2cfc72")
    sys.path.insert(0,str(author.parent))
    from camp_fixture import build,canonical
    raw=canonical(build())
    need(len(raw)==108293 and hashlib.sha256(raw).hexdigest()=="b1291f8ece91b30efb1363c33e3dac0b4c0fe7df39922bb9baf4af31bf72e717")
    with (out/"lab/camp_recipe.json").open("xb") as f:f.write(raw)
    (out/"lab/META-INF").mkdir()
    shutil.copyfile(BASE/"tests/camp-home519-520/src/main/resources/META-INF/neoforge.mods.toml",out/"lab/META-INF/neoforge.mods.toml")
    print("TLC_CAMP_COMPILE_PASS minecraft_runtime=0 actors=0")
if __name__=="__main__":main()

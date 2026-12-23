#!/usr/bin/env python3
"""Exact stock Ad Astra station helper compile. No game runtime in this entrypoint."""
import hashlib,importlib.util,io,json,os,re,subprocess,sys,tempfile
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
B=Path(__file__).resolve().parent
REPO=B.parent.parent
HELPER=B.parent/'rail-station-native/run.py'
if hashlib.sha256(HELPER.read_bytes()).hexdigest()!='679c163fc6586efa371f28ecb9de6d7ee1afac08e2c51081bf7099ff22c2f116':
    raise RuntimeError('exact reviewed helper refused')
spec=importlib.util.spec_from_file_location('rail_native_compile_helpers',HELPER)
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
P=REPO/'lab/playable/candidates/adastra-stock'
PROFILE=P/'ad-astra-stock-profile.json'
FIXTURE=P/'ad-astra-stock-station.json'
SOURCES=[B/'AdAstraStockEntry.java',B/'AdAstraStockStation.java']
META=B/'neoforge.mods.toml'
PINS={SOURCES[0]:'1d4496bb24a753f519e1181b83628f6d33678d8f5e9903465b31d7cf678dd82d',
      SOURCES[1]:'ed039b2ca3e69b64203445fb90d9766eadc55fd826bcee36cbb031700df32a40',
      META:'26c66903faa23a5288c76087e3d11d1d8db131b2cf7844ccd95b0a2c8aaceda9',
      PROFILE:'38f4e7ab22c3d62c733a8507a5bb154e668dd5e6b387ea595cf3ec0d6c626980',
      FIXTURE:'79bef46ca4ddae069952766ee030e405a0d472441eb8f1392d57dc23c3a6b01d'}
def env(root,java):
    return {"HOME":str(root/"home"),"JAVA_HOME":str(java),"PATH":f"{java}/bin:/usr/bin:/bin","LANG":"C.UTF-8"}
def prepare(root,java):
    r.verified(PINS)
    (root/"home").mkdir();d=root/"installed";d.mkdir();jar=d/"installer.jar"
    r.exclusive(jar,r.fetch(r.INSTALLER,"maven.neoforged.net",32<<20));r.need(r.sha(jar)==r.INSTALLER_HASH)
    with (root/"installer-private.log").open("xb") as f:
        q=subprocess.run([str(java/"bin/java"),"-jar","installer.jar","--installServer"],cwd=d,stdin=subprocess.DEVNULL,
          stdout=f,stderr=subprocess.STDOUT,timeout=420,env=env(root,java))
    r.need(q.returncode==0 and (d/r.ARGS).is_file() and r.sha(jar)==r.INSTALLER_HASH)
    profile=json.loads(PROFILE.read_bytes());mods=root/"stock";mods.mkdir();pins={}
    r.need(profile["minecraft"]=="1.21.1" and profile["neoforge"]=="21.1.268" and len(profile["files"])==4)
    for a in profile["files"]:
        name=Path(a["path"]).name;r.need(a["path"]=="mods/"+name and re.fullmatch(r"[a-zA-Z0-9_.-]+\.jar",name))
        raw=r.fetch(a["downloads"][0],"cdn.modrinth.com",a["fileSize"])
        r.need(len(raw)==a["fileSize"] and hashlib.sha1(raw).hexdigest()==a["hashes"]["sha1"]
              and hashlib.sha512(raw).hexdigest()==a["hashes"]["sha512"] and hashlib.sha256(raw).hexdigest()==a["sha256"])
        path=mods/name;r.exclusive(path,raw);pins[name]=a["sha256"]
    r.need(len(pins)==4);r.verified({mods/n:h for n,h in pins.items()})
    return d,mods,pins
def build(root,java,d,mods):
    r.verified(PINS)
    lines=(d/r.ARGS).read_text().splitlines();module=next(l[3:] for l in lines if l.startswith("-p "));legacy=next(l.split("=",1)[1] for l in lines if l.startswith("-DlegacyClassPath="))
    fixed=["libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar","libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar",
      "libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar"]
    refs=[d/x for x in fixed+(module+":"+legacy).split(":")]
    r.need(all(p.is_file() and p.resolve().is_relative_to(d) for p in refs))
    refs.extend(sorted(mods.glob("*.jar")));r.need(len(list(mods.iterdir()))==4)
    # Exact pinned Common Storage outer JAR holds its three ordinary compile
    # submodules; extract only these known members, never classload them here.
    nested=root/"compile-only-nested";nested.mkdir()
    with ZipFile(mods/"common-storage-lib-neoforge-1.21.1-0.0.10.jar") as z:
        names={f"META-INF/jars/common-storage-lib-{n}-neoforge-1.21.1-0.0.10.jar" for n in ("data","lookup","resources")}
        r.need({i.filename for i in z.infolist() if i.filename.endswith(".jar")}==names)
        for name in sorted(names):
            i=z.getinfo(name);r.need(0<i.file_size<=8<<20 and not i.flag_bits&1)
            raw=z.read(i);r.need(len(raw)==i.file_size)
            p=nested/Path(name).name;r.exclusive(p,raw);refs.append(p)
    out=root/"adastra-stock-classes";out.mkdir()
    with (root/"compile-private.log").open("xb") as f:
        q=subprocess.run([str(java/"bin/javac"),"-proc:none","--release","21","-classpath",":".join(map(str,refs)),"-d",str(out),*map(str,SOURCES)],
                         stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=120,env=env(root,java))
    if q.returncode!=0:
        with (root/"compile-private.log").open("rb") as f:raw=f.read(16384)
        print(raw.decode("utf8","replace").replace(str(B),"tests/adastra-stock").replace(str(root),"[temp]")[:12000],file=sys.stderr)
    r.need(q.returncode==0)
    cs=r.files(out,8<<20);r.need(set(cs)=={"fr/tlc/lab/AdAstraStockEntry.class","fr/tlc/lab/AdAstraStockEntry$Board.class","fr/tlc/lab/AdAstraStockStation.class"})
    jar=root/"tlc-adastra-stock-seed.jar"
    with ZipFile(jar,"x",compression=ZIP_DEFLATED) as z:
        for n,p in sorted(cs.items()):z.writestr(ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=ZIP_DEFLATED)
        z.writestr(ZipInfo("META-INF/neoforge.mods.toml",(1980,1,1,0,0,0)),META.read_bytes(),compress_type=ZIP_DEFLATED)
    with ZipFile(jar) as z:r.need(z.testzip() is None and set(z.namelist())==set(cs)|{"META-INF/neoforge.mods.toml"})
    return jar
def main():
    r.need(os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("GITHUB_REPOSITORY")=="Braoux/Minecraft---The-Lost-Civilization")
    java=Path(os.environ["JAVA_HOME_21_X64"]).resolve();r.need((java/"bin/javac").is_file())
    with tempfile.TemporaryDirectory(prefix="tlc-adastra-stock-compile-",dir=os.environ["RUNNER_TEMP"]) as t:
        root=Path(t);d,mods,pins=prepare(root,java);build(root,java,d,mods)
        print("TLC_ADASTRA_STOCK_COMPILE_PASS minecraft_runtime=0 official_refs=4 first_party_classes=3")
if __name__=="__main__":
    try:main()
    except Exception:
        print("TLC_ADASTRA_STOCK_COMPILE_REFUSED",file=sys.stderr);raise SystemExit(2)

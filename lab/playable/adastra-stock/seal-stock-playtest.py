#!/usr/bin/env python3
"""Seal the exact qualified Ad Astra stock player trial, not a gameplay claim."""
import argparse,base64,hashlib,io,json,stat,sys,zipfile
from pathlib import Path
STATIC={
"ADASTRA-INPUTS.json":"6e1eae4e5d486cb62b0a43260857d1a8d1acfa2e90c4fe2d95485f90c72b180d",
"tlc-ad-astra-stock.mrpack.base64":"bfd7f2a3f4be9a0da7ad42050f4965dc3c062cf2daac124a5fb4b2aa69afeab2",
"stock_world_gate.py":"2d7c55c341ed9766fd9b63331addb47ec201d000289eac83a274f45c0813e61d",
"Start-SPACE.bat":"664fc4c1d12ad5d9240f3077b8f08ab3629ead2b9fa22f5aeba08f896ae2ea1f",
"Stop-SPACE.bat":"0500880736edbf47da4d8ccc21589c5c3e5e85c3d907c8bd9143d2cb9ba1305e",
"README.md":"f2e38b696e2a2d9610136d07ddf0a738d143b68c8150a9f0b6dc00c3e74e0954"}
SEED={"adastra-stock-seed-not-playable.tar.gz":(243807,"8d8158d51bde0309e7cde4fe872ab3cdf746a8302ceb48556b37abee4a179737"),"aggregate-receipt.json":(400,"1b59d6ec9acc9349af862022e2525882cfc57458fff11305ee6dd7db931bf212")}
SMOKE={"adastra-launch-smoke.py":(45348,"f0bc0fe3a41d7c39934c0e424e164c7d025ff96fb9ee76ef655f3fe3d95095cc"),"player-qualification.txt":(193,"a694d0d95e399e72342b73f5246159b1f57b5492e9b8d1f8f0a2c14f9c19849a"),"smoke-aggregate.json":(713,"a619776a226d14fc783c008deb673d7e89c1dc4786fe6f45397956800360af5e")}
PACK_SHA="12a4baa317f9cc9039dbf1ed2bb2bbceea14a3f63957d757cbcd2a5c055660f0"
def need(v):
    if not v:raise ValueError("seal refused")
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,size,digest):
    st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size==size)
    b=p.read_bytes();post=p.lstat();need(len(b)==size and sha(b)==digest and (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==(post.st_dev,post.st_ino,post.st_size,post.st_mtime_ns))
    return b
def exact_directory(folder,names):
    need(folder.is_absolute() and folder.resolve()==folder and folder.is_dir() and not folder.is_symlink())
    need({p.name for p in folder.iterdir()}==set(names))
    return folder
def artifact(folder,outer,expected):
    folder=exact_directory(folder,{"outer.zip",*expected})
    raw=read(folder/"outer.zip",*outer)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(len(z.namelist())==len(expected) and set(z.namelist())==set(expected) and z.testzip() is None)
        out={}
        for name,(size,digest) in expected.items():
            i=z.getinfo(name);need(i.file_size==size and not i.is_dir() and not i.flag_bits&1 and stat.S_IFMT(i.external_attr>>16) in (0,stat.S_IFREG))
            b=z.read(i);need(b==read(folder/name,size,digest));out[name]=b
    return out
def package(static,seed_dir,smoke_dir):
    need(set(static)==set(STATIC) and all(sha(static[n])==h for n,h in STATIC.items()))
    seed=artifact(seed_dir,(244533,"f7f15dbe23531be60a21db650bae8ba162dafdce3b5b5ce2c73ba9afcf79587a"),SEED)
    smoke=artifact(smoke_dir,(46686,"442ace14355f0cd970daf4cc5e1bf0da97505dd0c6e6ba22952f903750d4024a"),SMOKE)
    active=smoke["adastra-launch-smoke.py"];qual=smoke["player-qualification.txt"]
    need(active.count(b"SOURCE_READY=True")==1 and active.count(b"DOCKER_PATH_QUALIFIED=False")==1 and active.count(b"QUALIFICATION_SHA256='UNSEALED'")==1)
    need(qual==f"schema=1\narchive_sha256={SEED['adastra-stock-seed-not-playable.tar.gz'][1]}\npack_sha256={PACK_SHA}\nsmoke=1\nsame_path_docker=1\n".encode())
    aggregate=json.loads(smoke["smoke-aggregate.json"])
    need(aggregate=={"schema":1,"kind":"stock-only closed Ad Astra Docker smoke, client unverified","seed_sha256":SEED["adastra-stock-seed-not-playable.tar.gz"][1],"pack_sha256":PACK_SHA,"gate_sha256":STATIC["stock_world_gate.py"],"smoke_launcher_sha256":SMOKE["adastra-launch-smoke.py"][1],"qualification_sha256":sha(qual),"same_path_docker":True,"native_same_uuid":True,"tank":True,"pad":9,"sign_blocks":2,"players":0,"public_ports":0,"gameplay":False,"player_release":False,"qa_host_absent":True})
    final=active.replace(b"DOCKER_PATH_QUALIFIED=False",b"DOCKER_PATH_QUALIFIED=True",1).replace(b"QUALIFICATION_SHA256='UNSEALED'",f"QUALIFICATION_SHA256='{sha(qual)}'".encode(),1)
    need(final.replace(b"DOCKER_PATH_QUALIFIED=True",b"DOCKER_PATH_QUALIFIED=False",1).replace(f"QUALIFICATION_SHA256='{sha(qual)}'".encode(),b"QUALIFICATION_SHA256='UNSEALED'",1)==active)
    compile(final,"adastra-launch.py","exec")
    pack=base64.b64decode(static["tlc-ad-astra-stock.mrpack.base64"].strip(),validate=True)
    need(len(pack)==2610 and sha(pack)==PACK_SHA)
    with zipfile.ZipFile(io.BytesIO(pack)) as z:
        need(z.namelist()==["modrinth.index.json"] and z.testzip() is None)
        j=json.loads(z.read("modrinth.index.json"))
        need(j["dependencies"]=={"minecraft":"1.21.1","neoforge":"21.1.268"} and len(j["files"])==4 and all(x["env"]=={"client":"required","server":"required"} for x in j["files"]))
    entries={n:b for n,b in static.items() if not n.endswith(".base64")}
    entries.update({"adastra-launch.py":final,"tlc-ad-astra-stock.mrpack":pack,"adastra-stock-seed-not-playable.tar.gz":seed["adastra-stock-seed-not-playable.tar.gz"],"player-qualification.txt":qual,"proof/native-aggregate-receipt.json":seed["aggregate-receipt.json"],"proof/docker-smoke-aggregate.json":smoke["smoke-aggregate.json"]})
    manifest={"schema":1,"kind":"TLC Ad Astra stock laboratory local player trial candidate","native_run":"51428238260","docker_run":"51437292074","port":25582,"gameplay_qualification":False,"windows_prism_qualification":False,"launch_qualification":False,"four_crew_qualification":False,"no_QA_jar":True,"members":{n:{"bytes":len(b),"sha256":sha(b)} for n,b in sorted(entries.items())}}
    entries["PACKAGE-MANIFEST.json"]=(json.dumps(manifest,sort_keys=True,ensure_ascii=True,indent=2)+"\n").encode("ascii")
    def build():
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_STORED) as z:
            for n,b in sorted(entries.items()):
                i=zipfile.ZipInfo(n,date_time=(2026,12,23,0,0,0));i.create_system=3;i.external_attr=(stat.S_IFREG|0o644)<<16
                z.writestr(i,b)
        return buf.getvalue()
    a,b=build(),build();need(a==b)
    with zipfile.ZipFile(io.BytesIO(a)) as z:
        need(z.testzip() is None and len(z.namelist())==len(entries) and set(z.namelist())==set(entries) and all(z.read(n)==v for n,v in entries.items()))
    return a,manifest
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--seed",type=Path,required=True);p.add_argument("--smoke",type=Path,required=True);p.add_argument("--output",type=Path);args=p.parse_args()
    base=exact_directory(args.source,STATIC)
    need(len({base,args.seed,args.smoke})==3)
    static={n:read(base/n,(base/n).lstat().st_size,h) for n,h in STATIC.items()}
    raw,manifest=package(static,args.seed,args.smoke)
    need(len(raw)==334195 and sha(raw)=="17cb7d192e719b8a0b0a113262fa3267c3c9d41c1f3d2a48c6676c61ca5ee09b")
    print(json.dumps({"bytes":len(raw),"sha256":sha(raw),"members":manifest["members"]},sort_keys=True))
    if args.output:
        out=args.output;need(out.is_absolute() and out.resolve()==out and not out.exists() and not out.is_symlink() and out.parent.is_dir() and not any(out.is_relative_to(x) for x in (base,args.seed,args.smoke)))
        with out.open("xb") as f:f.write(raw)
        need(out.read_bytes()==raw)
if __name__=="__main__":main()

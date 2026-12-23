#!/usr/bin/env python3
"""Candidate archive for the exact closed synthetic boat; never a player release."""
import hashlib,json,re,stat,uuid
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import naval_world_gate as g
ARCHIVE="naval294-checked-seed-not-playable.zip"
HOST="tlc-naval294-seed-host.jar"
MAX_HOST=8<<20
MAX_MANIFEST=2<<20
MAX_ARCHIVE=(g.CAP+MAX_HOST+MAX_MANIFEST+4*1024*1024)
def need(v,reason="EXPORT_GUARD"):
    if not v:raise g.Refused(reason)
def omit_defaults(s):
    # Only known, already strictly parsed server configs from the original
    # closed no-player world are eligible for a separately proved recreation.
    if "WORLD_SABLE_STALE_PRIVATE_ONLY" in s["export_hold"]:
        raise g.Refused("EXPORT_STALE_SABLE_HOLD")
    need(set(s["export_hold"])<={"WORLD_CONFIG_PRIVATE_ONLY"},"EXPORT_UNKNOWN_HOLD")
    names=set(s["files"])&g.PRIVATE_TOML
    need(bool(names)==("WORLD_CONFIG_PRIVATE_ONLY" in s["export_hold"]),"EXPORT_CONFIG_HOLD_MISMATCH")
    return {n:s["files"][n] for n in sorted(names)}
def omit_index(s,omitted):
    need(omitted==omit_defaults(s))
    base=g.without_lock(s) if g.LOCK in s["files"] else s
    return {"files":{n:v for n,v in base["files"].items() if n not in omitted},"dirs":base["dirs"],"export_hold":[]}
def approved_index(s,omitted,recreated):
    # recreated mapping must be obtained from a distinct actual native cold
    # boot, not copied from the original manifest.
    need(omitted==omit_defaults(s) and omitted==recreated,"EXPORT_DEFAULT_RECREATION_MISMATCH")
    return omit_index(s,omitted)["files"]
def read_member(z,name,maximum):
    info=z.getinfo(name)
    need(info.filename==name and info.file_size<=maximum and not info.is_dir() and info.flag_bits&1==0,"EXPORT_MEMBER")
    need(stat.S_ISREG(info.external_attr>>16),"EXPORT_MEMBER_TYPE")
    with z.open(info) as f:raw=f.read(maximum+1)
    need(len(raw)==info.file_size,"EXPORT_MEMBER_LENGTH")
    return raw
def metadata(raw):
    return {"bytes":len(raw),"sha256":g.sha(raw)}
def validate_host(raw):
    import io
    expected={"META-INF/neoforge.mods.toml","tlc294/naval-basin-v0.1-fixture-rle.json"}
    prefix="fr/tlc/playlab/Naval294SeedHost"
    with ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist();need(len(names)==len(set(names)) and len(names)<=32 and expected<=set(names),"EXPORT_HOST_MEMBERS")
        cls=set(names)-expected
        need(prefix+".class" in cls and all(re.fullmatch(re.escape(prefix)+r"(?:\$[A-Za-z0-9_]+)*\.class",n) for n in cls),"EXPORT_HOST_CLASSES")
        need(sum(i.file_size for i in z.infolist())<=MAX_HOST and all(not i.is_dir() for i in z.infolist()),"EXPORT_HOST_SIZE")
        need(z.testzip() is None,"EXPORT_HOST_CRC")
        for n in cls:need(z.getinfo(n).file_size<=MAX_HOST and z.read(n)[:4]==b"\xca\xfe\xba\xbe","EXPORT_HOST_CLASS")
        need(g.sha(z.read("META-INF/neoforge.mods.toml"))=="8a4c1220c9cbd261f0d144b97db21e196bfd51324a6d20ce4d2a74aa08d3998a","EXPORT_HOST_META")
        need(g.sha(z.read("tlc294/naval-basin-v0.1-fixture-rle.json"))=="fd59077972baf33f92255672dd3344219712a158f7d8afe26d3a7842ee92433f","EXPORT_HOST_FIXTURE")
def manifest_bytes(m):
    return (json.dumps(m,sort_keys=True,separators=(",",":"))+"\n").encode("ascii")
def check_archive(path,manifest,world,host,proof,original,omitted,recreated):
    idx=approved_index(original,omitted,recreated)
    need(manifest["world_files"]==idx and manifest["omitted_recreated_defaults"]==omitted,"EXPORT_INDEX")
    need(g.snapshot(world,g.LOCK in original['files'])==original,"EXPORT_SOURCE_CHANGED")
    need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and 0<path.stat().st_size<=MAX_ARCHIVE,"EXPORT_SIZE")
    expected={"manifest.json","host/"+HOST,"seed-proof.txt"}|{"world/"+n for n in idx}
    with ZipFile(path) as z:
        names=z.namelist();need(len(names)==len(set(names)) and set(names)==expected,"EXPORT_MEMBERS")
        need(read_member(z,"manifest.json",MAX_MANIFEST)==manifest_bytes(manifest),"EXPORT_MANIFEST")
        actual_host=read_member(z,"host/"+HOST,MAX_HOST);need(actual_host==host and metadata(actual_host)==manifest["host"],"EXPORT_HOST_HASH");validate_host(actual_host)
        need(read_member(z,"seed-proof.txt",256)==proof and metadata(proof)==manifest["proof"],"EXPORT_PROOF")
        total=0
        for n,meta in sorted(idx.items()):
            raw=read_member(z,"world/"+n,g.MAX_FILE);total+=len(raw);need(total<=g.CAP and metadata(raw)==meta,"EXPORT_WORLD_HASH")
            fam,active,hold=g.verify_member(n,raw)
            need(fam not in ("lock","private_toml") and hold is None,"EXPORT_WORLD_SCOPE")
    need(g.snapshot(world,g.LOCK in original['files'])==original,"EXPORT_SOURCE_CHANGED")
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def build_archive(lab,world,host_path,proof,original,omitted,recreated,nonce,ident,source_pins,artifact_pins,normalization,original_world_hash):
    idx=approved_index(original,omitted,recreated)
    need(re.fullmatch("[a-f0-9]{32}",nonce) is not None and str(uuid.UUID(ident))==ident and uuid.UUID(ident).int!=0,"EXPORT_IDENTITY")
    need(type(proof) is bytes and proof.startswith(f"TLC_NAVAL294_SEED_PROOF_V1\n{nonce}\n{ident}\n".encode("ascii")) and len(proof)<=256,"EXPORT_PROOF")
    host=g.secure_read(host_path,MAX_HOST);validate_host(host)
    manifest={"schema":1,"kind":"checked synthetic candidate, not playable","world_files":idx,"omitted_recreated_defaults":omitted,
      "host":metadata(host),"proof":metadata(proof),"seed_nonce":nonce,"native_uuid":ident,
      "sable_canonicalization":normalization,"original_world_snapshot_sha256":original_world_hash,
      "minecraft":"1.21.1","neoforge":"21.1.268","source_pins":source_pins,"official_artifact_references":artifact_pins,
      "players":0,"cold_same_uuid":True,"source_unchanged":True,"player_release":False,"native_driving":False,
      "same_path_docker":False}
    raw=manifest_bytes(manifest);need(len(raw)<=MAX_MANIFEST)
    archive=lab/ARCHIVE
    def add(z,name,data):
        i=ZipInfo(name,(1980,1,1,0,0,0));i.create_system=3;i.external_attr=(stat.S_IFREG|0o600)<<16
        z.writestr(i,data,compress_type=ZIP_DEFLATED)
    with ZipFile(archive,"x") as z:
        add(z,"manifest.json",raw);add(z,"host/"+HOST,host);add(z,"seed-proof.txt",proof)
        for n,meta in sorted(idx.items()):
            data=g.secure_read(world/n);need(metadata(data)==meta,"EXPORT_SOURCE_CHANGED")
            add(z,"world/"+n,data)
    digest=check_archive(archive,manifest,world,host,proof,original,omitted,recreated)
    return archive,digest,manifest

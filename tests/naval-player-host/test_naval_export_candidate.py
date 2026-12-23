#!/usr/bin/env python3
"""Pure/temporary synthetic export checks only; no Minecraft or upload."""
import gzip,hashlib,io,tempfile,types,unittest,warnings,struct
from pathlib import Path
from zipfile import ZipFile,ZipInfo
import naval_world_gate as g
import naval_export_candidate as e
import test_naval_world_gate as fixtures
import naval_sable_canonical as canonical
B=Path(__file__).resolve().parent
def m(raw):return e.metadata(raw)
def routine():
    lock=m(g.LOCK_BYTES);base={"level.dat":m(fixtures.NBT),g.LOCK:lock,"entities/r.0.0.mca":m(b"")}
    plain={"files":base,"dirs":["entities"],"export_hold":[]}
    cfg={n:m(b"[physics]\nvalue=1\n") for n in sorted(g.PRIVATE_TOML)}
    withcfg={"files":base|cfg,"dirs":["entities","serverconfig"],"export_hold":["WORLD_CONFIG_PRIVATE_ONLY"]}
    n=0
    def yes(v):
        nonlocal n;assert v;n+=1
    def no(f):
        nonlocal n
        try:f()
        except g.Refused:n+=1
        else:raise AssertionError("candidate accepted")
    yes(e.omit_defaults(plain)=={})
    yes(e.approved_index(plain,{}, {})=={k:v for k,v in base.items() if k!=g.LOCK})
    yes(e.omit_defaults(withcfg)==cfg)
    yes(e.omit_index(withcfg,cfg)["export_hold"]==[])
    yes(e.approved_index(withcfg,cfg,cfg)=={k:v for k,v in base.items() if k!=g.LOCK})
    no(lambda:e.approved_index(withcfg,cfg,{}))
    no(lambda:e.approved_index(withcfg,cfg,{**cfg,"unknown.toml":m(b"x")}))
    changed=dict(cfg);changed[next(iter(changed))]=m(b"different")
    no(lambda:e.approved_index(withcfg,cfg,changed))
    no(lambda:e.approved_index(withcfg,{},{}))
    no(lambda:e.omit_defaults(withcfg|{"export_hold":["WORLD_CONFIG_PRIVATE_ONLY","WORLD_SABLE_STALE_PRIVATE_ONLY"]}))
    no(lambda:e.omit_defaults(plain|{"export_hold":["WORLD_UNKNOWN_HOLD"]}))
    no(lambda:e.omit_defaults(plain|{"export_hold":["WORLD_CONFIG_PRIVATE_ONLY"]}))
    no(lambda:e.omit_defaults(withcfg|{"export_hold":[]}))
    print(f"Naval archive policy pure cases={n} passed")
def canonical_pure():
    n=0
    def yes(v):
        nonlocal n;assert v;n+=1
    def no(f):
        nonlocal n
        try:f()
        except g.Refused:n+=1
        else:raise AssertionError("bad Sable page accepted")
    for fam,sector in (("slvlr",128),("slvls",4096)):
        head=4096//sector;start=head+1;length=2
        raw=bytearray(4096+4*sector)
        struct.pack_into(">I",raw,0,(start<<8)|length)
        first=start*sector;size=len(fixtures.NBT)+1;end=first+4+size
        struct.pack_into(">I",raw,first,size);raw[first+4]=0;raw[first+5:end]=fixtures.NBT
        # Proven unallocated gap, allocated trailing slack, and free tail.
        raw[4096]=11;raw[end]=22;raw[-1]=33
        raw=bytes(raw)
        yes(g.verify_page(raw,fam)==(1,False))
        out,proof=canonical.canonical_page(raw,fam)
        yes(g.verify_page(out,fam)==(1,True))
        yes(out[:4096]==raw[:4096] and out[first:end]==raw[first:end] and len(out)==len(raw))
        yes(proof["zeroed_nonzero_bytes"]==3 and proof["records"]==1)
        yes(proof["before_sha256"]==g.sha(raw) and proof["after_sha256"]==g.sha(out))
        yes(canonical.canonical_page(out,fam)[0]==out)
        x=bytearray(raw);x[first+4]=1;no(lambda:canonical.canonical_page(bytes(x),fam))
        x=bytearray(raw);struct.pack_into(">I",x,4,(start<<8)|length);no(lambda:canonical.canonical_page(bytes(x),fam))
        x=bytearray(raw);x[first+5]=0;no(lambda:canonical.canonical_page(bytes(x),fam))
        no(lambda:canonical.canonical_page(raw[:-1],fam))
        yes(canonical.canonical_page(bytes(4096),fam)[0]==bytes(4096))
    print(f"Naval Sable canonical pure cases={n} passed")
def filesystem():
    with tempfile.TemporaryDirectory(prefix="tlc-naval-export-synthetic-") as tmp:
        lab=Path(tmp).resolve();world=lab/"world";world.mkdir();(world/"data").mkdir();(world/"sublevels").mkdir();(world/"entities").mkdir();(world/"serverconfig").mkdir()
        (world/"level.dat").write_bytes(fixtures.NBT);(world/g.LOCK).write_bytes(g.LOCK_BYTES)
        (world/"data/sable_sub_level_occupancy.dat").write_bytes(fixtures.NBT)
        (world/"sublevels/r.0.0.slvlr").write_bytes(fixtures.page(128));(world/"sublevels/r.0.0.0.slvls").write_bytes(fixtures.page(4096))
        (world/"entities/r.0.0.mca").write_bytes(b"")
        cfgname=sorted(g.PRIVATE_TOML)[0];(world/cfgname).write_bytes(b"[physics]\nvalue=1\n")
        original=g.snapshot(world,True);omitted=e.omit_defaults(original)
        # Synthetic recreated mapping is a test of the validator, not native evidence.
        host=lab/e.HOST
        fixture=B.parent.parent/"lab/playable/candidates/naval294/naval-basin-v0.1-fixture-rle.json"
        with ZipFile(host,"x") as z:
            z.writestr("fr/tlc/playlab/Naval294SeedHost.class",b"\xca\xfe\xba\xbeSynthetic")
            z.writestr("META-INF/neoforge.mods.toml",(B/"neoforge.mods.toml").read_bytes())
            z.writestr("tlc294/naval-basin-v0.1-fixture-rle.json",fixture.read_bytes())
        nonce="0"*32;ident="12345678-1234-4234-8234-123456789abc"
        proof=f"TLC_NAVAL294_SEED_PROOF_V1\n{nonce}\n{ident}\n0.00000,-52.00000,0.00000\n".encode()
        archive,digest,manifest=e.build_archive(lab,world,host,proof,original,omitted,omitted,nonce,ident,{}, {},{},g.sha(e.manifest_bytes(original)))
        assert g.snapshot(world,True)==original
        with ZipFile(archive) as z:
            assert "world/"+g.LOCK not in z.namelist() and "world/"+cfgname not in z.namelist()
            assert z.read("world/entities/r.0.0.mca")==b""
        assert e.check_archive(archive,manifest,world,host.read_bytes(),proof,original,omitted,omitted)==digest
        with ZipFile(archive,"a") as z:z.writestr("world/playerdata/forbidden.dat",b"not a player")
        try:e.check_archive(archive,manifest,world,host.read_bytes(),proof,original,omitted,omitted)
        except g.Refused:pass
        else:raise AssertionError("unexpected member accepted")
        assert g.snapshot(world,True)==original
        # Separate stale-source fixture. The original remains byte-identical;
        # canonical donor has no session.lock and only proven slack is zeroed.
        original_stale=lab/"stale-source"
        import shutil
        shutil.copytree(world,original_stale)
        p=original_stale/"sublevels/r.0.0.slvlr";p.write_bytes(fixtures.page(128,True))
        stale=g.snapshot(original_stale,True)
        donor=lab/"canonical-source";normalized,receipt=canonical.prepare(original_stale,donor,stale)
        assert len(receipt)==1 and next(iter(receipt.values()))["zeroed_nonzero_bytes"]==1
        assert g.snapshot(original_stale,True)==stale and g.snapshot(donor,False)==normalized
        assert canonical.verify(original_stale,donor,stale)==(normalized,receipt)
        assert not (donor/g.LOCK).exists() and "WORLD_SABLE_STALE_PRIVATE_ONLY" not in normalized["export_hold"]
        omitted2=e.omit_defaults(normalized)
        archive2root=lab/"archive2";archive2root.mkdir()
        archive2,digest2,manifest2=e.build_archive(archive2root,donor,host,proof,normalized,omitted2,omitted2,nonce,ident,{}, {},receipt,g.sha(e.manifest_bytes(stale)))
        assert e.check_archive(archive2,manifest2,donor,host.read_bytes(),proof,normalized,omitted2,omitted2)==digest2
        with ZipFile(archive2) as z:assert z.read("world/sublevels/r.0.0.slvlr")==p.read_bytes()[:-1]+b"\x00"
        assert g.snapshot(original_stale,True)==stale
    print("Naval archive synthetic filesystem/CRC/member/refusal and canonical source preservation checks passed")
if __name__=="__main__":routine();canonical_pure();filesystem()

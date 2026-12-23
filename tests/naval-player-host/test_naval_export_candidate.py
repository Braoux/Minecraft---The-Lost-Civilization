#!/usr/bin/env python3
"""Pure/temporary synthetic export checks only; no Minecraft or upload."""
import gzip,hashlib,io,tempfile,types,unittest,warnings
from pathlib import Path
from zipfile import ZipFile,ZipInfo
import naval_world_gate as g
import naval_export_candidate as e
import test_naval_world_gate as fixtures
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
        archive,digest,manifest=e.build_archive(lab,world,host,proof,original,omitted,omitted,nonce,ident,{}, {})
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
    print("Naval archive synthetic filesystem/CRC/member/refusal checks passed")
if __name__=="__main__":routine();filesystem()

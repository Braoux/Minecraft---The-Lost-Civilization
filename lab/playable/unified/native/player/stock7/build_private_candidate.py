"""Private compile-only target trial host for exact restored schema7.
No Java launch, no network/whitelist, no change to stored world, no release.
The old locked compiler and owner activation gates remain unchanged.
"""
from pathlib import Path
import owner_sources as own
import stock7_lineage as l

HERE=own.HERE
LOCKED='dbcb478c02ca367c382159ff959bd87a12c5e38f0ae6a7cf1ae11fd735120e2a'
OWNER='6b22463780b1c332066c889aebd1b2205d97705b9f7c4843fba22acbefcdacc4'
LINEAGE='79f122bd440b58c3a7d8e801ca1a771c2cedd15b2e4e51becdd68966ffff2f06'

def derive():
    own.exact(HERE/'owner_sources.py',OWNER);own.exact(HERE/'stock7_lineage.py',LINEAGE)
    raw=own.exact(HERE/'compile_locked.py',LOCKED)
    raw=own.once(raw,b"    return src,base['ROSTER']|EXTRA_CLASSES",b"""    # Exact same narrowly scoped two-route target trial as prior stock64.
    # No general permission, crew-airship route or operational gate activated.
    for n,key in (('UnifiedPlayerHost.java',b'ACTIVATION'),('UnifiedPlayerStations.java',b'ACTIVATION'),
        ('StockPlayerAccess.java',b'STOCK_ROUTES_ACTIVE'),('StockPlayerAccess.java',b'TARGET_TRIAL_ACTIVE'),
        ('GroundControlAdapter.java',b'TARGET_TRIAL_ACTIVE'),('TrainInteractionGate.java',b'TRAIN_PACKET_GATE_ACTIVE')):
        src[n]=own.once(src[n],key+b'=false;',key+b'=true;')
    return src,base['ROSTER']|EXTRA_CLASSES""")
    raw=own.once(raw,b'def compile_candidate(runtime,mods,jdk):',b'def compile_candidate(runtime,mods,jdk,output):\n    need(output.is_absolute() and output.resolve()==output and output.parent.is_dir() and not output.exists() and not output.is_symlink())')
    old=b"        print(f'TLC_STOCK7_LOCKED_COMPILE_PASS classes={len(roster)} exact_core_files=105 union_jars=9 nested=17 activation=0 actors=0 source_unchanged=1',flush=True)"
    new=b"""        output.mkdir(mode=0o700)
        jar=output/'tlc-unified-player-host.jar'
        with zipfile.ZipFile(jar,'x') as z:
            for n in sorted(actual_roster):
                z.writestr(zipfile.ZipInfo(n,(1980,1,1,0,0,0)),(out/n).read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
            for name,key in [('META-INF/neoforge.mods.toml','neoforge.mods.toml'),('tlc_unified_stock_train.mixins.json','tlc_unified_stock_train.mixins.json'),('tlc_ground_control.mixins.json','tlc_ground_control.mixins.json')]:
                z.writestr(zipfile.ZipInfo(name,(1980,1,1,0,0,0)),src[key],compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(jar) as z:
            extra={'META-INF/neoforge.mods.toml','tlc_unified_stock_train.mixins.json','tlc_ground_control.mixins.json'}
            need(z.testzip() is None and len(z.namelist())==len(actual_roster|extra) and set(z.namelist())==actual_roster|extra)
        receipt={'schema':1,'kind':'private compile-only stock7 target trial','mode':'active_private_candidate','player_release':False,'runtime_started':False,
                 'fixture':l.candidate(),'profile_sha256':l.PROFILE,'classes':len(actual_roster),'source_sha256':{n:own.sha(b) for n,b in sorted(src.items())},
                 'jar_sha256':q.sha(jar),'derived_builder_sha256':DERIVED_SHA,'core_manifest_sha256':q.INPUT,'union_outer_sha256':pins}
        with (output/'build-receipt.json').open('x') as f:json.dump(receipt,f,sort_keys=True,separators=(',',':'))
        os.chmod(jar,0o600);os.chmod(output/'build-receipt.json',0o600)
        print(f'TLC_STOCK7_PRIVATE_BUILD_PASS classes={len(roster)} exact_core_files=105 union_jars=9 nested=17 actors=0 runtime_started=0 release=0',flush=True)"""
    raw=own.once(raw,old,new)
    start=raw.index(b"if __name__=='__main__':")
    raw=raw[:start]+b"""if __name__=='__main__':
    import stock7_access_roster as archive_roster
    import uuid
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--runtime',type=Path,required=True);p.add_argument('--union-cache',type=Path,required=True);p.add_argument('--java-home',type=Path,required=True);p.add_argument('--archive',type=Path,required=True);p.add_argument('--proof',type=Path,required=True);p.add_argument('--provenance',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--private-target-trial',action='store_true',required=True);a=p.parse_args()
    need(a.private_target_trial and not l.READY)
    archive_roster.from_approved_archive(a.archive.absolute(),a.proof.absolute(),a.provenance.absolute(),str(uuid.uuid4()))
    compile_candidate(a.runtime.resolve(),a.union_cache.resolve(),a.java_home.resolve(),a.output.absolute())
"""
    return raw

def main():
    raw=derive();exec(compile(raw,'<exact stock7 private compile derivation>','exec'),{'__file__':str(Path(__file__).resolve()),'__name__':'__main__','DERIVED_SHA':own.sha(raw)})
if __name__=='__main__':main()

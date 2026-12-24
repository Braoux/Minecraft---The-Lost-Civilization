"""Fresh private schema7 owner staging only, no server or launcher invocation.
Exact reviewed compile-only JAR, strict import, roster, seal and secure properties.
Never touches /data or a user's volume; output is a new closed candidate folder.
"""
import argparse,json,os,shutil,tempfile,uuid,zipfile
from pathlib import Path
import build_private_candidate as b
import stock7_access_roster as roster
import stock7_lineage as l

q=roster.i.q
HERE=b.HERE
BUILDER_SHA='392a46dc57ef0bd63cba42102208d44f842085a813acbe73ea981de214834e2f'
BUILD_RECEIPT_SHA='3b2f14d9f3c888709e820609c87edd842511899c3f127259ae8fb5fff2a329a5'
HOST_SHA='5328abddbd38714f805220d930e32ac281a7aed8b1ef8a5ed6c87121d23920d6'
DERIVED_SHA='e24da85c6d1fbcbd16d96cd64dc8764dcadb641d49ab75c9b99a4965b8c791b6'

def need(ok):
    if not ok:raise ValueError('stock7 private stage refused')
def exact_build(build):
    b.own.exact(HERE/'build_private_candidate.py',BUILDER_SHA)
    raw=b.derive();need(b.own.sha(raw)==DERIVED_SHA)
    scope={'__file__':str(HERE/'build_private_candidate.py'),'__name__':'stock7_stage_sources'}
    exec(compile(raw,'<exact staged builder source>','exec'),scope)
    sources,classes=scope['sources']()
    receipt=json.loads(roster.i.file_pin(build/'build-receipt.json',BUILD_RECEIPT_SHA,65536))
    need(receipt=={'schema':1,'kind':'private compile-only stock7 target trial','mode':'active_private_candidate','player_release':False,
        'runtime_started':False,'fixture':l.candidate(),'profile_sha256':l.PROFILE,'classes':len(classes),
        'source_sha256':{n:b.own.sha(v) for n,v in sorted(sources.items())},'jar_sha256':HOST_SHA,
        'derived_builder_sha256':DERIVED_SHA,'core_manifest_sha256':q.INPUT,'union_outer_sha256':receipt['union_outer_sha256']})
    host=build/'tlc-unified-player-host.jar';roster.i.file_pin(host,HOST_SHA,8<<20)
    resources={'META-INF/neoforge.mods.toml','tlc_unified_stock_train.mixins.json','tlc_ground_control.mixins.json'}
    with zipfile.ZipFile(host) as z:need(z.testzip() is None and len(z.namelist())==len(classes|resources) and set(z.namelist())==classes|resources)
    return host,receipt

def exclusive(path,raw):
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600),'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())

def candidate_properties():
    p=q.props();p.update({'server-port':'25565','gamemode':'adventure','max-players':'4','force-gamemode':'true','online-mode':'true','enforce-secure-profile':'true'})
    need(p['server-ip']=='127.0.0.1' and p['enforce-whitelist']==p['white-list']=='true' and all(p[n]=='false' for n in ('enable-rcon','enable-query','enable-status','enable-jmx-monitoring')))
    return p

def stage(archive,proof,provenance,build,runtime,mods,dest):
    need(dest.is_absolute() and dest.resolve()==dest and not dest.exists() and not dest.is_symlink() and dest.parent.is_dir() and any(dest.is_relative_to(r) and dest!=r for r in (Path('/tmp'),Path('/workspace/shared'))) and not dest.is_relative_to(Path('/data')))
    need(not l.READY)
    host,receipt=exact_build(build)
    common=q.module(q.ROOT/'tests/crew-checkpoint-native/run_local.py',q.COMMON,'stock7_stage_common')
    manifest={e['path']:e for e in json.loads(q.pinned(q.ROOT/'tests/crew-checkpoint-native/inputs.json',q.INPUT))['files']}
    actual=common.files(runtime);need(len(manifest)==105 and set(actual)==set(manifest) and all(p.stat().st_size==manifest[n]['bytes'] and q.sha(p)==manifest[n]['sha256'] for n,p in actual.items()))
    entries,_=q.union_profile.profile(q.ROOT);need(len(entries)==9 and set(entries)=={p.name for p in mods.iterdir()});pins={}
    for n,e in entries.items():
        p=mods/n;need(p.is_file() and p.resolve()==p and not p.is_symlink());q.union_profile.verify_bytes(n,e,p.read_bytes());pins[n]=q.sha(p)
    need(pins==receipt['union_outer_sha256'])
    with tempfile.TemporaryDirectory(prefix='.stock7-owner-',dir=dest.parent) as temp:
        base=Path(temp);stage=base/'candidate';stage.mkdir(mode=0o700);play=stage/'play';play.mkdir(mode=0o700);(play/'native-reports').mkdir(mode=0o700);(play/'home').mkdir(mode=0o700)
        world=str(uuid.uuid4());raw=roster.from_approved_archive(archive,proof,provenance,world);imported=base/'strict-import';roster.i.extract_seed(archive,proof,provenance,imported)
        marks=q.receipts(imported);need(raw==roster.make(marks,world,l.ARCHIVE,l.PROOF,l.PROVENANCE,l.SOURCE))
        original=q.inventory(imported/q.WORLD);shutil.copytree(imported/q.WORLD,play/q.WORLD);need(q.inventory(play/q.WORLD)==original)
        common.copy_runtime(play,runtime,manifest)
        for n in sorted(entries):
            p=play/'mods'/n
            if p.exists():need(q.sha(p)==pins[n])
            else:exclusive(p,(mods/n).read_bytes());need(q.sha(p)==pins[n])
        exclusive(play/'mods'/host.name,host.read_bytes());need(q.sha(play/'mods'/host.name)==HOST_SHA)
        need({p.name for p in (play/'mods').iterdir()}==set(entries)|{host.name})
        bind=l.make_binding(world,HOST_SHA,b.own.sha(raw));cart=marks['.cart'].decode('ascii').strip()
        props=candidate_properties()
        for n,value in {'server.properties':''.join(f'{k}={v}\n' for k,v in props.items()).encode('ascii'),
            'ops.json':b'[]\n','whitelist.json':b'[]\n','eula.txt':b'eula=true\n',
            '.tlc-native-player-seal':l.seal_text(bind,cart).encode('ascii'),'.tlc-stock-access-roster':raw}.items():exclusive(play/n,value)
        exclusive(stage/'candidate-binding.json',(json.dumps(bind,sort_keys=True,separators=(',',':'))+'\n').encode('ascii'))
        report={'schema':1,'fixture':l.candidate(),'host_sha256':HOST_SHA,'world_files':len(original),'marker_files':10,'stock_fixtures':12,'sable_bodies':4,
            'runtime_started':False,'whitelist_entries':0,'routes_activated':0,'player_release':False}
        exclusive(stage/'stage-receipt.json',(json.dumps(report,sort_keys=True,separators=(',',':'))+'\n').encode('ascii'))
        need(q.inventory(imported/q.WORLD)==q.inventory(play/q.WORLD)==original and q.receipts(imported)==marks and q.sha(play/'.tlc-stock-access-roster')==bind['stock_roster_sha256'])
        need(all(p.stat().st_size==manifest[n]['bytes'] and q.sha(p)==manifest[n]['sha256'] for n,p in actual.items()) and all(q.sha(mods/n)==h for n,h in pins.items()))
        need(q.sha(archive)==l.ARCHIVE and q.sha(proof)==l.PROOF and q.sha(provenance)==l.PROVENANCE and q.sha(host)==HOST_SHA)
        roster.i.publish(stage,dest)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('archive','proof','provenance','build','runtime','union-cache','destination'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--private-stage-only',action='store_true',required=True);a=p.parse_args();need(a.private_stage_only)
    print('TLC_STOCK7_PRIVATE_OWNER_STAGE_PASS '+json.dumps(stage(a.archive.absolute(),a.proof.absolute(),a.provenance.absolute(),a.build.absolute(),a.runtime.resolve(),a.union_cache.resolve(),a.destination.absolute()),sort_keys=True),flush=True)

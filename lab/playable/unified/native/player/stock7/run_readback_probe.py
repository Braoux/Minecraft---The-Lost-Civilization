"""One real zero-actor readback probe on a fresh strict schema7 import.
Does not activate player owner, routes, controls, whitelist or old export.
Exact old closed proof classes plus readback source; distinct private JAR.
"""
import argparse,json,os,re,shutil,subprocess,tempfile,uuid,zipfile
from pathlib import Path
import compile_locked as c
import owner_sources as own
import stock7_lineage as l
import stock7_access_roster as roster

q=roster.i.q
HERE=own.HERE;ROOT=own.ROOT
COMPILER_PIN='dbcb478c02ca367c382159ff959bd87a12c5e38f0ae6a7cf1ae11fd735120e2a'
READBACK_PIN='5f67794273a85f5449b0f2985420e10520a5cf9d4f6339e8baf14b5a10ba8b71'
ROSTER_PIN='31637a73fa14cbf9589be2adc39c9663e7583df488066545e8d42fc730b2d25a'
PROBE_MARK=b'TLC_STOCK7_NATIVE_READBACK_PASS ground=1 train=1 crew_airship_parked=1 actors=0 routes=0'
EXTRA=frozenset({'fr/tlc/unified/StockReadback.class','fr/tlc/unified/StockReadback$1.class','fr/tlc/unified/StockReadback$Pose.class','fr/tlc/unified/StockReadback$Sable.class',
'fr/tlc/unified/StockPlayerAccess.class','fr/tlc/unified/StockPlayerAccess$Owner.class','fr/tlc/unified/SessionJournal.class','fr/tlc/unified/SessionJournal$Event.class','fr/tlc/unified/SessionJournal$Outcome.class','fr/tlc/unified/SessionJournal$EndReason.class'})

GATES=b'TLC_STOCK7_NATIVE_READBACK_GATES ground=1 train=1 crew=1 actors=0'
BEFORE=b'TLC_UNIFIED_CORE_HABITABLE_TRANSIT mode=cold safe_points=29 sable_overlap=4 foreign_overlap=3 players=0 routes=0'
AFTER=b'TLC_UNIFIED_CORE_COLD_PASS same_uuid=1 create_active=1 hub_pads=19 stock_fixtures=12 players=0 routes=0'

def probe_markers(log):
    lines=log.splitlines()
    markers=[x for x in lines if b'TLC_STOCK7_NATIVE_READBACK_' in x]
    return markers==[GATES,PROBE_MARK] and lines.count(BEFORE)==lines.count(AFTER)==1 and lines.index(BEFORE)<lines.index(GATES)<lines.index(PROBE_MARK)<lines.index(AFTER)

def probe_source():
    old=q.activate(own.CREW/'UnifiedCoreHost.java',q.HOST,q.HOST_ACTIVE)
    hook=b'                save();System.out.println("TLC_UNIFIED_CORE_COLD_PASS'
    raw=own.once(old,hook,b'                probeStock7Readback();\n'+hook)
    method=b'''    private void probeStock7Readback()throws Exception{
        must(level.players().isEmpty()&&level.getServer().getPlayerList().getPlayers().isEmpty());
        Path file=root.resolve(".tlc-stock7-probe-roster");
        must(Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS)&&file.toRealPath().equals(file)&&Files.size(file)>0&&Files.size(file)<=2048);
        byte[] raw=Files.readAllBytes(file);must(raw.length>0&&raw.length<=2048);
        String[] header=new String(raw,java.nio.charset.StandardCharsets.US_ASCII).split("\\n",2)[0].split(" ",-1);
        must(header.length==6&&header[0].equals("TLC_STOCK_ACCESS_7"));
        UUID world=UUID.fromString(header[1]);must(world.version()==4&&world.variant()==2&&!world.equals(cartId));
        StockReadback w=new StockReadback(level,raw,world,cartId,"'''+l.ARCHIVE.encode()+b'''","'''+l.PROOF.encode()+b'''","'''+l.PROVENANCE.encode()+b'''","'''+l.SOURCE.encode()+b'''");
        boolean ground=w.ready(StockTransitWitness.Station.GROUND);String groundGate=w.diagnostic();
        boolean train=w.ready(StockTransitWitness.Station.TRAIN);boolean crew=w.crewAirshipReady();String crewGate=w.diagnostic();
        System.out.printf(Locale.ROOT,"TLC_STOCK7_READBACK_DIAGNOSTIC ground_gate=%s crew_gate=%s%n",groundGate,crewGate);
        System.out.printf(Locale.ROOT,"TLC_STOCK7_NATIVE_READBACK_GATES ground=%d train=%d crew=%d actors=0%n",ground?1:0,train?1:0,crew?1:0);
        must(ground&&train&&crew);
        System.out.println("'''+PROBE_MARK+b'''");
    }
'''
    raw=own.once(raw,b'    private void tick(ServerTickEvent.Post e){',method+b'    private void tick(ServerTickEvent.Post e){')
    q.need(raw.count(b'probeStock7Readback();')==1 and raw.count(PROBE_MARK)==1)
    return raw

def build(base,source,mods,entries,jdk,common,proofjar):
    own.exact(HERE/'compile_locked.py',COMPILER_PIN);own.exact(HERE/'StockReadback.java',READBACK_PIN);own.exact(HERE/'stock7_access_roster.py',ROSTER_PIN)
    q.need(proofjar.is_file() and proofjar.resolve()==proofjar and q.sha(proofjar)==roster.i.JAR_SHA)
    src,_=c.sources();work=base/'build';work.mkdir();staged=work/'src';staged.mkdir();out=work/'classes';out.mkdir();nested=work/'nested';nested.mkdir()
    raw={'UnifiedCoreHost.java':probe_source(),**{n:src[n] for n in ('StockReadback.java','StockPlayerAccess.java','SessionJournal.java')}}
    for n,b in raw.items():(staged/n).write_bytes(b)
    libs=source/'libraries';patched=libs/'net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar';srg=libs/'net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar'
    others=[p for p in sorted(libs.rglob('*.jar')) if p!=patched and not p.is_relative_to(libs/'net/minecraft/server')];ex=[]
    for n in sorted(entries):
        with zipfile.ZipFile(mods/n) as z:
            for i in z.infolist():
                if not i.filename.startswith(('META-INF/jarjar/','META-INF/jars/')) or not i.filename.endswith('.jar'):continue
                q.need(0<i.file_size<=128<<20 and len(ex)<64);target=nested/Path(i.filename).name;b=z.read(i);q.need(len(b)==i.file_size)
                if target.exists():q.need(target.is_file() and target.read_bytes()==b);continue
                with target.open('xb') as f:f.write(b)
                ex.append(target)
    q.need(len(ex)==17);cp=os.pathsep.join(map(str,[patched,srg,*others,*[mods/n for n in sorted(entries)],*ex,proofjar]));env,_=common.java_env(work,jdk)
    v=subprocess.run([str(jdk/'bin/javac'),'-version'],capture_output=True,check=True,timeout=10,env=env);q.need(re.match(rb'javac 21(?:[.\s]|$)',v.stdout+v.stderr))
    r=subprocess.run([str(jdk/'bin/javac'),'-proc:none','--release','21','-cp',cp,'-d',str(out),*map(str,sorted(staged.glob('*.java')))],capture_output=True,timeout=120,env=env)
    if r.returncode:print(r.stderr.decode('utf-8','replace')[:8000]);raise ValueError('compile')
    classes={p.relative_to(out).as_posix():p for p in out.rglob('*.class')};q.need(set(classes)==EXTRA|{'fr/tlc/unified/UnifiedCoreHost.class'})
    _,old=q.historical_roster();resources={'META-INF/neoforge.mods.toml','camp_recipe.json','tlc294/naval-basin-v0.1-fixture-rle.json'};jar=work/'tlc-stock7-readback-proof.jar'
    with zipfile.ZipFile(proofjar) as original,zipfile.ZipFile(jar,'x',compression=zipfile.ZIP_DEFLATED) as outjar:
        q.need(original.testzip() is None and len(original.namelist())==len(old|resources) and set(original.namelist())==old|resources)
        for n in sorted(set(original.namelist())-set(classes)):outjar.writestr(n,original.read(n))
        for n,p in sorted(classes.items()):outjar.writestr(n,p.read_bytes())
    with zipfile.ZipFile(jar) as z:q.need(z.testzip() is None and set(z.namelist())==old|EXTRA|resources and len(z.namelist())==len(old|EXTRA|resources))
    print('TLC_STOCK7_READBACK_PROBE_COMPILE_PASS classes=48 player_owner=0 routes=0',flush=True)
    return jar

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--archive',type=Path,required=True);ap.add_argument('--proof',type=Path,required=True);ap.add_argument('--provenance',type=Path,required=True);ap.add_argument('--proof-jar',type=Path,required=True);ap.add_argument('--runtime',type=Path,required=True);ap.add_argument('--union-cache',type=Path,required=True);ap.add_argument('--java-home',type=Path,required=True);ap.add_argument('--accept-eula',action='store_true',required=True);a=ap.parse_args();q.need(a.accept_eula)
    runtime=a.runtime.resolve();mods=a.union_cache.resolve();jdk=a.java_home.resolve();common=q.module(ROOT/'tests/crew-checkpoint-native/run_local.py',q.COMMON,'readback7_common');cleanup=q.module(ROOT/'tests/ground-motion-e-native/parse_result.py',q.CLEANUP,'readback7_cleanup')
    import sys
    p=ROOT/'tests/camp-home519-520/native_camp.py';sys.path.insert(0,str(p.parent));budget=q.module(p,q.CAMP,'readback7_budget')
    manifest={e['path']:e for e in json.loads(q.pinned(ROOT/'tests/crew-checkpoint-native/inputs.json',q.INPUT))['files']};actual=common.files(runtime);q.need(len(manifest)==105 and set(actual)==set(manifest) and all(p.stat().st_size==manifest[n]['bytes'] and q.sha(p)==manifest[n]['sha256'] for n,p in actual.items()))
    entries,_=q.union_profile.profile(ROOT);q.need(len(entries)==9 and set(entries)=={p.name for p in mods.iterdir()});pins={}
    for n,e in entries.items():
        p=mods/n;q.need(p.is_file() and not p.is_symlink() and p.resolve()==p);q.union_profile.verify_bytes(n,e,p.read_bytes());pins[n]=q.sha(p)
    common.enable_isolated_loopback();base=Path(tempfile.mkdtemp(prefix='tlc-stock7-readback-')).resolve();ok=False
    try:
        # New isolated donor from strict archive, never a played world or old volume.
        world=str(uuid.uuid4());raw=roster.from_approved_archive(a.archive.absolute(),a.proof.absolute(),a.provenance.absolute(),world)
        imported=base/'imported';roster.i.extract_seed(a.archive.absolute(),a.proof.absolute(),a.provenance.absolute(),imported);original=q.inventory(imported/q.WORLD);markers=q.receipts(imported)
        q.need(raw==roster.make(markers,world,l.ARCHIVE,l.PROOF,l.PROVENANCE,l.SOURCE))
        jar=build(base,runtime,mods,entries,jdk,common,a.proof_jar.absolute());jarsha=q.sha(jar);root,nonce=q.prepare(base,runtime,manifest,mods,entries,jar,'cold',common);shutil.copytree(imported/q.WORLD,root/q.WORLD);q.need(q.inventory(root/q.WORLD)==original)
        for n,v in markers.items():
            with (root/n).open('xb') as f:f.write(v)
        with (root/'.tlc-stock7-probe-roster').open('xb') as f:f.write(raw)
        q.need(q.sha(root/'mods'/jar.name)==jarsha)
        q.run(root,nonce,'cold',jdk,common,cleanup,budget)
        log=(root/'private-joint.log').read_bytes();q.need(probe_markers(log) and q.sha(jar)==q.sha(root/'mods'/jar.name)==jarsha)
        q.need(q.inventory(imported/q.WORLD)==original and q.receipts(imported)==q.receipts(root)==markers and (root/'.tlc-stock7-probe-roster').read_bytes()==raw)
        q.need(q.sha(a.archive.absolute())==l.ARCHIVE and q.sha(a.proof.absolute())==l.PROOF and q.sha(a.provenance.absolute())==l.PROVENANCE and q.sha(a.proof_jar.absolute())==roster.i.JAR_SHA)
        q.need(all(p.stat().st_size==manifest[n]['bytes'] and q.sha(p)==manifest[n]['sha256'] for n,p in actual.items()) and all(q.sha(mods/n)==h for n,h in pins.items()))
        print(PROBE_MARK.decode(),flush=True);print('TLC_STOCK7_READBACK_PROBE_COMPLETE source_unchanged=1 closed=1 release=0',flush=True);ok=True
    finally:
        if ok:shutil.rmtree(base)
        else:print('TLC_STOCK7_READBACK_PROBE_DIAGNOSTIC retained=1',flush=True)
if __name__=='__main__':main()

"""One exact *new* locally isolated common-world seed/cold proof, not an export.
Never calls the historical hosted runner or activates the checkout. Uses cached
exact Core + union files only, no network/credentials/player/world input.
"""
import argparse,ast,hashlib,io,json,os,re,resource,secrets,shutil,signal,stat,subprocess,sys,tempfile,time,types,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[4];NATIVE=HERE.parent
sys.path.insert(0,str(NATIVE))
WORLD='tlc-unified-core'
COMMON='7194546da704b50d308c17262868283eec268fb036ec382810a263708aad5776'
CLEANUP='c35afdffdd93085071cb3bb8854f8d2df8a64f921d654dbed27ed5897d9d9b0e'
INPUT='b36f21de0c6422703795b9bc8e67938f355a51c52688ae45d70b21f16e78dee1'
OLD_RUNNER='3ff089304ed8ab0bef0287440172e8e4d23d6aff94dd9bd5235b683d1fc13382'
HOST='828aece2b8f6ad3ce533c14b5f6924773310a23b200ffcfb94770b6c6aaff73c'
HOST_ACTIVE='ba89396449e39d4a71ddcbe844624833903f29556899dddf3d10630e403a9952'
ADAPTER='923a96a016e5bd376e5de106c5deab947358efb2af6978aadcb39d8a1bb733ac'
ADAPTER_ACTIVE='9f5bd8184e2b07f3f9c2a02496534df8d3cbaa572ec2d1f39778509fc9de2dd1'
TRANSIT='4d9255f00c51d260bb6a8e4b962333b7a475c65b33ff80773b03db96ccc20d29'
PLAN='80b31a84efc0f2f916353a80de0c97b0ecd9f3cdb4bfe995af6d910675fead4d'
CAMP='8cbef1f1b8364679f3ccf0cff4d0450209aeee547989b59f57b4ac16450d59bb'
CAMP_FIXTURE='900c45e83f2de0ee9ca538d77a4f9f9c529f758ae9dab8549b71174b2c2cfc72'
STAGE='scope'

def need(ok):
    if not ok:raise ValueError('joint local guard')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pinned(p,h,maxbytes=262144):
    need(p.is_file() and not p.is_symlink() and p.resolve()==p and 0<p.stat().st_size<=maxbytes)
    b=p.read_bytes();need(hashlib.sha256(b).hexdigest()==h);return b
def module(p,h,name):
    raw=pinned(p,h);m=types.ModuleType(name);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
# All profile/pack inputs pinned before imports; execute exact module bytes,
# not timestamp-valid cached bytecode. No network lookups by these modules.
INPUT_LOCKS={'lab/playable/unified/audit.py': 'b103e2cbf79ae0d8c378b7faca816513cbbf31bfa4d62c603485c1dac549d4a7', 'lab/playable/unified/hub.py': 'd5eda9f42b3c8d62e3902e5649adaad07e3b9f447de0107e0c3aaf08a2132a92', 'lab/playable/unified/native/closed_pack.py': 'cc880ed6e2fc4625cdc01eef99992ec243f6c19a6f1ff120411a5ca0b9d21d04', 'lab/playable/unified/native/union_profile.py': 'e409af5c55416deac9ebffa496a8fc5512c9652899b68f9efb8df20a20208c09', 'lab/playable/unified/native/crew_airship/parse_joint.py': '869d1031a417f88b95941ecd316e6df873a2e32e6e42aa6e161bbdad8c8095de', 'lab/playable/unified/plan.json': 'a0245af7a570ed58d2ab5004f06e2e58e413ad802399b0f50537880bb404f1ab', 'lab/playable/stations.json': 'ee14aff156acbd42dfded881008d07796c1b24d9d36e5ffdded2d385bf6963c8', 'lab/playable/selector/profiles.json': '27242a76a5da78052a35bc790596f11829fb3526285fe6b5c4189f0ff36d3d74', 'tests/train290-seed/player-docker/tlc-lab-core.mrpack.base64': '8b7fdbdbab7ac85240841518f78f3a0ec3c4655bdc6bb8b9c48983012cfe5a6f', 'tests/crew120-train-seed/player-docker/tlc-lab-core.mrpack.base64': '8b7fdbdbab7ac85240841518f78f3a0ec3c4655bdc6bb8b9c48983012cfe5a6f', 'lab/playable/naval294/tlc-naval294.mrpack.base64': '9ca2fc48b1d59fc88cfb6fb1451802069d3dea676247f9af7f0da377637ff4d4', 'lab/playable/submarine415/tlc-sub415.mrpack.base64': '9ca2fc48b1d59fc88cfb6fb1451802069d3dea676247f9af7f0da377637ff4d4', 'lab/playable/civilair/tlc-civilair.mrpack.base64': '8eb75255a68e1c5b83af0bbbe26ad4364c79b2a5934fb4ad27a532d22113a8f6', 'lab/playable/adastra-stock/tlc-ad-astra-stock.mrpack.base64': 'bfd7f2a3f4be9a0da7ad42050f4965dc3c062cf2daac124a5fb4b2aa69afeab2', 'tests/civilair-player-release/modrinth.index.json': 'e6e69b5428700c46a4d82810e50d0215bf7a2d72cf423490d1b35cb38819bb14', 'lab/playable/civilair/CIVILAIR-INPUTS.json': '72681d9c37ba4f74971906f78936a75f37dfd5cccd8f8b0997d425366ee82a14'}
for path,h in INPUT_LOCKS.items():pinned(ROOT/path,h,1<<20)
def locked_module(name,path):
    p=ROOT/path;raw=pinned(p,INPUT_LOCKS[path]);m=types.ModuleType(name);m.__file__=str(p);sys.modules[name]=m;exec(compile(raw,str(p),'exec'),m.__dict__);return m
locked_module('audit','lab/playable/unified/audit.py');locked_module('hub','lab/playable/unified/hub.py')
closed_pack=locked_module('closed_pack','lab/playable/unified/native/closed_pack.py');union_profile=locked_module('union_profile','lab/playable/unified/native/union_profile.py')
parser=locked_module('parse_joint','lab/playable/unified/native/crew_airship/parse_joint.py');parse,diagnostics,MAX_LOG=parser.parse,parser.diagnostics,parser.MAX_LOG

def activate(p,before,after):
    raw=pinned(p,before);need(raw.count(b'ACTIVATION=false')==1);active=raw.replace(b'ACTIVATION=false',b'ACTIVATION=true');need(hashlib.sha256(active).hexdigest()==after);return active

def historical_roster():
    # Static reading of exact old source; never import or call its hosted gate.
    raw=pinned(NATIVE/'run_closed.py',OLD_RUNNER);tree=ast.parse(raw);values={}
    for node in tree.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in {'STOCK_PINS','GROUND_SOURCES','HABITABLE_SOURCES','TRANSIT_PIN','META_PIN'}:values[node.targets[0].id]=ast.literal_eval(node.value)
    need(set(values)=={'STOCK_PINS','GROUND_SOURCES','HABITABLE_SOURCES','TRANSIT_PIN','META_PIN'})
    rosters=[]
    for node in ast.walk(tree):
        if isinstance(node,ast.Set) and len(node.elts)==37:
            try:r=ast.literal_eval(node)
            except (ValueError,TypeError):continue
            if 'fr/tlc/unified/UnifiedCoreHost.class' in r:rosters.append(r)
    need(len(rosters)==1);return values,rosters[0]|{'fr/tlc/unified/CrewAirshipStockStation.class'}

def compile_host(work,source,mods,entries,jdk,common):
    vals,roster=historical_roster();src=work/'src';src.mkdir();out=work/'classes';out.mkdir();nested=work/'nested';nested.mkdir();files=[]
    for n,h in vals['STOCK_PINS'].items():
        if n=='StockTransitWitness.java':raw=pinned(HERE/n,TRANSIT)
        else:raw=pinned(NATIVE/n,h)
        p=src/n;p.write_bytes(raw);files.append(p)
    for n,h in vals['GROUND_SOURCES'].items():
        raw=pinned(ROOT/'tests/ground-player-mode/src/main/java'/n,h);need(raw.count(b'package fr.tlc.playlab;')==1);p=src/n;p.write_bytes(raw.replace(b'package fr.tlc.playlab;',b'package fr.tlc.unified;'));files.append(p)
    for n,h in vals['HABITABLE_SOURCES'].items():p=ROOT/n;pinned(p,h);files.append(p)
    transit=NATIVE/'TransitSafety.java';pinned(transit,vals['TRANSIT_PIN']);files.append(transit)
    for n,h,a in [('UnifiedCoreHost.java',HOST,HOST_ACTIVE),('CrewAirshipStockStation.java',ADAPTER,ADAPTER_ACTIVE)]:
        p=src/n;p.write_bytes(activate(HERE/n,h,a));files.append(p)
    libs=source/'libraries';patched=libs/'net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar';srg=libs/'net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar'
    others=[p for p in sorted(libs.rglob('*.jar')) if p!=patched and not p.is_relative_to(libs/'net/minecraft/server')];ex=[]
    for name in sorted(entries):
        zpath=mods/name;union_profile.verify_bytes(name,entries[name],zpath.read_bytes())
        with zipfile.ZipFile(zpath) as z:
            for i in z.infolist():
                if not i.filename.startswith(('META-INF/jarjar/','META-INF/jars/')) or not i.filename.endswith('.jar'):continue
                need(0<i.file_size<=128<<20 and len(ex)<64);target=nested/Path(i.filename).name
                raw=z.read(i);need(len(raw)==i.file_size)
                if target.exists():need(target.is_file() and target.read_bytes()==raw);continue
                with target.open('xb') as f:f.write(raw)
                ex.append(target)
    cp=os.pathsep.join(map(str,[patched,srg,*others,*[mods/n for n in sorted(entries)],*ex]));env,_=common.java_env(work,jdk)
    ver=subprocess.run([str(jdk/'bin/javac'),'-version'],capture_output=True,check=True,timeout=10,env=env);need(re.match(rb'javac 21(?:[.\s]|$)',ver.stdout+ver.stderr))
    r=subprocess.run([str(jdk/'bin/javac'),'-proc:none','-cp',cp,'-d',str(out),*map(str,files)],capture_output=True,timeout=120,env=env)
    if r.returncode:
        (work/'private-compile.log').write_bytes(r.stdout+r.stderr);print('TLC_CREW_JOINT_LOCAL_COMPILE_REFUSED',flush=True);raise ValueError('compile')
    actual={p.relative_to(out).as_posix():p for p in out.rglob('*.class')};need(set(actual)==roster and len(actual)==38)
    naval=pinned(ROOT/'lab/playable/candidates/naval294/naval-basin-v0.1-fixture-rle.json','fd59077972baf33f92255672dd3344219712a158f7d8afe26d3a7842ee92433f')
    camp=module(ROOT/'tests/camp-home519-520/camp_fixture.py',CAMP_FIXTURE,'crew_joint_camp_recipe');recipe=camp.canonical(camp.build());need(len(recipe)==108293 and hashlib.sha256(recipe).hexdigest()=='b1291f8ece91b30efb1363c33e3dac0b4c0fe7df39922bb9baf4af31bf72e717')
    jar=work/'tlc-unified-crew-airship-proof.jar';meta=pinned(NATIVE/'neoforge.mods.toml',vals['META_PIN'])
    with zipfile.ZipFile(jar,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for n,p in sorted(actual.items()):z.write(p,n)
        z.writestr('tlc294/naval-basin-v0.1-fixture-rle.json',naval);z.writestr('camp_recipe.json',recipe);z.writestr('META-INF/neoforge.mods.toml',meta)
    with zipfile.ZipFile(jar) as z:need(z.testzip() is None and set(z.namelist())==set(actual)|{'tlc294/naval-basin-v0.1-fixture-rle.json','camp_recipe.json','META-INF/neoforge.mods.toml'})
    print('TLC_CREW_JOINT_LOCAL_COMPILE_PASS classes=38 third_party_bundled=0',flush=True);return jar

def props():return {'level-name':WORLD,'level-seed':'5462026','level-type':'minecraft:flat','generate-structures':'false','generator-settings':json.dumps({'biome':'minecraft:plains','layers':[{'block':'minecraft:bedrock','height':1},{'block':'minecraft:dirt','height':2},{'block':'minecraft:grass_block','height':1}],'structure_overrides':[]},separators=(',',':')),'server-ip':'127.0.0.1','server-port':'0','online-mode':'true','enforce-secure-profile':'true','white-list':'true','enforce-whitelist':'true','enable-rcon':'false','enable-query':'false','enable-status':'false','enable-jmx-monitoring':'false','difficulty':'peaceful','spawn-monsters':'false','spawn-animals':'true','spawn-npcs':'false','view-distance':'4','simulation-distance':'4','max-players':'1','gamemode':'survival','pvp':'false','force-gamemode':'true','spawn-protection':'0'}

def prepare(base,source,manifest,mods,entries,jar,mode,common):
    nonce=secrets.token_hex(16);root=base/(WORLD+'-'+nonce);root.mkdir(mode=0o700);common.copy_runtime(root,source,manifest)
    for n,e in entries.items():
        p=root/'mods'/n
        if p.exists():union_profile.verify_bytes(n,e,p.read_bytes())
        else:
            raw=(mods/n).read_bytes();union_profile.verify_bytes(n,e,raw)
            with p.open('xb') as f:f.write(raw)
    shutil.copyfile(jar,root/'mods'/jar.name)
    for n,v in {'server.properties':''.join(f'{k}={v}\n' for k,v in props().items()),'ops.json':'[]\n','whitelist.json':'[]\n','eula.txt':'eula=true\n','.tlc-unified-seal':f'TLC_UNIFIED_CORE {mode} {nonce} union\n'}.items():
        with (root/n).open('xb') as f:f.write(v.encode('ascii'))
    with (root/'crew-airship-plan.json').open('xb') as f:f.write(pinned(HERE/'plan.json',PLAN))
    need(not (root/WORLD).exists())
    if mode=='seed':closed_pack.install(root/WORLD/'datapacks'/'tlc_unified_closed')
    return root,nonce

def inventory(world):
    need(world.is_dir() and not world.is_symlink() and world.resolve()==world);result={};total=0
    for base,dirs,names in os.walk(world,followlinks=False):
        for d in dirs:need(not (Path(base)/d).is_symlink())
        for n in names:
            p=Path(base)/n;rel=p.relative_to(world).as_posix();st=p.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and not p.is_symlink())
            if rel=='session.lock':continue
            total+=st.st_size;need(total<=256<<20 and st.st_size<=64<<20 and len(result)<4096);result[rel]=(st.st_size,sha(p))
    need('level.dat' in result and result['level.dat'][0]>0 and not any(k.split('/')[0] in ('playerdata','advancements','stats') for k in result));return result

def run(root,nonce,mode,jdk,common,cleanup,budget):
    ns=common.namespace_id();common.namespace_guard(ns);env,jvm=common.java_env(root,jdk);log=root/'private-joint.log';seen_tcp=False;deadline=time.monotonic()+260;proc=None
    def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with log.open('xb') as f:
        f.write(b'TLC_UNIFIED_CORE_NAMESPACE_LOOPBACK_ONLY\n');f.flush()
        proc=subprocess.Popen(['/usr/bin/setpriv','--no-new-privs','--inh-caps=-all','--ambient-caps=-all','--bounding-set=-all',str(jdk/'bin/java'),*jvm,'-Djava.net.preferIPv4Stack=true','-Xms1G','-Xmx4G','-Dtlc.unified.qa.armed=true',f'-Dtlc.unified.qa.mode={mode}',f'-Dtlc.unified.qa.nonce={nonce}',f'-Dtlc.unified.qa.root={root}','-Dtlc.unified.qa.profile=union','@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt','nogui'],cwd=root,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,env=env,preexec_fn=limit)
        try:
            while proc.poll() is None:
                need(time.monotonic()<deadline and log.stat().st_size<=MAX_LOG);common.namespace_guard(ns)
                try:
                    need(common.namespace_id(proc.pid)==ns);found=common.listeners(proc.pid)
                except FileNotFoundError:
                    if proc.poll() is not None:break
                    time.sleep(.1);continue
                tcp=[x for x in found if x[0].startswith('tcp')];need(not tcp or (len(tcp)==1 and tcp[0][0]=='tcp' and tcp[0][1].startswith('0100007F:') and int(tcp[0][1].split(':')[1],16)>0))
                if tcp:seen_tcp=True
                if (root/WORLD).exists():
                    try:budget.live_world_budget(root/WORLD)
                    except Exception:print("TLC_CREW_JOINT_LOCAL_WORLD_BUDGET_REFUSED",flush=True);raise ValueError("world budget")
                time.sleep(.5)
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(timeout=15)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
        code=proc.wait();common.namespace_guard(ns)
    raw=log.read_bytes();marks=parse(raw,code,mode,'union')
    if marks is None or not seen_tcp:
        for m in diagnostics(raw):print('TLC_CREW_JOINT_LOCAL_DIAGNOSTIC '+m,flush=True)
        print(f'TLC_CREW_JOINT_LOCAL_NOT_PROVEN mode={mode} exit={code} loopback_observed={int(seen_tcp)}',flush=True);raise ValueError('native proof')
    need(b'Stopping server' in raw and (b'All dimensions are saved' in raw or b'All chunks are saved' in raw));need(json.loads((root/'ops.json').read_text())==[] and json.loads((root/'whitelist.json').read_text())==[])
    forced=root/WORLD/'data/chunks.dat';need(not forced.is_symlink() and (not forced.exists() or cleanup.persisted_forced_empty(forced))) # Host never acquires persistent Forced.
    for m in marks:print(m,flush=True)
    print(f'TLC_CREW_JOINT_LOCAL_STOP mode={mode} loopback_observed=1 forced_empty=1 actors=0',flush=True)

UUID=rb'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}'
SLOT=rb'(?:0|[1-9][0-9]{0,6})'
POSE=rb'(?:-?0x[0-9a-f]+\.[0-9a-f]+p-?\d+\n){3}'
def receipts(root):
    patterns={'.attempt':rb'ONE CLOSED INSTALL\n','.cart':UUID+rb'\n','.stocks':rb'(?:'+UUID+rb'\n){3}','.camp-stock':rb'(?:'+UUID+rb'\n){2}','.train-stock':UUID+rb'\n'+POSE,'.crew-train-stock':UUID+rb'\n'+POSE,'.ground-stock':UUID+rb'\n'+SLOT+rb'\n','.naval-stock':UUID+rb'\n'+SLOT+rb'\n'+POSE,'.sub415-stock':UUID+rb'\n'+SLOT+rb'\n','.crew-airship-stock':UUID+rb' '+SLOT+rb' 91\n'};data={}
    for n,pat in patterns.items():
        p=root/n;need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=256);v=p.read_bytes();need(re.fullmatch(pat,v) is not None);data[n]=v
    ids=[]
    for n,v in data.items():ids.extend(re.findall(UUID,v))
    need(len(ids)==12 and len(set(ids))==12);slots=[int(data[n].splitlines()[1]) for n in ('.ground-stock','.naval-stock','.sub415-stock')]+[int(data['.crew-airship-stock'].split()[1])];need(len(set(slots))==4 and all(0<=x<1048576 for x in slots));return data

def main():
    global STAGE
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--runtime',type=Path,required=True);p.add_argument('--union-cache',type=Path,required=True);p.add_argument('--java-home',type=Path,required=True);p.add_argument('--accept-eula',action='store_true',required=True);p.add_argument('--retain-proof',action='store_true',help='Retain only the private synthetic seed/cold donors after successful proof; never export automatically.');a=p.parse_args();need(a.accept_eula and os.name=='posix')
    source=a.runtime.resolve();mods=a.union_cache.resolve();jdk=a.java_home.resolve();common=module(ROOT/'tests/crew-checkpoint-native/run_local.py',COMMON,'crew_common');cleanup=module(ROOT/'tests/ground-motion-e-native/parse_result.py',CLEANUP,'crew_cleanup')
    # Imports only exact public proof helpers, no game launch or legacy runner call.
    camp_path=ROOT/'tests/camp-home519-520/native_camp.py';sys.path.insert(0,str(camp_path.parent));budget=module(camp_path,CAMP,'crew_budget')
    manifest={e['path']:e for e in json.loads(pinned(ROOT/'tests/crew-checkpoint-native/inputs.json',INPUT))['files']};actual=common.files(source);need(len(manifest)==105 and set(actual)==set(manifest) and all(p.stat().st_size==manifest[n]['bytes'] and sha(p)==manifest[n]['sha256'] for n,p in actual.items()))
    entries,_=union_profile.profile(ROOT);need(len(entries)==9 and set(entries)=={p.name for p in mods.iterdir()});union_hashes={}
    for n,e in entries.items():p=mods/n;need(p.is_file() and not p.is_symlink());union_profile.verify_bytes(n,e,p.read_bytes());union_hashes[n]=sha(p)
    # Isolation BEFORE any activation/compilation of private active source copies.
    common.enable_isolated_loopback();base=Path(tempfile.mkdtemp(prefix='tlc-crew-joint407-')).resolve();ok=False
    try:
        STAGE='compile';jar=compile_host(base,source,mods,entries,jdk,common)
        STAGE='seed';root,nonce=prepare(base,source,manifest,mods,entries,jar,'seed',common);run(root,nonce,'seed',jdk,common,cleanup,budget)
        STAGE='copy';original=inventory(root/WORLD);marks=receipts(root);cold,bnonce=prepare(base,source,manifest,mods,entries,jar,'cold',common);shutil.copytree(root/WORLD,cold/WORLD,ignore=lambda d,n:['session.lock'] if Path(d)==root/WORLD and 'session.lock' in n else []);need(inventory(cold/WORLD)==original)
        for n,v in marks.items():
            with (cold/n).open('xb') as f:f.write(v)
        STAGE='cold';run(cold,bnonce,'cold',jdk,common,cleanup,budget)
        STAGE='final';need(inventory(root/WORLD)==original and receipts(root)==receipts(cold)==marks and sha(root/'crew-airship-plan.json')==sha(cold/'crew-airship-plan.json')==PLAN);inventory(cold/WORLD)
        need(all(p.stat().st_size==manifest[n]['bytes'] and sha(p)==manifest[n]['sha256'] for n,p in actual.items()) and all(sha(mods/n)==h for n,h in union_hashes.items()))
        if a.retain_proof:
            # Private, stopped donors only. No artifact release. No raw UUIDs in this proof descriptor.
            proof={'schema':1,'release':False,'actors':0,'routes':0,'stock_fixtures':12,'sable_bodies':4,'points':29,
                'seed':root.name,'cold':cold.name,'seed_inventory_sha256':hashlib.sha256(json.dumps(original,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                'cold_inventory_sha256':hashlib.sha256(json.dumps(inventory(cold/WORLD),sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                'receipt_sha256':{n:hashlib.sha256(v).hexdigest() for n,v in marks.items()},'host_sha256':HOST,'adapter_sha256':ADAPTER,'plan_sha256':PLAN,'runner_sha256':sha(HERE/'run_joint_local.py'),'parser_sha256':sha(HERE/'parse_joint.py')}
            with (base/'private-proof.json').open('x') as out:json.dump(proof,out,sort_keys=True,separators=(',',':'))
            print('TLC_CREW_JOINT_LOCAL_RETAINED private_stopped_donors=2 release=0',flush=True)
        ok=True;print('TLC_CREW_JOINT_LOCAL_PROOF_PASS stock_fixtures=12 sable_bodies=4 points=29 seed_copy_cold=1 original_unchanged=1 runtime_unchanged=1 actors=0 routes=0 export=0',flush=True)
    finally:
        if ok and not a.retain_proof:shutil.rmtree(base)
        elif not ok:print('TLC_CREW_JOINT_LOCAL_DIAGNOSTIC retained=1',flush=True)
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,KeyError,zipfile.BadZipFile):print('TLC_CREW_JOINT_LOCAL_PROOF_REFUSED stage='+STAGE,flush=True);raise SystemExit(2)

"""Compile new schema7 owner in the LOCKED state against exact cached union.
No server starts, no auth, no JAR release, no game/world reads or writes.
"""
import argparse,ast,hashlib,json,os,re,subprocess,tempfile,types,zipfile
from pathlib import Path
import owner_sources as own
import stock7_lineage as l

HERE=own.HERE;ROOT=own.ROOT
BASE='d6dc49f789cb743343ae1f4f906cc88da3c1f10e51ff3d85df0412f30cd641c1'
JOINT='5c25b9773fc4524c44bb8d28936877bd7d03e2bef2b7905f854b818e0136891f'
READBACK_PIN='5f67794273a85f5449b0f2985420e10520a5cf9d4f6339e8baf14b5a10ba8b71'
EXTRA_CLASSES=frozenset()

def need(ok):
    if not ok:raise ValueError('stock7 locked compile refused')

def base_roster():
    raw=own.exact(own.STOCK64/'stock_build64.py',BASE)
    tree=ast.parse(raw);values={}
    for node in tree.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            n=node.targets[0].id
            if n=='SOURCE_PINS':values[n]=ast.literal_eval(node.value)
            if n=='ROSTER':
                need(isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Name) and node.value.func.id=='frozenset' and len(node.value.args)==1)
                values[n]=frozenset(ast.literal_eval(node.value.args[0]))
    need(set(values)=={'SOURCE_PINS','ROSTER'} and len(values['ROSTER'])==52)
    return values

def sources():
    base=base_roster();material=own.sources();src={}
    need(READBACK_PIN is not None)
    material['StockReadback.java']=own.exact(HERE/'StockReadback.java',READBACK_PIN)
    for rel,pin in base['SOURCE_PINS'].items():
        p=ROOT/rel;raw=own.exact(p,pin);name='neoforge.mods.toml' if p.name=='neoforge.stock64.mods.toml' else p.name
        need(name not in src)
        if name in material:raw=material[name]
        elif name in {'GroundPlan.java','GroundWitness.java'}:
            raw=own.once(raw,b'package fr.tlc.playlab;',b'package fr.tlc.unified;')
            if name=='GroundPlan.java':need(own.sha(raw)==l.GROUND_PLAN)
        if name in {'TrainContraptionPacketMixin.java','TrainControlsPacketMixin.java'}:
            raw=own.once(raw,b'package fr.tlc.unified;',b'package fr.tlc.unified.trainmixin;\n\nimport fr.tlc.unified.TrainInteractionGate;')
        if name=='tlc_unified_stock_train.mixins.json':
            raw=own.once(raw,b'"package":"fr.tlc.unified"',b'"package":"fr.tlc.unified.trainmixin"')
        src[name]=raw
    for name,token in {'UnifiedPlayerHost.java':b'ACTIVATION=false;','UnifiedPlayerStations.java':b'ACTIVATION=false;','StockPlayerAccess.java':b'STOCK_ROUTES_ACTIVE=false;',
                       'GroundControlAdapter.java':b'GROUND_CONTROLS_ACTIVE=false;','TrainInteractionGate.java':b'TRAIN_PACKET_GATE_ACTIVE=false;'}.items():need(src[name].count(token)==1)
    for t in (b'TARGET_TRIAL_ACTIVE=false;',b'NATIVE_HOOK_PROVEN=false;',b'MENU_PROVEN=false;',b'MOTION_AND_EXIT_PROVEN=false;'):
        need(t in src['GroundControlAdapter.java'])
    need(src['StockPlayerAccess.java'].count(b'TARGET_TRIAL_ACTIVE=false;')==1)
    return src,base['ROSTER']|EXTRA_CLASSES

def exact_joint():
    p=own.CREW/'run_joint_local.py';raw=own.exact(p,JOINT);m=types.ModuleType('stock7_exact_joint_helpers');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m

def compile_candidate(runtime,mods,jdk):
    src,roster=sources()
    q=exact_joint();common=q.module(ROOT/'tests/crew-checkpoint-native/run_local.py',q.COMMON,'stock7_compile_common')
    manifest={e['path']:e for e in json.loads(q.pinned(ROOT/'tests/crew-checkpoint-native/inputs.json',q.INPUT))['files']}
    actual=common.files(runtime);need(len(manifest)==105 and set(actual)==set(manifest) and all(p.stat().st_size==manifest[n]['bytes'] and q.sha(p)==manifest[n]['sha256'] for n,p in actual.items()))
    entries,_=q.union_profile.profile(ROOT);need(len(entries)==9 and set(entries)=={p.name for p in mods.iterdir()});pins={}
    for n,e in entries.items():
        p=mods/n;need(p.is_file() and not p.is_symlink() and p.resolve()==p);q.union_profile.verify_bytes(n,e,p.read_bytes());pins[n]=q.sha(p)
    libs=runtime/'libraries';patched=libs/'net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar';srg=libs/'net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar'
    others=[p for p in sorted(libs.rglob('*.jar')) if p!=patched and not p.is_relative_to(libs/'net/minecraft/server')]
    with tempfile.TemporaryDirectory(prefix='tlc-stock7-locked-compile-') as name:
        work=Path(name);nested=work/'nested';nested.mkdir();out=work/'classes';out.mkdir();staged=work/'src';staged.mkdir();ex=[]
        for n in sorted(entries):
            with zipfile.ZipFile(mods/n) as z:
                for i in z.infolist():
                    if not i.filename.startswith(('META-INF/jarjar/','META-INF/jars/')) or not i.filename.endswith('.jar'):continue
                    need(0<i.file_size<=128<<20 and len(ex)<64);target=nested/Path(i.filename).name;raw=z.read(i);need(len(raw)==i.file_size)
                    if target.exists():need(target.is_file() and target.read_bytes()==raw);continue
                    with target.open('xb') as f:f.write(raw)
                    ex.append(target)
        need(len(ex)==17)
        files=[]
        for n,raw in sorted(src.items()):
            if n.endswith('.java'):
                p=staged/n;p.write_bytes(raw);files.append(p)
        env,_=common.java_env(work,jdk);cp=os.pathsep.join(map(str,[patched,srg,*others,*[mods/n for n in sorted(entries)],*ex]))
        version=subprocess.run([str(jdk/'bin/javac'),'-version'],capture_output=True,check=True,timeout=10,env=env);need(re.match(rb'javac 21(?:[.\s]|$)',version.stdout+version.stderr))
        result=subprocess.run([str(jdk/'bin/javac'),'-proc:none','--release','21','-cp',cp,'-d',str(out),*map(str,files)],capture_output=True,timeout=120,env=env)
        if result.returncode:
            print(result.stderr.decode('utf-8','replace')[:8000]);raise ValueError('compile')
        actual_roster={p.relative_to(out).as_posix() for p in out.rglob('*.class')}
        if actual_roster!=roster:
            print('class_additions='+repr(sorted(actual_roster-roster))+' class_missing='+repr(sorted(roster-actual_roster)));raise ValueError('class roster')
        need(src==sources()[0] and all(q.sha(mods/n)==h for n,h in pins.items()) and all(p.stat().st_size==manifest[n]['bytes'] and q.sha(p)==manifest[n]['sha256'] for n,p in actual.items()))
        print(f'TLC_STOCK7_LOCKED_COMPILE_PASS classes={len(roster)} exact_core_files=105 union_jars=9 nested=17 activation=0 actors=0 source_unchanged=1',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--runtime',type=Path,required=True);p.add_argument('--union-cache',type=Path,required=True);p.add_argument('--java-home',type=Path,required=True);a=p.parse_args();compile_candidate(a.runtime.resolve(),a.union_cache.resolve(),a.java_home.resolve())

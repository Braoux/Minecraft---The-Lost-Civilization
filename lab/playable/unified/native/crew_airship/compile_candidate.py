"""Compile inactive adapter and exact shared ledger with installed pinned Core.
No server launch, world files, generated mod, or third-party redistribution.
"""
import argparse,hashlib,json,os,re,stat,subprocess,tempfile,zipfile
from pathlib import Path
from plan import ROOT,HERE,pinned,need,output
INPUT='b36f21de0c6422703795b9bc8e67938f355a51c52688ae45d70b21f16e78dee1'
PINS={'lab/playable/unified/native/SableLedger.java':'586d800faea7dd43b711a34a438a5716e20b881cea93281b4b2f21fce5e32ba4','tests/ground-steering-corrected/src/main/java/GroundWitness.java':'45d33a85fa752548a154715618ad9c46f0027fe6f94a6e307cd87b5079f2ae01','tests/ground-steering-corrected/src/main/java/GroundPlan.java':'16fb27c46c427097afcc6699c4734b6a43f966d326ac849b6e385b629e2092f5'}
def runtime_files(root):
    result={}
    for d in ('libraries','mods'):
        folder=root/d;need(folder.is_dir() and not folder.is_symlink())
        for base,dirs,names in os.walk(folder,followlinks=False):
            for name in dirs:need(not (Path(base)/name).is_symlink())
            for name in names:
                p=Path(base)/name;need(stat.S_ISREG(p.lstat().st_mode) and not p.is_symlink());result[p.relative_to(root).as_posix()]=p
    return result
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def compile_candidate(runtime,jdk):
    need((HERE/'plan.json').read_bytes()==output());adapter=HERE/'CrewAirshipStockStation.java';need(b'ACTIVATION=false;' in adapter.read_bytes() and b'must(ACTIVATION&&' in adapter.read_bytes())
    manifest=json.loads(pinned(ROOT/'tests/crew-checkpoint-native/inputs.json',INPUT))['files'];need(len(manifest)==105)
    expected={e['path']:e for e in manifest};actual=runtime_files(runtime);need(len(expected)==105 and set(expected)==set(actual))
    need(all(p.stat().st_size==expected[n]['bytes'] and sha(p)==expected[n]['sha256'] for n,p in actual.items()))
    for path,s in PINS.items():pinned(ROOT/path,s)
    libs=runtime/'libraries';mods=runtime/'mods';patched=libs/'net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar';srg=libs/'net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar'
    others=[p for p in sorted(libs.rglob('*.jar')) if p!=patched and not p.is_relative_to(libs/'net/minecraft/server')]
    need((jdk/'bin/javac').is_file());v=subprocess.run([str(jdk/'bin/javac'),'-version'],capture_output=True,check=True,timeout=10);need(re.match(rb'javac 21(?:[.\s]|$)',v.stdout+v.stderr) is not None)
    with tempfile.TemporaryDirectory(prefix='tlc-crew-airship-compile-') as tmp:
        d=Path(tmp);nested=d/'nested';nested.mkdir();ex=[]
        for m in sorted(mods.glob('*.jar')):
            with zipfile.ZipFile(m) as z:
                for info in z.infolist():
                    if not info.filename.startswith('META-INF/jarjar/') or not info.filename.endswith('.jar'):continue
                    need(0<info.file_size<=128*1024*1024);p=nested/Path(info.filename).name
                    with p.open('xb') as f:f.write(z.read(info))
                    ex.append(p)
        need(len(ex)==9);sources=[]
        for path in PINS:
            if path.endswith('SableLedger.java'):sources.append(ROOT/path);continue
            original=(ROOT/path).read_bytes();need(original.count(b'package fr.tlc.playlab;')==1);p=d/Path(path).name;p.write_bytes(original.replace(b'package fr.tlc.playlab;',b'package fr.tlc.unified;',1));sources.append(p)
        out=d/'classes';out.mkdir();cp=os.pathsep.join(map(str,[patched,srg,*others,*sorted(mods.glob('*.jar')),*ex]));r=subprocess.run([str(jdk/'bin/javac'),'-proc:none','-cp',cp,'-d',str(out),str(adapter),*map(str,sources)],capture_output=True,timeout=90)
        if r.returncode:print(r.stderr.decode('utf-8','replace')[:8000]);raise ValueError('compile refused')
        classes=sorted(p.relative_to(out).as_posix() for p in out.rglob('*.class'));need(len(classes)==7 and all(p.startswith('fr/tlc/unified/') for p in classes))
        need(all(p.stat().st_size==expected[n]['bytes'] and sha(p)==expected[n]['sha256'] for n,p in actual.items()))
        print('TLC_CREW_AIRSHIP_ADAPTER_COMPILE_PASS exact_core_files=105 nested=9 classes=7 activation=0 actors=0 source_unchanged=1')
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--runtime',type=Path,required=True);a.add_argument('--java-home',type=Path,required=True);args=a.parse_args();compile_candidate(args.runtime.resolve(),args.java_home.resolve())

"""Exact cached Core native survival transmission proof. Default compile-only.
Runtime requires an explicitly reviewed private runner/source; no network,
old save, player, public socket, creative motor, third-party jar delivery.
"""
import argparse,hashlib,json,os,re,resource,secrets,shutil,signal,subprocess,tempfile,time,types,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
WORLD='tlc-airship-survival-prop-407'
COMMON='7194546da704b50d308c17262868283eec268fb036ec382810a263708aad5776'
INPUT='b36f21de0c6422703795b9bc8e67938f355a51c52688ae45d70b21f16e78dee1'
CLEANUP='c35afdffdd93085071cb3bb8854f8d2df8a64f921d654dbed27ed5897d9d9b0e'
JAVA_SOURCE='be0b634486fb22af95da74d4fa33b192f90f29f4202ce4bfc08368a9653f4eba'
JAVA_ACTIVE='866ceba85d551993b5192aef2d4d795cc5a475ebcfefdec420cec261067215ff'
META='783767c211f3d0d7151fa73f1c2bfa4b2051ce707782f75d2a99c0a2c9e904b1'
PARSER='d88d46414fb0c815c4e0f42540e5ad01ba0d60a2b1c8449e1c165cd5d457091c'
RUN_APPROVED=False # private reviewed copy only; never from an environment variable
ROSTER={'fr/tlc/crewair/AirshipSurvivalPropulsion.class','fr/tlc/crewair/AirshipSurvivalPropulsion$Branch.class'}
NESTED={
 'Registrate-MC1.21-1.3.0+67.jar':(181448,'510f4041c41739f1d8ea8850ab8364d3e3a5fada8529beed5d9f479e2523db52'),
 'dev.eriksonn.aeronautics.aeronautics-neoforge-1.21.1-1.3.3.jar':(25636383,'91a3656860eb7685c4fae635d8afccb64b0b0bdf0e076d50e573627f5714d358'),
 'dev.ryanhcode.offroad.offroad-neoforge-1.21.1-1.3.3.jar':(830490,'4f46c8a789b6fcacd3269df0ae0e5af0cf0633c5715af64d70b02d6c4e21f532'),
 'dev.ryanhcode.sable.sable-sable_rapier-1.21.1-2.0.6.jar':(7607225,'0f0ec5f9a0cdbff937fb36542eb568988f27e6eb7f848cb4df35ad202ced53a7'),
 'dev.simulated_team.simulated.simulated-neoforge-1.21.1-1.3.3.jar':(6317195,'6a7d67e29029836ee366bd5d7d8a67e2581923975ad00e8fa478cad9dcb624c8'),
 'flywheel-neoforge-1.21.1-1.0.6.jar':(873570,'31dda15c205eb596d3b3449ef03f6af7363a6cd35b3da4bfe916b304f9e5337e'),
 'ponder-neoforge-1.0.82+mc1.21.1.jar':(820109,'0cf4611ad853042b689ac386184c5bbe02950efcffddb49e5f604e82baddb0dc'),
 'sable-companion-common-1.21.1-1.6.0.jar':(35444,'873633e35046e3761b277ff8a1ecad0d55d9a3014fa81a0b084c9aecba1f3bed'),
 'veil-neoforge-1.21.1-4.3.2.jar':(3359227,'774b83887d882dc47cd4d29d140cef0c8677747a6fe7799649f490926a4e0265')}
stage='gate'
def need(ok):
    if not ok:raise ValueError('survival local guard')
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def exact(path,pin):
    need(path.is_absolute() and path.resolve()==path and path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=262144 and sha(path)==pin)
    return path.read_bytes()
def module(path,pin,name):
    raw=exact(path,pin);m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
def source_inventory(source,common):
    data=json.loads(exact(ROOT/'tests/crew-checkpoint-native/inputs.json',INPUT));manifest={e['path']:e for e in data['files']}
    need(data['schema']==1 and len(manifest)==len(data['files'])==105)
    need(all(n.startswith(('libraries/','mods/')) and '..' not in Path(n).parts for n in manifest))
    actual=common.files(source)
    need(set(actual)==set(manifest) and all(p.stat().st_size==manifest[n]['bytes'] and sha(p)==manifest[n]['sha256'] for n,p in actual.items()))
    return manifest
def compile_proof(source,work,jdk,common,active):
    libs=source/'libraries';mods=source/'mods';nested=work/'nested';nested.mkdir()
    fixed=[libs/'net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar',libs/'net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar']
    refs=[*fixed,*[p for p in sorted(libs.rglob('*.jar')) if p!=fixed[0] and not p.is_relative_to(libs/'net/minecraft/server')],*sorted(mods.glob('*.jar'))]
    need(all(p.is_file() and p.resolve()==p for p in refs) and len(list(mods.glob('*.jar')))==3)
    seen=set()
    for parent in sorted(mods.glob('*.jar')):
        with zipfile.ZipFile(parent) as z:
            for info in z.infolist():
                if not info.filename.startswith(('META-INF/jarjar/','META-INF/jars/')) or not info.filename.endswith('.jar'):continue
                n=Path(info.filename).name;need(n in NESTED and n not in seen and info.file_size==NESTED[n][0] and not info.flag_bits&1)
                raw=z.read(info);need(len(raw)==info.file_size and hashlib.sha256(raw).hexdigest()==NESTED[n][1]);p=nested/n
                with p.open('xb') as f:f.write(raw)
                refs.append(p);seen.add(n)
    need(seen==set(NESTED))
    src=work/'AirshipSurvivalPropulsion.java';raw=exact(HERE/'src/fr/tlc/crewair/AirshipSurvivalPropulsion.java',JAVA_SOURCE)
    need(raw.count(b'ACTIVATION=false;')==1)
    if active:
        need(RUN_APPROVED);raw=raw.replace(b'ACTIVATION=false;',b'ACTIVATION=true;')
        need(hashlib.sha256(raw).hexdigest()==JAVA_ACTIVE)
    src.write_bytes(raw);out=work/'classes';out.mkdir()
    env,_=common.java_env(work,jdk)
    v=subprocess.run([str(jdk/'bin/javac'),'-version'],capture_output=True,check=True,timeout=10,env=env);need(re.match(rb'javac 21(?:[.\s]|$)',v.stdout+v.stderr))
    proc=subprocess.run([str(jdk/'bin/javac'),'-proc:none','--release','21','-cp',os.pathsep.join(map(str,refs)),'-d',str(out),str(src)],capture_output=True,timeout=120,env=env)
    if proc.returncode:(work/'private-compile.log').write_bytes(proc.stdout+proc.stderr);raise ValueError('compile')
    classes={p.relative_to(out).as_posix():p for p in out.rglob('*.class')};need(set(classes)==ROSTER)
    jar=work/'tlc-airship-survival-prop-proof.jar';meta=exact(HERE/'resources/META-INF/neoforge.mods.toml',META)
    with zipfile.ZipFile(jar,'x') as z:
        for n,p in sorted(classes.items()):z.writestr(zipfile.ZipInfo(n,(1980,1,1,0,0,0)),p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo('META-INF/neoforge.mods.toml',(1980,1,1,0,0,0)),meta,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(jar) as z:need(z.testzip() is None and set(z.namelist())==ROSTER|{'META-INF/neoforge.mods.toml'} and len(z.namelist())==3)
    print(f'TLC_AIRSURV_COMPILE_PASS classes=2 nested=9 active_candidate={int(active)} runtime_started=0',flush=True)
    return jar
def prepare(work,source,manifest,jar,common):
    nonce=secrets.token_hex(16);root=work/(WORLD+'-'+nonce);root.mkdir(mode=0o700)
    common.copy_runtime(root,source,manifest);shutil.copyfile(jar,root/'mods'/jar.name)
    (root/'.tlc-seal').write_text('TLC AIR SURVIVAL PROP '+nonce+'\n',encoding='ascii')
    (root/'eula.txt').write_text('eula=true\n',encoding='ascii')
    for n in ('ops.json','whitelist.json'):(root/n).write_text('[]\n',encoding='ascii')
    return root,nonce
def run(root,nonce,jdk,common,cleanup,parser,jar):
    need(RUN_APPROVED);namespace=common.namespace_id();common.namespace_guard(namespace);port=common.choose_port()
    props={'server-ip':'127.0.0.1','server-port':str(port),'level-name':WORLD,'level-seed':'4076402026',
      'level-type':'minecraft:flat','generate-structures':'false','online-mode':'true','white-list':'true','enforce-whitelist':'true',
      'enforce-secure-profile':'true','enable-rcon':'false','enable-query':'false','enable-status':'false','enable-jmx-monitoring':'false',
      'max-players':'4','view-distance':'5','simulation-distance':'5','spawn-protection':'0','allow-nether':'false',
      'spawn-animals':'false','spawn-monsters':'false','spawn-npcs':'false'}
    (root/'server.properties').write_text(''.join(f'{k}={v}\n' for k,v in props.items()),encoding='ascii')
    env,jvm=common.java_env(root,jdk);log=root/'private-native.log';deadline=time.monotonic()+260
    def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(16<<20,16<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with log.open('xb') as out:
        proc=subprocess.Popen([str(jdk/'bin/java'),*jvm,'-Djava.net.preferIPv4Stack=true','-Xms1G','-Xmx3G',
            '-Dtlc.airship.survival.qa.armed=true',f'-Dtlc.airship.survival.qa.nonce={nonce}',f'-Dtlc.airship.survival.qa.root={root}',
            '@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt','nogui'],cwd=root,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,
            start_new_session=True,env=env,preexec_fn=limit)
        try:
            while time.monotonic()<deadline and proc.poll() is None:
                need(log.stat().st_size<=parser.MAX_LOG);raw=log.read_bytes()
                if b'TLC_AIRSURV_REFUSED' in raw:
                    # Only actual finite markers; no paths, coordinates, logs or credentials.
                    for line in raw.splitlines():
                        if parser.ROW.fullmatch(line) or parser.REFUSED.fullmatch(line) or line in (parser.BUILT,parser.FUEL,parser.RELEASE):print(line.decode('ascii'),flush=True)
                    raise ValueError('native refused')
                if parser.PASS in raw:
                    metrics=parser.parse(raw);tcp=[x for x in common.listeners(proc.pid) if x[0].startswith('tcp')]
                    want4=('tcp',f'0100007F:{port:04X}');want6=('tcp6',f'0000000000000000FFFF00000100007F:{port:04X}')
                    common.namespace_guard(namespace);need(common.namespace_id(proc.pid)==namespace and tcp in ([want4],[want6]))
                    proc.stdin.write(b'list\n');proc.stdin.flush();until=time.monotonic()+10
                    while time.monotonic()<until and proc.poll() is None:
                        need(log.stat().st_size<=parser.MAX_LOG)
                        if b'There are 0 of a max of 4 players online' in log.read_bytes():break
                        time.sleep(.2)
                    else:raise ValueError('zero actors')
                    common.namespace_guard(namespace);need(common.namespace_id(proc.pid)==namespace and [x for x in common.listeners(proc.pid) if x[0].startswith('tcp')]==tcp)
                    proc.stdin.write(b'stop\n');proc.stdin.flush();need(proc.wait(timeout=60)==0)
                    final=log.read_bytes();need(len(final)<=parser.MAX_LOG and b'Stopping server' in final and b'All dimensions are saved' in final and parser.parse(final)==metrics)
                    need(json.loads((root/'whitelist.json').read_text())==[] and json.loads((root/'ops.json').read_text())==[])
                    for part in ('playerdata','stats','advancements'):
                        d=root/WORLD/part;need(not d.exists() or not any(d.iterdir()))
                    need(cleanup.persisted_forced_empty(root/WORLD/'data/chunks.dat') and sha(root/'mods'/jar.name)==sha(jar))
                    common.namespace_guard(namespace)
                    for line in metrics:print(line.decode('ascii'),flush=True)
                    print('TLC_AIRSURV_LOCAL_CLEAN_STOP loopback=1 isolated_network=1 persisted_forced_empty=1 actors=0',flush=True)
                    return
                time.sleep(.25)
            raise ValueError('deadline or native exit')
        finally:
            if proc.poll() is None:
                try:proc.stdin.write(b'stop\n');proc.stdin.flush();proc.wait(timeout=20)
                except (OSError,subprocess.TimeoutExpired):
                    if proc.poll() is None:
                        os.killpg(proc.pid,signal.SIGTERM)
                        try:proc.wait(timeout=10)
                        except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
            if proc.stdin:proc.stdin.close()
def main():
    global stage
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--runtime',type=Path,required=True);p.add_argument('--java-home',type=Path,required=True)
    p.add_argument('--private-run',action='store_true');p.add_argument('--accept-eula',action='store_true');a=p.parse_args()
    need(os.name=='posix' and (not a.private_run or RUN_APPROVED and a.accept_eula))
    common=module(ROOT/'tests/crew-checkpoint-native/run_local.py',COMMON,'survival_core')
    cleanup=module(ROOT/'tests/ground-motion-e-native/parse_result.py',CLEANUP,'survival_cleanup')
    parser=module(HERE/'parse_result.py',PARSER,'survival_parser')
    source=a.runtime.resolve();jdk=a.java_home.resolve();need((jdk/'bin/java').is_file() and (jdk/'bin/javac').is_file())
    stage='source_inventory';manifest=source_inventory(source,common)
    if a.private_run:common.enable_isolated_loopback()
    work=Path(tempfile.mkdtemp(prefix='tlc-air-survival407-native-')).resolve();success=False
    try:
        stage='compile';jar=compile_proof(source,work,jdk,common,a.private_run)
        if a.private_run:
            stage='prepare';root,nonce=prepare(work,source,manifest,jar,common)
            stage='native';run(root,nonce,jdk,common,cleanup,parser,jar)
        stage='source_readback';need(source_inventory(source,common)==manifest);success=True
        print(f'TLC_AIRSURV_LOCAL_PASS source_unchanged=1 runtime={int(a.private_run)} actors=0 flight=0 release=0',flush=True)
    finally:
        if success:shutil.rmtree(work)
        else:print('TLC_AIRSURV_LOCAL_DIAGNOSTIC retained=1',flush=True)
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,KeyError,zipfile.BadZipFile):
        print('TLC_AIRSURV_LOCAL_REFUSED stage='+stage,flush=True);raise SystemExit(2)

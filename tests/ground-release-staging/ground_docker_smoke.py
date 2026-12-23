#!/usr/bin/env python3
"""Same-path ground Docker smoke adapter. No native launch without reviewed hosted one-shot."""
import hashlib,importlib.util,json,os,re,selectors,signal,stat,subprocess,sys,time
from pathlib import Path
B=Path(__file__).resolve().parent
REPO=B.parent.parent
DERIVE=REPO/'tests/ground-player-mode/derive_seed_receipt.py'
DERIVE_SHA='a1912f0b4c7814cbfca1b85e8298d0d932654869232d914760f05c1599e1b8fa'
LAUNCHER=REPO/'lab/playable/ground289/ground-launch.py'
INDEX=LAUNCHER.with_name('GROUND-INPUTS.json')
LAUNCHER_SHA='242a9256e7cd6dfc71b2eeb5b3ef71be147962e54adf2640aaf6d862eb330cc0'
INDEX_SHA='185c5c3643ce4fda984784795d16ad2779ed14ea8c5d765ff22de19b42ec4816'
SEED_SHA='7ea7ef01c202cd5e6d89723a2768d10698e4e81a62ed57b6f5f695dddf2923d0'
RECEIPT_SHA='73fc2cd4712683f94d0874b18c7b76230b204caf898c2503057f663c44ab3326'
CORE_PACK_SHA='bb131536dd0024e3bed59836cab048b29adf9150ece062279c9b8d2209fb539e'
SOURCE_SHA='0377f698ef08a7154a1b11548adb4fad5be9681bbedc7cba78f9d99edc66f792'
ACTIVATED_SHA='a5c1d0e58ad964a9852bf939a5cb2c3e708b5df34e956888f7ec1a849311fcf0'
SUCCESS='TLC_GROUND_DOCKER_CLOSED_PASS players=0 published_ports=0 release=0 cleanup=1'
BOOT_DIAG=re.compile(r'TLC_GROUND_BOOT_DIAG step=(?:not_started|start_call|start_returned|inspect|logs|native_marker|wait|ready_observed) state=(?:unknown|running|exited|dead|oom|restarting) exit=(?:unknown|zero|nonzero) pid=(?:unknown|zero|positive) log=(?:(?:unavailable|oversize)|bounded host_refusal=(?:scope_or_seed_receipt|initialize|idle|none|ambiguous) ready=[0-2] done=[01] stop=[0-2] save=[0-2] join=[01] categories=(?:none|(?:activation|jvm_entry|jvm_args|jvm_option|mod_loading|linkage|jni|server_start|bind|server_tick|world_lock|access_denied)(?:,(?:activation|jvm_entry|jvm_args|jvm_option|mod_loading|linkage|jni|server_start|bind|server_tick|world_lock|access_denied)){0,11}))')
IDLE_DIAG=re.compile(r'TLC_GROUND_PLAYER_IDLE_DIAG step=(?:scope|body|brake|bounds|handle|linear|angular|pose|sample|people|ready_body|ready_signs|ready_chest|ready_spawn|ready_marker) reason=(?:unknown|abi|brake|bounds|nonfinite|horizontal_speed|vertical_speed|angular_speed|first_sample|orientation_drift|horizontal_drift|vertical_drift|window_horizontal|window_vertical|window_orientation|stable|people) attempts=(?:0|[1-9][0-9]?|1[0-9]{2}|2[0-3][0-9]|24[01]) streak=(?:[0-9]|1[0-9]|20) max_streak=(?:[0-9]|1[0-9]|20) horizontal_speed_mm_s=(?:-1|0|[1-9][0-9]{0,5}) vertical_speed_mm_s=(?:-1|0|[1-9][0-9]{0,5}) angular_millirad_s=(?:-1|0|[1-9][0-9]{0,5}) horizontal_mm=(?:-1|0|[1-9][0-9]{0,5}) vertical_mm=(?:-1|0|[1-9][0-9]{0,5}) angle_millirad=(?:-1|0|[1-9][0-9]{0,5}) window_horizontal_mm=(?:-1|0|[1-9][0-9]{0,5}) window_vertical_mm=(?:-1|0|[1-9][0-9]{0,5}) window_angle_millirad=(?:-1|0|[1-9][0-9]{0,5})')
DISPOSAL=re.compile(r'TLC_GROUND_SMOKE_DISPOSAL result=(?:pass|refused)')
STAGE='guard'
def need(v):
    if not v:raise ValueError('refused')
def sha(b):return hashlib.sha256(b).hexdigest()
def regular(p,cap,digest=None):
    need(p.resolve()==p and p.is_file() and not p.is_symlink())
    st=p.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<=st.st_size<=cap)
    with p.open('rb') as f:b=f.read(cap+1)
    post=p.lstat();need(len(b)==st.st_size and (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==(post.st_dev,post.st_ino,post.st_size,post.st_mtime_ns))
    if digest is not None:need(sha(b)==digest)
    return b
def exclusive(p,b):
    with p.open('xb') as f:f.write(b)
def stage(name):
    global STAGE
    STAGE=name;print('TLC_GROUND_SMOKE_STAGE '+name,flush=True)
def stage_launcher(raw,host_sha):
    need(sha(raw)==LAUNCHER_SHA and re.fullmatch('[a-f0-9]{64}',host_sha))
    changes={b'SOURCE_READY=False':b'SOURCE_READY=True',b"HOST_SOURCE='UNSEALED'":b"HOST_SOURCE='"+ACTIVATED_SHA.encode()+b"'",b"HOST_JAR_SHA256='UNSEALED'":b"HOST_JAR_SHA256='"+host_sha.encode()+b"'"}
    for old,new in changes.items():
        need(raw.count(old)==1);raw=raw.replace(old,new,1)
    need(raw.count(b'DOCKER_PATH_QUALIFIED=False')==1 and raw.count(b"QUALIFICATION_SHA256='UNSEALED'")==1)
    return raw
def validate_cold_receipt(raw):
    need(sha(raw)==RECEIPT_SHA);d=json.loads(raw)
    need(d=={'artifact_sha256':SEED_SHA,'world_files':30,'native_body':1,'same_uuid':True,'players':0,'author_in_archive':False,'playable':False})
def host_receipt(raw,jar):
    d=json.loads(raw)
    need(set(d)=={'source_sha256','activated_source_sha256','host_jar_sha256','minecraft','neoforge','classes'})
    need(d['source_sha256']==SOURCE_SHA and d['activated_source_sha256']==ACTIVATED_SHA and d['host_jar_sha256']==sha(jar)
      and d['minecraft']=='1.21.1' and d['neoforge']=='21.1.268' and d['classes']==6)
    return d['host_jar_sha256']
def capture_launcher(path,env,seconds=1100):
    # Wrapper owns outer process group. This nested process remains in that
    # group; bounded output and wait, no inherited token or arbitrary raw log.
    p=subprocess.Popen([sys.executable,'-I','-B',str(path),'smoke'],cwd=path.parent,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,close_fds=True)
    data=bytearray();overflow=False;deadline=time.monotonic()+seconds
    try:
        with p.stdout as f,selectors.DefaultSelector() as sel:
            fd=f.fileno();os.set_blocking(fd,False);sel.register(fd,selectors.EVENT_READ)
            while True:
                remain=deadline-time.monotonic();need(remain>0 and bool(sel.select(remain)))
                try:b=os.read(fd,4096)
                except BlockingIOError:continue
                if not b:break
                cap=32768-len(data);overflow|=len(b)>cap
                if cap:data+=b[:cap]
        rc=p.wait(timeout=max(.01,deadline-time.monotonic()))
    finally:
        if p.poll() is None:p.terminate()
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
    need(not overflow and len(data)<=32768)
    lines=bytes(data).decode('utf-8','strict').splitlines()
    if rc!=0:
        known={'guard','local_engine','sealed_artifacts','image_guard','prefetch','verified_root','create','boot','closed_stop'}
        for pattern in (BOOT_DIAG,IDLE_DIAG,DISPOSAL):
            found=[l for l in lines if pattern.fullmatch(l)]
            if len(found)==1:print(found[0],flush=True)
        for l in lines:
            m=re.fullmatch(r"Lancement sol non confirmé, étape ([a-z_]+)\. Volume conservé\.",l)
            if m and m[1] in known:print('TLC_GROUND_SMOKE_LAUNCHER_REFUSED phase='+m[1],flush=True)
    need(rc==0 and lines==[SUCCESS])
def main():
    e=os.environ
    need(e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted' and e.get('RUNNER_OS')=='Linux'
         and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and e.get('GITHUB_RUN_ATTEMPT')=='1'
         and e.get('TLC_GROUND_SAME_PATH_ARMED')=='yes' and os.getuid()!=0 and not e.get('GITHUB_TOKEN') and not e.get('GH_TOKEN'))
    t=Path(e['RUNNER_TEMP']).resolve()
    handoff=t/'ground289-handoff';build=t/'ground289-activated-host';run=t/'ground289-smoke-local';out=t/'ground289-smoke-verified'
    need(all(p.resolve()==p and p.is_dir() for p in (handoff,build)) and not run.exists() and not out.exists())
    need({p.name for p in handoff.iterdir()}=={'candidate-world.tar.gz','cold-qualified.json','tlc-lab-core.mrpack'})
    stage('exact_inputs')
    seed=regular(handoff/'candidate-world.tar.gz',274261,SEED_SHA);need(len(seed)==274261)
    validate_cold_receipt(regular(handoff/'cold-qualified.json',2048,RECEIPT_SHA))
    core=regular(handoff/'tlc-lab-core.mrpack',2<<20,CORE_PACK_SHA)
    source=regular(LAUNCHER,128<<10,LAUNCHER_SHA);index=regular(INDEX,1<<20,INDEX_SHA)
    jar=regular(build/'tlc-ground-player-host.jar',8<<20)
    host_hash=host_receipt(regular(build/'activated-host.json',4096),jar)
    # Exact same source byte path, with only compile-reviewed activation pins;
    # normal player activation is still false until independent smoke result.
    run.mkdir(mode=0o700)
    smoke_source=stage_launcher(source,host_hash)
    exclusive(run/'ground-launch.py',smoke_source);exclusive(run/'GROUND-INPUTS.json',index)
    exclusive(run/'candidate-world.tar.gz',seed);exclusive(run/'tlc-lab-core.mrpack',core);exclusive(run/'tlc-ground-player-host.jar',jar)
    spec=importlib.util.spec_from_file_location('ground',run/'ground-launch.py')
    g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    g.seed_members(seed,json.loads(index)['world'])
    regular(DERIVE,128<<10,DERIVE_SHA)
    derived=subprocess.run([sys.executable,'-I','-B',str(DERIVE),str(run/'candidate-world.tar.gz'),str(run/'sealed-seed.txt')],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=15,env={'HOME':str(run),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
    need(derived.returncode==0 and derived.stdout==b'TLC_GROUND_SEED_RECEIPT typed_uuid=1 pin_match=1\n')
    regular(run/'sealed-seed.txt',256,'16cd82382f8e47e5042b475928e9a176523d6c787a68ae6729353a75e2dc2004')
    need(g.source_guard(False)['world']==json.loads(index)['world'])
    stage('same_path_launcher')
    home=run/'home';home.mkdir()
    fixed={k:e[k] for k in ('GITHUB_ACTIONS','GITHUB_REPOSITORY','GITHUB_ACTOR','GITHUB_EVENT_NAME','GITHUB_REF','GITHUB_RUN_ATTEMPT','GITHUB_RUN_ID','RUNNER_ENVIRONMENT','RUNNER_OS','RUNNER_TEMP')}
    fixed.update(HOME=str(home),PATH='/usr/bin:/bin',LANG='C.UTF-8',PYTHONNOUSERSITE='1',TLC_GROUND_SMOKE_ARMED='yes')
    capture_launcher(run/'ground-launch.py',fixed)
    stage('source_reread')
    need(regular(handoff/'candidate-world.tar.gz',274261,SEED_SHA)==seed and regular(run/'candidate-world.tar.gz',274261,SEED_SHA)==seed)
    need(regular(run/'ground-launch.py',128<<10)==smoke_source and regular(run/'tlc-ground-player-host.jar',8<<20,host_hash)==jar)
    # No world, raw logs, player UUID, account data or mods in artifact.
    out.mkdir(mode=0o700)
    exclusive(out/'ground-launch-smoke.py',smoke_source);exclusive(out/'tlc-ground-player-host.jar',jar)
    qualified=('schema=1\narchive_sha256='+SEED_SHA+'\nhost_jar_sha256='+host_hash+'\nsmoke=1\nsame_path_docker=1\n').encode('ascii')
    exclusive(out/'player-qualification.txt',qualified)
    receipt={'schema':1,'kind':'same-path closed ground Docker smoke, client unverified','seed_sha256':SEED_SHA,'host_jar_sha256':host_hash,'activated_source_sha256':ACTIVATED_SHA,'launcher_smoke_sha256':sha(smoke_source),'qualification_sha256':sha(qualified),
      'actual_ready':True,'coal':8,'stable_ticks':20,'saved':True,'clean_exit':True,'same_uuid':True,'players':0,'published_ports':0,'cleanup':True,'player_release':False}
    exclusive(out/'smoke-aggregate.json',(json.dumps(receipt,sort_keys=True)+'\n').encode())
    print('TLC_GROUND_SAME_PATH_SMOKE_PASS actual_ready=1 coal=8 stable_ticks=20 saved=1 clean_exit=1 same_uuid=1 players=0 published_ports=0 cleanup=1 release=0',flush=True)
if __name__=='__main__':
    try:main()
    except Exception:print('TLC_GROUND_SMOKE_REFUSED stage='+STAGE,flush=True);raise SystemExit(2)

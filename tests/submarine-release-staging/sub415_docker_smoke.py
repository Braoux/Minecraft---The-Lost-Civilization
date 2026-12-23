#!/usr/bin/env python3
"""Same-path submarine Docker smoke adapter. No native launch without reviewed hosted one-shot."""
import hashlib,importlib.util,json,os,re,selectors,signal,stat,subprocess,sys,time
from pathlib import Path
B=Path(__file__).resolve().parent
REPO=B.parent.parent
DERIVE=REPO/'tests/submarine-release-staging/sub415_seed_gate.py'
DERIVE_SHA='1ea230eb71952746eb550c0b99054aaf151ef2652c7d490f9db1fc236bb06f62'
LAUNCHER=REPO/'lab/playable/submarine415/sub415-launch.py'
INDEX=LAUNCHER.with_name('SUB415-INPUTS.json')
LAUNCHER_SHA='31dd0fc712ed7d2aa4a308e7c2d17bec582df7bf3c8a15fb0aa6d6173aebc92e'
INDEX_SHA='e310a2180f572735d18576c56bf24bf6ccc424351f36f8f94f315a19fe1e36bf'
SEED_SHA='5d0c58a9173349f8f1bc39fbe118b19d3327e51ff7027af80716a80ac381d0a6'
RECEIPT_SHA='699fc06e0d6ddc94162f54bd1e433c00ea9b6edb7a521cc16cc919432260d020'
CORE_PACK_SHA='adb9d53938bed3c10d082704b958e490312c1f638bb6378abc2335879a97fb12'
SOURCE_SHA='dc22b88e43a0abfebace2cb5bb8f98d5b487649dee6981244701f2b056476d24'
ACTIVATED_SHA='3b57732d64aa6a1d7b6371bc7233d0e9cac4c2fdca9ed58ad99c8da1cbf84c77'
SUCCESS='TLC_SUB415_DOCKER_CLOSED_PASS samples=21 storage_water=17383 same_uuid=1 tickets=0 players=0 published_ports=0 release=0 cleanup=1'
BOOT_DIAG=re.compile(r'TLC_SUB415_BOOT_DIAG step=(?:not_started|start_call|start_returned|inspect|logs|native_marker|wait|ready_observed) state=(?:unknown|running|exited|dead|oom|restarting) exit=(?:unknown|zero|nonzero) pid=(?:unknown|zero|positive) log=(?:(?:unavailable|oversize)|bounded host_refusal=(?:host_guard|chunk_wait|geometry|motor_warm|observation|none|ambiguous) ready=[0-2] stop=[0-2] save=[0-2] join=[01] categories=(?:none|(?:activation|jvm_entry|jvm_args|jvm_option|mod_loading|linkage|jni|server_start|bind|server_tick|world_lock|access_denied)(?:,(?:activation|jvm_entry|jvm_args|jvm_option|mod_loading|linkage|jni|server_start|bind|server_tick|world_lock|access_denied)){0,11}))')
DISPOSAL=re.compile(r'TLC_SUB415_SMOKE_DISPOSAL result=(?:pass|refused)')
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
    STAGE=name;print('TLC_SUB415_SMOKE_STAGE '+name,flush=True)
def stage_launcher(raw,host_sha):
    need(sha(raw)==LAUNCHER_SHA and re.fullmatch('[a-f0-9]{64}',host_sha))
    changes={b'SOURCE_READY=False':b'SOURCE_READY=True',b"HOST_JAR_SHA256='UNSEALED'":b"HOST_JAR_SHA256='"+host_sha.encode()+b"'"}
    for old,new in changes.items():
        need(raw.count(old)==1);raw=raw.replace(old,new,1)
    need((b"HOST_SOURCE='"+ACTIVATED_SHA.encode()+b"'") in raw and raw.count(b'DOCKER_PATH_QUALIFIED=False')==1 and raw.count(b"QUALIFICATION_SHA256='UNSEALED'")==1)
    return raw
def validate_cold_receipt(raw):
    need(sha(raw)==RECEIPT_SHA);d=json.loads(raw)
    need(d=={'archive_bytes':280182,'archive_host_absent':True,'archive_sha256':SEED_SHA,'clean_saved':True,'cold_runtime_probe_present':True,'cold_verified':True,'dive':False,'files':30,'kind':'synthetic closed submarine seed, NOT release','player_release':False,'players':0,'same_uuid':True,'schema':1,'source_unchanged':True,'storage_water':17383})

def host_receipt(raw,jar):
    d=json.loads(raw)
    need(set(d)=={'source_sha256','activated_source_sha256','host_jar_sha256','minecraft','neoforge','classes'})
    need(d['source_sha256']==SOURCE_SHA and d['activated_source_sha256']==ACTIVATED_SHA and d['host_jar_sha256']==sha(jar)
      and d['minecraft']=='1.21.1' and d['neoforge']=='21.1.268' and d['classes']==4)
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
        for pattern in (BOOT_DIAG,DISPOSAL):
            found=[l for l in lines if pattern.fullmatch(l)]
            if len(found)==1:print(found[0],flush=True)
        for l in lines:
            m=re.fullmatch(r"Lancement sous-marin non confirmé, étape ([a-z_]+)\. Volume conservé\.",l)
            if m and m[1] in known:print('TLC_SUB415_SMOKE_LAUNCHER_REFUSED phase='+m[1],flush=True)
    need(rc==0 and lines==[SUCCESS])
def main():
    e=os.environ
    need(e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted' and e.get('RUNNER_OS')=='Linux'
         and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and e.get('GITHUB_RUN_ATTEMPT')=='1'
         and e.get('TLC_SUB415_SAME_PATH_ARMED')=='yes' and os.getuid()!=0 and not e.get('GITHUB_TOKEN') and not e.get('GH_TOKEN'))
    t=Path(e['RUNNER_TEMP']).resolve()
    handoff=t/'sub415-handoff';build=t/'sub415-activated-host';run=t/'sub415-smoke-local';out=t/'sub415-smoke-verified'
    need(all(p.resolve()==p and p.is_dir() for p in (handoff,build)) and not run.exists() and not out.exists())
    need({p.name for p in handoff.iterdir()}=={'candidate-world.tar.gz','cold-qualified.json','tlc-sub415.mrpack'})
    stage('exact_inputs')
    seed=regular(handoff/'candidate-world.tar.gz',280182,SEED_SHA);need(len(seed)==280182)
    validate_cold_receipt(regular(handoff/'cold-qualified.json',2048,RECEIPT_SHA))
    core=regular(handoff/'tlc-sub415.mrpack',2<<20,CORE_PACK_SHA)
    source=regular(LAUNCHER,128<<10,LAUNCHER_SHA);index=regular(INDEX,1<<20,INDEX_SHA)
    jar=regular(build/'tlc-sub415-player-host.jar',8<<20)
    host_hash=host_receipt(regular(build/'activated-host.json',4096),jar)
    # Exact same source byte path, with only compile-reviewed activation pins;
    # normal player activation is still false until independent smoke result.
    run.mkdir(mode=0o700)
    smoke_source=stage_launcher(source,host_hash)
    exclusive(run/'sub415-launch.py',smoke_source);exclusive(run/'SUB415-INPUTS.json',index)
    exclusive(run/'candidate-world.tar.gz',seed);exclusive(run/'tlc-sub415.mrpack',core);exclusive(run/'tlc-sub415-player-host.jar',jar)
    exclusive(run/'cold-qualified.json',regular(handoff/'cold-qualified.json',2048,RECEIPT_SHA));exclusive(run/'sub415_seed_gate.py',regular(DERIVE,128<<10,DERIVE_SHA))
    spec=importlib.util.spec_from_file_location('sub415',run/'sub415-launch.py')
    g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    g.seed_members(seed,json.loads(index)['world'])
    regular(DERIVE,128<<10,DERIVE_SHA)
    derived=subprocess.run([sys.executable,'-I','-B',str(DERIVE),str(run/'candidate-world.tar.gz'),str(run/'SUB415-INPUTS.json'),str(run/'cold-qualified.json'),str(run/'sealed-seed.txt')],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=15,env={'HOME':str(run),'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
    need(derived.returncode==0 and derived.stdout==b'TLC_SUB415_SEED_GATE_PASS files=30 storage=1 canonical=1 tickets=0 playerfiles=0 receipt_sha256=4f74138cbf0f56e303197bff1d8b1066100250887cbf50d0b04f006d50e6a56e\n')
    regular(run/'sealed-seed.txt',256,'4f74138cbf0f56e303197bff1d8b1066100250887cbf50d0b04f006d50e6a56e')
    need(g.source_guard(False)['world']==json.loads(index)['world'])
    stage('same_path_launcher')
    home=run/'home';home.mkdir()
    fixed={k:e[k] for k in ('GITHUB_ACTIONS','GITHUB_REPOSITORY','GITHUB_ACTOR','GITHUB_EVENT_NAME','GITHUB_REF','GITHUB_RUN_ATTEMPT','GITHUB_RUN_ID','RUNNER_ENVIRONMENT','RUNNER_OS','RUNNER_TEMP')}
    fixed.update(HOME=str(home),PATH='/usr/bin:/bin',LANG='C.UTF-8',PYTHONNOUSERSITE='1',TLC_SUB415_SMOKE_ARMED='yes')
    capture_launcher(run/'sub415-launch.py',fixed)
    stage('source_reread')
    need(regular(handoff/'candidate-world.tar.gz',280182,SEED_SHA)==seed and regular(run/'candidate-world.tar.gz',280182,SEED_SHA)==seed)
    need(regular(run/'sub415-launch.py',128<<10)==smoke_source and regular(run/'tlc-sub415-player-host.jar',8<<20,host_hash)==jar and regular(run/'sub415_seed_gate.py',128<<10,DERIVE_SHA)==regular(DERIVE,128<<10,DERIVE_SHA))
    # No world, raw logs, player UUID, account data or mods in artifact.
    out.mkdir(mode=0o700)
    exclusive(out/'sub415-launch-smoke.py',smoke_source);exclusive(out/'tlc-sub415-player-host.jar',jar)
    qualified=('schema=1\narchive_sha256='+SEED_SHA+'\nhost_jar_sha256='+host_hash+'\nsmoke=1\nsame_path_docker=1\n').encode('ascii')
    exclusive(out/'player-qualification.txt',qualified)
    receipt={'schema':1,'kind':'same-path closed submarine Docker smoke, client unverified','seed_sha256':SEED_SHA,'host_jar_sha256':host_hash,'activated_source_sha256':ACTIVATED_SHA,'launcher_smoke_sha256':sha(smoke_source),'qualification_sha256':sha(qualified),
      'actual_ready':True,'samples':21,'storage_water':17383,'tickets':0,'saved':True,'clean_exit':True,'same_uuid':True,'players':0,'published_ports':0,'cleanup':True,'player_release':False}
    exclusive(out/'smoke-aggregate.json',(json.dumps(receipt,sort_keys=True)+'\n').encode())
    print('TLC_SUB415_SAME_PATH_SMOKE_PASS actual_ready=1 samples=21 storage_water=17383 saved=1 clean_exit=1 same_uuid=1 tickets=0 players=0 published_ports=0 cleanup=1 release=0',flush=True)
if __name__=='__main__':
    try:main()
    except Exception:print('TLC_SUB415_SMOKE_REFUSED stage='+STAGE,flush=True);raise SystemExit(2)

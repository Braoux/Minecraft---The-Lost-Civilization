#!/usr/bin/env python3
"""Same-path civilian flight Docker smoke adapter. No native launch without reviewed hosted one-shot."""
import io,zipfile,hashlib,importlib.util,json,os,re,selectors,signal,stat,subprocess,sys,time
from pathlib import Path
B=Path(__file__).resolve().parent
REPO=B.parent.parent
LAUNCHER=REPO/'lab/playable/civilair/civilair-launch.py'
INDEX=LAUNCHER.with_name('CIVILAIR-INPUTS.json')
LAUNCHER_SHA='dacbc2ffd2383906cb1be8e0faf024b1ec7bc7d9a8b8582118287b5c3bde7d8b'
INDEX_SHA='72681d9c37ba4f74971906f78936a75f37dfd5cccd8f8b0997d425366ee82a14'
SEED_SHA='f6a94221ddef187fef80dd7f7a99838bd173d2a2edcad9ac2a602f599ba7da17'
RECEIPT_SHA='cf834d1d91dcf9098d8bf919989d08d8944821e37c3ff4712c857f8901f4bf15'
CORE_PACK_SHA='e5df4b42e89cbc5055153b9b8524206081e4c03f9fea18b8a2f9779b01286447'
SOURCE_SHA='af86ba172fc03217647dab31097618f6526439b1f106db318ef9389429d6586e'
ACTIVATED_SHA='af86ba172fc03217647dab31097618f6526439b1f106db318ef9389429d6586e'
SUCCESS='TLC_CIVILAIR_DOCKER_CLOSED_PASS players=0 published_ports=0 release=0 cleanup=1'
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
    STAGE=name;print('TLC_CIVILAIR_SMOKE_STAGE '+name,flush=True)
def stage_launcher(raw,host_sha):
    need(sha(raw)==LAUNCHER_SHA and re.fullmatch('[a-f0-9]{64}',host_sha))
    changes={b'SOURCE_READY=False':b'SOURCE_READY=True',b"HOST_SOURCE='UNSEALED'":b"HOST_SOURCE='"+ACTIVATED_SHA.encode()+b"'",b"HOST_JAR_SHA256='UNSEALED'":b"HOST_JAR_SHA256='"+host_sha.encode()+b"'"}
    for old,new in changes.items():
        need(raw.count(old)==1);raw=raw.replace(old,new,1)
    need(raw.count(b'DOCKER_PATH_QUALIFIED=False')==1 and raw.count(b"QUALIFICATION_SHA256='UNSEALED'")==1)
    return raw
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
        for l in lines:
            m=re.fullmatch(r"Lancement vol civil non confirmé, étape ([a-z_]+)\. Volume conservé\.",l)
            if m and m[1] in known:print('TLC_CIVILAIR_SMOKE_LAUNCHER_REFUSED phase='+m[1],flush=True)
    need(rc==0 and lines==[SUCCESS])
def main():
    e=os.environ
    need(e.get('GITHUB_ACTIONS')=='true' and e.get('RUNNER_ENVIRONMENT')=='github-hosted' and e.get('RUNNER_OS')=='Linux'
         and e.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization' and e.get('GITHUB_RUN_ATTEMPT')=='1'
         and e.get('TLC_CIVILAIR_SAME_PATH_ARMED')=='yes' and os.getuid()!=0 and not e.get('GITHUB_TOKEN') and not e.get('GH_TOKEN'))
    t=Path(e['RUNNER_TEMP']).resolve()
    handoff=t/'civilair-handoff';build=t/'civilair-player-host';run=t/'civilair-smoke-local';out=t/'civilair-smoke-verified'
    need(all(p.resolve()==p and p.is_dir() for p in (handoff,build)) and not run.exists() and not out.exists())
    need({p.name for p in handoff.iterdir()}=={'civilair-seed.zip'})
    stage('exact_inputs')
    seed=regular(handoff/'civilair-seed.zip',4414661,SEED_SHA);need(len(seed)==4414661)
    b=io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(seed)) as src,zipfile.ZipFile(b,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as dst:
        f=zipfile.ZipInfo('modrinth.index.json',(1980,1,1,0,0,0));f.compress_type=zipfile.ZIP_DEFLATED;f.create_system=3;f.external_attr=0o100644<<16
        dst.writestr(f,src.read('modrinth.index.json'),compresslevel=9)
        native_receipt=src.read('.civilair-seed-proof');need(sha(native_receipt)==RECEIPT_SHA)
    core=b.getvalue();need(sha(core)==CORE_PACK_SHA)
    source=regular(LAUNCHER,128<<10,LAUNCHER_SHA);index=regular(INDEX,1<<20,INDEX_SHA)
    jar=regular(build/'tlc-civilair-player-host.jar',8<<20)
    host_hash=host_receipt(regular(build/'activated-host.json',4096),jar)
    # Exact same source byte path, with only compile-reviewed activation pins;
    # normal player activation is still false until independent smoke result.
    run.mkdir(mode=0o700)
    smoke_source=stage_launcher(source,host_hash)
    exclusive(run/'civilair-launch.py',smoke_source);exclusive(run/'CIVILAIR-INPUTS.json',index)
    exclusive(run/'civilair-seed.zip',seed);exclusive(run/'tlc-civilair.mrpack',core);exclusive(run/'tlc-civilair-player-host.jar',jar)
    spec=importlib.util.spec_from_file_location('ground',run/'civilair-launch.py')
    g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    g.seed_members(seed,json.loads(index)['world'])
    exclusive(run/'sealed-seed.txt',native_receipt)
    need(len(g.seed_receipt(native_receipt))==2)
    need(g.source_guard(False)['world']==json.loads(index)['world'])
    stage('same_path_launcher')
    home=run/'home';home.mkdir()
    fixed={k:e[k] for k in ('GITHUB_ACTIONS','GITHUB_REPOSITORY','GITHUB_ACTOR','GITHUB_EVENT_NAME','GITHUB_REF','GITHUB_RUN_ATTEMPT','GITHUB_RUN_ID','RUNNER_ENVIRONMENT','RUNNER_OS','RUNNER_TEMP')}
    fixed.update(HOME=str(home),PATH='/usr/bin:/bin',LANG='C.UTF-8',PYTHONNOUSERSITE='1',TLC_CIVILAIR_SMOKE_ARMED='yes')
    capture_launcher(run/'civilair-launch.py',fixed)
    stage('source_reread')
    need(regular(handoff/'civilair-seed.zip',4414661,SEED_SHA)==seed and regular(run/'civilair-seed.zip',4414661,SEED_SHA)==seed)
    need(regular(run/'civilair-launch.py',128<<10)==smoke_source and regular(run/'tlc-civilair-player-host.jar',8<<20,host_hash)==jar)
    # No world, raw logs, player UUID, account data or mods in artifact.
    out.mkdir(mode=0o700)
    exclusive(out/'civilair-launch-smoke.py',smoke_source);exclusive(out/'tlc-civilair-player-host.jar',jar)
    qualified=('schema=1\narchive_sha256='+SEED_SHA+'\nhost_jar_sha256='+host_hash+'\nsmoke=1\nsame_path_docker=1\n').encode('ascii')
    exclusive(out/'player-qualification.txt',qualified)
    receipt={'schema':1,'kind':'same-path closed civilian flight Docker smoke, client unverified','seed_sha256':SEED_SHA,'host_jar_sha256':host_hash,'activated_source_sha256':ACTIVATED_SHA,'launcher_smoke_sha256':sha(smoke_source),'qualification_sha256':sha(qualified),
      'actual_ready':True,'fuel':64,'idle_samples':21,'saved':True,'clean_exit':True,'same_uuid':2,'players':0,'published_ports':0,'cleanup':True,'player_release':False}
    exclusive(out/'smoke-aggregate.json',(json.dumps(receipt,sort_keys=True)+'\n').encode())
    print('TLC_CIVILAIR_SAME_PATH_SMOKE_PASS actual_ready=1 fuel=64 idle_samples=21 saved=1 clean_exit=1 same_uuid=2 players=0 published_ports=0 cleanup=1 release=0',flush=True)
if __name__=='__main__':
    try:main()
    except Exception:print('TLC_CIVILAIR_SMOKE_REFUSED stage='+STAGE,flush=True);raise SystemExit(2)

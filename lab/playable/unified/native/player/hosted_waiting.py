"""LOCKED hosted zero-actor effective secure-profile WAITING qualification.
No executable upon import; exact sole-child wrapper makes private active copy.
"""
import datetime as dt
import hashlib,importlib.util,io,ipaddress,json,os,re,resource,shutil,stat,subprocess,sys,tarfile,time,uuid
from pathlib import Path
ACTIVATION=False
EGRESS_REVIEWED=False
BRANCH='refs/heads/ci/546-unified-eleven-native-waiting-foundation-locale-once-20261224'
WORKFLOW='.github/workflows/unified546-eleven-native-waiting-foundation-locale-once.yml'
EXPORT={'schema':2,'stations':11,'source_commit':'39486b5b430f4d4c7040d765a7ebbf06e33bbbc6','source_run':'51585870517',
 'proof_sha256':'fec66ca3fe6e191ee49f213d75000f3a641cc55c718c63d16b73757c11af2874'}
ARCHIVE_SHA='a7a662f892f9d5c3ebf20e90b12e9d07afbbdeba0207efd7fd6226a1fb9663a8'
PROFILE='f8f32961ace5525997aa931095831e7581b008888a5b0506b0ebd58de51df7cd'
# Pure expected-list syntax fixture; never sent to account lookup or whitelist.
SYNTHETIC='TLC_Fixture_000'
SMOKE_PIN='6f1bc1738ee0ad1d7f2412717ad22d6b2836cda085bb2c239048761af452cbfb'
BRIDGE_PIN='b7c5639a5966afcd5b13769e038824dd141dfcce52d3346e84f7b7cf37ada683'
FOUNDATION_PIN='725d54ce066b1487d5985e536609764e5170f53d2d886fa06c36e6f0863cd4cd'
FOUNDATION_DIAGNOSTICS_PIN='02427f86e40600d90ca0bfd64882053133aed4de4c1c0cad83e1a782665f690b'
FOUNDATION_ORIGINAL_PIN='c2df5ed1d06495cfbf8b7c73ecda1a1d32d604130c7e57a6ffd416c2f565902f'
DOCKER=['docker','--context','default']
ENV={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'}
EgressScope='reviewed_disposable_nat_not_destination_filtered'
SUBNETS=('172.30.240.0/28','172.30.241.0/28','172.30.242.0/28','10.253.240.0/28','10.253.241.0/28')
class Refused(ValueError):pass
def need(test,gate):
    if not test:raise Refused(gate)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def digest(path):
    need(path.is_absolute() and path.resolve()==path and path.is_file() and path.stat().st_nlink==1,'input_scope')
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def exclusive(path,raw):
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(raw)
def command(args,*,cwd=None,cap=1<<20,timeout=30):
    try:out=subprocess.check_output(args,cwd=cwd,stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=ENV,timeout=timeout)
    except (subprocess.SubprocessError,OSError):raise Refused('command_refused') from None
    need(len(out)<=cap,'command_bound');return out
def git(repo,*args):return command(['git',*args],cwd=repo).decode('utf8','strict').strip()
def gate(repo,lab):
    need(ACTIVATION and EGRESS_REVIEWED,'activation')
    env=os.environ
    fixed={'GITHUB_ACTIONS':'true','GITHUB_EVENT_NAME':'push','GITHUB_REPOSITORY':'Braoux/Minecraft---The-Lost-Civilization',
      'GITHUB_REPOSITORY_OWNER':'Braoux','GITHUB_ACTOR':'Braoux','GITHUB_TRIGGERING_ACTOR':'Braoux',
      'GITHUB_REF':BRANCH,'GITHUB_RUN_ATTEMPT':'1','RUNNER_ENVIRONMENT':'github-hosted','RUNNER_OS':'Linux'}
    need(os.getuid()!=0 and os.uname().machine=='x86_64' and all(env.get(k)==v for k,v in fixed.items()) and not any(env.get(k) for k in ('GITHUB_TOKEN','GH_TOKEN','TLC_ACTIONS_READ_TOKEN')),'owned_runner')
    head=env.get('GITHUB_SHA','');pin=env.get('PIN','')
    need(re.fullmatch(r'[a-f0-9]{40}',head) and re.fullmatch(r'[a-f0-9]{40}',pin) and head!=pin,'source_pin')
    need(repo.is_absolute() and repo.resolve()==repo and Path(env['GITHUB_WORKSPACE']).resolve()==repo and git(repo,'rev-parse','HEAD')==head
      and git(repo,'rev-list','--parents','-n1','HEAD')==head+' '+pin and git(repo,'diff-tree','--no-commit-id','--name-status','--no-renames','-r','HEAD')=='A\t'+WORKFLOW
      and not git(repo,'status','--porcelain'),'sole_child')
    deadline=dt.datetime.fromisoformat(env['DEADLINE_UTC']);now=dt.datetime.now(dt.timezone.utc)
    need(deadline.utcoffset()==dt.timedelta(0) and dt.timedelta(0)<deadline-now<=dt.timedelta(hours=1),'deadline')
    temp=Path(env['RUNNER_TEMP']).resolve()
    need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and lab.name.startswith('tlc-native-waiting.') and lab.is_dir()
      and lab.stat().st_uid==os.getuid() and stat.S_IMODE(lab.stat().st_mode)==0o700
      and {p.name for p in lab.iterdir()}=={'artifact','active-orchestrator.py'},'lab_scope')
def source_copy(repo,dest):
    """Only exact public tracked HEAD, no .git/config/credentials or links."""
    raw=command(['git','archive','--format=tar','HEAD'],cwd=repo,cap=32<<20,timeout=60)
    dest.mkdir(mode=0o700);seen=set();total=0
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as tar:
        for i in tar:
            n=i.name;parts=n.split('/')
            need(n and all(re.fullmatch(r'[A-Za-z0-9_.-]+',x) and x not in ('.','..','.git') for x in parts)
                 and n not in seen and len(seen)<4096,'source_member')
            seen.add(n);p=dest/n
            if i.isdir():p.mkdir(mode=0o700,parents=True,exist_ok=True)
            else:
                need(i.isreg() and 0<=i.size<=16<<20,'source_member')
                total+=i.size;need(total<=24<<20,'source_bound')
                b=tar.extractfile(i).read(i.size+1);need(len(b)==i.size,'source_size')
                p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);exclusive(p,b)
                if i.mode&0o111:p.chmod(0o700)
def patch_once(raw,old,new):
    need(raw.count(old)==1,'source_lock')
    return raw.replace(old,new)
def activate_private(source,image):
    p=source/'lab/playable/unified/native/player'
    smoke=p/'smoke_build.py';bridge=p/'bridge_waiting.py'
    need(digest(smoke)==SMOKE_PIN and digest(bridge)==BRIDGE_PIN and re.fullmatch(r'sha256:[a-f0-9]{64}',image),'source_pin')
    a=smoke.read_bytes();a=patch_once(a,b'ARMED=False',b'ARMED=True')
    a=patch_once(a,b'APPROVED_EXPORT=None',('APPROVED_EXPORT='+repr(EXPORT)).encode('ascii'))
    a=patch_once(a,b'APPROVED_IMAGE=None',('APPROVED_IMAGE='+repr(image)).encode('ascii'))
    b=bridge.read_bytes();b=patch_once(b,b'BRIDGE_ARMED=False',b'BRIDGE_ARMED=True')
    b=patch_once(b,b'APPROVED_EGRESS_SCOPE=None',('APPROVED_EGRESS_SCOPE='+repr(EgressScope)).encode('ascii'))
    # Only the owned, exact temporary source tree. No checked-in activation.
    smoke.write_bytes(a);bridge.write_bytes(b)
    return p
def check_local_engine_early():
    # Context metadata is local configuration. Reject remote socket before
    # asking daemon info or building/creating any resource.
    ctx=json.loads(command(DOCKER+['context','inspect','default']))
    need(type(ctx) is list and len(ctx)==1 and ctx[0]['Name']=='default'
      and ctx[0]['Endpoints']['docker']['Host']=='unix:///var/run/docker.sock','local_context')
    info=json.loads(command(DOCKER+['info','--format','{{json .}}']))
    match=re.fullmatch(r'(\d+)\.(\d+)\.(\d+)',info['ServerVersion'])
    need(info['OSType']=='linux' and info.get('Swarm',{}).get('LocalNodeState')=='inactive'
      and match is not None and tuple(map(int,match.groups()))>=(28,0,0),'local_engine')

def foundation_module(repo):
    path=repo/'lab/playable/unified/native/player/foundation_diagnostics.py'
    need(digest(path)==FOUNDATION_DIAGNOSTICS_PIN,'foundation_diagnostics_pin')
    spec=importlib.util.spec_from_file_location('tlc_pinned_foundation_diagnostics',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def build_foundation(repo,lab):
    p=repo/'lab/playable/unified/native/player/Dockerfile.waiting'
    original=repo/'lab/playable/unified/player/foundation/Dockerfile.native'
    need(digest(p)==FOUNDATION_PIN and digest(original)==FOUNDATION_ORIGINAL_PIN,'foundation_pin')
    diag=foundation_module(repo)
    need(p.read_bytes()==diag.derive(original.read_bytes()) and b'COPY ' not in p.read_bytes(),'foundation_scope')
    context=lab/'foundation';context.mkdir(mode=0o700);exclusive(context/'Dockerfile',p.read_bytes())
    iid=lab/'foundation-iid';log=lab/'foundation-private.log'
    def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(16<<20,16<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    ret=None;timed=False
    with log.open('xb') as f:
        try:ret=subprocess.run(DOCKER+['build','--platform','linux/amd64','--progress=plain','--no-cache','--iidfile',str(iid),str(context)],
          stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,env=ENV,timeout=600,preexec_fn=limit)
        except subprocess.TimeoutExpired:timed=True
        except (subprocess.SubprocessError,OSError):pass
    with log.open('rb') as f:raw=f.read((16<<20)+1)
    phase,cause,install=diag.summarize(raw)
    if ret is None or ret.returncode!=0 or log.stat().st_size>16<<20:
        print('TLC_NATIVE_FOUNDATION_DIAGNOSTIC phase='+phase+' cause='+('timeout' if timed else cause)+' install='+install,flush=True)
        raise Refused('foundation_build')
    if not (phase=='ready' and install=='dpkg_exact_ok' and iid.is_file() and iid.resolve()==iid):
        print('TLC_NATIVE_FOUNDATION_DIAGNOSTIC phase='+phase+' cause=receipt install='+install,flush=True)
        raise Refused('foundation_receipt')
    print('TLC_NATIVE_FOUNDATION_BUILD_PASS install='+install,flush=True)
    image=iid.read_text().strip();need(re.fullmatch(r'sha256:[a-f0-9]{64}',image),'foundation_image')
    doc=json.loads(command(DOCKER+['image','inspect',image]))[0]
    need(doc['Id']==image and doc['Architecture']=='amd64' and doc['Os']=='linux'
      and 'JAVA_VERSION=jdk-21.0.13.1+2' in doc['Config']['Env'],'foundation_image')
    return image
def jdk_copy(image,lab):
    # Create but NEVER start this extraction-only container.
    java=lab/'host-jdk';java.mkdir(mode=0o700)
    cid=command(DOCKER+['create','--pull=never','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--entrypoint','java',image,'-version']).decode('ascii').strip()
    need(re.fullmatch(r'[a-f0-9]{64}',cid),'jdk_container')
    try:
        doc=json.loads(command(DOCKER+['inspect',cid]))[0]
        need(doc['Id']==cid and doc['Image']==image and doc['State']['Status']=='created' and not doc['State']['Running'] and doc['HostConfig']['NetworkMode']=='none'
          and not doc['Mounts'] and not doc['HostConfig'].get('PortBindings'),'jdk_container')
        command(DOCKER+['cp',cid+':/opt/java/openjdk/.',str(java)],timeout=120)
    finally:
        command(DOCKER+['rm',cid])
    need(cid not in command(DOCKER+['ps','-aq','--no-trunc']).decode('ascii').split(),'jdk_cleanup')
    try:version=subprocess.check_output([str(java/'bin/javac'),'-version'],stdin=subprocess.DEVNULL,stderr=subprocess.STDOUT,env=ENV,timeout=30)
    except (subprocess.SubprocessError,OSError):raise Refused('jdk_version') from None
    need(java.resolve()==java and version.decode('ascii').strip()=='javac 21.0.13.1','jdk_version')
    return java
def select_subnet(occupied):
    for text in SUBNETS:
        candidate=ipaddress.IPv4Network(text)
        if not any(candidate.overlaps(o) for o in occupied):return str(candidate),str(candidate.network_address+1)
    raise Refused('network_overlap')
def occupied_subnets():
    occupied=[]
    ids=command(DOCKER+['network','ls','--quiet','--no-trunc']).decode('ascii').split()
    need(len(ids)<=128 and all(re.fullmatch(r'[a-f0-9]{64}',x) for x in ids),'network_inventory')
    for ident in ids:
        doc=json.loads(command(DOCKER+['network','inspect',ident]))[0]
        for config in doc.get('IPAM',{}).get('Config',[]) or []:
            text=config.get('Subnet')
            if text:
                net=ipaddress.ip_network(text,strict=False)
                if net.version==4:occupied.append(net)
    routes=json.loads(command(['/usr/sbin/ip','-j','-4','route','show','table','all']))
    for row in routes:
        text=row.get('dst')
        if text and text!='default':
            net=ipaddress.ip_network(text,strict=False)
            if net.version==4:occupied.append(net)
    return occupied
def run(repo,lab):
    gate(repo,lab)
    artifact=lab/'artifact';archive=artifact/'seed.tar.gz';proof_path=artifact/'proof.json'
    need(artifact.resolve()==artifact and {p.name for p in artifact.iterdir()}=={'seed.tar.gz','proof.json'}
      and digest(archive)==ARCHIVE_SHA and digest(proof_path)==EXPORT['proof_sha256'],'artifact_pin')
    check_local_engine_early()
    image=build_foundation(repo,lab);java=jdk_copy(image,lab)
    private=lab/'private-source';source_copy(repo,private)
    p=activate_private(private,image)
    sys.path.insert(0,str(p));sys.path.insert(0,str(p.parent.parent/'client'))
    import smoke_build as s
    import bridge_waiting as bridge
    import client_candidate as client
    need(Path(s.__file__).resolve().parent==p and Path(bridge.__file__).resolve().parent==p and s.ARMED and bridge.BRIDGE_ARMED,'private_activation')
    need(s.APPROVED_EXPORT==EXPORT and s.APPROVED_IMAGE==image and bridge.APPROVED_EGRESS_SCOPE==bridge.EGRESS_SCOPE,'private_activation')
    proof=proof_path.read_bytes();receipt=s.proof_receipt(proof,EXPORT)
    need(receipt['schema']==2 and receipt['stations']==11 and receipt['sable_bodies']==3 and receipt['marker_files']==9,'artifact_proof')
    server,_=client.profile()
    sodium={'path':'mods/'+client.FILENAME,'fileSize':client.PUBLISHED_SIZE,'hashes':client.PUBLISHED_HASHES,
        'env':{'client':'required','server':'unsupported'},'downloads':[client.URL]}
    index=client.lock(server,sodium);index.update(name='TLC — Laboratoire unifié (préqualification)',versionId='tlc-unified-player-0.1.0',summary='10 stations natives; client à qualifier')
    mrpack=lab/'TLC-Lab-Unifie.mrpack';exclusive(mrpack,client.pack_bytes(index));need(digest(mrpack)==PROFILE,'client_profile')
    prep=lab/'prep';prep.mkdir(mode=0o700);(prep/'home').mkdir(mode=0o700)
    installed,mods=s.q.c.prefetch(prep,java);entries,_=s.union_profile.prefetch(prep/'hold',s.r,mods);lib=s.r.index(installed/'libraries',900<<20)
    host,build=s.compile_candidate(prep/'player-build',java,installed,mods,entries,lib,active=True)
    root=lab/'waiting-world'
    info=s.prepare_waiting(root,archive,proof,mrpack,host,build,installed,mods,entries,lib,(SYNTHETIC,))
    need(info['names']==SYNTHETIC and info['export_commit']==EXPORT['source_commit'] and info['export_proof_sha256']==EXPORT['proof_sha256'],'waiting_fixture')
    bridge.check_local_engine(json.loads(command(DOCKER+['context','inspect','default'])),json.loads(command(DOCKER+['info','--format','{{json .}}'])))
    network,gateway=select_subnet(occupied_subnets());session=uuid.uuid4().hex
    ident=command(bridge.network_create_args(session,network,gateway)).decode('ascii').strip()
    owned=bridge.network_receipt(session,ident,network,gateway)
    def inspect():return json.loads(command(DOCKER+['network','inspect',ident]))[0]
    try:
        bridge.inspect_network(inspect(),owned)
        bridge.run_bridge_waiting(root,info,host,entries,lib,owned)
    finally:
        # Exact identity/empty peer check before removing only our network.
        bridge.inspect_network(inspect(),owned)
        command(DOCKER+['network','rm',ident])
        need(ident not in command(DOCKER+['network','ls','--quiet','--no-trunc']).decode('ascii').split(),'network_cleanup')
    need(s.exact_json((root/'ops.json').read_bytes())==[] and s.exact_json((root/'whitelist.json').read_bytes())==[] and not list((root/'native-reports').iterdir()),'zero_actor')
    s.q.inventory(root);s.q.check_runtime(root,host,lib,entries,'union')
    print('TLC_NATIVE_PLAYER_HOSTED_WAITING_PASS stations_stocked=11 waiting=1 clean_stop=1 network_removed=1 players=0 ready=0 journal=0 release=0 egress_destination_filter=0',flush=True)
if __name__=='__main__':
    try:need(len(sys.argv)==3,'arguments');run(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception as exc:
        # Fixed guard token only: never emit exception trace, paths, signed
        # locations, Java logs, environment or identity.
        gate=str(exc) if isinstance(exc,Refused) or exc.__class__.__module__=='smoke_build' else ''
        print('TLC_NATIVE_PLAYER_HOSTED_WAITING_REFUSED gate='+ (gate if re.fullmatch(r'[a-z_]{1,48}',gate) else 'unknown'),file=sys.stderr)
        raise SystemExit(2)

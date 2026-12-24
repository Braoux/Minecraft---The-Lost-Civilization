"""LOCKED hosted schema5 52-class stock64 owner preparation and zero-actor secure WAITING qualification.
No executable upon import; exact sole-child wrapper makes private active copy.
"""
import datetime as dt
import hashlib,importlib.util,io,ipaddress,json,os,re,resource,shutil,stat,subprocess,sys,tarfile,time,uuid
from pathlib import Path
ACTIVATION=False
EGRESS_REVIEWED=False
BRANCH='refs/heads/ci/546-unified-ground64-stock-owner-waiting-mixin-scope-once-20261224'
WORKFLOW='.github/workflows/unified546-ground64-stock-owner-waiting-mixin-scope-once.yml'
EXPORT={'schema':5,'stations':11,'source_commit':'9db30402e9539ae92463231c18591e5ab4d6893c','source_run':'51605554455',
 'proof_sha256':'317532bdbe473a2fd0d2762785aaee9c52d9968f4464ec03e9eb1dd894482ecd'}
ARCHIVE_SHA='af993b2c8a2cd8c7a2d05ae11ec18f69757cf56d7140c55ab77765198df741b3'
PROFILE='f8f32961ace5525997aa931095831e7581b008888a5b0506b0ebd58de51df7cd'
# Pure expected-list syntax fixture; never sent to account lookup or whitelist.
SYNTHETIC='TLC_Fixture_000'
SMOKE_PIN='c817b498ea85b952b6ff00081384ebbe96c2123db3838ee97dcbe20371766456'
BRIDGE_PIN='75e5e945a72b5428af3203863438afc65c12d404d5a15fd3c81772dc73e5f7db'
FOUNDATION_PIN='02bc87ec27872aeebd7a1f63e9ee01d30e79fed396b9136db0e6b71de9d9d47b'
FOUNDATION_DIAGNOSTICS_PIN='02427f86e40600d90ca0bfd64882053133aed4de4c1c0cad83e1a782665f690b'
FOUNDATION_PREFIX_PIN='316b9dbe7cb7e816812b0822158a444d83b66c97029775db7bc03e55e34a5033'
STOCK_SOURCE_PINS='a5912cd5e33633d1839d5d6dd2ecc37d1add67192fbc16cd0168e80fde9d2c21'
STOCK_PROOF_SOURCE='9db30402e9539ae92463231c18591e5ab4d6893c'
STOCK_PROOF_RUN='51605554455'
P='lab/playable/unified/player/'
DOCKER=['docker','--context','default']
ENV={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'}
EgressScope='reviewed_disposable_nat_not_destination_filtered'
SUBNETS=('172.30.240.0/28','172.30.241.0/28','172.30.242.0/28','10.253.240.0/28','10.253.241.0/28')
STAGES=('gate','artifact','engine_early','source_copy','client_profile','image_build','extract_create','extract_inspect',
'extract_libraries','extract_installer','extract_mods','extract_host','extract_receipt','extract_cleanup','extract_done',
'private_waiting_patch','private_import','private_provenance','artifact_proof','prepared_receipt','prepared_libraries','prepared_mods','prepared_jar',
'waiting_world','waiting_roster','bridge_engine','bridge_subnet','bridge_create','bridge_inspect','bridge_runtime','bridge_cleanup',
'final_zero_actor','final_runtime','final_roster')
RUNTIME_GATES=frozenset(('activation', 'arguments', 'artifact_pin', 'artifact_proof', 'bridge_cleanup', 'bridge_create', 'bridge_engine', 'bridge_inspect', 'bridge_runtime', 'bridge_subnet', 'client_profile', 'command_bound', 'command_refused', 'container_endpoint', 'container_env', 'container_id', 'container_network', 'container_scope', 'deadline', 'docker_output', 'docker_spec', 'engine_early', 'engine_version', 'entrypoint_locked', 'export_lineage', 'extract_cleanup', 'extract_container', 'extract_create', 'extract_done', 'extract_inspect', 'final_roster', 'final_runtime', 'final_zero_actor', 'foundation_diagnostics_pin', 'foundation_pin', 'foundation_prefix', 'gateway', 'host_roster', 'host_source_pin', 'image_build', 'input_scope', 'invalid_stage', 'ipam', 'java_listener', 'java_scope', 'lab_scope', 'linux_engine', 'listener_address', 'listener_row', 'listener_table', 'live_waiting', 'local_context', 'local_engine', 'native_refusal', 'network_cleanup', 'network_endpoint', 'network_id', 'network_inventory', 'network_overlap', 'network_peers', 'network_receipt', 'network_scope', 'owned_runner', 'owner_image', 'owner_image_build', 'owner_image_receipt', 'prepared_jar', 'prepared_libraries', 'prepared_mods', 'prepared_receipt', 'private_activation', 'private_import', 'private_provenance', 'private_subnet', 'private_waiting_patch', 'proof_sha256', 'report_root', 'root_scope', 'session', 'smoke_budget', 'sole_child', 'source_commit', 'source_copy', 'source_lock', 'source_pin', 'source_run', 'stable_owner_locked', 'stock64_preflight', 'stock_alias', 'stock_roster', 'stock_source_manifest', 'stock_source_pin', 'stock_source_roster', 'stock_source_row', 'unexpected_listener', 'waiting_fixture', 'waiting_roster', 'waiting_stop', 'waiting_world', 'zero_actor'))
stage='gate'
def step(value):
    global stage
    if value not in STAGES:raise RuntimeError('invalid_stage')
    stage=value
def failure_label(exc):
    # No exception string unless exact internal refusal class and finite token.
    module=exc.__class__.__module__;name=exc.__class__.__name__
    if isinstance(exc,Refused) or (module,name) in {('smoke_build','Refused'),('stock64_local_owner','Refused'),('seed_import11','Refused'),('seed_export','Refused')}:
        value=str(exc);return 'refused',value if value in RUNTIME_GATES else 'unknown'
    for kind,typ in (('subprocess_timeout',subprocess.TimeoutExpired),('subprocess_exit',subprocess.CalledProcessError),
      ('missing_file',FileNotFoundError),('permission',PermissionError),('file_exists',FileExistsError),('os_error',OSError),
      ('import',ImportError),('attribute',AttributeError),('key',KeyError),('type',TypeError),('value',ValueError),
      ('assertion',AssertionError),('runtime',RuntimeError)):
        if isinstance(exc,typ):return kind,'unknown'
    return 'unknown','unknown'
def runtime_log_diagnostic(root):
    # Closed, owned log only; report fixed categories, never line details.
    path=root/'bridge-smoke-private.log'
    try:
        if path.resolve()!=path or not path.is_file() or path.is_symlink() or path.stat().st_nlink!=1 or path.stat().st_uid!=os.getuid():
            return 'absent'
        with path.open('rb') as f:raw=f.read((8<<20)+1)
    except OSError:return 'unavailable'
    if len(raw)>8<<20:return 'oversize'
    for label,tokens in (
      ('mixin_package',(b'IllegalClassLoadError',b'is in a defined mixin package')),
      ('mixin_injection',(b'InvalidInjectionException',b'InjectionError',b'Critical injection failure')),
      ('mixin_apply',(b'MixinApplyError',b'MixinTransformerError',b'InvalidMixinException')),
      ('native_refused',(b'TLC_NATIVE_PLAYER_REFUSED',)),
      ('mod_loading',(b'ModLoadingException',b'Failed to load mods',b'LoadingFailedException')),
      ('class_linkage',(b'NoClassDefFoundError',b'ClassNotFoundException',b'NoSuchMethodError',b'IllegalAccessError')),
      ('secure_profile',(b'Failed to fetch Mojang public key',b'Failed to fetch public key',b'Failed to request yggdrasil public key')),
      ('java_exception',(b'Exception in thread',b'Error: Could not',b'UnsupportedClassVersionError')),
      ('server_failed',(b'Failed to start the minecraft server',b'Exception in server tick loop')),
      ('waiting_seen',(b'TLC_NATIVE_PLAYER_WAITING',)),
      ('preflight_seen',(PREFLIGHT,))):
        if any(token in raw for token in tokens):return label
    return 'no_fixed_marker'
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
    """Exact source-only closure from reviewed stock package roster; excludes
    top Windows launchers just as the stock package's source/ folder does."""
    pinfile=repo/'lab/playable/unified/native/player/stock64/hosted_stock64_source_pins.sha256'
    need(digest(pinfile)==STOCK_SOURCE_PINS,'stock_source_manifest')
    rows=pinfile.read_text('ascii').splitlines();need(len(rows)==120,'stock_source_roster')
    dest.mkdir(mode=0o700);seen=set()
    top={P+n for n in ('DEMARRER.bat','ARRETER.bat','Demarrer.ps1','Arreter.ps1')}
    for row in rows:
        m=re.fullmatch(r'([a-f0-9]{64})  ([A-Za-z0-9_./+\-]+)',row);need(m is not None,'stock_source_row')
        pin,n=m.groups();parts=n.split('/');need(n not in seen and all(x not in ('','.','..','.git') for x in parts),'stock_source_row')
        seen.add(n);path=repo/n;need(path.is_relative_to(repo) and digest(path)==pin,'stock_source_pin')
        if n in top:continue
        output=dest/n;output.parent.mkdir(mode=0o700,parents=True,exist_ok=True);exclusive(output,path.read_bytes())
    # Exact same alias as locked stock release package.
    relay='lab/playable/unified/native/player/transport/relay.py';alias=dest/P/'transport/relay.py'
    need(relay in seen and not alias.exists(),'stock_alias')
    alias.parent.mkdir(mode=0o700,parents=True,exist_ok=True);exclusive(alias,(dest/relay).read_bytes())
def patch_once(raw,old,new):
    need(raw.count(old)==1,'source_lock')
    return raw.replace(old,new,1)
def patch_file(path,changes):
    raw=path.read_bytes()
    for old,new in changes:raw=patch_once(raw,old,new)
    path.write_bytes(raw)
HOST_SOURCE_PIN='2c68d3d4325f23b217c0cbbbb5562f1c6631bac5a42ba021544e63163b7d081b'
BUILD_SOURCE_PIN='0456ad6040b5223ed2100d027053db8a0374b7b34a225027c3c0287c09ec5000'
PREFLIGHT=b'TLC_NATIVE_STOCK64_PREFLIGHT train_interaction=1 train_controls=1 ground_steering=1 roster=1 routes=0 controls=0 players=0'
def private_host_preflight(raw):
    need(sha(raw)==HOST_SOURCE_PIN,'host_source_pin')
    insertion=b"""
        // Diagnostic-only private source copy. No route activation or actor.
        must("5".equals(schema)&&"no".equals(value("stockRoutes"))&&!StockPlayerAccess.sourceLock());
        must(flag(StockPlayerAccess.class,"HABITABLE_ROUTE_BOUND",false)
            &&flag(TrainInteractionGate.class,"TRAIN_PACKET_GATE_ACTIVE",false)
            &&flag(GroundControlAdapter.class,"GROUND_CONTROLS_ACTIVE",false)
            &&flag(GroundControlAdapter.class,"NATIVE_HOOK_PROVEN",false)
            &&flag(GroundControlAdapter.class,"MENU_PROVEN",false)
            &&flag(GroundControlAdapter.class,"MOTION_AND_EXIT_PROVEN",false));
        Path preflightRoster=ROOT.resolve(".tlc-stock-access-roster");
        String preflightHash=value("stockRosterSha256");must(preflightHash.matches("[a-f0-9]{64}"));
        byte[] preflightRaw=readBounded(preflightRoster,2048);
        must(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(preflightRaw)).equals(preflightHash));
        new StockReadback(level,preflightRaw,worldId,railId,proof);
        filePin(preflightRoster,preflightHash,"SHA-256");
        must(handler("com.simibubi.create.content.contraptions.sync.ContraptionInteractionPacket","tlc$guard",ServerPlayer.class)
            &&handler("com.simibubi.create.content.contraptions.sync.ContraptionInteractionPacket","tlc$after",ServerPlayer.class)
            &&handler("com.simibubi.create.content.contraptions.actors.trainControls.ControlsInputPacket","tlc$guard",ServerPlayer.class)
            &&handler("dev.simulated_team.simulated.network.packets.SteeringWheelPacket","tlc$guard",Class.forName("foundry.veil.api.network.handler.ServerPacketContext",false,getClass().getClassLoader())));
        System.out.println("TLC_NATIVE_STOCK64_PREFLIGHT train_interaction=1 train_controls=1 ground_steering=1 roster=1 routes=0 controls=0 players=0");
"""
    raw=patch_once(raw,b"        bound=true;\n    }",insertion+b"        bound=true;\n    }")
    methods=b"""
    private static boolean flag(Class<?> c,String name,boolean expected)throws Exception{
        var f=c.getDeclaredField(name);return f.getType()==boolean.class&&java.lang.reflect.Modifier.isStatic(f.getModifiers())
            &&f.trySetAccessible()&&f.getBoolean(null)==expected;
    }
    private boolean handler(String target,String suffix,Class<?> context)throws Exception{
        Class<?> c=Class.forName(target,false,getClass().getClassLoader());
        Class<?> cb=Class.forName("org.spongepowered.asm.mixin.injection.callback.CallbackInfo",false,getClass().getClassLoader());
        return Arrays.stream(c.getDeclaredMethods()).filter(m->(m.getName().startsWith("handler$")||m.getName().equals(suffix))
            &&m.getName().endsWith(suffix)&&m.getReturnType()==Void.TYPE
            &&Arrays.equals(m.getParameterTypes(),new Class<?>[]{context,cb})).count()==1;
    }
"""
    return patch_once(raw,b"    private boolean baseScope(){",methods+b"    private boolean baseScope(){")
def activate_build(source):
    """Only private image preparation. Actual owner ENTRY_ACTIVE stays false."""
    p=source/'lab/playable/unified/native/player';v=p/'stock64';owner=source/P/'stock64'
    need(digest(p/'smoke_build.py')==SMOKE_PIN and digest(p/'bridge_waiting.py')==BRIDGE_PIN,'source_pin')
    need(digest(v/'stock_build64.py')==BUILD_SOURCE_PIN,'source_pin')
    host=v/'UnifiedPlayerHost.java';raw=private_host_preflight(host.read_bytes());host.write_bytes(raw)
    patch_file(p/'smoke_build.py',[(b'ARMED=False',b'ARMED=True')])
    expected=repr(EXPORT).encode('ascii')
    patch_file(v/'stock_build64.py',[(HOST_SOURCE_PIN.encode(),sha(raw).encode()),
      (b'STOCK_BUILD_ARMED=False',b'STOCK_BUILD_ARMED=True'),
      (b'STOCK_APPROVED_EXPORT=None',b'STOCK_APPROVED_EXPORT='+expected),
      (b'HABITABLE_EXPORT=None',b'HABITABLE_EXPORT='+expected),
      (b'CORRECTED_GROUND_EXPORT=None',b'CORRECTED_GROUND_EXPORT='+expected),
      (b'JOINT_SOURCE_REVIEWED=False',b'JOINT_SOURCE_REVIEWED=True')])
    patch_file(owner/'stock64_local_owner.py',[(b'\nLOCAL_ACTIVE=False\n',b'\nLOCAL_ACTIVE=True\n'),(b'\nSTOCK_LOCAL_ACTIVE=False\n',b'\nSTOCK_LOCAL_ACTIVE=True\n')])
    patch_file(owner/'prepare_stock64_image.py',[(b'BUILD_ACTIVE=False',b'BUILD_ACTIVE=True')])
    need((owner/'stock64_owner_entrypoint.py').read_bytes().count(b'ENTRY_ACTIVE=False')==1,'entrypoint_locked')
    for n in ('stock_owner_entrypoint.py','owner_entrypoint.py'):need((source/P/n).read_bytes().count(b'ENTRY_ACTIVE=False')==1,'entrypoint_locked')
    for n in ('prepare_image.py','local_owner.py','stock_local_owner.py'):need(b'_ACTIVE=False' in (source/P/n).read_bytes(),'stable_owner_locked')
    return p
def activate_waiting(source,image):
    """Private runner only; no owner whitelist or READY command."""
    p=source/'lab/playable/unified/native/player'
    need(re.fullmatch(r'sha256:[a-f0-9]{64}',image) and digest(p/'bridge_waiting.py')==BRIDGE_PIN,'source_pin')
    patch_file(p/'smoke_build.py',[(b'APPROVED_IMAGE=None',('APPROVED_IMAGE='+repr(image)).encode('ascii')),
      (b'APPROVED_EXPORT=None',('APPROVED_EXPORT='+repr(EXPORT)).encode('ascii')),
      (b'schema in (1,2)',b'schema==5')])
    bridge=p/'bridge_waiting.py'
    patch_file(bridge,[(b'BRIDGE_ARMED=False',b'BRIDGE_ARMED=True'),
      (b'APPROVED_EGRESS_SCOPE=None',('APPROVED_EGRESS_SCOPE='+repr(EgressScope)).encode('ascii')),
      (b"schema=='2' and set(approved)",b"schema=='5' and set(approved)"),
      (b'    return DOCKER+spec[1:]\n',b"""    at=spec.index('@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt')
    need(HEX64.fullmatch(info['stock_roster_sha256']) is not None,'stock_roster')
    spec[at:at]=['-Dtlc.unified.player.stockRoutes=no','-Dtlc.unified.player.stockRosterSha256='+info['stock_roster_sha256']]
    return DOCKER+spec[1:]
"""),
      (b'                    need(running and peer is not None,',b"                    need(raw.count("+repr(PREFLIGHT).encode()+b")==1,'stock64_preflight')\n                    need(running and peer is not None,"),
      (b'        need(s.waiting_pass(raw,proc.returncode,sent)',b"        need(raw.count("+repr(PREFLIGHT).encode()+b")==1,'stock64_preflight')\n        need(s.waiting_pass(raw,proc.returncode,sent)"),
      (b'    cid=command(spec).decode',b"    print('TLC_NATIVE_STOCK64_BRIDGE_STAGE create',flush=True)\n    cid=command(spec).decode"),
      (b'        inspect_network(netdoc(),network);doc=inspect(cid);',b"        print('TLC_NATIVE_STOCK64_BRIDGE_STAGE inspect',flush=True)\n        inspect_network(netdoc(),network);doc=inspect(cid);"),
      (b'            proc=subprocess.Popen(DOCKER+',b"            print('TLC_NATIVE_STOCK64_BRIDGE_STAGE start',flush=True)\n            proc=subprocess.Popen(DOCKER+"),
      (b"                    proc.stdin.write(b'stop",b"                    print('TLC_NATIVE_STOCK64_BRIDGE_STAGE waiting_verified',flush=True)\n                    proc.stdin.write(b'stop"),
      (b'        final=inspect(cid);',b"        print('TLC_NATIVE_STOCK64_BRIDGE_STAGE final_stop',flush=True)\n        final=inspect(cid);")])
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
    path=repo/'lab/playable/unified/native/player/stock64/foundation_diagnostics.py'
    need(digest(path)==FOUNDATION_DIAGNOSTICS_PIN,'foundation_diagnostics_pin')
    spec=importlib.util.spec_from_file_location('tlc_pinned_foundation_diagnostics',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def stock_dockerfile(raw):
    need(sha(raw)==FOUNDATION_PIN,'foundation_pin')
    prefix,sep,_=raw.partition(b'COPY --chown=10000:10000 source /opt/tlc/source')
    need(sep and sha(prefix)==FOUNDATION_PREFIX_PIN,'foundation_prefix')
    raw=patch_once(raw,b'/opt/tlc/source/lab/playable/unified/player/prepare_image.py',b'/opt/tlc/source/lab/playable/unified/player/stock64/prepare_stock64_image.py')
    return patch_once(raw,b'/opt/tlc/source/lab/playable/unified/player/owner_entrypoint.py',b'/opt/tlc/source/lab/playable/unified/player/stock64/stock64_owner_entrypoint.py')
def bounded_count(n):
    return str(n) if n in (0,1) else 'many'
def owner_image_receipt(raw,iid,diag):
    """Report each real predicate separately, never raw build lines or paths.
    This is not an alternate success criterion. Missing/duplicate/unknown
    markers remain a refusal exactly as in the previous reviewed proof.
    """
    phase,cause,install=diag.summarize(raw)
    prepared=[line for line in raw.splitlines() if re.fullmatch(rb'(?:#[0-9]{1,5} [0-9]+(?:\.[0-9]+)? )?TLC_NATIVE_IMAGE_PREPARED\r?',line)]
    token_count=raw.count(b'TLC_NATIVE_IMAGE_PREPARED')
    strict_stage_count=0
    for line in raw.splitlines():
        m=diag.OUTPUT.fullmatch(line)
        if m and m[1]==b'TLC_FOUNDATION_STAGE' and m[2].decode('ascii') in diag.STAGES:strict_stage_count+=1
    try:
        st=iid.lstat()
        if not stat.S_ISREG(st.st_mode):iid_state='nonregular'
        elif iid.resolve()!=iid:iid_state='alias'
        elif st.st_nlink!=1:iid_state='links'
        elif st.st_uid!=os.getuid():iid_state='owner'
        elif not 0<st.st_size<=128:iid_state='size'
        else:iid_state='regular'
    except OSError:iid_state='missing'
    clipped=int(any(x in raw.lower() for x in (b'output clipped',b'log limit',b'log speed limit')))
    print('TLC_NATIVE_STOCK_BUILD_RECEIPT phase='+phase+' install='+install
        +' prepared='+bounded_count(len(prepared))+' prepared_token='+bounded_count(token_count)
        +' stages='+str(min(strict_stage_count,len(diag.STAGES)+1))+' expected_stages='+str(len(diag.STAGES))
        +' iid='+iid_state+' clipped='+str(clipped),flush=True)
    return phase=='ready' and install=='dpkg_exact_ok' and len(prepared)==1 and iid_state=='regular'
def build_owner_image(repo,lab,context):
    p=repo/'lab/playable/unified/player/foundation/Dockerfile.native'
    exclusive(context/'Dockerfile',stock_dockerfile(p.read_bytes()))
    diag=foundation_module(repo)
    iid=lab/'owner-iid';log=lab/'owner-build-private.log'
    def limit():resource.setrlimit(resource.RLIMIT_FSIZE,(16<<20,16<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    ret=None;timed=False
    with log.open('xb') as f:
        try:ret=subprocess.run(DOCKER+['build','--platform','linux/amd64','--progress=plain','--no-cache','--iidfile',str(iid),str(context)],
          stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,env=ENV,timeout=1200,preexec_fn=limit)
        except subprocess.TimeoutExpired:timed=True
        except (subprocess.SubprocessError,OSError):pass
    with log.open('rb') as f:raw=f.read((8<<20)+1)
    phase,cause,install=diag.summarize(raw)
    prepared=[line for line in raw.splitlines() if re.fullmatch(rb'(?:#[0-9]{1,5} [0-9]+(?:\.[0-9]+)? )?TLC_NATIVE_IMAGE_PREPARED\r?',line)]
    if ret is None or ret.returncode!=0 or log.stat().st_size>16<<20:
        print('TLC_NATIVE_STOCK_BUILD_DIAGNOSTIC phase='+phase+' cause='+('timeout' if timed else cause)+' install='+install+' prepared='+str(len(prepared)),flush=True)
        raise Refused('owner_image_build')
    need(owner_image_receipt(raw,iid,diag),'owner_image_receipt')
    image=iid.read_text().strip();need(re.fullmatch(r'sha256:[a-f0-9]{64}',image),'owner_image')
    doc=json.loads(command(DOCKER+['image','inspect',image]))[0]
    need(doc['Id']==image and doc['Architecture']=='amd64' and doc['Os']=='linux'
      and doc['Config']['Entrypoint']==['python3','-B','/opt/tlc/source/lab/playable/unified/player/stock64/stock64_owner_entrypoint.py']
      and doc['Config']['User']=='10000:10000' and doc['Config']['WorkingDir']=='/opt/tlc'
      and 'JAVA_VERSION=jdk-21.0.13.1+2' in doc['Config']['Env'],'owner_image')
    print('TLC_NATIVE_STOCK_OWNER_IMAGE_PREPARED install=dpkg_exact_ok classes_expected=52 entrypoint_locked=1',flush=True)
    return image
def extract_prepared(image,lab):
    """Nonstarted image extraction only; copy explicit private paths, no logs."""
    step('extract_create');prep=lab/'prepared';prep.mkdir(mode=0o700)
    for n in ('installed','installed/libraries','core','player-build'):(prep/n).mkdir(mode=0o700)
    cid=command(DOCKER+['create','--pull=never','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--entrypoint','java',image,'-version']).decode('ascii').strip()
    need(re.fullmatch(r'[a-f0-9]{64}',cid),'extract_container')
    try:
        step('extract_inspect');doc=json.loads(command(DOCKER+['inspect',cid]))[0]
        need(doc['Id']==cid and doc['Image']==image and doc['State']['Status']=='created' and not doc['State']['Running'] and doc['HostConfig']['NetworkMode']=='none'
          and not doc['Mounts'] and not doc['HostConfig'].get('PortBindings'),'extract_container')
        for phase,src,dst in [('extract_libraries','installed/libraries/.','installed/libraries'),('extract_installer','installed/installer.jar','installed/installer.jar'),('extract_mods','core/.','core'),('extract_host','player-build/tlc-unified-player-host.jar','player-build/tlc-unified-player-host.jar'),('extract_receipt','prepared-receipt.json','prepared-receipt.json')]:
            step(phase);command(DOCKER+['cp',cid+':/opt/tlc/prepared/'+src,str(prep/dst)],timeout=240)
    finally:
        previous=stage;step('extract_cleanup')
        command(DOCKER+['rm',cid]);step(previous)
    step('extract_cleanup');need(cid not in command(DOCKER+['ps','-aq','--no-trunc']).decode('ascii').split(),'extract_cleanup')
    step('extract_done');print('TLC_NATIVE_STOCK64_POST_IMAGE extracted=1',flush=True)
    return prep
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
    step('gate');gate(repo,lab)
    step('artifact');artifact=lab/'artifact';archive=artifact/'seed.tar.gz';proof_path=artifact/'proof.json'
    need(artifact.resolve()==artifact and {p.name for p in artifact.iterdir()}=={'seed.tar.gz','proof.json'}
      and digest(archive)==ARCHIVE_SHA and digest(proof_path)==EXPORT['proof_sha256'],'artifact_pin')
    step('engine_early');check_local_engine_early()
    step('source_copy');context=lab/'context';context.mkdir(mode=0o700)
    private=context/'source';source_copy(repo,private);p=activate_build(private)
    # Exact release profile from pinned client source; no account or client.
    step('client_profile');sys.path.insert(0,str(private/'lab/playable/unified/client'))
    import client_candidate as client
    server,_=client.profile()
    sodium={'path':'mods/'+client.FILENAME,'fileSize':client.PUBLISHED_SIZE,'hashes':client.PUBLISHED_HASHES,
        'env':{'client':'required','server':'unsupported'},'downloads':[client.URL]}
    index=client.lock(server,sodium);index.update(name='TLC — Laboratoire unifié (préqualification)',versionId='tlc-unified-player-0.1.0',summary='10 stations natives; client à qualifier')
    mrpack=context/'TLC-Lab-Unifie.mrpack';exclusive(mrpack,client.pack_bytes(index));need(digest(mrpack)==PROFILE,'client_profile')
    exclusive(context/'seed.tar.gz',archive.read_bytes());exclusive(context/'proof.json',proof_path.read_bytes())
    step('image_build');image=build_owner_image(repo,lab,context)
    prep=extract_prepared(image,lab)
    step('private_waiting_patch');p=activate_waiting(private,image)
    step('private_import');sys.path[:0]=[str(p),str(p/'stock64'),str(private/P/'stock64')]
    import smoke_build as s
    import bridge_waiting as bridge
    import stock_build64 as sb
    import stock64_local_owner as owner
    step('private_provenance');need(Path(s.__file__).resolve().parent==p and Path(bridge.__file__).resolve().parent==p and Path(sb.__file__).resolve().parent==p/'stock64'
      and s.ARMED and sb.STOCK_BUILD_ARMED and bridge.BRIDGE_ARMED,'private_activation')
    need(s.APPROVED_EXPORT==EXPORT and s.APPROVED_IMAGE==image and bridge.APPROVED_EGRESS_SCOPE==bridge.EGRESS_SCOPE
      and owner.STOCK_ROUTE_PROOF_SOURCE==STOCK_PROOF_SOURCE and owner.STOCK_ROUTE_PROOF_RUN==STOCK_PROOF_RUN,'private_activation')
    step('artifact_proof');proof=proof_path.read_bytes();receipt=owner.joint.proof_receipt(proof,EXPORT)
    need(receipt['schema']==5 and receipt['stations']==11 and receipt['sable_bodies']==3 and receipt['marker_files']==9,'artifact_proof')
    installed=prep/'installed';mods=prep/'core';host=prep/'player-build'/s.HOST
    step('prepared_receipt');received=owner.checked_json(prep/'prepared-receipt.json',2<<20);need(set(received)=={'libraries','build'},'prepared_receipt')
    lib=received['libraries'];build=received['build'];entries,_=s.union_profile.profile()
    step('prepared_libraries');need(s.r.index(installed/'libraries',900<<20)==lib and digest(installed/'installer.jar')==s.r.INSTALLER_HASH
      and build['classes']==52 and len(sb.ROSTER)==52 and digest(host)==build['jar_sha256'],'prepared_receipt')
    step('prepared_mods');s.union_profile.check(mods,entries)
    step('prepared_jar');from zipfile import ZipFile
    with ZipFile(host) as z:need(z.testzip() is None and len(z.namelist())==55 and set(z.namelist())==sb.ROSTER|{'META-INF/neoforge.mods.toml','tlc_unified_stock_train.mixins.json','tlc_ground_control.mixins.json'},'host_roster')
    step('waiting_world');root=lab/'waiting-world'
    info=sb.prepare_waiting(root,archive,proof,mrpack,host,build,installed,mods,entries,lib,(SYNTHETIC,))
    step('waiting_roster');need(info['names']==SYNTHETIC and info['export_commit']==EXPORT['source_commit'] and info['export_proof_sha256']==EXPORT['proof_sha256']
      and owner.verify_stock_roster(root,info)==info['stock_roster_sha256'],'waiting_fixture')
    expected_stock=owner.stock_access_roster.from_approved_archive(archive,proof,EXPORT,info['world'])
    need((root/'.tlc-stock-access-roster').read_bytes()==expected_stock,'stock_roster')
    step('bridge_engine');bridge.check_local_engine(json.loads(command(DOCKER+['context','inspect','default'])),json.loads(command(DOCKER+['info','--format','{{json .}}'])))
    step('bridge_subnet');network,gateway=select_subnet(occupied_subnets());session=uuid.uuid4().hex
    step('bridge_create');ident=command(bridge.network_create_args(session,network,gateway)).decode('ascii').strip()
    owned=bridge.network_receipt(session,ident,network,gateway)
    def inspect():return json.loads(command(DOCKER+['network','inspect',ident]))[0]
    try:
        step('bridge_inspect');bridge.inspect_network(inspect(),owned)
        step('bridge_runtime')
        try:bridge.run_bridge_waiting(root,info,host,entries,lib,owned)
        except Exception:
            print('TLC_NATIVE_STOCK64_RUNTIME_DIAGNOSTIC cause='+runtime_log_diagnostic(root),flush=True)
            raise
    finally:
        # Exact identity/empty peer check before removing only our network.
        previous=stage;step('bridge_cleanup');bridge.inspect_network(inspect(),owned)
        command(DOCKER+['network','rm',ident])
        need(ident not in command(DOCKER+['network','ls','--quiet','--no-trunc']).decode('ascii').split(),'network_cleanup');step(previous)
    step('final_zero_actor');need(s.exact_json((root/'ops.json').read_bytes())==[] and s.exact_json((root/'whitelist.json').read_bytes())==[] and not list((root/'native-reports').iterdir()),'zero_actor')
    step('final_runtime');s.q.inventory(root);s.q.check_runtime(root,host,lib,entries,'union')
    step('final_roster');need((root/'.tlc-stock-access-roster').read_bytes()==expected_stock and owner.verify_stock_roster(root,info)==info['stock_roster_sha256'],'stock_roster')
    print('TLC_NATIVE_STOCK64_HOSTED_WAITING_PASS stations_stocked=11 classes=52 mixins=3 roster=1 waiting=1 routes=0 controls=0 clean_stop=1 network_removed=1 players=0 ready=0 journal=0 release=0 egress_destination_filter=0',flush=True)
if __name__=='__main__':
    try:need(len(sys.argv)==3,'arguments');run(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception as exc:
        # Fixed guard token only: never emit exception trace, paths, signed
        # locations, Java logs, environment or identity.
        kind,gate=failure_label(exc)
        print('TLC_NATIVE_STOCK64_WAITING_DIAGNOSTIC phase='+stage+' kind='+kind+' gate='+gate,file=sys.stderr,flush=True)
        print('TLC_NATIVE_PLAYER_HOSTED_WAITING_REFUSED gate='+gate,file=sys.stderr)
        raise SystemExit(2)

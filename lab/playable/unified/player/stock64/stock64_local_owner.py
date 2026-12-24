"""Separate stock access local owner candidate. Never replaces existing two-route owner.
Owns one JVM, accepts only exact stop token, preserves report and world.
"""
from pathlib import Path
import hashlib,json,os,queue,re,shutil,signal,stat,subprocess,sys,threading,time,uuid
HERE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HERE.parent/'native'/'player'))
import smoke_build as s
import finalize_session as finalizer
sys.path.insert(0,str(HERE.parent/'native'/'player'/'stock64'))
import stock_build64 as sb
import stock64_access_roster as stock_access_roster
import ground64_lineage as joint

LOCAL_ACTIVE=False
STOCK_LOCAL_ACTIVE=False
STOCK_HABITABLE_ROUTE_BOUND=False
TARGET_TRIAL_OWNER_ACTIVE=False
STOCK_ROUTE_PROOF_SOURCE="9db30402e9539ae92463231c18591e5ab4d6893c"
STOCK_ROUTE_PROOF_RUN="51605554455"
LOCAL_PORT=25565
STOP_TOKEN=b'TLC_OWNER_STOP\n'
WAIT=s.WAITING
READY={b'TLC_NATIVE_PLAYER_READY stations=2':2,b'TLC_NATIVE_PLAYER_READY stations=1 rail_degraded=1':1}
OTHER={b'TLC_NATIVE_PLAYER_ESCAPE_UNRECORDED reason=journal_unavailable',b'TLC_NATIVE_PLAYER_ESCAPE_UNRECORDED reason=outside_schema'}
RAW_CAP=64<<20
LINE_CAP=8192
class Refused(RuntimeError):pass
def need(test,gate):
    if not test:raise Refused(gate)
def names_input(text):
    need(type(text) is str and 0<len(text)<=80,'names')
    names=tuple(x.strip() for x in text.split(','))
    s.scoped_names(names);return names
def checked_json(path,cap=1<<20):
    need(path.is_absolute() and path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and path.stat().st_size<=cap,'file')
    with path.open('rb') as f:raw=f.read(cap+1)
    need(len(raw)<=cap,'file');return s.exact_json(raw)
def exclusive(path,raw):
    with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
def reset_whitelist(root):
    # Only called under exclusive owner session marker before any JVM exists.
    dest=root/'whitelist.json';need(dest.is_file() and dest.resolve()==dest and dest.stat().st_nlink==1,'whitelist')
    pending=root/'.whitelist-local-pending';exclusive(pending,b'[]\n')
    os.replace(pending,dest)
def verify_whitelist(root,names):
    players=checked_json(root/'whitelist.json',16384);ops=checked_json(root/'ops.json',16384)
    need(type(players) is list and ops==[] and len(players)==len(names),'whitelist')
    seen=set();ids=set()
    for p in players:
        need(type(p) is dict and set(p)=={'uuid','name'} and type(p['name']) is str and re.fullmatch(r'[A-Za-z0-9_]{3,16}',p['name']),'whitelist')
        identity=str(uuid.UUID(p['uuid']));need(identity==p['uuid'] and identity not in ids and p['name'].lower() not in seen,'whitelist')
        ids.add(identity);seen.add(p['name'].lower())
    need(seen=={n.lower() for n in names},'whitelist')
    return True

def read_props(path):
    need(path.is_file() and path.resolve()==path and path.stat().st_nlink==1 and path.stat().st_size<=16384,'properties')
    raw=path.read_text(encoding='ascii');values={}
    for line in raw.splitlines():
        if not line or line.startswith(('#','!')):continue
        k,sep,v=line.partition('=');need(sep=='=' and k not in values,'properties');values[k]=v
    return values
REQUIRED={'server-ip':'127.0.0.1','server-port':'25565','online-mode':'true','enforce-secure-profile':'true',
 'white-list':'true','enforce-whitelist':'true','gamemode':'adventure','force-gamemode':'true','max-players':'4',
 'enable-rcon':'false','enable-query':'false','enable-status':'false','enable-jmx-monitoring':'false','level-name':s.WORLD}
def verify_props(root):
    values=read_props(root/'server.properties');need(all(values.get(k)==v for k,v in REQUIRED.items()),'properties')
def initialize_local_port(root):
    # Fresh verified seed only, before durable rename; change ONLY local port.
    path=root/'server.properties';raw=path.read_bytes();old=f'server-port={s.PORT}\n'.encode()
    need(raw.count(old)==1,'port');new=raw.replace(old,b'server-port=25565\n')
    pending=root/'.properties-local-pending';exclusive(pending,new);os.replace(pending,path);verify_props(root)

def owner_binding(data,info):
    return {'schema':1,'world':s.v4(info['world']),'profile_sha256':s.PROFILE,'host_sha256':info['host_sha256'],
      'export_schema':info['export_schema'],'export_commit':info['export_commit'],'export_run':info['export_run'],'export_proof_sha256':info['export_proof_sha256'],'stock_roster_sha256':info['stock_roster_sha256']}
def validate_binding(root,binding,host,entries,lib,archive,proof_bytes):
    need(type(binding) is dict and set(binding)=={'schema','world','profile_sha256','host_sha256','export_schema','export_commit','export_run','export_proof_sha256','stock_roster_sha256'}
      and binding['schema']==1 and binding['profile_sha256']==s.PROFILE and binding['host_sha256']==s.digest(host),'binding')
    s.v4(binding['world']);schema,source,run,proof=joint.lineage(binding)
    expected=sb.approved_export()
    need(expected is not None and schema==str(expected.get('schema',1)) and source==expected['source_commit'] and run==expected['source_run'] and proof==expected['proof_sha256'],'lineage')
    marker=root/'.tlc-native-player-seal'
    need(marker.is_file() and marker.resolve()==marker and marker.stat().st_nlink==1 and marker.stat().st_size<=512,'seal')
    line=marker.read_text(encoding='ascii');parts=line.strip().split(' ')
    need(len(parts)==8,'seal');cart=s.v4(parts[-1])
    need(line==joint.seal_text(binding['world'],cart,{'schema':int(schema),'source_commit':source,'source_run':run},proof),'seal')
    raw_stock=stock_access_roster.from_approved_archive(archive,proof_bytes,expected,binding['world'])
    need(verify_stock_roster(root,binding)==s.sha(raw_stock),'stock_roster_binding')
    need((root/'.tlc-stock-access-roster').read_bytes()==raw_stock,'stock_roster_binding')
    need(root.resolve()==root and stat.S_IMODE(root.stat().st_mode)==0o700 and (root/'native-reports').resolve()==root/'native-reports'
      and (root/'native-reports').is_dir() and stat.S_IMODE((root/'native-reports').stat().st_mode)==0o700,'root_scope')
    s.q.check_runtime(root,host,lib,entries,'union')
    # A legitimate resumed world may contain actual player data, unlike the
    # closed seed. Check only immutable datapack membership and exact bytes.
    pack=root/s.WORLD/'datapacks'
    need(pack.resolve()==pack and {p.name for p in pack.iterdir()}=={'tlc_unified_closed'},'pack')
    need(s.r.index(pack/'tlc_unified_closed',2<<20)=={n:hashlib.sha256(raw).hexdigest() for n,raw in s.q.pack_build().items()},'pack')
    verify_props(root);need(checked_json(root/'ops.json',16384)==[],'ops')
    return binding

def prepare_volume(data,archive,proof,client,host,build_receipt,installed,mods,entries,lib,names):
    """First launch only exact approved seed; resume never imports/rewrites world.
    Caller holds exclusive owner marker before entry and owns Docker volume.
    """
    need(LOCAL_ACTIVE and STOCK_LOCAL_ACTIVE,'stock_activation');sb.approved_export()
    need(data==Path('/data') and data.resolve()==data and data.is_dir() and os.getuid()==10000,'volume_scope')
    need(s.digest(client)==s.PROFILE,'profile')
    root=data/'play';pending=data/'.play-native-pending';receipt=data/'native-owner.json'
    existing={p.name for p in data.iterdir()};need(existing<={'play','.play-native-pending','native-owner.json','.native-owner-session','native-logs','native-session-reports'},'volume_inventory')
    if root.exists() or receipt.exists() or pending.exists():
        need(root.is_dir() and receipt.is_file() and not pending.exists(),'existing_volume')
        return root,validate_binding(root,checked_json(receipt,4096),host,entries,lib,archive,proof)
    need(existing=={'.native-owner-session'},'fresh_volume')
    # Strict seed import performs its own private staging + archive receipt.
    # No existing volume/world file can be silently replaced.
    info=sb.prepare_waiting(pending,archive,proof,client,host,build_receipt,installed,mods,entries,lib,names)
    initialize_local_port(pending)
    binding=owner_binding(data,info)
    need(not root.exists() and not receipt.exists(),'new_volume')
    pending.rename(root);exclusive(receipt,s.canonical(binding))
    return root,validate_binding(root,binding,host,entries,lib,archive,proof)

class Protocol:
    """Fixed native marker transition and controlled writes, no arbitrary console."""
    def __init__(self,names,verify):
        self.names=names_input(','.join(names));self.verify=verify
        self.waited=False;self.whitelist_sent=False;self.ready=0;self.sent_stop=False;self.stopping=False;self.saved=False;self.fault=False
    def stop(self):
        if self.sent_stop:return []
        self.sent_stop=True;return ['stop']
    def mark(self,line):
        commands=[];events=[]
        if b'logged in with entity id' in line or b'joined the game' in line:
            if not self.ready:self.fault=True
        at=line.find(b'TLC_NATIVE_PLAYER_')
        if at>=0:
            row=line[at:].strip()
            if row==WAIT and not self.waited and not self.sent_stop and not self.fault:
                self.waited=True;self.whitelist_sent=True
                commands=['whitelist add '+name for name in self.names]
            elif row in READY and self.waited and self.whitelist_sent and not self.ready and not self.sent_stop and not self.fault:
                try:need(self.verify(self.names) is True,'whitelist');self.ready=READY[row];events.append(f'TLC_LOCAL_OWNER_READY stations={self.ready}')
                except Exception:self.fault=True
            elif row in OTHER and self.ready and not self.sent_stop:pass
            else:self.fault=True
        if s.STOP in line:
            if not self.sent_stop:self.fault=True
            self.stopping=True
        if s.SAVE in line and self.stopping:self.saved=True
        if self.fault:commands=self.stop();events.append('TLC_LOCAL_OWNER_REFUSED')
        return commands,events
    def clean(self,code):return code==0 and self.sent_stop and self.stopping and self.saved
    def success(self,code):return bool(self.ready and self.clean(code) and not self.fault)

def verify_stock_roster(root,info):
    p=root/'.tlc-stock-access-roster';st=p.lstat()
    need(root.is_absolute() and root.resolve()==root and p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1
        and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid() and 0<st.st_size<=2048,'stock_roster_file')
    pin=info['stock_roster_sha256'];need(re.fullmatch(r'[a-f0-9]{64}',pin) is not None and s.digest(p)==pin,'stock_roster_pin');return pin

def stock_properties(root,info):
    need((STOCK_HABITABLE_ROUTE_BOUND or (TARGET_TRIAL_OWNER_ACTIVE and sb.TARGET_TRIAL_BUILD_ARMED)) and re.fullmatch(r"[a-f0-9]{40}",STOCK_ROUTE_PROOF_SOURCE) is not None
        and re.fullmatch(r"[1-9][0-9]{0,13}",STOCK_ROUTE_PROOF_RUN) is not None,"habitable_route_hold")
    need(LOCAL_ACTIVE and STOCK_LOCAL_ACTIVE,'stock_activation');sb.approved_export()
    joint.lineage(info)
    pin=verify_stock_roster(root,info)
    return ['-Dtlc.unified.player.stockRoutes=yes','-Dtlc.unified.player.stockRosterSha256='+pin,
        '-Dtlc.unified.player.stockRouteProofSource='+STOCK_ROUTE_PROOF_SOURCE,'-Dtlc.unified.player.stockRouteProofRun='+STOCK_ROUTE_PROOF_RUN]

def java_args(java,root,info,names,session):
    s.v4(session);schema,source,run,proof=joint.lineage(info)
    need(s.digest(root/'mods'/s.HOST)==info['host_sha256'],'host')
    return [str(java/'bin/java'),'-Djava.net.preferIPv4Stack=true','-Xms1G','-Xmx4G','-Dtlc.unified.player.armed=true',
      '-Dtlc.unified.player.world='+info['world'],'-Dtlc.unified.player.session='+session,'-Dtlc.unified.player.port='+str(LOCAL_PORT),
      '-Dtlc.unified.player.whitelist='+s.scoped_names(names),'-Dtlc.unified.player.hostSha256='+info['host_sha256'],
      '-Dtlc.unified.player.exportSchema='+schema,'-Dtlc.unified.player.exportSource='+source,'-Dtlc.unified.player.exportRun='+run,
      '-Dtlc.unified.player.exportProof='+proof,*stock_properties(root,info),'@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt','nogui']

def supervise_java(root,info,names,session,java,data,stop_event,control_fault):
    """Only owned JVM process. Reader retains bounded raw private log and sends
    fixed observations; console receives no arbitrary command passthrough."""
    verify_props(root);need(checked_json(root/'ops.json',16384)==[],'ops');reset_whitelist(root)
    logs=data/'native-logs';logs.mkdir(mode=0o700,exist_ok=True);need(logs.resolve()==logs,'logs')
    log=logs/(session+'.log');proto=Protocol(names,lambda n:verify_whitelist(root,n))
    env={'HOME':str(root/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'}
    observations=queue.Queue(maxsize=256);reader_fault=threading.Event()
    def reader(proc,out):
        total=0
        try:
            while True:
                row=proc.stdout.readline(LINE_CAP+1)
                if not row:break
                total+=len(row)
                if len(row)>LINE_CAP or total>RAW_CAP:reader_fault.set();break
                out.write(row)
                if any(marker in row for marker in (b'TLC_NATIVE_PLAYER_',s.STOP,s.SAVE,b'logged in with entity id',b'joined the game')):
                    try:observations.put(row,timeout=1)
                    except queue.Full:reader_fault.set();break
        except Exception:reader_fault.set()
    with log.open('xb') as out:
        proc=subprocess.Popen(java_args(java,root,info,names,session),cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,close_fds=True,start_new_session=True)
        worker=threading.Thread(target=reader,args=(proc,out),daemon=True);worker.start()
        boot=time.monotonic();wait_at=None;stop_at=None
        def send(commands):
            nonlocal stop_at
            for command in commands:
                if command=='stop' and stop_at is None:stop_at=time.monotonic()
                if proc.poll() is None:
                    try:proc.stdin.write((command+'\n').encode('ascii'));proc.stdin.flush()
                    except (BrokenPipeError,ValueError):proto.fault=True
        try:
            while proc.poll() is None or worker.is_alive() or not observations.empty():
                now=time.monotonic()
                if reader_fault.is_set() or control_fault.is_set() or (not proto.waited and now-boot>180) or (wait_at is not None and not proto.ready and now-wait_at>60):
                    proto.fault=True;stop_event.set()
                if stop_event.is_set():send(proto.stop())
                if stop_at is not None and now-stop_at>90 and proc.poll() is None:proto.fault=True;s.q.c.stop_group(proc)
                try:row=observations.get(timeout=.2)
                except queue.Empty:continue
                commands,events=proto.mark(row)
                if proto.waited and wait_at is None:wait_at=time.monotonic()
                if proto.fault:stop_event.set()
                send(commands)
                for event in events:print(event,flush=True)
        finally:
            if proc.poll() is None or s.q.c.group_exists(proc.pid):
                proto.fault=True;s.q.c.stop_group(proc)
            need(proc.poll() is not None and not s.q.c.group_exists(proc.pid),'process_stop')
            worker.join(timeout=3);need(not worker.is_alive(),'log_reader')
        if reader_fault.is_set():proto.fault=True
        out.flush();os.fsync(out.fileno())
    return proto,proc.returncode

def run_owner(data,archive,proof,client,host,build_receipt,installed,mods,entries,lib,java,session,names):
    """Called only by final reviewed owner entrypoint; no CLI/default activation."""
    need(LOCAL_ACTIVE and STOCK_LOCAL_ACTIVE and sb.STOCK_BUILD_ARMED and s.ARMED and os.environ.get('TLC_EULA')=='accepted','stock_activation')
    joint.proof_receipt(proof,sb.approved_export())
    os.umask(0o077);session=s.v4(session);names=names_input(','.join(names))
    need(data==Path('/data') and data.resolve()==data and data.is_dir() and data.stat().st_uid==10000 and os.getuid()==10000,'volume_scope')
    # An interrupted owner's marker is never overwritten or silently removed.
    lock=data/'.native-owner-session';exclusive(lock,(session+'\n').encode('ascii'))
    control_stop=threading.Event();control_fault=threading.Event();binding=None
    def control():
        while not control_stop.is_set():
            line=sys.stdin.buffer.readline(64)
            if line==STOP_TOKEN:control_stop.set();return
            # EOF/owner loss requests a stop, never forwards arbitrary text.
            if line:control_fault.set()
            control_stop.set();return
    def signal_stop(*_):control_stop.set()
    signal.signal(signal.SIGTERM,signal_stop);signal.signal(signal.SIGINT,signal_stop)
    threading.Thread(target=control,daemon=True).start()
    try:
        root,binding=prepare_volume(data,archive,proof,client,host,build_receipt,installed,mods,entries,lib,names)
        reports=data/'native-session-reports';reports.mkdir(mode=0o700,exist_ok=True);need(reports.resolve()==reports and stat.S_IMODE(reports.stat().st_mode)==0o700,'reports')
        proto,code=supervise_java(root,binding,names,session,java,data,control_stop,control_fault)
        # Exact JVM ownership ended, not merely a journal terminal. Only then finalize.
        try:validate_binding(root,binding,host,entries,lib,archive,proof);runtime_ok=True
        except Exception:runtime_ok=False;proto.fault=True
        dest,scope=finalizer.finalize(root/'native-reports',reports,session,binding['world'],s.PROFILE)
        need(dest==reports/('tlc-session-'+session+'.json'),'report_scope')
        clean=proto.clean(code) and runtime_ok
        print(f'TLC_LOCAL_OWNER_REPORT session={session} clean_stop={int(clean)}',flush=True)
        if clean:
            need(lock.read_text()==session+'\n','owner_lock');lock.unlink()
        return 0 if proto.success(code) else 2
    except Exception:
        # Keep the world, previous reports, and own lock on unexpected error.
        print('TLC_LOCAL_OWNER_REFUSED',flush=True);return 2

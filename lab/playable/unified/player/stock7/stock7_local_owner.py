"""Schema7 local owner candidate. Locked in repository, no launch at import.
Only a future reviewed package may arm the exact local entrypoint. World
ownership, archive/provenance, process and transport closure are independent.
"""
import base64,hashlib,json,os,queue,re,shutil,signal,stat,subprocess,sys,threading,time,uuid
from pathlib import Path
import owner_inputs as i
import owner_protocol as protocol
import transport_authority as transport
from stock7_lineage import v4
sys.path.insert(0,str(i.NATIVE.parent))
import finalize_session as finalizer
l=i.l
q=i.q
stage=i.stage
roster=i.roster

LOCAL_ACTIVE=False
HOST='tlc-unified-player-host.jar'
WORLD=q.WORLD
LOCAL_PORT=25565
RELAY_PORT=25566
STOP_TOKEN=b'TLC_OWNER_STOP\n'
RAW_CAP=64<<20
LINE_CAP=8192
VOLUME_NAMES={'play','.play-native-pending','native-owner.json','.native-owner-session','native-logs','native-session-reports'}
REQUIRED={'server-ip':'127.0.0.1','server-port':'25565','online-mode':'true','enforce-secure-profile':'true',
 'white-list':'true','enforce-whitelist':'true','gamemode':'adventure','force-gamemode':'true','max-players':'4',
 'enable-rcon':'false','enable-query':'false','enable-status':'false','enable-jmx-monitoring':'false',
 'level-name':WORLD,'level-seed':'5462026','generate-structures':'false','pvp':'false'}
class Refused(RuntimeError):pass

def need(ok):
    if not ok:raise Refused('stock7 owner refused')

def names_input(text):
    need(type(text) is str and 0<len(text)<=80)
    return protocol.names_input(tuple(x.strip() for x in text.split(',')))

def json_file(path,limit):
    return i.exact_json(i.checked(path,limit))

def mode_dir(path,private=True):
    i.directory(path);s=path.lstat();need(s.st_uid==os.getuid() and (not private or stat.S_IMODE(s.st_mode)==0o700))
    return path

def exact_private(path,limit):
    raw=i.checked(path,limit);s=path.lstat();need(s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==0o600)
    return raw

def props_file(path):
    raw=i.checked(path,32768).decode('ascii');result={}
    for line in raw.splitlines():
        if not line or line.startswith(('#','!')):continue
        # Java Properties treats whitespace, colon, backslash escapes and
        # continuations specially. Reject aliases before the JVM opens sockets.
        need(not line[0].isspace() and (len(line)-len(line.rstrip('\\')))%2==0)
        k,sep,v=line.partition('=');need(sep=='=' and (re.fullmatch('[a-z][a-z0-9-]*',k) is not None or k in ('query.port','rcon.port','rcon.password')) and k not in result);result[k]=v
    return result

def verify_props(play):
    actual=props_file(play/'server.properties')
    need(all(actual.get(k)==v for k,v in REQUIRED.items()))
    need(actual.get('rcon.password','')=='')
    return actual

def verify_whitelist(play,names):
    names=protocol.names_input(names);rows=json_file(play/'whitelist.json',16384);ops=json_file(play/'ops.json',16384)
    need(type(rows) is list and ops==[] and len(rows)==len(names))
    seen=set();ids=set()
    for r in rows:
        need(type(r) is dict and set(r)=={'uuid','name'} and type(r['name']) is str and re.fullmatch('[A-Za-z0-9_]{3,16}',r['name']) is not None)
        value=v4(r['uuid']);name=r['name'].lower();need(value not in ids and name not in seen);ids.add(value);seen.add(name)
    return seen=={n.lower() for n in names}

def reset_whitelist(play):
    # Only while the owner session lock is held and no owned JVM exists.
    dest=play/'whitelist.json';i.checked(dest,16384);need(json_file(play/'ops.json',16384)==[])
    pending=play/'.whitelist-local-pending';stage.exclusive(pending,b'[]\n');os.replace(pending,dest)

def roster_cart(raw):
    rows=[row for row in raw.splitlines() if row.startswith(b'.cart ')]
    need(len(rows)==1);encoded=rows[0].split(b' ',1)[1]
    decoded=base64.b64decode(encoded,validate=True)
    need(base64.b64encode(decoded)==encoded and decoded.endswith(b'\n'))
    return v4(decoded[:-1].decode('ascii'))

def approved_roster(release,world):
    return roster.from_approved_archive(release/'seed.tar.gz',release/'proof.json',release/'provenance.json',world)

def verify_world_pack(play):
    world=i.directory(play/WORLD);need((world/'level.dat').is_file() and (world/'level.dat').resolve()==world/'level.dat')
    pack=i.directory(world/'datapacks');need({p.name for p in pack.iterdir()}=={'tlc_unified_closed'})
    closed=i.directory(pack/'tlc_unified_closed');want=q.closed_pack.build(q.ROOT);got={}
    for base,dirs,files in os.walk(closed,followlinks=False):
        for name in dirs:i.directory(Path(base)/name)
        for name in files:
            p=Path(base)/name;key=p.relative_to(closed).as_posix();need(key in want)
            got[key]=i.checked(p,1<<20)
    need(got==want)

def verify_runtime(play,prepared,inputs):
    # All library/mod bytes immutable in the player owner; never scan played
    # world contents or regenerate its seed on resume.
    actual=inputs['common'].files(play)
    expect={n:spec['sha256'] for n,spec in inputs['manifest'].items() if n.startswith('libraries/')}
    expect.update({'mods/'+n:h for n,h in inputs['hashes'].items()})
    expect['mods/'+HOST]=stage.HOST_SHA
    need(set(actual)==set(expect) and all(q.sha(p)==expect[n] for n,p in actual.items()))
    verify_world_pack(play);verify_props(play)
    need(json_file(play/'ops.json',16384)==[] and i.checked(play/'eula.txt',4096)==b'eula=true\n')

def validate_binding(play,binding,prepared,release,inputs):
    mode_dir(play);mode_dir(play/'native-reports');mode_dir(play/'home')
    l.validate_binding(binding);need(binding['host_sha256']==stage.HOST_SHA)
    raw=approved_roster(release,binding['world'])
    need(hashlib.sha256(raw).hexdigest()==binding['stock_roster_sha256'])
    need(exact_private(play/'.tlc-stock-access-roster',2048)==raw)
    need(exact_private(play/'.tlc-native-player-seal',512)==l.seal_text(binding,roster_cart(raw)).encode('ascii'))
    verify_runtime(play,prepared,inputs)
    return binding

def prepare_volume(data,prepared,release,session):
    """Pure staging/resume logic under caller's existing exclusive session.
    The executable owner below fixes /data and uid10000; test-only helpers
    invoke this with a disposable private directory and never start Java.
    """
    mode_dir(data,False);v4(session)
    lock=data/'.native-owner-session';need(exact_private(lock,128)==(session+'\n').encode('ascii'))
    play=data/'play';pending=data/'.play-native-pending';receipt=data/'native-owner.json'
    names={p.name for p in data.iterdir()};need(names<=VOLUME_NAMES)
    inputs=i.verify_prepared(prepared,release)
    if play.exists() or receipt.exists() or pending.exists():
        need(play.is_dir() and receipt.is_file() and not pending.exists())
        binding=i.exact_json(exact_private(receipt,4096))
        need(i.canonical(binding)==exact_private(receipt,4096))
        return play,validate_binding(play,binding,prepared,release,inputs),inputs
    need(names=={'.native-owner-session'})
    pending.mkdir(mode=0o700);(pending/'native-reports').mkdir(mode=0o700);(pending/'home').mkdir(mode=0o700)
    world=str(uuid.uuid4());raw=approved_roster(release,world)
    imported=pending/'strict-import'
    roster.i.extract_seed(release/'seed.tar.gz',release/'proof.json',release/'provenance.json',imported)
    marks=q.receipts(imported);need(raw==roster.make(marks,world,l.ARCHIVE,l.PROOF,l.PROVENANCE,l.SOURCE))
    original=q.inventory(imported/WORLD)
    # Copy only to a brand-new pending world in the same owned volume.
    shutil.copytree(imported/WORLD,pending/WORLD);need(q.inventory(pending/WORLD)==original)
    inputs['common'].copy_runtime(pending,prepared/'runtime',inputs['manifest'])
    for n,h in inputs['hashes'].items():
        target=pending/'mods'/n
        if not target.exists():stage.exclusive(target,(prepared/'union'/n).read_bytes())
        need(q.sha(target)==h)
    stage.exclusive(pending/'mods'/HOST,inputs['host'].read_bytes());need(q.sha(pending/'mods'/HOST)==stage.HOST_SHA)
    info=l.make_binding(world,stage.HOST_SHA,hashlib.sha256(raw).hexdigest())
    props=stage.candidate_properties()
    for n,body in {'server.properties':''.join(f'{k}={v}\n' for k,v in props.items()).encode('ascii'),
            'ops.json':b'[]\n','whitelist.json':b'[]\n','eula.txt':b'eula=true\n',
            '.tlc-native-player-seal':l.seal_text(info,roster_cart(raw)).encode('ascii'),'.tlc-stock-access-roster':raw}.items():stage.exclusive(pending/n,body)
    need(q.inventory(imported/WORLD)==q.inventory(pending/WORLD)==original and q.receipts(imported)==marks)
    # Only strict synthetic import duplicate, never the player volume.
    shutil.rmtree(imported)
    validate_binding(pending,info,prepared,release,inputs)
    roster.i.publish(pending,play)
    stage.exclusive(receipt,i.canonical(info))
    return play,validate_binding(play,info,prepared,release,inputs),inputs

def java_args(java,play,binding,names,session):
    names=protocol.names_input(names);v4(session);l.validate_binding(binding)
    need(session!=binding['world'] and q.sha(play/'mods'/HOST)==binding['host_sha256']==stage.HOST_SHA)
    props={'armed':'true','world':binding['world'],'session':session,'port':str(LOCAL_PORT),
        'whitelist':','.join(names),'hostSha256':binding['host_sha256'],'stockRoutes':'yes',**l.properties(binding)}
    exe=java/'bin/java';need(java.resolve()==java and exe.is_file())
    return [str(exe),'-Djava.net.preferIPv4Stack=true','-Xms1G','-Xmx4G',
        *('-Dtlc.unified.player.'+k+'='+v for k,v in props.items()),'@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt','nogui']

def parse_tcp(raw,family):
    """Bounded Linux kernel table, no DNS/connection and no stored addresses."""
    need(type(raw) is bytes and 0<len(raw)<=1<<20)
    lines=raw.decode('ascii').splitlines();header=lines[0].split()
    need(family in (4,6) and len(header)>=4 and header[:3]==['sl','local_address','rem_address' if family==4 else 'remote_address'] and header[3]=='st')
    out=[]
    for line in lines[1:]:
        parts=line.split();need(len(parts)>=4 and re.fullmatch('[0-9]+:',parts[0]) is not None and re.fullmatch('[0-9A-F]{2}',parts[3]) is not None)
        pair=[]
        for value in parts[1:3]:
            address,sep,port=value.partition(':')
            need(sep==':' and re.fullmatch('[0-9A-F]{8}' if family==4 else '[0-9A-F]{32}',address) is not None and re.fullmatch('[0-9A-F]{4}',port) is not None)
            pair.append((address,int(port,16)))
        out.append((pair[0],pair[1],parts[3]))
    return out

def transport_closed(tcp,tcp6,java_present=True):
    """Independent kernel observation before a normal stop. One exact Java
    loopback listener must exist; no relay listener or active relay/Java TCP.
    TIME_WAIT and CLOSE are terminal, not active sockets. Unknown state on
    either port refuses. Does not claim future closure under external admin."""
    listeners=[]
    for family,raw in ((4,tcp),(6,tcp6)):
        for local,remote,state in parse_tcp(raw,family):
            touches=local[1] in (LOCAL_PORT,RELAY_PORT) or remote[1] in (LOCAL_PORT,RELAY_PORT)
            if not touches:continue
            if state=='0A' and local[1]==LOCAL_PORT:
                listeners.append((family,local,remote));continue
            if state not in ('06','07'):return False
    return listeners==([(4,('0100007F',LOCAL_PORT),('00000000',0))] if java_present else [])

def observe_transport_closed(java_present=True):
    try:
        raws=[]
        for name in ('/proc/net/tcp','/proc/net/tcp6'):
            with open(name,'rb') as f:raw=f.read((1<<20)+1)
            raws.append(raw)
        return transport_closed(*raws,java_present=java_present)
    except (OSError,ValueError,RuntimeError,UnicodeError):return False

def wait_transport_closed(limit=5):
    deadline=time.monotonic()+limit;previous=False
    while time.monotonic()<deadline:
        current=observe_transport_closed()
        if current and previous:return True
        previous=current;time.sleep(.1)
    return False

def group_exists(pid):
    try:os.killpg(pid,0);return True
    except ProcessLookupError:return False
    except PermissionError:return True

def stop_group(proc):
    for sig,wait in ((signal.SIGTERM,5),(signal.SIGKILL,3)):
        if not group_exists(proc.pid):break
        try:os.killpg(proc.pid,sig)
        except ProcessLookupError:break
        try:proc.wait(timeout=wait)
        except subprocess.TimeoutExpired:pass
    proc.wait(timeout=2)
    until=time.monotonic()+3
    while group_exists(proc.pid) and time.monotonic()<until:time.sleep(.05)
    need(not group_exists(proc.pid))

def supervise_java(play,binding,names,session,java,data,stop_event,control_fault):
    verify_props(play);need(json_file(play/'ops.json',16384)==[]);reset_whitelist(play)
    logs=data/'native-logs';logs.mkdir(mode=0o700,exist_ok=True);mode_dir(logs)
    path=logs/(session+'.log');proto=protocol.Protocol(names,lambda ns:verify_whitelist(play,ns))
    env={'HOME':str(play/'home'),'JAVA_HOME':str(java),'PATH':f'{java}/bin:/usr/bin:/bin','LANG':'C.UTF-8'}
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
                if protocol.observe(row):
                    try:observations.put(row,timeout=1)
                    except queue.Full:reader_fault.set();break
        except Exception:reader_fault.set()
    with path.open('xb') as out:
        proc=subprocess.Popen(java_args(java,play,binding,names,session),cwd=play,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env,close_fds=True,start_new_session=True)
        worker=threading.Thread(target=reader,args=(proc,out),daemon=True);worker.start()
        boot=time.monotonic();wait_at=None;stop_at=None;exit_at=None;authority=None
        def revoke_authority():
            nonlocal authority
            if authority is None:return
            try:
                path=data/transport.AUTHORITY
                need(exact_private(path,2048)==authority);path.unlink();authority=None
            except Exception:proto.fault=True
        def send(commands):
            nonlocal stop_at
            for command in commands:
                if command=='stop' and stop_at is None:revoke_authority();stop_at=time.monotonic()
                # Both whitelisting and stop commands come only from the fixed protocol.
                need(command=='stop' or command in {'whitelist add '+name for name in names})
                if proc.poll() is None:
                    try:proc.stdin.write((command+'\n').encode('ascii'));proc.stdin.flush()
                    except (BrokenPipeError,ValueError):proto.fault=True
        try:
            while proc.poll() is None or worker.is_alive() or not observations.empty():
                now=time.monotonic()
                # A child may retain stdout after Java exits. Never let a
                # dead process parent keep us waiting indefinitely for EOF.
                if proc.poll() is not None:
                    if exit_at is None:exit_at=now
                    if now-exit_at>5:
                        proto.fault=True
                        if group_exists(proc.pid):stop_group(proc)
                        break
                if reader_fault.is_set() or control_fault.is_set() or (not proto.waited and now-boot>180) or (wait_at is not None and not proto.ready and now-wait_at>60):
                    proto.fault=True;stop_event.set()
                if stop_event.is_set() and not proto.sent_stop:
                    revoke_authority()
                    # Only a requested normal stop with an actual kernel
                    # closure before stop can credit a clean outcome.
                    if not proto.fault and not control_fault.is_set() and proc.poll() is None and wait_transport_closed():
                        proto.observed_closed_transport()
                    else:proto.fault=True
                    send(proto.stop())
                if stop_at is not None and now-stop_at>90 and proc.poll() is None:proto.fault=True;stop_group(proc)
                try:row=observations.get(timeout=.2)
                except queue.Empty:continue
                commands,events=proto.mark(row)
                if proto.waited and wait_at is None:wait_at=time.monotonic()
                if proto.fault:stop_event.set()
                # READY is not published to Windows until a separate,
                # process-bound authority receipt exists for the exact relay.
                if any(event.startswith('TLC_LOCAL_OWNER_READY ') for event in events):
                    try:
                        need(authority is None and proc.poll() is None and verify_whitelist(play,names))
                        value=transport.record(binding,session,proc.pid,proto.ready)
                        payload=transport.canonical(value);stage.exclusive(data/transport.AUTHORITY,payload);authority=payload
                    except Exception:
                        proto.fault=True;stop_event.set();events=['TLC_LOCAL_OWNER_REFUSED'];commands=proto.stop()
                send(commands)
                for event in events:print(event,flush=True)
        finally:
            revoke_authority()
            if proc.poll() is None or group_exists(proc.pid):
                proto.fault=True;stop_group(proc)
            need(proc.poll() is not None and not group_exists(proc.pid))
            worker.join(timeout=3);need(not worker.is_alive())
        if reader_fault.is_set():proto.fault=True
        out.flush();os.fsync(out.fileno())
    return proto,proc.returncode

def run_owner(data,prepared,release,java,session,names):
    need(LOCAL_ACTIVE and os.environ.get('TLC_EULA')=='accepted')
    os.umask(0o077);v4(session);names=protocol.names_input(names)
    need(data==Path('/data') and mode_dir(data,False)==data and os.getuid()==10000)
    lock=data/'.native-owner-session';stage.exclusive(lock,(session+'\n').encode('ascii'))
    control_stop=threading.Event();control_fault=threading.Event();binding=None
    def control():
        line=sys.stdin.buffer.readline(64)
        if line!=STOP_TOKEN:control_fault.set()  # EOF or arbitrary input: emergency only.
        control_stop.set()
    def sigstop(*_):control_fault.set();control_stop.set()
    signal.signal(signal.SIGTERM,sigstop);signal.signal(signal.SIGINT,sigstop)
    threading.Thread(target=control,daemon=True).start()
    try:
        play,binding,inputs=prepare_volume(data,prepared,release,session)
        reports=data/'native-session-reports';reports.mkdir(mode=0o700,exist_ok=True);mode_dir(reports)
        proto,code=supervise_java(play,binding,names,session,java,data,control_stop,control_fault)
        try:
            validate_binding(play,binding,prepared,release,inputs)
            # Check no relay listener after actual process teardown as well.
            # Java listener is gone, so the pre-stop predicate is no longer applicable.
            runtime_ok=observe_transport_closed(java_present=False)
            if not runtime_ok:proto.fault=True
        except Exception:runtime_ok=False;proto.fault=True
        dest,scope=finalizer.finalize(play/'native-reports',reports,session,binding['world'],l.PROFILE)
        need(dest==reports/('tlc-session-'+session+'.json'))
        clean=proto.clean(code) and runtime_ok and not proto.fault
        print(f'TLC_LOCAL_OWNER_REPORT session={session} clean_stop={int(clean)}',flush=True)
        if clean:
            need(exact_private(lock,128)==(session+'\n').encode('ascii'));lock.unlink()
        return 0 if proto.success(code) and clean else 2
    except Exception:
        print('TLC_LOCAL_OWNER_REFUSED',flush=True);return 2

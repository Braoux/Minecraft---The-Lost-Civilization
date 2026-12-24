"""Private zero-actor secure WAITING probe, inside disposable mount/user/PID namespace.
No whitelist add, no relay, no READY, no log publication or player access.
"""
import hashlib,json,os,queue,re,signal,subprocess,sys,threading,time,uuid
from pathlib import Path
WAIT=b'TLC_NATIVE_PLAYER_WAITING'
BODY=b'TLC_STOCK7_READBACK_WAITING bodies=4 crew_airship_parked=1 players=0 ready=0'
TRIAL=b'TLC_GROUND_TRAIN_TRIAL_FIXTURES_WAITING stations=2 landings=6 mixins=3 players=0 ready=0'
PREFIXES=(b'TLC_NATIVE_PLAYER_',b'TLC_STOCK7_READBACK_WAITING',b'TLC_GROUND_TRAIN_TRIAL_FIXTURES_WAITING')
LOG_PREFIX=rb'\[[0-9]{2}:[0-9]{2}:[0-9]{2}\] \[Server thread/INFO\] \[minecraft/MinecraftServer\]: '
STOP_LINE=re.compile(LOG_PREFIX+rb'Stopping server')
SAVE_LINE=re.compile(LOG_PREFIX+rb'ThreadedAnvilChunkStorage: All dimensions are saved')
HOST='5328abddbd38714f805220d930e32ac281a7aed8b1ef8a5ed6c87121d23920d6'
ARCHIVE='1a4441b829f01c83ad462e28cee79f9c6c099c469135987da11a692d2f33fadc'
PROOF='225ed7643c817be477456ef92ea7fa57cd4988db61ddccccf6f852789b9f59d7'
PROVENANCE='bcebb34536b87d88159e11a99dd051baf35d4f32086453711a2cfae7a3317790'
SOURCE='334fc3523895b5a06ed5251ef7981da45bcd74f9'
PROFILE='f8f32961ace5525997aa931095831e7581b008888a5b0506b0ebd58de51df7cd'
JAVA='/usr/lib/jvm/java-21-openjdk-amd64/bin/java'
CAP=64<<20
LINE=8192

def need(ok):
    if not ok:raise ValueError('waiting probe refused')

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def isolated_namespace():
    interfaces={line.split(':',1)[0].strip() for line in Path('/proc/net/dev').read_text().splitlines()[2:]}
    need(interfaces=={'lo'})
    for line in Path('/proc/net/route').read_text().splitlines()[1:]:
        fields=line.split();need(fields[0]=='lo' and fields[1]!='00000000')
    for line in Path('/proc/net/ipv6_route').read_text().splitlines():need(line.split()[-1]=='lo')

def validate(args):
    isolated_namespace();play=Path('/data/play');need(os.getuid()==10000 and Path.cwd()==play and play.resolve()==play)
    need(args[:4]==[JAVA,'-Djava.net.preferIPv4Stack=true','-Xms1G','-Xmx4G'])
    need(args[-2:]==['@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt','nogui'])
    binding=json.loads((play.parent/'native-owner.json').read_bytes());need(binding['schema']==2 and binding['profile_sha256']==PROFILE and binding['host_sha256']==HOST)
    need(binding['export_schema']==7 and binding['export_commit']==SOURCE and binding['export_archive_sha256']==ARCHIVE and binding['export_proof_sha256']==PROOF and binding['export_provenance_sha256']==PROVENANCE)
    world=binding['world'];need(str(uuid.UUID(world))==world and uuid.UUID(world).version==4)
    marker=(play.parent/'.native-owner-session').read_text();session=marker.strip();need(str(uuid.UUID(session))==session and uuid.UUID(session).version==4 and session!=world and marker==session+'\n')
    roster=binding['stock_roster_sha256'];need(re.fullmatch('[a-f0-9]{64}',roster) is not None and sha(play/'.tlc-stock-access-roster')==roster)
    expected={'armed':'true','world':world,'session':session,'port':'25565','whitelist':'TLCProbe7','hostSha256':HOST,'stockRoutes':'yes',
        'exportSchema':'7','exportSource':SOURCE,'exportArchive':ARCHIVE,'exportProof':PROOF,'exportProvenance':PROVENANCE,'stockRosterSha256':roster,
        'stockRouteProofSource':SOURCE,'stockRouteProofArchive':ARCHIVE,'stockRouteProofProvenance':PROVENANCE}
    actual={}
    for arg in args[4:-2]:
        need(arg.startswith('-Dtlc.unified.player.'))
        name,eq,value=arg[len('-Dtlc.unified.player.'):].partition('=');need(eq=='=' and name not in actual);actual[name]=value
    need(actual==expected and sha(play/'mods/tlc-unified-player-host.jar')==HOST)
    need((play/'whitelist.json').read_bytes()==(play/'ops.json').read_bytes()==b'[]\n')
    properties=dict(line.split('=',1) for line in (play/'server.properties').read_text().splitlines() if line and not line.startswith(('#','!')))
    for name,value in {'server-ip':'127.0.0.1','server-port':'25565','online-mode':'true','enforce-secure-profile':'true','white-list':'true','enforce-whitelist':'true','enable-rcon':'false','enable-query':'false','enable-status':'false','enable-jmx-monitoring':'false'}.items():need(properties[name]==value)

def sockets(pid):
    result=set()
    for fd in (Path('/proc')/str(pid)/'fd').iterdir():
        try:link=os.readlink(fd)
        except FileNotFoundError:continue
        m=re.fullmatch(r'socket:\[([0-9]+)\]',link)
        if m:result.add(m[1])
    return result

def listeners():
    result=[]
    for family,name in ((4,'/proc/net/tcp'),(6,'/proc/net/tcp6')):
        with open(name,'rb') as f:raw=f.read((1<<20)+1)
        need(len(raw)<=1<<20)
        for line in raw.decode('ascii').splitlines()[1:]:
            p=line.split();need(len(p)>=10)
            if p[3]!='0A':continue
            local=p[1].split(':');need(len(local)==2)
            result.append((family,local[0],int(local[1],16),p[9]))
    return result

def check_listeners(pid):
    owned=sockets(pid);all_listeners=listeners()
    isolated_namespace();ours=[(family,addr,port) for family,addr,port,inode in all_listeners if inode in owned]
    need(all(x==(4,'0100007F',25565) for x in ours) and len(ours)<=1)
    target=[n for n in all_listeners if n[2] in (25565,25566)]
    need(len(target)==len(ours) and all(n[3] in owned for n in target))
    return bool(ours)

def main(args):
    validate(args);need(not any(n[2] in (25565,25566) for n in listeners()))
    result=queue.Queue(maxsize=256);fault=threading.Event()
    def read(proc,log):
        total=0
        try:
            while True:
                line=proc.stdout.readline(LINE+1)
                if not line:break
                total+=len(line)
                if len(line)>LINE or total>CAP:fault.set();break
                log.write(line)
                if any(m in line for m in (*PREFIXES,b'Stopping server',b'All dimensions are saved',b'joined the game',b'logged in with entity id')):result.put(line,timeout=1)
        except Exception:fault.set()
    with Path('/data/waiting-probe-private.log').open('xb') as log:
        proc=subprocess.Popen(args,cwd='/data/play',stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,close_fds=True,start_new_session=True,
            env={'HOME':'/data/play/home','PATH':'/usr/bin:/bin','JAVA_HOME':'/usr/lib/jvm/java-21-openjdk-amd64','LANG':'C.UTF-8'})
        reader=threading.Thread(target=read,args=(proc,log),daemon=True);reader.start()
        passed=False;sent=False;stopping=False;saved=False;seen=False;markers=[];deadline=time.monotonic()+210;stop_deadline=None;exit_at=None
        def stop():
            nonlocal sent,stop_deadline
            if sent:return
            sent=True;stop_deadline=time.monotonic()+90
            if proc.poll() is None:
                try:proc.stdin.write(b'stop\n');proc.stdin.flush()
                except (OSError,ValueError):fault.set()
        try:
            while proc.poll() is None or reader.is_alive() or not result.empty():
                if proc.poll() is None:
                    try:seen=check_listeners(proc.pid) or seen
                    except (FileNotFoundError,ProcessLookupError):
                        if proc.poll() is None:fault.set()
                    except Exception:fault.set()
                now=time.monotonic()
                if proc.poll() is not None:
                    if exit_at is None:exit_at=now
                    if now-exit_at>5:
                        fault.set()
                        try:os.killpg(proc.pid,signal.SIGKILL)
                        except ProcessLookupError:pass
                        break
                if now>deadline or fault.is_set():stop()
                if stop_deadline is not None and now>stop_deadline and proc.poll() is None:
                    fault.set();os.killpg(proc.pid,signal.SIGTERM)
                    try:proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=3)
                try:line=result.get(timeout=.1).rstrip(b'\r\n')
                except queue.Empty:continue
                if b'joined the game' in line or b'logged in with entity id' in line:fault.set()
                if any(p in line for p in PREFIXES):
                    wanted=[WAIT,BODY,TRIAL]
                    if len(markers)<len(wanted) and line==wanted[len(markers)] and not sent and not fault.is_set():
                        markers.append(line);print(line.decode('ascii'),flush=True)
                        if markers==wanted:
                            need(seen and check_listeners(proc.pid) and (Path('/data/play')/'whitelist.json').read_bytes()==b'[]\n')
                            passed=True;stop()
                    else:fault.set();stop()
                if STOP_LINE.fullmatch(line):
                    if not sent or stopping:fault.set()
                    stopping=True
                if SAVE_LINE.fullmatch(line) and stopping:
                    if saved:fault.set()
                    saved=True
        finally:
            if proc.poll() is None:
                fault.set();os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=3)
            reader.join(timeout=3);need(not reader.is_alive())
            log.flush();os.fsync(log.fileno())
        need(proc.returncode==0 and not fault.is_set() and passed and sent and stopping and saved and markers==[WAIT,BODY,TRIAL])
        isolated_namespace();need(not any(n[2] in (25565,25566) for n in listeners()))
        need(json.loads((Path('/data/play')/'whitelist.json').read_bytes())==json.loads((Path('/data/play')/'ops.json').read_bytes())==[])
        print('TLC_STOCK7_SECURE_WAITING_PASS body=4 hooks=3 target_stocks=2 players=0 ready=0 loopback=1 clean_stop=1 release=0',flush=True)
if __name__=='__main__':
    try:main(sys.argv[1:])
    except Exception:print('TLC_STOCK7_SECURE_WAITING_REFUSED',flush=True);raise SystemExit(2)

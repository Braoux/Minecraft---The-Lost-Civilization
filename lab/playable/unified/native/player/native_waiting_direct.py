"""LOCKED direct hosted Linux native WAITING witness. No Docker or player.
Only exact reviewed sole-child wrapper may create an active private copy."""
import datetime as dt
import hashlib,io,json,os,re,resource,shutil,signal,stat,subprocess,sys,tarfile,time,uuid
from pathlib import Path
ACTIVATION=False
EGRESS_REVIEWED=False
BRANCH='refs/heads/ci/546-unified-eleven-direct-waiting-artifact-once-20261224'
WORKFLOW='.github/workflows/unified546-eleven-direct-waiting-artifact-once.yml'
EXPORT={'schema':2,'stations':11,'source_commit':'39486b5b430f4d4c7040d765a7ebbf06e33bbbc6','source_run':'51585870517',
 'proof_sha256':'fec66ca3fe6e191ee49f213d75000f3a641cc55c718c63d16b73757c11af2874'}
ARCHIVE_SHA='a7a662f892f9d5c3ebf20e90b12e9d07afbbdeba0207efd7fd6226a1fb9663a8'
PROFILE='f8f32961ace5525997aa931095831e7581b008888a5b0506b0ebd58de51df7cd'
SMOKE_PIN='6f1bc1738ee0ad1d7f2412717ad22d6b2836cda085bb2c239048761af452cbfb'
SYNTHETIC='TLC_Fixture_000'
PORT=25565
DATA=Path('/data')
WORLD='tlc-unified-core'
ENV={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'}
NS=r'''set -euo pipefail
umask 077
# Mount/PID namespace only. Ordinary dedicated hosted runner NAT egress is
# deliberately retained for authentic public secure-profile keys.
test "$(id -u)" -eq 0
test "$3" = /data/play
test "$5" = /home/runner
mount --make-rprivate /
mount --bind /data /data
mount -o remount,bind,ro /
mount --bind "$4" "$4"
mount -o remount,bind,ro "$4"
mount -t tmpfs -o size=16m,mode=0700,uid="$1",gid="$2",nosuid,nodev,noexec tmpfs "$5"
mount -t tmpfs -o size=128m,mode=1777,nosuid,nodev tmpfs /tmp
mount -t tmpfs -o size=64m,mode=1777,nosuid,nodev tmpfs /dev/shm
findmnt -no OPTIONS -T / | grep -Eq '(^|,)ro(,|$)'
findmnt -no OPTIONS -T /data | grep -Eq '(^|,)rw(,|$)'
findmnt -no OPTIONS -T "$4" | grep -Eq '(^|,)ro(,|$)'
for p in "$5" /tmp /dev/shm; do test "$(findmnt -no FSTYPE -T "$p")" = tmpfs; done
test -z "$(ls -A "$5")"
cd "$3"
echo TLC_DIRECT_WAITING_NAMESPACE_PRIVATE host_egress=reviewed
shift 5
exec setpriv --reuid "$TLC_RUN_UID" --regid "$TLC_RUN_GID" --clear-groups --no-new-privs   --inh-caps=-all --ambient-caps=-all --bounding-set=-all   env -i HOME=/data/play/home JAVA_HOME="$TLC_JAVA" PATH="$TLC_JAVA/bin:/usr/bin:/bin" LANG=C.UTF-8   "$@"
'''
class Refused(ValueError):pass
def need(test,gate):
    if not test:raise Refused(gate)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def digest(path):
    need(path.is_absolute() and path.resolve()==path and path.is_file() and path.stat().st_nlink==1,'input_scope')
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def command(args,*,cwd=None,cap=1<<20,timeout=30):
    try:out=subprocess.check_output(args,cwd=cwd,stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=ENV,timeout=timeout)
    except (subprocess.SubprocessError,OSError):raise Refused('command_refused') from None
    need(len(out)<=cap,'command_bound');return out
def git(repo,*args):return command(['git',*args],cwd=repo).decode('utf8','strict').strip()
def exclusive(path,raw):
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(raw)
def exists(p):return os.path.lexists(p)
def identity(path):
    st=path.lstat();need(stat.S_ISDIR(st.st_mode) and path.resolve()==path,'directory_scope')
    return (st.st_dev,st.st_ino)
def gate(repo,lab):
    need(ACTIVATION and EGRESS_REVIEWED,'activation')
    e=os.environ
    fixed={'GITHUB_ACTIONS':'true','GITHUB_EVENT_NAME':'push','GITHUB_REPOSITORY':'Braoux/Minecraft---The-Lost-Civilization',
      'GITHUB_REPOSITORY_OWNER':'Braoux','GITHUB_ACTOR':'Braoux','GITHUB_TRIGGERING_ACTOR':'Braoux',
      'GITHUB_REF':BRANCH,'GITHUB_RUN_ATTEMPT':'1','RUNNER_ENVIRONMENT':'github-hosted','RUNNER_OS':'Linux'}
    need(os.getuid()!=0 and os.uname().machine=='x86_64' and all(e.get(k)==v for k,v in fixed.items())
      and not any(e.get(k) for k in ('GITHUB_TOKEN','GH_TOKEN','TLC_ACTIONS_READ_TOKEN')),'owned_runner')
    head=e.get('GITHUB_SHA','');pin=e.get('PIN','')
    need(re.fullmatch(r'[a-f0-9]{40}',head) and re.fullmatch(r'[a-f0-9]{40}',pin) and head!=pin,'source_pin')
    need(repo.is_absolute() and repo.resolve()==repo and Path(e['GITHUB_WORKSPACE']).resolve()==repo and git(repo,'rev-parse','HEAD')==head
      and git(repo,'rev-list','--parents','-n1','HEAD')==head+' '+pin and git(repo,'diff-tree','--no-commit-id','--name-status','--no-renames','-r','HEAD')=='A\t'+WORKFLOW
      and not git(repo,'status','--porcelain'),'sole_child')
    deadline=dt.datetime.fromisoformat(e['DEADLINE_UTC']);now=dt.datetime.now(dt.timezone.utc)
    need(deadline.utcoffset()==dt.timedelta(0) and dt.timedelta(0)<deadline-now<=dt.timedelta(hours=1),'deadline')
    temp=Path(e['RUNNER_TEMP']).resolve()
    need(lab.is_absolute() and lab.resolve()==lab and lab.parent==temp and lab.name.startswith('tlc-native-direct.')
      and lab.stat().st_uid==os.getuid() and stat.S_IMODE(lab.stat().st_mode)==0o700
      and {p.name for p in lab.iterdir()}=={'artifact','active-orchestrator.py'},'lab_scope')
    # Never use, inspect children of, or replace a pre-existing /data.
    need(not exists(DATA),'data_preexisting')
    need(Path(e.get('HOME',''))==Path('/home/runner') and Path('/home/runner').resolve()==Path('/home/runner'),'host_home')
def source_copy(repo,dest):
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
    need(raw.count(old)==1,'source_lock');return raw.replace(old,new)
def activate_private(source):
    p=source/'lab/playable/unified/native/player';smoke=p/'smoke_build.py'
    need(digest(smoke)==SMOKE_PIN,'source_pin');a=smoke.read_bytes()
    a=patch_once(a,b'ARMED=False',b'ARMED=True')
    a=patch_once(a,b'APPROVED_EXPORT=None',('APPROVED_EXPORT='+repr(EXPORT)).encode('ascii'))
    # Port is a supported native host runtime input, not a Java source change.
    a=patch_once(a,b'PORT=25586',b'PORT=25565')
    need(a.count(b'APPROVED_IMAGE=None')==1,'docker_lock')
    smoke.write_bytes(a);return p
def java_toolchain():
    java=Path(os.environ['JAVA_HOME_21_X64']).resolve()
    need(java.is_absolute() and java.resolve()==java and java.is_relative_to(Path('/opt/hostedtoolcache'))
      and (java/'bin/java').is_file() and (java/'bin/javac').is_file(),'jdk_scope')
    def version(exe):
        try:return subprocess.check_output([str(java/'bin'/exe),'-version'],stdin=subprocess.DEVNULL,stderr=subprocess.STDOUT,env=ENV,timeout=30).decode('ascii','strict')
        except (OSError,ValueError,subprocess.SubprocessError):raise Refused('jdk_version') from None
    javac=re.fullmatch(r'javac (21(?:\.\d+){1,3})\s*',version('javac'))
    jvm=re.search(r'(?m)^openjdk version "(21(?:\.\d+){1,3})"(?:[ \t].*)?$',version('java'))
    need(javac is not None and jvm is not None and javac[1]==jvm[1],'jdk_version')
    print('TLC_NATIVE_PLAYER_DIRECT_JAVA version='+jvm[1]+' docker_equivalent=0',flush=True)
    return java
class OwnedData:
    """Atomic /data allocation on reviewed fresh hosted runner only.
    No pre-existing path use, no privileged recursive removal."""
    def __init__(self):
        self.root=DATA;self.play=DATA/'play';self.root_id=None;self.play_id=None;self.marker=None;self.runtime_stopped=True
        self.nonce=uuid.uuid4().hex;self.marker_raw=('TLC_DIRECT_WAITING '+self.nonce+'\n').encode('ascii')
    def create(self):
        need(self.root==Path('/data') and not exists(self.root),'data_preexisting')
        command(['sudo','-n','mkdir','-m','0700',str(self.root)])
        self.root_id=identity(self.root)
        st=self.root.lstat();need(st.st_uid==0 and stat.S_IMODE(st.st_mode)==0o700,'data_create')
        command(['sudo','-n','chown',f'{os.getuid()}:{os.getgid()}',str(self.root)])
        self.check_root();need(not list(self.root.iterdir()),'data_create')
        self.marker=self.root/('.tlc-owner-'+self.nonce);exclusive(self.marker,self.marker_raw)
    def check_root(self):
        need(self.root_id is not None and identity(self.root)==self.root_id,'data_identity')
        st=self.root.lstat();need(st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o700,'data_permissions')
    def check_marker(self):
        self.check_root();need(self.marker is not None and self.marker.resolve()==self.marker,'data_marker')
        st=self.marker.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==os.getuid() and st.st_size==len(self.marker_raw) and self.marker.read_bytes()==self.marker_raw,'data_marker')
    def bind_play(self):
        self.check_marker();need(self.play.resolve()==self.play,'play_scope')
        self.play_id=identity(self.play);st=self.play.lstat()
        need(st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o700,'play_scope')
    def cleanup(self):
        if self.root_id is None:return
        # If privileged mkdir succeeded but setup failed before marker, only
        # remove the same exact empty inode; never sudo rm or traverse it.
        need(identity(self.root)==self.root_id,'data_identity')
        if self.marker is None:
            # rmdir itself atomically refuses a nonempty directory, even if
            # the failed chown left mode 0700 owned by root.
            command(['sudo','-n','rmdir',str(self.root)])
        else:
            self.check_marker();want={self.marker.name}
            if exists(self.play):
                need(self.runtime_stopped,'cleanup_live_process')
                if self.play_id is None:self.bind_play()
                need(identity(self.play)==self.play_id and shutil.rmtree.avoids_symlink_attacks,'play_scope');want.add('play')
            need({p.name for p in self.root.iterdir()}==want,'data_cleanup')
            if exists(self.play):shutil.rmtree(self.play)
            self.check_marker();need({p.name for p in self.root.iterdir()}=={self.marker.name},'data_cleanup')
            self.marker.unlink();self.root.rmdir()
        need(not exists(self.root),'data_cleanup')
def properties(raw):
    out={}
    for line in raw.decode('ascii').splitlines():
        if not line or line.startswith('#'):continue
        k,sep,v=line.partition('=');need(sep=='=' and k not in out,'properties');out[k]=v
    required={'level-name':WORLD,'server-ip':'127.0.0.1','server-port':str(PORT),'enable-status':'false',
      'enable-query':'false','enable-rcon':'false','enable-jmx-monitoring':'false','online-mode':'true',
      'enforce-secure-profile':'true','white-list':'true','enforce-whitelist':'true','force-gamemode':'true','gamemode':'adventure','max-players':'4'}
    need(all(out.get(k)==v for k,v in required.items()),'properties');return out
def listener_pid(raw):
    """Only exact kernel loopback listener with a single Java PID is valid."""
    if raw==b'':return None
    text=raw.decode('ascii','strict')
    lines=text.splitlines()
    need(len(lines)==1,'listener_scope')
    match=re.fullmatch(r'LISTEN\s+\d+\s+\d+\s+127\.0\.0\.1:25565\s+(?:0\.0\.0\.0:\*|\*:\*)\s+users:\(\("java",pid=([1-9][0-9]*),fd=[0-9]+\)\)\s*',lines[0])
    need(match is not None,'listener_scope');return int(match[1])
def sockets():
    return command(['sudo','-n','ss','-H','-ltnp','sport = :25565'],cap=16384)
def status(raw):
    rows={}
    for line in raw.splitlines():
        k,sep,v=line.partition(':')
        if sep and k in ('Uid','PPid','NSpid','NoNewPrivs','CapEff','CapBnd'):rows[k]=v.split()
    need(set(rows)=={'Uid','PPid','NSpid','NoNewPrivs','CapEff','CapBnd'},'process_scope');return rows
def process_witness(pid,supervisor,argv,java):
    # First prove ancestry from the exact process-group supervisor before any
    # process-specific argv/environment read. Root read-only probes may be
    # required after setpriv changes dumpability; never emit their raw bytes.
    ancestor=pid;owned=False
    for _ in range(16):
        if ancestor==supervisor:owned=True;break
        text=(Path('/proc')/str(ancestor)/'status').read_text('ascii')
        parent=status(text)['PPid'];need(len(parent)==1 and parent[0].isdigit(),'process_scope')
        ancestor=int(parent[0]);need(ancestor>1,'process_ancestry')
    need(owned,'process_ancestry')
    p=Path('/proc')/str(pid);raw=(p/'status').read_text('ascii')
    need(len(raw)<=32<<10,'process_scope');st=status(raw)
    need(st['Uid']==[str(os.getuid())]*4 and st['NoNewPrivs']==['1'] and st['CapEff']==st['CapBnd']==['0000000000000000']
         and len(st['NSpid'])>=2 and st['NSpid'][-1]=='1','process_scope')
    def readlink(path):return command(['sudo','-n','readlink',str(path)],cap=4096).decode('ascii','strict').strip()
    need(Path(readlink(p/'exe')).resolve()==(java/'bin/java').resolve(),'process_scope')
    need(command(['sudo','-n','cat',str(p/'cmdline')],cap=16384)==b'\0'.join(x.encode() for x in argv)+b'\0','process_scope')
    env=command(['sudo','-n','cat',str(p/'environ')],cap=4096)
    expected={b'HOME=/data/play/home',('JAVA_HOME='+str(java)).encode(),('PATH='+str(java)+'/bin:/usr/bin:/bin').encode(),b'LANG=C.UTF-8'}
    rows=env.rstrip(b'\0').split(b'\0');need(len(rows)==len(expected) and set(rows)==expected,'process_environment')
    need(readlink(p/'ns/pid')!=str(Path('/proc/self/ns/pid').readlink()) and readlink(p/'ns/mnt')!=str(Path('/proc/self/ns/mnt').readlink())
       and readlink(p/'ns/net')==str(Path('/proc/self/ns/net').readlink()),'process_namespace')
    ident=re.compile(rb'\bpid='+str(pid).encode()+rb'(?=[,\)])')
    tcp=command(['sudo','-n','ss','-H','-ltnp'],cap=1<<20)
    udp=command(['sudo','-n','ss','-H','-lunp'],cap=1<<20)
    owned_tcp=b'\n'.join(line for line in tcp.splitlines() if ident.search(line))
    need(listener_pid(owned_tcp)==pid and not ident.search(udp),'extra_listener')

def java_args(s,java,info):
    schema,source,run,proof=s.lineage(info)
    need(info['names']==SYNTHETIC and schema=='2' and source==EXPORT['source_commit'] and run==EXPORT['source_run']
         and proof==EXPORT['proof_sha256'] and re.fullmatch(r'[a-f0-9]{64}',info['host_sha256']),'launch_scope')
    return [str(java/'bin/java'),'-Xms1G','-Xmx4G','-Dtlc.unified.player.armed=true',
      '-Dtlc.unified.player.world='+s.v4(info['world']),'-Dtlc.unified.player.session='+s.v4(info['session']),
      '-Dtlc.unified.player.port='+str(PORT),'-Dtlc.unified.player.whitelist='+SYNTHETIC,
      '-Dtlc.unified.player.hostSha256='+info['host_sha256'],'-Dtlc.unified.player.exportSchema='+schema,
      '-Dtlc.unified.player.exportSource='+source,'-Dtlc.unified.player.exportRun='+run,'-Dtlc.unified.player.exportProof='+proof,
      '@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt','nogui']
def terminate_owned(proc):
    # The group was exclusively created with start_new_session; never kill by
    # name or broad PID search. unshare --kill-child kills namespace PID1.
    try:
        if proc.poll() is None:proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        command(['sudo','-n','kill','-KILL','--','-'+str(proc.pid)])
        proc.wait(timeout=15)
    try:os.killpg(proc.pid,0)
    except ProcessLookupError:return
    except PermissionError:pass
    command(['sudo','-n','kill','-KILL','--','-'+str(proc.pid)])
    for _ in range(30):
        try:os.killpg(proc.pid,0)
        except ProcessLookupError:return
        except PermissionError:pass
        time.sleep(.1)
    raise Refused('group_cleanup')
def zero_actor(s,root):
    for name in ('ops.json','whitelist.json'):
        p=root/name;st=p.lstat()
        need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=4096,'zero_actor')
        need(s.exact_json(p.read_bytes())==[],'zero_actor')
    report=root/'native-reports';identity(report);need(not list(report.iterdir()),'zero_actor')
def run_waiting(s,root,info,host,entries,lib,java,lab,owned):
    need(root==DATA/'play' and root.resolve()==root and not sockets(),'listener_preexisting')
    properties((root/'server.properties').read_bytes());zero_actor(s,root)
    args=java_args(s,java,info)
    # Pass no process/runner token or real account data. Exact namespace script
    # uses positional arguments and a private root only.
    uid=str(os.getuid());gid=str(os.getgid())
    # sudo resets its environment; positional shell args supply fixed UID/JDK.
    script=NS.replace('shift 5\n','TLC_RUN_UID="$1"; TLC_RUN_GID="$2"; TLC_JAVA="$4"\nshift 5\n')
    cmd=['sudo','-n','unshare','--mount','--pid','--fork','--kill-child','--mount-proc','/bin/bash','-c',script,
       'tlc-direct-waiting',uid,gid,str(root),str(java),'/home/runner',*args]
    log=lab/'direct-private.log';began=time.monotonic();sent=False;listener=None
    def caps():
        resource.setrlimit(resource.RLIMIT_FSIZE,(64<<20,64<<20));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with log.open('xb') as out:
        proc=subprocess.Popen(cmd,cwd=root,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,
          env=ENV,close_fds=True,start_new_session=True,preexec_fn=caps)
        owned.runtime_stopped=False
        try:
            while proc.poll() is None:
                need(time.monotonic()-began<180 and log.stat().st_size<=s.CAP,'waiting_budget')
                s.q.c.live_world_budget(root/WORLD)
                with log.open('rb') as inp:raw=inp.read(s.CAP+1)
                marks=s.native_marks(raw,partial=True);need(marks is not None,'native_refusal')
                if marks==[s.WAITING] and not sent:
                    need(b'TLC_DIRECT_WAITING_NAMESPACE_PRIVATE host_egress=reviewed' in raw,'namespace')
                    listener=listener_pid(sockets());need(listener is not None,'listener_missing')
                    process_witness(listener,proc.pid,args,java);zero_actor(s,root)
                    print('TLC_NATIVE_PLAYER_DIRECT_LISTENER loopback=1 port=25565 owned_jvm=1',flush=True)
                    proc.stdin.write(b'stop\n');proc.stdin.flush();sent=True
                time.sleep(.5)
        finally:
            terminate_owned(proc)
            owned.runtime_stopped=True
    with log.open('rb') as inp:raw=inp.read(s.CAP+1)
    need(b'TLC_DIRECT_WAITING_NAMESPACE_PRIVATE host_egress=reviewed' in raw,'namespace_setup')
    need(s.waiting_pass(raw,proc.returncode,sent) and listener is not None,'waiting_stop')
    need(not sockets() and not Path('/proc',str(listener)).exists(),'listener_cleanup')
    zero_actor(s,root);s.q.inventory(root);s.q.check_runtime(root,host,lib,entries,'union')

def run(repo,lab):
    gate(repo,lab)
    artifact=lab/'artifact';archive=artifact/'seed.tar.gz';proof_path=artifact/'proof.json'
    need(artifact.resolve()==artifact and {p.name for p in artifact.iterdir()}=={'seed.tar.gz','proof.json'}
      and digest(archive)==ARCHIVE_SHA and digest(proof_path)==EXPORT['proof_sha256'],'artifact_pin')
    java=java_toolchain();need(not sockets(),'listener_preexisting')
    private=lab/'private-source';source_copy(repo,private);p=activate_private(private)
    sys.path.insert(0,str(p));sys.path.insert(0,str(p.parent.parent/'client'))
    import smoke_build as s
    import client_candidate as client
    need(Path(s.__file__).resolve().parent==p and s.ARMED and s.APPROVED_EXPORT==EXPORT and s.APPROVED_IMAGE is None and s.PORT==PORT,'private_activation')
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
    owned=OwnedData()
    try:
        owned.create()
        info=s.prepare_waiting(owned.play,archive,proof,mrpack,host,build,installed,mods,entries,lib,(SYNTHETIC,))
        owned.bind_play()
        need(info['names']==SYNTHETIC and info['export_commit']==EXPORT['source_commit'] and info['export_proof_sha256']==EXPORT['proof_sha256'],'waiting_fixture')
        run_waiting(s,owned.play,info,host,entries,lib,java,lab,owned)
        need(digest(archive)==ARCHIVE_SHA and digest(proof_path)==EXPORT['proof_sha256'],'artifact_changed')
    finally:owned.cleanup()
    print('TLC_NATIVE_PLAYER_DIRECT_WAITING_PASS stations_stocked=11 waiting=1 clean_stop=1 data_removed=1 players=0 ready=0 journal=0 release=0 docker_equivalent=0 egress_destination_filter=0',flush=True)
if __name__=='__main__':
    try:need(len(sys.argv)==3,'arguments');run(Path(sys.argv[1]),Path(sys.argv[2]))
    except Exception as exc:
        gate=str(exc) if isinstance(exc,Refused) or exc.__class__.__module__=='smoke_build' else ''
        print('TLC_NATIVE_PLAYER_DIRECT_WAITING_REFUSED gate='+ (gate if re.fullmatch(r'[a-z_]{1,48}',gate) else 'unknown'),file=sys.stderr,flush=True)
        raise SystemExit(2)

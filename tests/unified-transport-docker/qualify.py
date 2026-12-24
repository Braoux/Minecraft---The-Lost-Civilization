#!/usr/bin/env python3
"""One-shot GitHub-hosted Linux synthetic Docker proof, never Minecraft."""
import hashlib
from datetime import datetime,timezone,timedelta
import ipaddress
import json
import os
from pathlib import Path
import re
import select
import selectors
import socket
import stat
import subprocess
import sys
import tempfile
import time
import uuid

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RELAY=ROOT/'lab/playable/unified/native/player/transport/relay.py'
RELAY_SHA='97482b04da29aa5a12e95d3442d32dfef851f950c6081943911c4770d5502564'
ECHO_SHA='0b8277f5cd9f2c05095de3e6f2ca85680884467638622c747f4964510fee42f0'
IMAGE='docker.io/library/python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2'
IMAGE_CONFIG='sha256:979e616872f487315bfcbf0363702aec93e81d3caa74ffd134082fa0e0631c68'
IMAGE_DIGEST=IMAGE.split('@')[1]
REPO='Braoux/Minecraft---The-Lost-Civilization'
REF='refs/heads/ci/unified-transport-docker-diagnostic-once-20261224'
WRAPPER='.github/workflows/unified-transport-docker-diagnostic-once.yml'
SEALED='SEALED'
LABEL='org.tlc.transport.fixture'
HOST=('127.0.0.1',25565)
MAPPING={'25566/tcp':[{'HostIp':'127.0.0.1','HostPort':'25565'}]}
OPTIONS={'com.docker.network.bridge.enable_icc':'false','com.docker.network.bridge.gateway_mode_ipv4':'nat',
         'com.docker.network.bridge.host_binding_ipv4':'127.0.0.1','com.docker.network.bridge.enable_ip_masquerade':'true'}
PAYLOAD=b'TLC-SYNTHETIC-TRANSPORT\x00\xff'
HEX64=re.compile('[a-f0-9]{64}')
PRIVATE=tuple(ipaddress.IPv4Network(v) for v in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))
def need(condition):
    if not condition:raise ValueError('fixture refused')

class FixtureRefusal(ValueError):
    def __init__(self,reason):
        need(re.fullmatch(r'[a-z][a-z0-9_]{0,63}',reason) is not None)
        self.reason=reason
        super().__init__('fixture refused')

def start_hint(raw):
    # These are classification hints only. Never return raw daemon text.
    data=raw.lower()
    if any(x in data for x in (b'address already in use',b'port is already allocated',b'failed to bind host port')):return 'port_hint'
    if any(x in data for x in (b'failed to set up container networking',b'failed to create endpoint',b'iptables',b'nftables')):return 'network_hint'
    if any(x in data for x in (b'mount',b'permission denied',b'read-only file system')):return 'mount_or_permission_hint'
    if any(x in data for x in (b'executable file not found',b'no such file or directory',b'oci runtime')):return 'exec_or_runtime_hint'
    return 'unclassified'

def logs_hint(raw):
    data=raw.lower()
    if b'logging driver' in data or b'log driver' in data:return 'driver_hint'
    if b'no such container' in data:return 'missing_hint'
    if b'permission denied' in data:return 'permission_hint'
    return 'unclassified'

ECHO_REASONS={b'uid',b'socket',b'bind',b'listen',b'deadline',b'loop'}
def echo_state(state,out,err):
    # Docker process metadata and exact source marker only; no raw output.
    if state.get('OOMKilled') is True:return 'echo_process_oom'
    for line in out.splitlines():
        prefix=b'TLC_ECHO_REFUSED '
        if line.startswith(prefix) and line[len(prefix):] in ECHO_REASONS:
            return 'echo_helper_'+line[len(prefix):].decode('ascii')
    lower=err.lower()
    if b"can't open file" in lower and b'permission denied' in lower:return 'echo_script_permission'
    if b"can't open file" in lower and b'no such file' in lower:return 'echo_script_missing'
    if b'syntaxerror' in lower:return 'echo_script_syntax'
    if state.get('Running') is not True:
        if state.get('Error'):return 'echo_process_'+start_hint(str(state['Error']).encode('utf-8','replace')[:65536])
        code=state.get('ExitCode')
        if type(code) is int and code in (0,1,2,126,127,137,143):return 'echo_process_exit_'+str(code)
        return 'echo_process_exit_other'
    if out.splitlines()==[b'TLC_ECHO_READY'] and not err:return 'ready'
    if not out and not err:return 'pending'
    return 'echo_unexpected_output'

def setup_files(root,relay,echo):
    config=root/'config';config.mkdir(mode=0o700);config.chmod(0o700)
    scratch=root/'fixture';scratch.mkdir(mode=0o755)
    # mkdir modes alone are subject to runner umask; explicitly set the
    # exact read-only shared source traversal modes, never expose config.
    root.chmod(0o711);scratch.chmod(0o755)
    for name,data in (('relay.py',relay),('echo.py',echo)):
        f=scratch/name
        with f.open('xb') as out:out.write(data)
        f.chmod(0o444)
    need(stat.S_IMODE(root.stat().st_mode)==0o711 and stat.S_IMODE(config.stat().st_mode)==0o700
         and stat.S_IMODE(scratch.stat().st_mode)==0o755 and all(stat.S_IMODE((scratch/n).stat().st_mode)==0o444 for n in ('relay.py','echo.py')))
    return config,scratch

def gate(env,payload,now=None):
    if now is None:now=datetime.now(timezone.utc)
    base=env.get('TLC_TRANSPORT_SOURCE','');head=env.get('GITHUB_SHA','')
    need(re.fullmatch('[a-f0-9]{40}',base) is not None and base!='0'*40
         and re.fullmatch('[a-f0-9]{40}',head) is not None and head!=base)
    cutoff=datetime.strptime(env.get('TLC_TRANSPORT_DEADLINE',''),'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    need(now.tzinfo is not None and timedelta(0)<cutoff-now<=timedelta(hours=2))
    need(env.get('GITHUB_ACTIONS')=='true' and env.get('RUNNER_ENVIRONMENT')=='github-hosted' and env.get('RUNNER_OS')=='Linux'
         and env.get('RUNNER_ARCH')=='X64' and env.get('GITHUB_EVENT_NAME')=='push' and env.get('GITHUB_RUN_ATTEMPT')=='1'
         and env.get('GITHUB_REF')==REF and env.get('GITHUB_REPOSITORY')==REPO
         and env.get('GITHUB_REPOSITORY_OWNER')=='Braoux' and env.get('GITHUB_ACTOR')=='Braoux'
         and env.get('GITHUB_TRIGGERING_ACTOR')=='Braoux' and env.get('TLC_TRANSPORT_ARMED')==SEALED
         and env.get('TLC_TRANSPORT_WRAPPER')==WRAPPER and type(payload) is dict)
    need(all(payload.get(k) is False for k in ('created','deleted','forced')))
    need(type(payload.get('repository')) is dict and type(payload.get('sender')) is dict
         and type(payload.get('head_commit')) is dict and type(payload.get('commits')) is list
         and len(payload['commits'])==1 and type(payload['commits'][0]) is dict)
    need((payload.get('ref'),payload.get('before'),payload.get('after'),payload['repository'].get('full_name'),
          payload['sender'].get('login'),payload['head_commit'].get('id'),payload['commits'][0].get('id'))
         ==(REF,base,head,REPO,'Braoux',head,head))

def checkout_binding(root,env):
    # Re-check Git identity and the sole regular-file wrapper addition. No
    # mutable branch checkout, worktree edits or untracked inputs may execute.
    base=env['TLC_TRANSPORT_SOURCE'];head=env['GITHUB_SHA']
    def git(*args):
        return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.DEVNULL,timeout=5).decode('utf-8')
    need(git('rev-list','--parents','-n1','HEAD').strip()==head+' '+base)
    need(git('diff','--name-status',base,'HEAD').strip()=='A\t'+WRAPPER)
    need(not git('status','--porcelain','--untracked-files=all').strip())
    wrapper=root/WRAPPER
    need(wrapper.is_file() and not wrapper.is_symlink() and wrapper.resolve()==wrapper)
    need(re.fullmatch(r'100644 blob [a-f0-9]{40}\t'+re.escape(WRAPPER)+r'\n?',git('ls-tree','HEAD','--',WRAPPER)) is not None)

def object_unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out);out[k]=v
    return out

def event_payload(env):
    p=Path(env.get('GITHUB_EVENT_PATH',''))
    with p.open('rb') as f:raw=f.read((1<<20)+1)
    need(0<len(raw)<=1<<20)
    return json.loads(raw,object_pairs_hook=object_unique)

def strict_private(value):
    addr=ipaddress.IPv4Address(value)
    need(str(addr)==value and any(addr in n for n in PRIVATE))
    return addr

def topology(network,container,nid,cid,nonce,image_id,scratch):
    """Pure check of exact own Docker inspect structures; no auth claims."""
    name='tlc-tx-'+nonce
    need(network['Id']==nid and network['Name']==name and network['Driver']=='bridge' and network['Scope']=='local'
         and network['EnableIPv4'] is True and network['EnableIPv6'] is False
         and network['Internal'] is False and network['Ingress'] is False
         and network['Labels'].get(LABEL)==nonce
         and all(network['Options'].get(k)==v for k,v in OPTIONS.items())
         and not network['Options'].get('com.docker.network.bridge.trusted_host_interfaces'))
    need(set(network['Containers'])=={cid})
    entry=network['Containers'][cid]
    need(container['Id']==cid and container['Name']=='/'+name and container['State']['Running'] is True
         and container['Image']==image_id and container['Config']['Image']==IMAGE and container['Config']['User']=='10000:10000'
         and container['Config']['Labels'].get(LABEL)==nonce
         and container['Config']['Entrypoint']==['python3'] and container['Config']['Cmd']==['-B','/fixture/echo.py']
         and container['Config'].get('Healthcheck',{}).get('Test')==['NONE'])
    cfg=container['HostConfig']
    need(cfg['NetworkMode'] in (nid,name) and cfg['Privileged'] is False and cfg['PublishAllPorts'] is False
         and cfg['ReadonlyRootfs'] is True and cfg['CapDrop']==['ALL'] and not cfg.get('CapAdd')
         and cfg['SecurityOpt'] in (['no-new-privileges'],['no-new-privileges=true'])
         and not cfg.get('Devices') and not cfg.get('PidMode') and cfg['PortBindings']==MAPPING
         and cfg['Memory']==256<<20 and cfg['PidsLimit']==64 and cfg['NanoCpus']==500000000)
    need(set(cfg['Tmpfs'])=={'/data','/tmp'})
    for spec in cfg['Tmpfs'].values():
        need({'rw','noexec','nosuid','nodev','size=16m'}<=set(spec.split(',')))
    mounts=container['Mounts'];bind=[m for m in mounts if m['Type']=='bind']
    need(len(bind)==1 and bind[0]['Source']==str(scratch) and bind[0]['Destination']=='/fixture' and bind[0]['RW'] is False)
    need(all(m['Type']=='bind' or (m['Type']=='tmpfs' and m['Destination'] in ('/data','/tmp')) for m in mounts))
    settings=container['NetworkSettings'];need(settings['Ports']==MAPPING)
    need(set(settings['Networks'])=={name})
    ep=settings['Networks'][name]
    need(ep['NetworkID']==nid and ep['EndpointID'] and entry['EndpointID']==ep['EndpointID']
         and entry['IPv4Address']==ep['IPAddress']+'/'+str(ep['IPPrefixLen'])
         and not entry.get('IPv6Address') and not ep.get('GlobalIPv6Address'))
    ip=strict_private(ep['IPAddress']);gw=strict_private(ep['Gateway']);need(ip!=gw)
    configs=network['IPAM']['Config'];need(len(configs)==1 and configs[0]['Gateway']==str(gw))
    subnet=ipaddress.IPv4Network(configs[0]['Subnet']);need(ip in subnet and gw in subnet and subnet.prefixlen==ep['IPPrefixLen'])
    return str(ip),str(gw)

def owned(item,oid,name,nonce,kind):
    if kind=='container':
        return item.get('Id')==oid and item.get('Name')=='/'+name and item.get('Config',{}).get('Labels',{}).get(LABEL)==nonce
    return item.get('Id')==oid and item.get('Name')==name and item.get('Labels',{}).get(LABEL)==nonce

def sha(path,expected):
    need(path.is_file() and not path.is_symlink() and path.resolve()==path and path.stat().st_size<=65536)
    data=path.read_bytes();need(hashlib.sha256(data).hexdigest()==expected);return data

class Docker:
    def __init__(self,config):
        self.base=['docker','--config',str(config),'--host','unix:///var/run/docker.sock']
        self.env={'PATH':'/usr/bin:/bin','HOME':str(config),'LANG':'C.UTF-8'}
    def call(self,args,timeout=12,optional=False):
        result=subprocess.run(self.base+list(args),env=self.env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=timeout)
        need(len(result.stdout)<=2<<20)
        if result.returncode:
            if optional:return None
            raise ValueError('docker command refused')
        return result.stdout
    def capture(self,args,timeout=12):
        # Restricted to bounded readiness/diagnostic calls. No raw bytes leave
        # this process; classify fixed markers and standard error hints only.
        command=self.base+list(args)
        try:
            proc=subprocess.Popen(command,env=self.env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
        except OSError:raise FixtureRefusal('diagnostic_cli_unavailable')
        deadline=time.monotonic()+timeout
        data=[bytearray(),bytearray()]
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(proc.stdout,selectors.EVENT_READ,0)
                selector.register(proc.stderr,selectors.EVENT_READ,1)
                while selector.get_map():
                    remaining=deadline-time.monotonic()
                    if remaining<=0:raise FixtureRefusal('diagnostic_cli_timeout')
                    ready=selector.select(remaining)
                    if not ready:raise FixtureRefusal('diagnostic_cli_timeout')
                    for key,_ in ready:
                        raw=os.read(key.fd,4096)
                        if not raw:selector.unregister(key.fileobj);continue
                        if len(data[key.data])+len(raw)>65536:raise FixtureRefusal('diagnostic_output_bound')
                        data[key.data].extend(raw)
            try:code=proc.wait(timeout=max(0,deadline-time.monotonic()))
            except subprocess.TimeoutExpired:raise FixtureRefusal('diagnostic_cli_timeout')
            return subprocess.CompletedProcess(command,code,bytes(data[0]),bytes(data[1]))
        finally:
            if proc.poll() is None:
                proc.kill()
                try:proc.wait(timeout=3)
                except subprocess.TimeoutExpired:pass
            proc.stdout.close();proc.stderr.close()
    def json(self,args,optional=False):
        value=self.call(args,optional=optional)
        return None if value is None else json.loads(value,object_pairs_hook=object_unique)
    def inspect(self,kind,name,optional=False):
        value=self.json([kind,'inspect',name],optional=optional)
        if value is None:return None
        need(type(value) is list and len(value)==1);return value[0]
    def exec_relay(self,cid,ip,gw):
        return subprocess.Popen(self.base+['exec','-i','--user','10000:10000',cid,'python3','-B','/fixture/relay.py','--expected-ip',ip,'--gateway',gw],
             env=self.env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,bufsize=0)

def marker(proc,expected,timeout):
    data=b'';end=time.monotonic()+timeout
    while time.monotonic()<end:
        if not select.select([proc.stdout],[],[],max(0,end-time.monotonic()))[0]:break
        byte=os.read(proc.stdout.fileno(),1)
        if not byte:break
        data+=byte;need(len(data)<=128)
        if data.endswith(b'\n'):need(data==expected+b'\n');return
    raise ValueError('marker absent')

def local_ipv4():
    raw=subprocess.check_output(['ip','-j','-4','addr','show','scope','global'],timeout=5)
    need(len(raw)<=1<<20)
    addresses=[]
    for link in json.loads(raw):
        for addr in link.get('addr_info',[]):
            if addr.get('family')=='inet' and addr.get('scope')=='global':
                ip=ipaddress.IPv4Address(addr['local'])
                need(not ip.is_loopback and not ip.is_unspecified)
                addresses.append(str(ip))
    need(1<=len(set(addresses))<=32)
    return sorted(set(addresses))

def exchange(conn):
    conn.settimeout(2);conn.sendall(PAYLOAD)
    result=b''
    while len(result)<len(PAYLOAD):
        part=conn.recv(len(PAYLOAD)-len(result));need(part);result+=part
    need(result==PAYLOAD)

def no_echo(address,source=None):
    """Distinguish no usable data path from TCP proxy listener existence."""
    try: c=socket.create_connection(address,timeout=.6,source_address=(source,0) if source else None)
    except OSError:return
    with c:
        c.settimeout(.6)
        try:
            c.sendall(PAYLOAD);data=c.recv(len(PAYLOAD))
            need(data==b'')
        except (ConnectionResetError,BrokenPipeError,ConnectionAbortedError):return
        except TimeoutError:
            raise ValueError('unexpected open idle path')

def host_listeners():
    listeners=[]
    for name in ('/proc/net/tcp','/proc/net/tcp6'):
        raw=Path(name).read_text();need(len(raw)<=1<<20)
        for row in raw.splitlines()[1:]:
            p=row.split();need(len(p)>=4)
            if p[3]=='0A' and p[1].split(':')[-1]=='63DD':listeners.append((name,p[1]))
    return listeners

def host_port_free():
    # A Docker proxy must not be confused with an unrelated pre-existing listener.
    need(not host_listeners())
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as s:s.bind(HOST)

def host_port_scope():
    # Docker may use a userspace proxy or only kernel DNAT. If a listener
    # exists, verify every one is strictly IPv4 loopback; actual echo and
    # negative local-interface checks still establish usable data paths.
    need(all(x==('/proc/net/tcp','0100007F:63DD') for x in host_listeners()))

class Fixture:
    def __init__(self,docker,scratch,image_id):
        self.d=docker;self.scratch=scratch;self.image_id=image_id
        self.nonce=uuid.uuid4().hex;self.name='tlc-tx-'+self.nonce;self.nid=None;self.cid=None;self.proc=None
        self.stage='preflight'
    def create(self):
        host_port_free()
        need(self.d.inspect('network',self.name,True) is None and self.d.inspect('container',self.name,True) is None)
        self.stage='network'
        args=['network','create','--driver','bridge','--ipv4=true','--ipv6=false','--label',LABEL+'='+self.nonce]
        for k,v in OPTIONS.items():args+=['--opt',k+'='+v]
        self.nid=self.d.call(args+[self.name]).decode('ascii').strip();need(HEX64.fullmatch(self.nid))
        net=self.d.inspect('network',self.nid);need(owned(net,self.nid,self.name,self.nonce,'network') and not net.get('Containers'))
        print('TLC_CLOSED_TRANSPORT_PROGRESS network_created',flush=True)
        self.stage='container'
        args=['container','create','--platform','linux/amd64','--name',self.name,'--label',LABEL+'='+self.nonce,
              '--network',self.nid,'--publish','127.0.0.1:25565:25566/tcp','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
              '--no-healthcheck','--user','10000:10000','--memory','256m','--pids-limit','64','--cpus','0.5',
              '--tmpfs','/data:rw,noexec,nosuid,nodev,size=16m','--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=16m',
              '--mount','type=bind,src='+str(self.scratch)+',dst=/fixture,readonly',
              '--log-driver','local','--log-opt','max-size=1m','--log-opt','max-file=1',
              '--entrypoint','python3',IMAGE,'-B','/fixture/echo.py']
        self.cid=self.d.call(args).decode('ascii').strip();need(HEX64.fullmatch(self.cid))
        print('TLC_CLOSED_TRANSPORT_PROGRESS container_created',flush=True)
        self.stage='echo_start'
        try:
            start=self.d.capture(['container','start',self.cid],timeout=25)
            if start.returncode:raise FixtureRefusal('echo_start_'+start_hint(start.stderr))
        except FixtureRefusal as refused:self.stage=refused.reason;raise
        print('TLC_CLOSED_TRANSPORT_PROGRESS container_started',flush=True)
        end=time.monotonic()+15
        while time.monotonic()<end:
            self.stage='echo_inspect'
            c=self.d.inspect('container',self.cid)
            self.stage='echo_logs'
            try:
                logs=self.d.capture(['container','logs','--tail','8',self.cid])
                if logs.returncode:raise FixtureRefusal('echo_logs_cli_'+logs_hint(logs.stderr))
                status=echo_state(c['State'],logs.stdout,logs.stderr)
                if status=='ready':break
                if status!='pending':raise FixtureRefusal(status)
            except FixtureRefusal as refused:self.stage=refused.reason;raise
            time.sleep(.2)
        else:
            self.stage='echo_ready_timeout';raise ValueError('echo not ready')
        print('TLC_CLOSED_TRANSPORT_PROGRESS echo_ready',flush=True)
        self.stage='topology'
        self.ip,self.gateway=self.check()
    def check(self):
        host_port_scope()
        return topology(self.d.inspect('network',self.nid),self.d.inspect('container',self.cid),
                        self.nid,self.cid,self.nonce,self.image_id,self.scratch)
    def renew(self):
        need(self.check()==(self.ip,self.gateway))
        self.proc.stdin.write(b'TLC_RENEW\n');self.proc.stdin.flush()
    def start_relay(self):
        self.stage='relay_ready'
        self.proc=self.d.exec_relay(self.cid,self.ip,self.gateway)
        self.renew();marker(self.proc,b'TLC_TRANSPORT_READY',8)
    def prove(self,expire=False):
        self.create();self.start_relay()
        self.stage='host_roundtrip'
        # Since exact relay rejects all non-gateway peers, an actual echo proves
        # this observed Linux host publication traversed the accepted gateway.
        with socket.create_connection(HOST,timeout=2) as c:exchange(c)
        self.renew()
        self.stage='negative_paths'
        addresses=local_ipv4()
        for addr in addresses:
            no_echo((addr,25565))
        no_echo((self.ip,25565))
        other=[addr for addr in addresses if addr!=self.gateway]
        need(other)
        no_echo((self.ip,25566),source=other[0])
        self.renew()
        self.stage='capacity'
        clients=[]
        try:
            for _ in range(8):
                c=socket.create_connection(HOST,timeout=2);clients.append(c);exchange(c)
            no_echo(HOST)
            for c in clients:exchange(c)
            self.renew()
            if expire:
                self.stage='lease_expiry'
                marker(self.proc,b'TLC_TRANSPORT_REFUSED',18);need(self.proc.wait(timeout=5)==2)
            else:
                self.stage='explicit_stop'
                self.proc.stdin.write(b'TLC_STOP\n');self.proc.stdin.flush()
                marker(self.proc,b'TLC_TRANSPORT_STOPPED',5);need(self.proc.wait(timeout=5)==0)
            for c in clients:
                c.settimeout(2)
                try:need(c.recv(1)==b'')
                except (ConnectionResetError,ConnectionAbortedError):pass
            self.stage='closed_path'
            no_echo(HOST)
        finally:
            for c in clients:c.close()
        need(self.check()==(self.ip,self.gateway))
    def cleanup(self):
        if self.proc is not None:
            try:
                if self.proc.poll() is None:
                    self.proc.stdin.close()
                    try:self.proc.wait(timeout=15)
                    except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait(timeout=5)
            finally:
                for f in (self.proc.stdin,self.proc.stdout):
                    if f is not None and not f.closed:f.close()
        clean=True
        c=self.d.inspect('container',self.cid or self.name,True)
        if c is not None:
            cid=self.cid or c['Id'];need(HEX64.fullmatch(cid) and owned(c,cid,self.name,self.nonce,'container'))
            if c['State']['Running']:
                self.d.call(['container','stop','--time','5',cid],timeout=15)
                c=self.d.inspect('container',cid);need(owned(c,cid,self.name,self.nonce,'container') and not c['State']['Running'])
                clean=c['State']['ExitCode']==0
            self.d.call(['container','rm',cid])
        n=self.d.inspect('network',self.nid or self.name,True)
        if n is not None:
            nid=self.nid or n['Id'];need(HEX64.fullmatch(nid) and owned(n,nid,self.name,self.nonce,'network') and not n.get('Containers'))
            self.d.call(['network','rm',nid])
        need(clean)

def engine(d):
    info=d.call(['info','--format','{{.OSType}} {{.Architecture}}']).decode('ascii').strip()
    need(info=='linux x86_64')
    v=d.call(['version','--format','{{.Server.Version}}']).decode('ascii').strip()
    need(re.fullmatch(r'\d+\.\d+\.\d+',v) and tuple(map(int,v.split('.')))>=(28,0,0))
    d.call(['pull','--platform','linux/amd64',IMAGE],timeout=240)
    image=d.inspect('image',IMAGE);need(image['Os']=='linux' and image['Architecture']=='amd64'
         and any(x.endswith('@'+IMAGE_DIGEST) for x in image.get('RepoDigests',[]))
         and image['Id']==IMAGE_CONFIG and not image['Config'].get('Volumes') and not image['Config'].get('ExposedPorts')
         and not image['Config'].get('Entrypoint') and image['Config'].get('Cmd')==['python3']
         and 'PYTHON_VERSION=3.12.16' in image['Config'].get('Env',[]))
    return image['Id']

def python_probe(d,image_id,scratch):
    # Fail before any bridge or published port if exact reviewed image lacks
    # Python/stdlib or the same read-only sources cannot be opened, hashed,
    # compiled, loopback-bound and log-read at uid10000.
    nonce=uuid.uuid4().hex;name='tlc-py-'+nonce;cid=None
    need(d.inspect('container',name,True) is None)
    code='''import os,socket,fcntl,select,threading,ipaddress,hashlib
from pathlib import Path
stage="uid"
try:
 assert os.getuid()==10000 and os.getgid()==10000
 stage="namespace"
 assert {n for _,n in socket.if_nameindex()}=={"lo"}
 stage="source"
 for name,want in (("relay.py","RELAY_SHA_PLACEHOLDER"),("echo.py","ECHO_SHA_PLACEHOLDER")):
  p=Path("/fixture")/name
  assert p.is_file() and not p.is_symlink() and p.stat().st_size<=65536
  raw=p.read_bytes()
  assert hashlib.sha256(raw).hexdigest()==want
  compile(raw,name,"exec")
 stage="loopback"
 with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as s:
  s.bind(("127.0.0.1",25565));s.listen(1)
 print("TLC_PYTHON_PROBE_PASS",flush=True)
except Exception:
 print("TLC_PYTHON_PROBE_REFUSED "+stage,flush=True)
 raise SystemExit(2)
'''.replace('RELAY_SHA_PLACEHOLDER',RELAY_SHA).replace('ECHO_SHA_PLACEHOLDER',ECHO_SHA)
    try:
        args=['container','create','--platform','linux/amd64','--name',name,'--label',LABEL+'='+nonce,
              '--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--no-healthcheck',
              '--user','10000:10000','--memory','128m','--pids-limit','32','--cpus','0.5',
              '--tmpfs','/data:rw,noexec,nosuid,nodev,size=16m','--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=16m',
              '--mount','type=bind,src='+str(scratch)+',dst=/fixture,readonly',
              '--log-driver','local','--log-opt','max-size=1m','--log-opt','max-file=1',
              '--entrypoint','python3',IMAGE,'-B','-c',code]
        cid=d.call(args).decode('ascii').strip();need(HEX64.fullmatch(cid))
        c=d.inspect('container',cid);need(owned(c,cid,name,nonce,'container') and c['Image']==image_id
             and c['HostConfig']['NetworkMode']=='none' and not c['HostConfig']['PortBindings']
             and c['HostConfig']['ReadonlyRootfs'] is True and c['HostConfig']['CapDrop']==['ALL']
             and c['Config']['Entrypoint']==['python3'] and c['Config']['User']=='10000:10000'
             and c['Config']['Cmd']==['-B','-c',code] and c['Config'].get('Healthcheck',{}).get('Test')==['NONE'])
        mounts=c['Mounts'];bind=[m for m in mounts if m['Type']=='bind']
        need(len(bind)==1 and bind[0]['Source']==str(scratch) and bind[0]['Destination']=='/fixture' and bind[0]['RW'] is False
             and all(m['Type']=='bind' or (m['Type']=='tmpfs' and m['Destination'] in ('/data','/tmp')) for m in mounts))
        result=d.capture(['container','start','-a',cid],timeout=20)
        c=d.inspect('container',cid)
        if result.returncode or c['State']['ExitCode']!=0:
            prefix=b'TLC_PYTHON_PROBE_REFUSED '
            for line in result.stdout.splitlines():
                if line.startswith(prefix) and line[len(prefix):] in (b'uid',b'namespace',b'source',b'loopback'):
                    raise FixtureRefusal('python_probe_'+line[len(prefix):].decode('ascii'))
            raise FixtureRefusal('python_probe_start_'+start_hint(result.stderr))
        if result.stdout.splitlines()!=[b'TLC_PYTHON_PROBE_PASS'] or result.stderr or c['State']['Running']:
            raise FixtureRefusal('python_probe_attach_output')
        logs=d.capture(['container','logs','--tail','8',cid])
        if logs.returncode:raise FixtureRefusal('python_probe_logs_cli_'+logs_hint(logs.stderr))
        if logs.stdout.splitlines()!=[b'TLC_PYTHON_PROBE_PASS'] or logs.stderr:raise FixtureRefusal('python_probe_logs_output')
    finally:
        c=d.inspect('container',cid or name,True)
        if c is not None:
            owned_id=cid or c['Id'];need(HEX64.fullmatch(owned_id) and owned(c,owned_id,name,nonce,'container'))
            if c['State']['Running']:
                d.call(['container','stop','--time','5',owned_id],timeout=12)
                c=d.inspect('container',owned_id);need(owned(c,owned_id,name,nonce,'container') and not c['State']['Running'])
            d.call(['container','rm',owned_id])

def main():
    stage='dispatch'
    try:
        # All checks before Docker, source setup or socket bind.
        need(sys.platform=='linux' and os.geteuid()!=0 and len(sys.argv)==1)
        gate(os.environ,event_payload(os.environ))
        stage='source_pins'
        checkout_binding(ROOT,os.environ)
        gate(os.environ,event_payload(os.environ))
        relay=sha(RELAY,RELAY_SHA);echo=sha(HERE/'echo.py',ECHO_SHA)
        stage='engine_image'
        with tempfile.TemporaryDirectory(prefix='tlc-tx-') as td:
            root=Path(td).resolve();config,scratch=setup_files(root,relay,echo)
            d=Docker(config);iid=engine(d)
            print('TLC_CLOSED_TRANSPORT_PROGRESS exact_image_verified',flush=True)
            stage='image_python_probe'
            gate(os.environ,event_payload(os.environ))
            try:python_probe(d,iid,scratch)
            except FixtureRefusal as refused:stage=refused.reason;raise
            print('TLC_CLOSED_TRANSPORT_PROGRESS python_mount_loopback_logs_verified',flush=True)
            for expire in (False,True):
                stage='one_shot_deadline'
                gate(os.environ,event_payload(os.environ))
                fixture=Fixture(d,scratch,iid)
                try:
                    fixture.prove(expire)
                except Exception:
                    stage=fixture.stage
                    print('TLC_CLOSED_TRANSPORT_PRIMARY_REFUSED stage='+stage,flush=True)
                    raise
                finally:
                    try:fixture.cleanup()
                    except Exception:
                        stage='owned_cleanup';raise
                print('TLC_CLOSED_TRANSPORT_PHASE_PASS '+('lease_expiry' if expire else 'explicit_stop'),flush=True)
        print('TLC_CLOSED_LINUX_TRANSPORT_PASS synthetic_echo=1 java_game=0 players=0 windows=0 auth=0 cleanup=1',flush=True)
        return 0
    except Exception:
        print('TLC_CLOSED_LINUX_TRANSPORT_REFUSED stage='+stage,flush=True);return 2

if __name__=='__main__':raise SystemExit(main())

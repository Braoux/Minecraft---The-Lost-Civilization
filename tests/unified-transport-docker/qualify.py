#!/usr/bin/env python3
"""One-shot GitHub-hosted Linux synthetic Docker proof, never Minecraft."""
import hashlib
import base64
import errno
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
REF='refs/heads/ci/unified-transport-docker-expiry-once-20261224'
WRAPPER='.github/workflows/unified-transport-docker-expiry-once.yml'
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

# One-line argv bootstrap. Exact public source bytes are verified *inside*
# the container, then compiled/executed without any host filesystem mount.
BOOT_BODY="""import base64,hashlib,sys
try:
 if len(sys.argv)<4:raise ValueError()
 raw=base64.b64decode(sys.argv[1],validate=True)
 want=sys.argv[2];name=sys.argv[3]
 if not (0<len(raw)<=65536 and len(want)==64 and hashlib.sha256(raw).hexdigest()==want and name in ('echo.py','relay.py','probe.py')):
  raise ValueError()
 code=compile(raw,name,'exec')
except Exception:
 print('TLC_INLINE_REFUSED',flush=True)
 raise SystemExit(2)
sys.argv=[name,*sys.argv[4:]]
exec(code,{'__name__':'__main__','__file__':name})
"""
BOOTSTRAP='exec('+repr(BOOT_BODY)+')'

def encoded(raw,digest):
    need(type(raw) is bytes and 0<len(raw)<=65536 and hashlib.sha256(raw).hexdigest()==digest)
    return base64.b64encode(raw).decode('ascii')

def inline_args(raw,digest,name,extra=()):
    need(name in ('echo.py','relay.py','probe.py') and type(extra) in (tuple,list)
         and all(type(x) is str and len(x)<=90000 and '\0' not in x for x in extra))
    args=['-B','-c',BOOTSTRAP,encoded(raw,digest),digest,name,*extra]
    need(sum(len(x) for x in args)<=262144 and all(len(x)<=90000 for x in args))
    return args

def start_hint(raw):
    # Bounded recognizers are hints, not unverified causal explanations.
    data=raw[:65536].lower()
    patterns=(
        ('port_hint',rb'address already in use|port is already allocated|failed to bind host port|failed to map port'),
        ('firewall_hint',rb'iptables|nftables|firewall rule'),
        ('network_endpoint_hint',rb'failed to set up container networking|failed to setup container networking|failed to create endpoint|veth|network namespace|failed to add the host'),
        ('cgroup_hint',rb'cgroup|cgroup2'),
        ('sysctl_hint',rb'sysctl|/proc/sys/'),
        ('logging_hint',rb'failed to initialize logging|logging driver|log driver|log option'),
        ('mount_hint',rb'invalid mount config|error mounting|failed to mount|read-only file system|mount source path|mountpoint'),
        ('permission_hint',rb'permission denied|operation not permitted|apparmor|seccomp'),
        ('exec_missing_hint',rb'executable file not found|exec:[^\n]{0,128}not found'),
        ('missing_path_hint',rb'no such file or directory'),
        ('argument_hint',rb'unknown flag|invalid argument|requires exactly|invalid option'),
        ('syntax_hint',rb'syntaxerror|indentationerror|traceback'),
        ('runc_init_hint',rb'error during container init|unable to start container process|runc create failed'),
        ('oci_create_hint',rb'oci runtime create failed'),
        ('shim_create_hint',rb'failed to create shim task|failed to start shim|failed to create task'),
        ('oci_generic_hint',rb'oci runtime'),
        ('daemon_hint',rb'cannot connect to the docker daemon|error response from daemon'),
    )
    for hint,pattern in patterns:
        if re.search(pattern,data):return hint
    return 'unclassified'

def logs_hint(raw):
    data=raw[:65536].lower()
    if b'logging driver' in data or b'log driver' in data:return 'driver_hint'
    if b'no such container' in data:return 'missing_hint'
    if b'permission denied' in data:return 'permission_hint'
    return 'unclassified'

def known_code(value):
    return str(value) if type(value) is int and value in (0,1,2,125,126,127,137,143) else 'other'

def process_token(state):
    if state.get('OOMKilled') is True:return 'oom'
    if state.get('Running') is True:return 'running'
    started=state.get('StartedAt')
    if not isinstance(started,str) or not started or started.startswith('0001-'):return 'nostart'
    return 'exit'+known_code(state.get('ExitCode'))

def result_reason(prefix,result,state):
    # Docker CLI return and native process metadata are separate facts.
    # A CLI 125/126/127 is not automatically a process exit; vice versa.
    raw=result.stderr+str(state.get('Error','')).encode('utf-8','replace')[:65536]
    return prefix+'_cli'+known_code(result.returncode)+'_proc'+process_token(state)+'_'+start_hint(raw)

def failure_marker(out,err,prefix,allowed):
    # Refusals may be observed on either attached stream. Success remains
    # exact stdout only; no stderr marker is accepted as success.
    for raw in (out,err):
        for line in raw.splitlines():
            if line.startswith(prefix) and line[len(prefix):] in allowed:return line[len(prefix):].decode('ascii')
    return None

ECHO_REASONS={b'uid',b'socket',b'bind',b'listen',b'deadline',b'loop'}
def echo_state(state,out,err):
    if state.get('OOMKilled') is True:return 'echo_process_oom'
    reason=failure_marker(out,err,b'TLC_ECHO_REFUSED ',ECHO_REASONS)
    if reason is not None:return 'echo_helper_'+reason
    if b'TLC_INLINE_REFUSED' in out.splitlines()+err.splitlines():return 'echo_inline_refused'
    lower=err.lower()
    if b'syntaxerror' in lower:return 'echo_script_syntax'
    if state.get('Running') is not True:
        if state.get('Error'):return 'echo_process_'+start_hint(str(state['Error']).encode('utf-8','replace')[:65536])
        return 'echo_process_'+process_token(state)
    if out.splitlines()==[b'TLC_ECHO_READY'] and not err:return 'ready'
    if not out and not err:return 'pending'
    return 'echo_unexpected_output'

def setup_config(root):
    # No host source or config is mounted into any container.
    root.chmod(0o700);config=root/'config';config.mkdir(mode=0o700);config.chmod(0o700)
    need(stat.S_IMODE(root.stat().st_mode)==0o700 and stat.S_IMODE(config.stat().st_mode)==0o700)
    return config

def tmpfs_only(cfg,mounts):
    need(not cfg.get('Binds') and set(cfg['Tmpfs'])=={'/data','/tmp'})
    need(all(m.get('Type')=='tmpfs' and m.get('Target') in ('/data','/tmp') and not m.get('Source') for m in (cfg.get('Mounts') or [])))
    for spec in cfg['Tmpfs'].values():
        need({'rw','noexec','nosuid','nodev','size=16m'}<=set(spec.split(',')))
    need(all(m['Type']=='tmpfs' and m['Destination'] in ('/data','/tmp') for m in mounts))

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

# Actual hosted V4: default json-file bridge passed, explicit local
# driver combination failed before process. Use only explicit bounded
# json-file, not a fallback or a daemon configuration change.
MODES={'published_expiry':True}
LOG_ARGS=['--log-driver','json-file','--log-opt','max-size=1m','--log-opt','max-file=1']

def container_args(nid,name,nonce,echo_command,published):
    need(type(published) is bool)
    args=['container','create','--platform','linux/amd64','--name',name,'--label',LABEL+'='+nonce,
          '--network',nid,'--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
          '--no-healthcheck','--user','10000:10000','--memory','256m','--pids-limit','64','--cpus','0.5',
          '--tmpfs','/data:rw,noexec,nosuid,nodev,size=16m','--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=16m']
    if published:args+=['--publish','127.0.0.1:25565:25566/tcp']
    return args+LOG_ARGS+['--entrypoint','python3',IMAGE,*echo_command]

def log_config(cfg):
    need(cfg['LogConfig']['Type']=='json-file' and cfg['LogConfig']['Config']=={'max-size':'1m','max-file':'1'})

def scope_need(condition,reason):
    if not condition:raise FixtureRefusal(reason)

def topology(network,container,nid,cid,nonce,image_id,echo_command,published=True):
    # Pure check of exact own Docker inspect structures; no auth claims.
    name='tlc-tx-'+nonce
    try:
        scope_need(network['Id']==nid and network['Name']==name and network['Driver']=='bridge' and network['Scope']=='local'
             and network['EnableIPv4'] is True and network['EnableIPv6'] is False
             and network['Internal'] is False and network['Ingress'] is False
             and network['Labels'].get(LABEL)==nonce
             and all(network['Options'].get(k)==v for k,v in OPTIONS.items())
             and not network['Options'].get('com.docker.network.bridge.trusted_host_interfaces'),'topology_network')
        scope_need(set(network['Containers'])=={cid},'topology_peers')
        entry=network['Containers'][cid]
        scope_need(container['Id']==cid and container['Name']=='/'+name and container['State']['Running'] is True
             and container['Image']==image_id and container['Config']['Image']==IMAGE and container['Config']['User']=='10000:10000'
             and container['Config']['Labels'].get(LABEL)==nonce
             and container['Config']['Entrypoint']==['python3'] and container['Config']['Cmd']==echo_command
             and container['Config'].get('Healthcheck',{}).get('Test')==['NONE'],'topology_container')
        cfg=container['HostConfig']
        scope_need(cfg['NetworkMode'] in (nid,name) and cfg['Privileged'] is False and cfg['PublishAllPorts'] is False
             and cfg['ReadonlyRootfs'] is True and cfg['CapDrop']==['ALL'] and not cfg.get('CapAdd')
             and cfg['SecurityOpt'] in (['no-new-privileges'],['no-new-privileges=true'])
             and not cfg.get('Devices') and not cfg.get('PidMode')
             and cfg['Memory']==256<<20 and cfg['PidsLimit']==64 and cfg['NanoCpus']==500000000,'topology_security')
        try:log_config(cfg)
        except (ValueError,KeyError,TypeError):raise FixtureRefusal('topology_logging')
        try:tmpfs_only(cfg,container['Mounts'])
        except (ValueError,KeyError,TypeError):raise FixtureRefusal('topology_tmpfs')
        settings=container['NetworkSettings']
        if published:scope_need(cfg['PortBindings']==MAPPING and settings['Ports']==MAPPING,'topology_publish')
        else:scope_need(not cfg['PortBindings'] and not settings['Ports'],'topology_unpublished')
        scope_need(set(settings['Networks'])=={name},'topology_network_membership')
        ep=settings['Networks'][name]
        scope_need(ep['NetworkID']==nid and ep['EndpointID'] and entry['EndpointID']==ep['EndpointID']
             and entry['IPv4Address']==ep['IPAddress']+'/'+str(ep['IPPrefixLen'])
             and not entry.get('IPv6Address') and not ep.get('GlobalIPv6Address'),'topology_endpoint')
        try:
            ip=strict_private(ep['IPAddress']);gw=strict_private(ep['Gateway']);need(ip!=gw)
            configs=network['IPAM']['Config'];need(len(configs)==1 and configs[0]['Gateway']==str(gw))
            subnet=ipaddress.IPv4Network(configs[0]['Subnet']);need(ip in subnet and gw in subnet and subnet.prefixlen==ep['IPPrefixLen'])
        except (ValueError,KeyError,TypeError):raise FixtureRefusal('topology_ipv4')
        return str(ip),str(gw)
    except FixtureRefusal:raise
    except (ValueError,KeyError,TypeError):raise FixtureRefusal('topology_missing_fields')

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
    def exec_relay(self,cid,ip,gw,relay):
        command=inline_args(relay,RELAY_SHA,'relay.py',['--expected-ip',ip,'--gateway',gw])
        return subprocess.Popen(self.base+['exec','-i','--user','10000:10000',cid,'python3',*command],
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

def host_port_records(port=HOST[1]):
    need(type(port) is int and 1024<=port<=65535)
    target=f'{port:04X}';records=[]
    for name in ('/proc/net/tcp','/proc/net/tcp6'):
        raw=Path(name).read_text();need(len(raw)<=1<<20)
        for row in raw.splitlines()[1:]:
            p=row.split();need(len(p)>=4)
            if p[1].split(':')[-1]==target:
                need(re.fullmatch(r'[0-9A-F]{8,32}:[0-9A-F]{4}',p[1]) and re.fullmatch(r'[0-9A-F]{2}',p[3]))
                records.append((name,p[1],p[3]));need(len(records)<=4096)
    return records

def host_listeners():
    return [(name,address) for name,address,state in host_port_records() if state=='0A']

def host_port_free(host=HOST,max_wait=65):
    # Test helper may use a loopback ephemeral port; production always HOST.
    # Never use SO_REUSEADDR or treat a live listener as stale ownership.
    need(type(host) is tuple and len(host)==2 and host[0]=='127.0.0.1'
         and type(host[1]) is int and 1024<=host[1]<=65535 and 0<=max_wait<=65)
    deadline=time.monotonic()+max_wait;waiting=False
    def records_safe():
        records=host_port_records(host[1])
        if any(state=='0A' for _,_,state in records):raise FixtureRefusal('host_port_listener')
        if any(state!='06' for _,_,state in records):raise FixtureRefusal('host_port_live_socket')
        return records
    while True:
        records=records_safe()
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
                sock.bind(host)
        except OSError as error:
            if error.errno!=errno.EADDRINUSE:raise FixtureRefusal('host_port_bind_refused')
            # Only observed kernel TIME_WAIT justifies a short wait. A bind
            # conflict without such a record can be another owner; refuse.
            records=records_safe()
            if not records:raise FixtureRefusal('host_port_bind_in_use_unknown')
            remaining=deadline-time.monotonic()
            if remaining<=0:raise FixtureRefusal('host_port_time_wait_timeout')
            if not waiting:
                print('TLC_CLOSED_TRANSPORT_PROGRESS host_port_time_wait_wait',flush=True);waiting=True
            time.sleep(min(.5,remaining));continue
        records_safe()
        return

def host_port_scope():
    # Docker may use a userspace proxy or only kernel DNAT. If a listener
    # exists, verify every one is strictly IPv4 loopback; actual echo and
    # negative local-interface checks still establish usable data paths.
    need(all(x==('/proc/net/tcp','0100007F:63DD') for x in host_listeners()))

class Fixture:
    def __init__(self,docker,image_id,relay,echo,phase):
        need(phase in MODES)
        self.phase=phase;self.published=MODES[phase]
        self.d=docker;self.image_id=image_id;self.relay=relay
        self.echo_command=inline_args(echo,ECHO_SHA,'echo.py')
        self.nonce=uuid.uuid4().hex;self.name='tlc-tx-'+self.nonce;self.nid=None;self.cid=None;self.proc=None
        self.stage='preflight'
    def create(self):
        try:host_port_free()
        except FixtureRefusal as refused:self.stage=refused.reason;raise
        self.stage='preflight_deadline'
        gate(os.environ,event_payload(os.environ))
        self.stage='preflight_resources'
        need(self.d.inspect('network',self.name,True) is None and self.d.inspect('container',self.name,True) is None)
        self.stage='network'
        args=['network','create','--driver','bridge','--ipv4=true','--ipv6=false','--label',LABEL+'='+self.nonce]
        for k,v in OPTIONS.items():args+=['--opt',k+'='+v]
        self.nid=self.d.call(args+[self.name]).decode('ascii').strip();need(HEX64.fullmatch(self.nid))
        net=self.d.inspect('network',self.nid);need(owned(net,self.nid,self.name,self.nonce,'network') and not net.get('Containers'))
        print('TLC_CLOSED_TRANSPORT_PROGRESS network_created',flush=True)
        self.stage='container'
        args=container_args(self.nid,self.name,self.nonce,self.echo_command,self.published)
        self.cid=self.d.call(args).decode('ascii').strip();need(HEX64.fullmatch(self.cid))
        print('TLC_CLOSED_TRANSPORT_PROGRESS container_created',flush=True)
        self.stage='echo_start'
        try:
            start=self.d.capture(['container','start',self.cid],timeout=25)
            if start.returncode:
                state=self.d.inspect('container',self.cid)['State']
                raise FixtureRefusal(result_reason('echo_start',start,state))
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
        try:
            if self.published:host_port_scope()
            else:need(not host_listeners())
        except (ValueError,OSError):
            self.stage='host_listener_scope';raise
        try:
            return topology(self.d.inspect('network',self.nid),self.d.inspect('container',self.cid),
                            self.nid,self.cid,self.nonce,self.image_id,self.echo_command,self.published)
        except FixtureRefusal as refused:self.stage=refused.reason;raise
    def renew(self):
        need(self.check()==(self.ip,self.gateway))
        self.proc.stdin.write(b'TLC_RENEW\n');self.proc.stdin.flush()
    def start_relay(self):
        need(self.published)
        self.stage='relay_ready'
        self.proc=self.d.exec_relay(self.cid,self.ip,self.gateway,self.relay)
        self.renew();marker(self.proc,b'TLC_TRANSPORT_READY',8)
    def prove_bridge(self):
        need(not self.published)
        self.create()
        self.stage='bridge_namespace_echo'
        try:bridge_probe(self.d,self.cid,self.relay,self.ip,self.gateway)
        except FixtureRefusal as refused:self.stage=refused.reason;raise
        self.stage='bridge_negative_paths'
        no_echo((self.ip,25565));no_echo((self.ip,25566));no_echo(HOST)
        need(self.check()==(self.ip,self.gateway))
    def prove(self,expire=False):
        need(self.published)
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
    driver=d.call(['info','--format','{{.LoggingDriver}}']).decode('ascii').strip()
    if driver not in ('json-file','local'):raise FixtureRefusal('default_log_driver_unrecognized')
    v=d.call(['version','--format','{{.Server.Version}}']).decode('ascii').strip()
    need(re.fullmatch(r'\d+\.\d+\.\d+',v) and tuple(map(int,v.split('.')))>=(28,0,0))
    d.call(['pull','--platform','linux/amd64',IMAGE],timeout=240)
    image=d.inspect('image',IMAGE);need(image['Os']=='linux' and image['Architecture']=='amd64'
         and any(x.endswith('@'+IMAGE_DIGEST) for x in image.get('RepoDigests',[]))
         and image['Id']==IMAGE_CONFIG and not image['Config'].get('Volumes') and not image['Config'].get('ExposedPorts')
         and not image['Config'].get('Entrypoint') and image['Config'].get('Cmd')==['python3']
         and 'PYTHON_VERSION=3.12.16' in image['Config'].get('Env',[]))
    return image['Id'],driver

BRIDGE_PROBE_BODY=b'''import base64,hashlib,sys,socket
stage="source"
try:
 if len(sys.argv)!=5:raise ValueError()
 raw=base64.b64decode(sys.argv[1],validate=True)
 if not (0<len(raw)<=65536 and hashlib.sha256(raw).hexdigest()==sys.argv[2]):raise ValueError()
 relay={"__name__":"fixture_relay","__file__":"relay.py"}
 exec(compile(raw,"relay.py","exec"),relay)
 stage="namespace"
 relay["assert_namespace"](sys.argv[3],sys.argv[4])
 stage="listener"
 relay["assert_java_listener"]()
 stage="loopback_echo"
 payload=b"TLC-SYNTHETIC-BRIDGE"
 with socket.create_connection(("127.0.0.1",25565),timeout=2) as c:
  c.settimeout(2);c.sendall(payload);result=b""
  while len(result)<len(payload):
   part=c.recv(len(payload)-len(result))
   if not part:raise ValueError()
   result+=part
  if result!=payload:raise ValueError()
 print("TLC_BRIDGE_NAMESPACE_ECHO_PASS",flush=True)
except Exception:
 print("TLC_BRIDGE_PROBE_REFUSED "+stage,flush=True)
 raise SystemExit(2)
'''

def bridge_probe(d,cid,relay,ip,gateway):
    # No relay listener or host publication: exact relay namespace/listener
    # guards plus real loopback synthetic echo inside the owned container.
    command=inline_args(BRIDGE_PROBE_BODY,hashlib.sha256(BRIDGE_PROBE_BODY).hexdigest(),'probe.py',
                        [encoded(relay,RELAY_SHA),RELAY_SHA,ip,gateway])
    result=d.capture(['exec','--user','10000:10000',cid,'python3',*command],timeout=10)
    if result.returncode:
        reason=failure_marker(result.stdout,result.stderr,b'TLC_BRIDGE_PROBE_REFUSED ',
                             {b'source',b'namespace',b'listener',b'loopback_echo'})
        if reason is not None:raise FixtureRefusal('bridge_probe_'+reason)
        if b'TLC_INLINE_REFUSED' in result.stdout.splitlines()+result.stderr.splitlines():raise FixtureRefusal('bridge_probe_inline_refused')
        raise FixtureRefusal('bridge_probe_cli'+known_code(result.returncode)+'_'+start_hint(result.stderr))
    if result.stdout.splitlines()!=[b'TLC_BRIDGE_NAMESPACE_ECHO_PASS'] or result.stderr:
        raise FixtureRefusal('bridge_probe_output')

PROBE_BODY=b'''import os,socket,fcntl,select,threading,ipaddress,hashlib,base64,sys
stage="uid"
try:
 if os.getuid()!=10000 or os.getgid()!=10000:raise ValueError()
 stage="namespace"
 if {n for _,n in socket.if_nameindex()}!={"lo"}:raise ValueError()
 stage="source"
 if len(sys.argv)!=5:raise ValueError()
 for name,encoded,want in (("relay.py",sys.argv[1],sys.argv[2]),("echo.py",sys.argv[3],sys.argv[4])):
  raw=base64.b64decode(encoded,validate=True)
  if not (0<len(raw)<=65536 and hashlib.sha256(raw).hexdigest()==want):raise ValueError()
  compile(raw,name,"exec")
 stage="loopback"
 with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as s:
  s.bind(("127.0.0.1",25565));s.listen(1)
 print("TLC_PYTHON_PROBE_PASS",flush=True)
except Exception:
 print("TLC_PYTHON_PROBE_REFUSED "+stage,flush=True)
 raise SystemExit(2)
'''

def python_probe(d,image_id,relay,echo):
    # Same reviewed image, network none, no publication and no host mount.
    # Prove exact bytes can be decoded, compiled and loopback-bound as uid10000.
    nonce=uuid.uuid4().hex;name='tlc-py-'+nonce;cid=None
    need(d.inspect('container',name,True) is None)
    command=inline_args(PROBE_BODY,hashlib.sha256(PROBE_BODY).hexdigest(),'probe.py',
                        [encoded(relay,RELAY_SHA),RELAY_SHA,encoded(echo,ECHO_SHA),ECHO_SHA])
    try:
        args=['container','create','--platform','linux/amd64','--name',name,'--label',LABEL+'='+nonce,
              '--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--no-healthcheck',
              '--user','10000:10000','--memory','128m','--pids-limit','32','--cpus','0.5',
              '--tmpfs','/data:rw,noexec,nosuid,nodev,size=16m','--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=16m',
              *LOG_ARGS,'--entrypoint','python3',IMAGE,*command]
        cid=d.call(args).decode('ascii').strip();need(HEX64.fullmatch(cid))
        c=d.inspect('container',cid);need(owned(c,cid,name,nonce,'container') and c['Image']==image_id
             and c['HostConfig']['NetworkMode']=='none' and not c['HostConfig']['PortBindings']
             and c['HostConfig']['ReadonlyRootfs'] is True and c['HostConfig']['CapDrop']==['ALL']
             and c['Config']['Entrypoint']==['python3'] and c['Config']['User']=='10000:10000'
             and c['Config']['Cmd']==command and c['Config'].get('Healthcheck',{}).get('Test')==['NONE'])
        tmpfs_only(c['HostConfig'],c['Mounts'])
        try:log_config(c['HostConfig'])
        except (ValueError,KeyError,TypeError):raise FixtureRefusal('python_probe_logging')
        result=d.capture(['container','start','-a',cid],timeout=20)
        state=d.inspect('container',cid)['State']
        if result.returncode or state['ExitCode']!=0:
            diagnostic=result_reason('probe',result,state)
            print('TLC_CLOSED_TRANSPORT_DIAG '+diagnostic,flush=True)
            reason=failure_marker(result.stdout,result.stderr,b'TLC_PYTHON_PROBE_REFUSED ',{b'uid',b'namespace',b'source',b'loopback'})
            if reason is not None:raise FixtureRefusal('python_probe_'+reason)
            if b'TLC_INLINE_REFUSED' in result.stdout.splitlines()+result.stderr.splitlines():raise FixtureRefusal('python_probe_inline_refused')
            raise FixtureRefusal(diagnostic)
        if result.stdout.splitlines()!=[b'TLC_PYTHON_PROBE_PASS'] or result.stderr or state['Running']:
            raise FixtureRefusal('python_probe_attach_output')
    finally:
        c=d.inspect('container',cid or name,True)
        if c is not None:
            owned_id=cid or c['Id'];need(HEX64.fullmatch(owned_id) and owned(c,owned_id,name,nonce,'container'))
            if c['State']['Running']:
                d.call(['container','stop','--time','5',owned_id],timeout=12)
                c=d.inspect('container',owned_id);need(owned(c,owned_id,name,nonce,'container') and not c['State']['Running'])
            d.call(['container','rm',owned_id])

def main():
    stage='dispatch';phase='none'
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
            root=Path(td).resolve();config=setup_config(root)
            d=Docker(config)
            try:iid,default_driver=engine(d)
            except FixtureRefusal as refused:stage=refused.reason;raise
            print('TLC_CLOSED_TRANSPORT_PROGRESS exact_image_verified',flush=True)
            print('TLC_CLOSED_TRANSPORT_PROGRESS default_log_'+default_driver.replace('-','_'),flush=True)
            stage='image_python_probe'
            gate(os.environ,event_payload(os.environ))
            try:python_probe(d,iid,relay,echo)
            except FixtureRefusal as refused:stage=refused.reason;raise
            print('TLC_CLOSED_TRANSPORT_PROGRESS python_inline_loopback_verified',flush=True)
            for phase in ('published_expiry',):
                stage='one_shot_deadline'
                gate(os.environ,event_payload(os.environ))
                print('TLC_CLOSED_TRANSPORT_PHASE_BEGIN '+phase,flush=True)
                fixture=Fixture(d,iid,relay,echo,phase)
                try:
                    if fixture.published:fixture.prove(phase=='published_expiry')
                    else:fixture.prove_bridge()
                except Exception:
                    stage=fixture.stage
                    print('TLC_CLOSED_TRANSPORT_PRIMARY_REFUSED phase='+phase+' stage='+stage,flush=True)
                    raise
                finally:
                    try:fixture.cleanup()
                    except Exception:
                        stage='owned_cleanup';raise
                print('TLC_CLOSED_TRANSPORT_PHASE_PASS '+phase+(' published=1' if fixture.published else ' published=0 namespace_echo=1'),flush=True)
        print('TLC_CLOSED_LINUX_TRANSPORT_EXPIRY_PASS synthetic_echo=1 java_game=0 players=0 windows=0 auth=0 cleanup=1',flush=True)
        return 0
    except Exception:
        print('TLC_CLOSED_LINUX_TRANSPORT_REFUSED stage='+stage+' phase='+phase,flush=True);return 2

if __name__=='__main__':raise SystemExit(main())

"""Additive WAITING-only topology candidate. No entrypoint, no runtime on import.
Exact native source/secure-profile guards are unchanged. Standard IPv4 NAT is
not an outbound destination allowlist. Do not arm before dedicated review.
"""
import ipaddress,json,os,re,subprocess,time
import smoke_build as s

BRIDGE_ARMED=False
# Source-level explicit acceptance of ordinary unrestricted NAT in a genuinely
# disposable isolated hosted runner. Never supplied by player/env/remote input.
APPROVED_EGRESS_SCOPE=None
EGRESS_SCOPE='reviewed_disposable_nat_not_destination_filtered'
OPTIONS={
 'com.docker.network.bridge.enable_icc':'false',
 'com.docker.network.bridge.gateway_mode_ipv4':'nat',
 'com.docker.network.bridge.host_binding_ipv4':'127.0.0.1',
 'com.docker.network.bridge.enable_ip_masquerade':'true',
}
SESSION_LABEL='org.tlc.waiting.session'
SCOPE_LABEL='org.tlc.waiting.scope'
SCOPE='closed-effective-secure-zero-actor'
DOCKER=['docker','--context','default']
HEX64=re.compile(r'[a-f0-9]{64}')
HEX32=re.compile(r'[a-f0-9]{32}')
RFC1918=tuple(ipaddress.IPv4Network(x) for x in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))
def need(v,gate):s.need(v,gate)
def labels(session):
    need(type(session) is str and HEX32.fullmatch(session) is not None,'session')
    return {SESSION_LABEL:session,SCOPE_LABEL:SCOPE}
def network_name(session):
    labels(session);return 'tlc-unified-waiting-'+session
def subnet(s):
    n=ipaddress.IPv4Network(s,strict=True)
    need(str(n)==s and 16<=n.prefixlen<=29 and any(n.subnet_of(base) for base in RFC1918),'private_subnet')
    return n
def network_create_args(session,network,gateway):
    """Pure owned caller plan; not executed here. Caller must ensure no subnet overlap."""
    n=subnet(network);g=ipaddress.IPv4Address(gateway)
    need(str(g)==gateway and g in n and g not in (n.network_address,n.broadcast_address),'gateway')
    return DOCKER+['network','create','--driver','bridge','--ipv4=true','--ipv6=false','--internal=false','--attachable=false',
      '--subnet',str(n),'--gateway',gateway,*[arg for k,v in OPTIONS.items() for arg in ('--opt',k+'='+v)],
      *[arg for k,v in labels(session).items() for arg in ('--label',k+'='+v)],network_name(session)]
def network_receipt(session,network_id,network,gateway):
    # ID must be the actual successful response of the controlled create in
    # the same disposable one-shot; caller must never use a player's network.
    need(type(network_id) is str and HEX64.fullmatch(network_id) is not None,'network_id')
    network_create_args(session,network,gateway)
    return {'session':session,'id':network_id,'name':network_name(session),'subnet':network,'gateway':gateway}

def check_local_engine(context,info):
    need(type(context) is list and len(context)==1 and context[0]['Name']=='default'
      and context[0]['Endpoints']['docker']['Host']=='unix:///var/run/docker.sock','local_context')
    need(info['OSType']=='linux' and info.get('Swarm',{}).get('LocalNodeState')=='inactive','linux_engine')
    m=re.fullmatch(r'(\d+)\.(\d+)\.(\d+)',info['ServerVersion'])
    need(m is not None and tuple(map(int,m.groups()))>=(28,0,0),'engine_version')

def inspect_network(doc,receipt,container=None,running=False):
    """Return exact peer only after verifying network/receipt and no other peers."""
    need(receipt==network_receipt(receipt['session'],receipt['id'],receipt['subnet'],receipt['gateway']),'network_receipt')
    need(doc['Id']==receipt['id'] and doc['Name']==receipt['name'] and doc['Scope']=='local' and doc['Driver']=='bridge'
      and doc['EnableIPv4'] is True and doc['EnableIPv6'] is False and doc['Internal'] is False and doc['Attachable'] is False
      and doc['Ingress'] is False and doc['Labels']==labels(receipt['session']) and doc['Options']==OPTIONS,'network_scope')
    ipam=doc['IPAM'];need(ipam['Driver']=='default' and not ipam.get('Options') and len(ipam['Config'])==1,'ipam')
    cfg=ipam['Config'][0];need(cfg.get('Subnet')==receipt['subnet'] and cfg.get('Gateway')==receipt['gateway']
      and not (set(cfg)-{'Subnet','Gateway','IPRange','AuxiliaryAddresses'}) and not cfg.get('IPRange') and not cfg.get('AuxiliaryAddresses'),'ipam')
    peers=doc['Containers'] or {}
    need(type(peers) is dict and (container is None or HEX64.fullmatch(container)),'network_peers')
    want={container} if running else set()
    # Created-but-not-running and stopped containers may have no attached endpoint.
    need(set(peers)==want,'network_peers')
    if not running:return None
    peer=peers[container];n=subnet(receipt['subnet']);ipv4=ipaddress.IPv4Interface(peer['IPv4Address'])
    need(peer['IPv6Address']=='' and HEX64.fullmatch(peer['EndpointID']) and ipv4.network==n
      and ipv4.ip not in (n.network_address,n.broadcast_address,ipaddress.IPv4Address(receipt['gateway'])),'network_endpoint')
    return {'endpoint':peer['EndpointID'],'ip':str(ipv4.ip),'gateway':receipt['gateway'],'prefix':n.prefixlen}

def docker_spec(root,info,image,network):
    # Reuse the closed spec, changing exactly its one network argument and
    # adding the owned label and strict IPv4 preference. No port or relay.
    spec=s.docker_spec(root,info,image);need(spec.count('--network=none')==1,'docker_spec')
    spec[spec.index('--network=none')]='--network='+network['id']
    at=spec.index('--network='+network['id'])+1
    spec[at:at]=[arg for k,v in labels(network['session']).items() for arg in ('--label',k+'='+v)]
    spec[spec.index('-Xms1G'):spec.index('-Xms1G')]=['-Djava.net.preferIPv4Stack=true']
    return DOCKER+spec[1:]

def inspect_container(doc,root,image,receipt,expected_cmd,peer=None):
    """Reject publication/proxy/env/privilege/topology drift; not a firewall proof."""
    h=doc['HostConfig'];m=doc['Mounts'];b=[v for v in m if v['Type']=='bind'];other=[v for v in m if v['Type']!='bind']
    cfg=doc['Config'];net=doc['NetworkSettings'];ports=net.get('Ports') or {}
    need(doc['Image']==image and h['NetworkMode'] in (receipt['id'],receipt['name']) and not h.get('PortBindings')
      and not h.get('PublishAllPorts') and all(not v for v in ports.values()) and not h['Privileged']
      and h['ReadonlyRootfs'] and h['CapDrop']==['ALL'] and h['SecurityOpt'] in (['no-new-privileges'],['no-new-privileges:true'])
      and cfg['User']==f'{os.getuid()}:{os.getgid()}' and cfg['WorkingDir']=='/data/play' and cfg['Entrypoint']==['java']
      and all(cfg['Labels'].get(k)==v for k,v in labels(receipt['session']).items())
      and len(b)==1 and b[0]['Source']==str(root) and b[0]['Destination']=='/data/play' and b[0]['RW'] is True
      and len(other)<=1 and all(v['Type']=='tmpfs' and v['Destination']=='/tmp' for v in other)
      and h.get('Tmpfs')=={'/tmp':'rw,noexec,nosuid,size=64m'} and s.bounded_json_log(h),'container_scope')
    # No host-supplied proxy, credentials, or JVM environment injection.
    forbidden=re.compile(r'(?:PROXY|TOKEN|PASSWORD|SECRET|CREDENTIAL|AUTH_CONFIG|JAVA_TOOL_OPTIONS|JDK_JAVA_OPTIONS|_JAVA_OPTIONS|CLASSPATH|GITHUB_)',re.I)
    for row in cfg.get('Env',[]):
        k,sep,v=row.partition('=');need(sep=='=' and not (v and forbidden.search(k)),'container_env')
    need(cfg['Cmd']==expected_cmd and cfg['Cmd'].count('-Djava.net.preferIPv4Stack=true')==1,'java_scope')
    networks=net['Networks'] or {}
    if peer is None:
        # Docker may retain the configured network record without a live endpoint.
        need(set(networks)<= {receipt['name']},'container_network')
        for endpoint in networks.values():
            need(endpoint.get('NetworkID') in ('',receipt['id']) and not endpoint.get('EndpointID')
              and not endpoint.get('IPAddress') and not endpoint.get('GlobalIPv6Address'),'container_network')
    else:
        need(set(networks)=={receipt['name']},'container_network')
        endpoint=networks[receipt['name']]
        need(endpoint['NetworkID']==receipt['id'] and endpoint['EndpointID']==peer['endpoint'] and endpoint['IPAddress']==peer['ip']
          and endpoint['IPPrefixLen']==peer['prefix'] and endpoint['Gateway']==peer['gateway']
          and not endpoint['GlobalIPv6Address'] and not endpoint.get('IPv6Gateway'),'container_endpoint')

def inspect_listeners(raw,port=s.PORT):
    """Native namespace listener evidence without emitting addresses or rows."""
    need(len(raw)<=1<<20 and b'local_address' in raw,'listener_table')
    matches=[]
    for line in raw.splitlines():
        fields=line.split()
        if not fields or fields[0]==b'sl':continue
        need(len(fields)>=4 and fields[0].endswith(b':') and re.fullmatch(rb'[A-Fa-f0-9]{2}',fields[3]),'listener_row')
        if fields[3].upper()!=b'0A':continue
        addr,sep,p=fields[1].partition(b':')
        need(sep==b':' and len(addr) in (8,32) and re.fullmatch(rb'[A-Fa-f0-9]+',addr) and re.fullmatch(rb'[A-Fa-f0-9]{4}',p),'listener_address')
        addr=addr.upper();is_v4=len(addr)==8
        loopback=(addr[-2:]==b'7F') if is_v4 else addr==b'00000000000000000000000001000000'
        need(loopback,'unexpected_listener')
        if int(p,16)==port:matches.append((is_v4,addr))
    need(matches==[(True,b'0100007F')],'java_listener')

def bound_export_info(info,approved):
    # prepare_waiting returned these from the exact validated pinned proof;
    # reject drift independently before creating any runtime container.
    schema,source,run,proof=s.lineage(info)
    need(type(approved) is dict and approved.get('source_commit')==source
      and approved.get('source_run')==run and approved.get('proof_sha256')==proof
      and str(approved.get('schema',1))==schema
      and ((schema=='1' and set(approved)=={'proof_sha256','source_commit','source_run'})
        or (schema=='2' and set(approved)=={'proof_sha256','source_commit','source_run','schema','stations'} and approved['stations']==11)),'export_lineage')

def run_bridge_waiting(root,info,host,entries,lib,network):
    """Owned already-created bridge only. No account login, whitelist add, port or relay."""
    need(BRIDGE_ARMED and s.ARMED and s.APPROVED_EXPORT is not None and s.APPROVED_IMAGE is not None
      and APPROVED_EGRESS_SCOPE==EGRESS_SCOPE,'activation')
    bound_export_info(info,s.APPROVED_EXPORT)
    # Only from a fresh owned hosted runner/wrapper, not a personal daemon.
    need(os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
      and os.environ.get('RUNNER_OS')=='Linux' and os.environ.get('GITHUB_REPOSITORY')=='Braoux/Minecraft---The-Lost-Civilization'
      and os.environ.get('GITHUB_ACTOR')=='Braoux' and os.environ.get('GITHUB_TRIGGERING_ACTOR')=='Braoux'
      and os.environ.get('GITHUB_RUN_ATTEMPT')=='1','owned_runner')
    need(root.is_absolute() and root.resolve()==root and root.stat().st_uid==os.getuid() and (root.stat().st_mode&0o777)==0o700,'root_scope')
    need(not (root/'native-reports').is_symlink() and not list((root/'native-reports').iterdir()),'report_root')
    env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'}
    def command(args):
        raw=subprocess.check_output(args,stdin=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=env,timeout=20)
        need(len(raw)<=1<<20,'docker_output');return raw
    def inspect(cid):return s.exact_json(command(DOCKER+['inspect',cid]))[0]
    def netdoc():return s.exact_json(command(DOCKER+['network','inspect',network['id']]))[0]
    check_local_engine(s.exact_json(command(DOCKER+['context','inspect','default'])),s.exact_json(command(DOCKER+['info','--format','{{json .}}'])))
    inspect_network(netdoc(),network)
    spec=docker_spec(root,info,s.APPROVED_IMAGE,network);expected_cmd=spec[spec.index(s.APPROVED_IMAGE)+1:]
    cid=command(spec).decode('ascii').strip();need(HEX64.fullmatch(cid),'container_id')
    proc=None
    try:
        inspect_network(netdoc(),network);doc=inspect(cid);need(doc['Id']==cid,'container_id');inspect_container(doc,root,s.APPROVED_IMAGE,network,expected_cmd)
        log=root/'bridge-smoke-private.log';began=time.monotonic();sent=False
        with log.open('xb') as out:
            proc=subprocess.Popen(DOCKER+['start','-ai',cid],stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,env=env,close_fds=True)
            while proc.poll() is None:
                need(time.monotonic()-began<180 and log.stat().st_size<=s.CAP,'smoke_budget')
                doc=inspect(cid);need(doc['Id']==cid,'container_id');running=doc['State']['Running'] is True
                # Require exact one peer during the live JVM. No other peers
                # at any observed check; an unexpected transition is a refusal.
                peer=inspect_network(netdoc(),network,cid,running)
                inspect_container(doc,root,s.APPROVED_IMAGE,network,expected_cmd,peer)
                s.q.c.live_world_budget(root/s.WORLD)
                with log.open('rb') as inp:raw=inp.read(s.CAP+1)
                marks=s.native_marks(raw,partial=True);need(marks is not None,'native_refusal')
                if marks==[s.WAITING] and not sent:
                    need(running and peer is not None,'live_waiting')
                    inspect_listeners(command(DOCKER+['exec','--user',f'{os.getuid()}:{os.getgid()}',cid,'/bin/sh','-c','set -e; cat /proc/net/tcp; if [ -e /proc/net/tcp6 ]; then cat /proc/net/tcp6; fi']))
                    proc.stdin.write(b'stop\n');proc.stdin.flush();sent=True
                time.sleep(.5)
        with log.open('rb') as inp:raw=inp.read(s.CAP+1)
        final=inspect(cid);need(final['Id']==cid,'container_id');inspect_network(netdoc(),network);inspect_container(final,root,s.APPROVED_IMAGE,network,expected_cmd)
        need(s.waiting_pass(raw,proc.returncode,sent) and final['State']['ExitCode']==0 and not final['State']['Running'],'waiting_stop')
        need(s.exact_json((root/'ops.json').read_bytes())==[] and s.exact_json((root/'whitelist.json').read_bytes())==[] and not list((root/'native-reports').iterdir()),'zero_actor')
        s.q.inventory(root);s.q.check_runtime(root,host,lib,entries,'union')
    finally:
        try:subprocess.run(DOCKER+['rm','-f',cid],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=env,timeout=30,check=True)
        finally:
            if proc is not None and proc.poll() is None:
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=10)
        # The caller owns pre-created network cleanup; confirm no observed
        # foreign peer and never remove a network on behalf of this helper.
        inspect_network(netdoc(),network)
    print('TLC_NATIVE_PLAYER_BRIDGE_SMOKE waiting=1 clean_stop=1 players=0 ready=0 journal=0 release=0 egress_destination_filter=0',flush=True)

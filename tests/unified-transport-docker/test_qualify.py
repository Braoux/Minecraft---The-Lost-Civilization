"""Offline-only guard/ownership/topology contract tests. Never call Docker."""
import copy
from datetime import datetime,timezone
import subprocess
import os
import stat
import socket
import errno
import time
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import qualify as q

N='a'*32;NID='b'*64;CID='c'*64;IID='sha256:'+'d'*64
NAME='tlc-tx-'+N

NOW=datetime(2026,12,24,12,0,0,tzinfo=timezone.utc)
BASE='a'*40;HEAD='b'*40

def env():
    return dict(GITHUB_ACTIONS='true',RUNNER_ENVIRONMENT='github-hosted',RUNNER_OS='Linux',RUNNER_ARCH='X64',
         GITHUB_EVENT_NAME='push',GITHUB_RUN_ATTEMPT='1',GITHUB_REF=q.REF,
         GITHUB_REPOSITORY=q.REPO,GITHUB_REPOSITORY_OWNER='Braoux',GITHUB_ACTOR='Braoux',GITHUB_TRIGGERING_ACTOR='Braoux',
         GITHUB_SHA=HEAD,TLC_TRANSPORT_SOURCE=BASE,TLC_TRANSPORT_DEADLINE='2026-12-24T12:30:00Z',
         TLC_TRANSPORT_ARMED=q.SEALED,TLC_TRANSPORT_WRAPPER=q.WRAPPER)

def payload():
    return {'created':False,'deleted':False,'forced':False,'ref':q.REF,'before':BASE,'after':HEAD,
        'repository':{'full_name':q.REPO},'sender':{'login':'Braoux'},'head_commit':{'id':HEAD},'commits':[{'id':HEAD}]}

def echo_command():
    return q.inline_args(q.sha(q.HERE/'echo.py',q.ECHO_SHA),q.ECHO_SHA,'echo.py')

def example(command):
    net={'Id':NID,'Name':NAME,'Driver':'bridge','Scope':'local','EnableIPv4':True,'EnableIPv6':False,
        'Internal':False,'Ingress':False,'Labels':{q.LABEL:N},'Options':q.OPTIONS.copy(),'Containers':{CID:{'EndpointID':'peer','IPv4Address':'172.21.1.2/24','IPv6Address':''}},
        'IPAM':{'Config':[{'Gateway':'172.21.1.1','Subnet':'172.21.1.0/24'}]}}
    c={'Id':CID,'Name':'/'+NAME,'State':{'Running':True},'Image':IID,
       'Config':{'Image':q.IMAGE,'User':'10000:10000','Labels':{q.LABEL:N},'Entrypoint':['python3'],'Cmd':copy.deepcopy(command),'Healthcheck':{'Test':['NONE']}},
       'HostConfig':{'NetworkMode':NID,'Privileged':False,'PublishAllPorts':False,'ReadonlyRootfs':True,'CapDrop':['ALL'],
                   'CapAdd':None,'SecurityOpt':['no-new-privileges'],'Devices':[],'PidMode':'','PortBindings':copy.deepcopy(q.MAPPING),
                   'Memory':256<<20,'PidsLimit':64,'NanoCpus':500000000,
                   'LogConfig':{'Type':'json-file','Config':{'max-size':'1m','max-file':'1'}},
                   'Tmpfs':{'/data':'rw,noexec,nosuid,nodev,size=16m','/tmp':'rw,noexec,nosuid,nodev,size=16m'}},
       'Mounts':[],
       'NetworkSettings':{'Ports':copy.deepcopy(q.MAPPING),'Networks':{NAME:{'NetworkID':NID,
                                 'EndpointID':'peer','IPAddress':'172.21.1.2','IPPrefixLen':24,'Gateway':'172.21.1.1','GlobalIPv6Address':''}}}}
    return net,c

class Gates(unittest.TestCase):
    def test_exact_push_gate(self):
        q.gate(env(),payload(),NOW)
        for k,v in [('RUNNER_ENVIRONMENT','self-hosted'),('GITHUB_EVENT_NAME','pull_request'),('GITHUB_RUN_ATTEMPT','2'),
                    ('GITHUB_REF','refs/heads/feature'),('GITHUB_ACTOR','thirdparty'),('GITHUB_TRIGGERING_ACTOR','thirdparty'),
                    ('GITHUB_REPOSITORY','other/repo'),('GITHUB_SHA','main'),('TLC_TRANSPORT_ARMED','UNSEALED'),
                    ('TLC_TRANSPORT_SOURCE','0'*40),('TLC_TRANSPORT_SOURCE',HEAD),('TLC_TRANSPORT_DEADLINE','1970-01-01T00:00:00Z'),
                    ('TLC_TRANSPORT_DEADLINE','2026-12-24T15:00:00Z'),('TLC_TRANSPORT_WRAPPER','other.yml')]:
            e=env();e[k]=v
            with self.assertRaises(ValueError):q.gate(e,payload(),NOW)
        for k,v in [('created',True),('deleted',True),('forced',True),('before','f'*40),('after','f'*40),('ref','refs/heads/main'),
                    ('sender',{'login':'thirdparty'}),('repository',{'full_name':'other/repo'}),('head_commit',{'id':'f'*40}),
                    ('commits',[{'id':HEAD},{'id':'f'*40}])]:
            event=payload();event[k]=v
            with self.assertRaises(ValueError):q.gate(env(),event,NOW)
    def test_real_git_sole_child_and_clean_worktree(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()
            def git(*args):
                return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.DEVNULL,timeout=5).decode().strip()
            git('init','-q');git('config','user.name','Synthetic');git('config','user.email','fixture@example.invalid')
            git('config','commit.gpgsign','false')
            (root/'source.txt').write_text('base')
            git('add','source.txt');git('commit','-qm','base');base=git('rev-parse','HEAD')
            wrapper=root/q.WRAPPER;wrapper.parent.mkdir(parents=True);wrapper.write_text('fixture')
            git('add',q.WRAPPER);git('commit','-qm','sole wrapper')
            head=git('rev-parse','HEAD');e=env();e.update(TLC_TRANSPORT_SOURCE=base,GITHUB_SHA=head)
            q.checkout_binding(root,e)
            (root/'untracked.txt').write_text('refuse')
            with self.assertRaises(ValueError):q.checkout_binding(root,e)
            (root/'untracked.txt').unlink()
            (root/'source.txt').write_text('changed')
            with self.assertRaises(ValueError):q.checkout_binding(root,e)
            git('add','source.txt');git('commit','-qm','modification')
            e.update(TLC_TRANSPORT_SOURCE=head,GITHUB_SHA=git('rev-parse','HEAD'))
            with self.assertRaises(ValueError):q.checkout_binding(root,e)
    def test_exact_topology(self):
        command=echo_command()
        n,c=example(command)
        self.assertEqual(q.topology(n,c,NID,CID,N,IID,command),('172.21.1.2','172.21.1.1'))
        changes=[
            lambda n,c:n['Containers'].update({'f'*64:{}}),
            lambda n,c:n['Options'].update({'com.docker.network.bridge.enable_icc':'true'}),
            lambda n,c:n['Options'].update({'com.docker.network.bridge.trusted_host_interfaces':'eth0'}),
            lambda n,c:n.update(EnableIPv6=True),
            lambda n,c:n['Labels'].update({q.LABEL:'foreign'}),
            lambda n,c:c['HostConfig']['PortBindings']['25566/tcp'][0].update(HostIp='0.0.0.0'),
            lambda n,c:c['NetworkSettings']['Ports'].update({'25565/tcp':[{'HostIp':'127.0.0.1','HostPort':'25565'}]}),
            lambda n,c:c['HostConfig'].update(Privileged=True),
            lambda n,c:c['Config'].update(Entrypoint=['/start']),
            lambda n,c:c['Config'].update(Healthcheck={'Test':['CMD','mc-health']}),
            lambda n,c:c['Config'].update(User='0'),
            lambda n,c:c['Mounts'].append({'Type':'volume','Destination':'/data'}),
            lambda n,c:c['HostConfig'].update(Binds=['/private:/fixture:ro']),
            lambda n,c:c['HostConfig'].update(Mounts=[{'Type':'bind','Target':'/fixture','Source':'/private'}]),
            lambda n,c:c['Mounts'].append({'Type':'bind','Destination':'/fixture'}),
            lambda n,c:c['Config']['Cmd'].__setitem__(3,'tampered'),
            lambda n,c:c['NetworkSettings']['Networks'][NAME].update(IPAddress='8.8.8.8'),
            lambda n,c:c['NetworkSettings']['Networks'][NAME].update(EndpointID='wrong'),
            lambda n,c:c['HostConfig'].update(CapDrop=[]),
        ]
        for change in changes:
            n,c=example(command);change(n,c)
            with self.assertRaises(ValueError):q.topology(n,c,NID,CID,N,IID,command)
    def test_bounded_json_modes_exact_same_security(self):
        command=echo_command()
        bridge=q.container_args(NID,NAME,N,command,False)
        published=q.container_args(NID,NAME,N,command,True)
        diff=published.copy();i=diff.index('--publish');del diff[i:i+2]
        self.assertEqual(diff,bridge)
        self.assertNotIn('--publish',bridge)
        self.assertEqual(published[published.index('--publish')+1],'127.0.0.1:25565:25566/tcp')
        self.assertEqual(q.LOG_ARGS,['--log-driver','json-file','--log-opt','max-size=1m','--log-opt','max-file=1'])
        for args in (bridge,published):
            for flag in ('--read-only','--cap-drop','--security-opt','--user','--memory','--pids-limit','--cpus','--no-healthcheck'):
                self.assertIn(flag,args)
            self.assertNotIn('--mount',args)
            self.assertEqual(args[args.index('--log-driver'):args.index('--log-driver')+len(q.LOG_ARGS)],q.LOG_ARGS)
        self.assertEqual(list(q.MODES),['published_expiry'])
        n,c=example(command);c['HostConfig']['PortBindings']={};c['NetworkSettings']['Ports']={}
        self.assertEqual(q.topology(n,c,NID,CID,N,IID,command,False),('172.21.1.2','172.21.1.1'))
        c['NetworkSettings']['Ports']=copy.deepcopy(q.MAPPING)
        with self.assertRaises(ValueError):q.topology(n,c,NID,CID,N,IID,command,False)
        c['NetworkSettings']['Ports']={}
        for invalid in ({'Type':'local','Config':{'max-size':'1m','max-file':'1'}},
                        {'Type':'json-file','Config':{}},
                        {'Type':'json-file','Config':{'max-size':'-1','max-file':'1'}},
                        {'Type':'json-file','Config':{'max-size':'1m','max-file':'9'}},
                        {'Type':'json-file','Config':{'max-size':'1m','max-file':'1','env':'SECRET'}}):
            c['HostConfig']['LogConfig']=invalid
            with self.assertRaises(ValueError):q.topology(n,c,NID,CID,N,IID,command,False)

    def test_cleanup_exact_identity(self):
        n,c=example(echo_command())
        self.assertTrue(q.owned(n,NID,NAME,N,'network'));self.assertTrue(q.owned(c,CID,NAME,N,'container'))
        self.assertFalse(q.owned(n,'e'*64,NAME,N,'network'))
        self.assertFalse(q.owned(c,CID,NAME,'foreign','container'))
        c['Config']['Labels'][q.LABEL]='foreign'
        self.assertFalse(q.owned(c,CID,NAME,N,'container'))
    def test_host_scope_no_wildcard(self):
        with patch.object(q,'host_listeners',return_value=[]):q.host_port_scope()
        with patch.object(q,'host_listeners',return_value=[('/proc/net/tcp','0100007F:63DD')]):q.host_port_scope()
        for row in ('00000000:63DD','0200007F:63DD'):
            with patch.object(q,'host_listeners',return_value=[('/proc/net/tcp',row)]):
                with self.assertRaises(ValueError):q.host_port_scope()
    def test_real_loopback_time_wait_and_live_port_refusal(self):
        # Ephemeral loopback only. Active close by server leaves a kernel
        # TIME_WAIT on its local port; the original strict bind can fail.
        listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
        listener.bind(('127.0.0.1',0));host=listener.getsockname();listener.listen(1)
        try:
            with self.assertRaises(q.FixtureRefusal) as e:q.host_port_free(host,max_wait=0)
            self.assertEqual(e.exception.reason,'host_port_listener')
            client=socket.create_connection(host,timeout=2);server,_=listener.accept()
            try:
                server.shutdown(socket.SHUT_WR);self.assertEqual(client.recv(1),b'')
            finally:
                client.close();server.close()
        finally:listener.close()
        # The local TCP state may take a few milliseconds to transition.
        end=time.monotonic()+1
        while time.monotonic()<end:
            records=q.host_port_records(host[1])
            if records and all(state=='06' for _,_,state in records):break
            time.sleep(.01)
        self.assertTrue(records)
        self.assertTrue(all(state=='06' for _,_,state in records))
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as fresh:
            with self.assertRaises(OSError) as exc:fresh.bind(host)
            self.assertEqual(exc.exception.errno,errno.EADDRINUSE)
        with self.assertRaises(q.FixtureRefusal) as e:q.host_port_free(host,max_wait=0)
        self.assertEqual(e.exception.reason,'host_port_time_wait_timeout')
    def test_bound_port_unknown_refusal(self):
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as held:
            held.bind(('127.0.0.1',0));host=held.getsockname()
            with self.assertRaises(q.FixtureRefusal) as e:q.host_port_free(host,max_wait=0)
            self.assertIn(e.exception.reason,('host_port_bind_in_use_unknown','host_port_live_socket'))
    def test_fixed_diagnostics_without_raw_output(self):
        running={'Running':True,'OOMKilled':False,'ExitCode':0,'Error':'','StartedAt':'2026-12-24T12:00:00Z'}
        exited={'Running':False,'OOMKilled':False,'ExitCode':2,'Error':'','StartedAt':'2026-12-24T12:00:00Z'}
        self.assertEqual(q.echo_state(running,b'TLC_ECHO_READY\n',b''),'ready')
        self.assertEqual(q.echo_state(running,b'',b''),'pending')
        self.assertEqual(q.echo_state(exited,b'TLC_ECHO_REFUSED bind\n',b''),'echo_helper_bind')
        self.assertEqual(q.echo_state(exited,b'',b'TLC_ECHO_REFUSED bind\n'),'echo_helper_bind')
        self.assertEqual(q.echo_state(exited,b'',b'TLC_INLINE_REFUSED\n'),'echo_inline_refused')
        self.assertEqual(q.echo_state(exited,b'private arbitrary text',b''),'echo_process_exit2')
        self.assertEqual(q.echo_state(dict(exited,OOMKilled=True),b'',b''),'echo_process_oom')
        self.assertEqual(q.echo_state(running,b'private arbitrary text',b''),'echo_unexpected_output')
        for raw,want in [(b'failed to bind host port 127.0.0.1:25565','port_hint'),
                         (b'failed to create endpoint private id','network_endpoint_hint'),
                         (b'permission denied /private/path','permission_hint'),
                         (b'OCI runtime exec private path','oci_generic_hint'),
                         (b'unknown flag --private','argument_hint'),
                         (b'SyntaxError: private code','syntax_hint'),
                         (b'OCI runtime create failed: error during container init: failed to mount /private','mount_hint'),
                         (b'OCI runtime create failed: failed to write cgroup private','cgroup_hint'),
                         (b'failed to set up container networking: iptables command failed','firewall_hint'),
                         (b'failed to initialize logging driver private','logging_hint'),
                         (b'error during container init: sysctl net.example failed','sysctl_hint'),
                         (b'OCI runtime create failed: unspecified private','oci_create_hint'),
                         (b'unknown sensitive payload','unclassified')]:
            self.assertEqual(q.start_hint(raw),want)
        self.assertEqual(q.logs_hint(b'configured logging driver does not support reading'),'driver_hint')
        self.assertEqual(q.logs_hint(b'synthetic raw text'),'unclassified')
        self.assertEqual(q.failure_marker(b'',b'TLC_PYTHON_PROBE_REFUSED source\n',b'TLC_PYTHON_PROBE_REFUSED ',{b'source'}),'source')
        self.assertIsNone(q.failure_marker(b'',b'TLC_PYTHON_PROBE_REFUSED private\n',b'TLC_PYTHON_PROBE_REFUSED ',{b'source'}))
    def test_cli_and_process_exit_classification(self):
        not_started={'Running':False,'OOMKilled':False,'ExitCode':0,'Error':'','StartedAt':'0001-01-01T00:00:00Z'}
        actual={'Running':False,'OOMKilled':False,'ExitCode':126,'Error':'','StartedAt':'2026-12-24T12:00:00Z'}
        cpp=lambda code,err=b'':subprocess.CompletedProcess([],code,b'',err)
        self.assertEqual(q.result_reason('probe',cpp(125,b'invalid argument'),not_started),'probe_cli125_procnostart_argument_hint')
        self.assertEqual(q.result_reason('probe',cpp(126),actual),'probe_cli126_procexit126_unclassified')
        self.assertEqual(q.result_reason('probe',cpp(127),not_started),'probe_cli127_procnostart_unclassified')
        self.assertEqual(q.result_reason('probe',cpp(0),dict(actual,ExitCode=2)),'probe_cli0_procexit2_unclassified')
    def test_inline_exact_bytes_argv_and_tamper(self):
        # Actual Python execution with public synthetic bytes only, no socket.
        raw=b'import sys;print(sys.argv[1:])'
        digest=q.hashlib.sha256(raw).hexdigest()
        args=q.inline_args(raw,digest,'probe.py',['one','two'])
        self.assertNotIn('\n',q.BOOTSTRAP)
        proc=subprocess.run([sys.executable,*args],capture_output=True,timeout=2)
        self.assertEqual((proc.returncode,proc.stdout,proc.stderr),(0,b"['one', 'two']\n",b''))
        tampered=args.copy();tampered[4]='0'*64
        proc=subprocess.run([sys.executable,*tampered],capture_output=True,timeout=2)
        self.assertEqual((proc.returncode,proc.stdout,proc.stderr),(2,b'TLC_INLINE_REFUSED\n',b''))
        with self.assertRaises(ValueError):q.inline_args(raw,'0'*64,'probe.py')
        with self.assertRaises(ValueError):q.inline_args(raw,digest,'unknown.py')
        # Execute the exact reviewed relay only against a knowingly false
        # namespace/binding: refusal happens before any listener is opened.
        relay=q.sha(q.RELAY,q.RELAY_SHA)
        args=q.inline_args(relay,q.RELAY_SHA,'relay.py',['--expected-ip','192.0.2.1','--gateway','192.0.2.2'])
        proc=subprocess.run([sys.executable,*args],capture_output=True,timeout=2)
        self.assertEqual((proc.returncode,proc.stdout,proc.stderr),(2,b'TLC_TRANSPORT_REFUSED\n',b''))
        for raw in (relay,q.sha(q.HERE/'echo.py',q.ECHO_SHA),q.PROBE_BODY,q.BRIDGE_PROBE_BODY):compile(raw,'fixture','exec')
        # Actual execution of bridge witness only against false namespace:
        # exact relay assert_namespace refuses before any socket exchange.
        args=q.inline_args(q.BRIDGE_PROBE_BODY,q.hashlib.sha256(q.BRIDGE_PROBE_BODY).hexdigest(),'probe.py',
                           [q.encoded(relay,q.RELAY_SHA),q.RELAY_SHA,'192.0.2.1','192.0.2.2'])
        proc=subprocess.run([sys.executable,*args],capture_output=True,timeout=2)
        self.assertEqual((proc.returncode,proc.stdout,proc.stderr),(2,b'TLC_BRIDGE_PROBE_REFUSED namespace\n',b''))
    def test_private_config_no_source_mount(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve();was=os.umask(0o077)
            try:config=q.setup_config(root)
            finally:os.umask(was)
            self.assertEqual(stat.S_IMODE(config.stat().st_mode),0o700)
            self.assertEqual(stat.S_IMODE(root.stat().st_mode),0o700)
            self.assertEqual(list(root.iterdir()),[config])
    def test_real_bounded_diagnostic_pipe(self):
        with tempfile.TemporaryDirectory() as td:
            cfg=q.Docker(Path(td))
            cfg.base=[sys.executable,'-c','import sys;print("fixed");print("synthetic",file=sys.stderr)']
            out=cfg.capture([],timeout=2)
            self.assertEqual((out.returncode,out.stdout,out.stderr),(0,b'fixed\n',b'synthetic\n'))
            cfg.base=[sys.executable,'-c','print("x"*70000)']
            with self.assertRaises(q.FixtureRefusal) as e:cfg.capture([],timeout=2)
            self.assertEqual(e.exception.reason,'diagnostic_output_bound')
            cfg.base=[sys.executable,'-c','import time;time.sleep(2)']
            with self.assertRaises(q.FixtureRefusal) as e:cfg.capture([],timeout=.1)
            self.assertEqual(e.exception.reason,'diagnostic_cli_timeout')
    def test_source_pins_and_no_auto_runtime(self):
        q.sha(q.RELAY,q.RELAY_SHA);q.sha(q.HERE/'echo.py',q.ECHO_SHA)
        workflow=(q.HERE/'unified-transport-docker-expiry-once.yml.example').read_text()
        self.assertIn('push:',workflow)
        self.assertNotIn('pull_request:',workflow);self.assertNotIn('workflow_dispatch:',workflow)
        self.assertIn('persist-credentials: false',workflow)
        self.assertIn('fetch-depth: 2',workflow)
        self.assertEqual(workflow.count('0'*40),2)
        self.assertIn('1970-01-01T00:00:00Z',workflow)
        self.assertIn('UNSEALED',workflow);self.assertIn(q.REF.removeprefix('refs/heads/'),workflow)
        for file in (q.RELAY,q.HERE/'echo.py',q.HERE/'qualify.py',q.HERE/'test_qualify.py'):
            self.assertIn(q.hashlib.sha256(file.read_bytes()).hexdigest()+'  '+str(file.relative_to(q.ROOT)),workflow)
        self.assertFalse((q.ROOT/'.github/workflows/unified-transport-docker-manual.yml').exists())
        source=(q.HERE/'qualify.py').read_text()
        for token in ('--no-healthcheck','--read-only','--cap-drop','--user','--host','unix:///var/run/docker.sock','--entrypoint','python3','host_port_scope'):
            self.assertIn(token,source)
        self.assertNotIn('docker prune',source);self.assertNotIn('apt-get',source)
        self.assertNotIn("'--mount'",source);self.assertNotIn('/fixture/',source)
        self.assertNotIn("'--log-driver','local'",source);self.assertIn('*LOG_ARGS',source)
        self.assertIn("for phase in ('published_expiry',):",source)
        self.assertIn('TLC_CLOSED_LINUX_TRANSPORT_EXPIRY_PASS',source)
        with tempfile.TemporaryDirectory() as td:
            cfg=q.Docker(Path(td));self.assertNotIn('DOCKER_HOST',cfg.env);self.assertNotIn('GITHUB_TOKEN',cfg.env)

if __name__=='__main__':unittest.main()

"""Offline-only guard/ownership/topology contract tests. Never call Docker."""
import copy
from datetime import datetime,timezone
import subprocess
import os
import stat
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

def example(scratch):
    net={'Id':NID,'Name':NAME,'Driver':'bridge','Scope':'local','EnableIPv4':True,'EnableIPv6':False,
        'Internal':False,'Ingress':False,'Labels':{q.LABEL:N},'Options':q.OPTIONS.copy(),'Containers':{CID:{'EndpointID':'peer','IPv4Address':'172.21.1.2/24','IPv6Address':''}},
        'IPAM':{'Config':[{'Gateway':'172.21.1.1','Subnet':'172.21.1.0/24'}]}}
    c={'Id':CID,'Name':'/'+NAME,'State':{'Running':True},'Image':IID,
       'Config':{'Image':q.IMAGE,'User':'10000:10000','Labels':{q.LABEL:N},'Entrypoint':['python3'],'Cmd':['-B','/fixture/echo.py'],'Healthcheck':{'Test':['NONE']}},
       'HostConfig':{'NetworkMode':NID,'Privileged':False,'PublishAllPorts':False,'ReadonlyRootfs':True,'CapDrop':['ALL'],
                   'CapAdd':None,'SecurityOpt':['no-new-privileges'],'Devices':[],'PidMode':'','PortBindings':copy.deepcopy(q.MAPPING),
                   'Memory':256<<20,'PidsLimit':64,'NanoCpus':500000000,
                   'Tmpfs':{'/data':'rw,noexec,nosuid,nodev,size=16m','/tmp':'rw,noexec,nosuid,nodev,size=16m'}},
       'Mounts':[{'Type':'bind','Source':str(scratch),'Destination':'/fixture','RW':False}],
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
        scratch=Path('/tmp/fixture')
        n,c=example(scratch)
        self.assertEqual(q.topology(n,c,NID,CID,N,IID,scratch),('172.21.1.2','172.21.1.1'))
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
            lambda n,c:c['NetworkSettings']['Networks'][NAME].update(IPAddress='8.8.8.8'),
            lambda n,c:c['NetworkSettings']['Networks'][NAME].update(EndpointID='wrong'),
            lambda n,c:c['HostConfig'].update(CapDrop=[]),
        ]
        for change in changes:
            n,c=example(scratch);change(n,c)
            with self.assertRaises(ValueError):q.topology(n,c,NID,CID,N,IID,scratch)
    def test_cleanup_exact_identity(self):
        n,c=example(Path('/tmp/fixture'))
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
    def test_fixed_diagnostics_without_raw_output(self):
        running={'Running':True,'OOMKilled':False,'ExitCode':0,'Error':''}
        exited={'Running':False,'OOMKilled':False,'ExitCode':2,'Error':''}
        self.assertEqual(q.echo_state(running,b'TLC_ECHO_READY\n',b''),'ready')
        self.assertEqual(q.echo_state(running,b'',b''),'pending')
        self.assertEqual(q.echo_state(exited,b'TLC_ECHO_REFUSED bind\n',b''),'echo_helper_bind')
        self.assertEqual(q.echo_state(exited,b'',b"python: can't open file '/private/test': Permission denied"),'echo_script_permission')
        self.assertEqual(q.echo_state(exited,b'',b"python: can't open file '/private/test': No such file"),'echo_script_missing')
        self.assertEqual(q.echo_state(exited,b'private arbitrary text',b''),'echo_process_exit_2')
        self.assertEqual(q.echo_state(dict(exited,OOMKilled=True),b'',b''),'echo_process_oom')
        self.assertEqual(q.echo_state(running,b'private arbitrary text',b''),'echo_unexpected_output')
        for raw,want in [(b'failed to bind host port 127.0.0.1:25565','port_hint'),
                         (b'failed to create endpoint private id','network_hint'),
                         (b'permission denied /private/path','mount_or_permission_hint'),
                         (b'OCI runtime exec private path','exec_or_runtime_hint'),
                         (b'unknown sensitive payload','unclassified')]:
            self.assertEqual(q.start_hint(raw),want)
        self.assertEqual(q.logs_hint(b'configured logging driver does not support reading'),'driver_hint')
        self.assertEqual(q.logs_hint(b'synthetic raw text'),'unclassified')
    def test_umask_mount_source_modes(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()
            was=os.umask(0o077)
            try:
                # The prior mkdir-only behavior really does create 0700,
                # not traversable by another UID. Revised helper corrects it.
                old=root/'prior';old.mkdir(mode=0o755)
                self.assertEqual(stat.S_IMODE(old.stat().st_mode),0o700)
                config,scratch=q.setup_files(root,b'fixture relay',b'fixture echo')
            finally:os.umask(was)
            self.assertEqual(stat.S_IMODE(config.stat().st_mode),0o700)
            self.assertEqual(stat.S_IMODE(scratch.stat().st_mode),0o755)
            self.assertEqual(stat.S_IMODE(root.stat().st_mode),0o711)
            self.assertEqual(stat.S_IMODE((scratch/'echo.py').stat().st_mode),0o444)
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
        workflow=(q.HERE/'unified-transport-docker-diagnostic-once.yml.example').read_text()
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
        with tempfile.TemporaryDirectory() as td:
            cfg=q.Docker(Path(td));self.assertNotIn('DOCKER_HOST',cfg.env);self.assertNotIn('GITHUB_TOKEN',cfg.env)

if __name__=='__main__':unittest.main()

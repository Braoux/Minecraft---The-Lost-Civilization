import copy,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import bridge_waiting as b
import smoke_build as s

class Bridge(unittest.TestCase):
 def setUp(self):
    self.receipt=b.network_receipt('a'*32,'b'*64,'172.28.0.0/24','172.28.0.1')
    r=self.receipt
    self.net={'Id':r['id'],'Name':r['name'],'Scope':'local','Driver':'bridge','EnableIPv4':True,'EnableIPv6':False,
        'Internal':False,'Attachable':False,'Ingress':False,'Labels':b.labels(r['session']),'Options':dict(b.OPTIONS),
        'IPAM':{'Driver':'default','Options':None,'Config':[{'Subnet':r['subnet'],'Gateway':r['gateway']}]},'Containers':{}}
 def test_bridge_create_pins(self):
    args=b.network_create_args('a'*32,'172.28.0.0/24','172.28.0.1')
    self.assertIn('--ipv4=true',args);self.assertIn('--ipv6=false',args);self.assertIn('--internal=false',args)
    self.assertIn('com.docker.network.bridge.enable_icc=false',args)
    self.assertIn('com.docker.network.bridge.gateway_mode_ipv4=nat',args)
    for network in ('192.0.2.0/24','172.28.0.1/24','::1/128','0.0.0.0/0'):
        with self.assertRaises((s.Refused,ValueError)):b.network_create_args('a'*32,network,'172.28.0.1')
 def test_exact_network_no_peers_then_one(self):
    self.assertIsNone(b.inspect_network(self.net,self.receipt))
    cid='c'*64
    self.net['Containers']={cid:{'EndpointID':'d'*64,'IPv4Address':'172.28.0.2/24','IPv6Address':''}}
    with self.assertRaises(s.Refused):b.inspect_network(self.net,self.receipt)
    self.assertEqual(b.inspect_network(self.net,self.receipt,cid,True),{'endpoint':'d'*64,'ip':'172.28.0.2','gateway':'172.28.0.1','prefix':24})
    self.net['Containers']['e'*64]={}
    with self.assertRaises(s.Refused):b.inspect_network(self.net,self.receipt,cid,True)
 def test_network_refuses_drift(self):
    for k,v in [('EnableIPv6',True),('EnableIPv4',False),('Driver','host'),('Internal',True),('Id','f'*64),('Labels',{}),('Ingress',True),('Attachable',True)]:
        n=copy.deepcopy(self.net);n[k]=v
        with self.assertRaises(s.Refused):b.inspect_network(n,self.receipt)
    for k,v in [('com.docker.network.bridge.enable_icc','true'),('com.docker.network.bridge.gateway_mode_ipv4','nat-unprotected'),('com.docker.network.bridge.trusted_host_interfaces','eth0')]:
        n=copy.deepcopy(self.net);n['Options'][k]=v
        with self.assertRaises(s.Refused):b.inspect_network(n,self.receipt)
 def test_local_engine(self):
    c=[{'Name':'default','Endpoints':{'docker':{'Host':'unix:///var/run/docker.sock'}}}]
    info={'OSType':'linux','ServerVersion':'28.4.0','Swarm':{'LocalNodeState':'inactive'}}
    b.check_local_engine(c,info)
    for key,value in [('OSType','windows'),('ServerVersion','27.9.9'),('Swarm',{'LocalNodeState':'active'})]:
        with self.assertRaises(s.Refused):b.check_local_engine(c,dict(info,**{key:value}))
    with self.assertRaises(s.Refused):b.check_local_engine([{'Name':'default','Endpoints':{'docker':{'Host':'tcp://remote:2375'}}}],info)
 def test_container_exact_scope_and_no_publish(self):
    with tempfile.TemporaryDirectory() as td,patch.object(s.os,'getuid',return_value=1000),patch.object(s.os,'getgid',return_value=1000):
        root=Path(td).resolve();image='sha256:'+'1'*64
        info={'world':str(uuid.uuid4()),'session':str(uuid.uuid4()),'names':'FixtureOnly','host_sha256':'2'*64,'export_schema':2,'export_commit':'a'*40,'export_run':'123','export_proof_sha256':'b'*64}
        approved={'schema':2,'stations':11,'source_commit':'a'*40,'source_run':'123','proof_sha256':'b'*64}
        b.bound_export_info(info,approved)
        for key,value in [('export_schema',1),('export_commit','c'*40),('export_run','124'),('export_proof_sha256','d'*64)]:
            with self.assertRaises(s.Refused):b.bound_export_info(dict(info,**{key:value}),approved)
        args=b.docker_spec(root,info,image,self.receipt)
        self.assertIn('--network='+self.receipt['id'],args);self.assertNotIn('--network=none',args)
        self.assertNotIn('--publish',args);self.assertNotIn('--privileged',args);self.assertIn('-Djava.net.preferIPv4Stack=true',args)
        self.assertEqual(args[args.index('--log-driver'):args.index('--log-driver')+6],['--log-driver','json-file','--log-opt','max-size=1m','--log-opt','max-file=1'])
        self.assertIn('-Dtlc.unified.player.exportSchema=2',args);self.assertIn('-Dtlc.unified.player.exportSource='+'a'*40,args)
        self.assertIn('-Dtlc.unified.player.exportRun=123',args);self.assertIn('-Dtlc.unified.player.exportProof='+'b'*64,args)
        cmd=args[args.index(image)+1:];r=self.receipt
        doc={'Image':image,'HostConfig':{'NetworkMode':r['id'],'PortBindings':{},'PublishAllPorts':False,'Privileged':False,
          'ReadonlyRootfs':True,'CapDrop':['ALL'],'SecurityOpt':['no-new-privileges'],'Tmpfs':{'/tmp':'rw,noexec,nosuid,size=64m'},
          'LogConfig':{'Type':'json-file','Config':{'max-size':'1m','max-file':'1'}}},
          'Mounts':[{'Type':'bind','Source':str(root),'Destination':'/data/play','RW':True}],
          'Config':{'User':'1000:1000','WorkingDir':'/data/play','Entrypoint':['java'],'Labels':b.labels(r['session']),'Env':['HOME=/data/play/home'],'Cmd':cmd},
          'NetworkSettings':{'Ports':{},'Networks':{r['name']:{'NetworkID':r['id'],'EndpointID':'','IPAddress':'','GlobalIPv6Address':''}}}}
        b.inspect_container(doc,root,image,r,cmd)
        peer={'endpoint':'d'*64,'ip':'172.28.0.2','gateway':'172.28.0.1','prefix':24}
        doc['NetworkSettings']['Networks'][r['name']].update({'EndpointID':peer['endpoint'],'IPAddress':peer['ip'],'Gateway':peer['gateway'],'IPPrefixLen':24})
        b.inspect_container(doc,root,image,r,cmd,peer)
        for key,value in [('Ports',{'25586/tcp':[{'HostIp':'127.0.0.1','HostPort':'25586'}]}),('Networks',{})]:
            bad=copy.deepcopy(doc);bad['NetworkSettings'][key]=value
            with self.assertRaises(s.Refused):b.inspect_container(bad,root,image,r,cmd,peer)
        for logger in ({'Type':'local','Config':{'max-size':'1m','max-file':'1'}},{'Type':'json-file','Config':{}},
                       {'Type':'json-file','Config':{'max-size':'1m','max-file':1}},
                       {'Type':'json-file','Config':{'max-size':'1m','max-file':'1','env':'PRIVATE'}}):
            bad=copy.deepcopy(doc);bad['HostConfig']['LogConfig']=logger
            with self.assertRaises(s.Refused):b.inspect_container(bad,root,image,r,cmd,peer)
        bad=copy.deepcopy(doc);bad['Config']['Env'].append('HTTPS_PROXY=http://private')
        with self.assertRaises(s.Refused):b.inspect_container(bad,root,image,r,cmd,peer)
        bad=copy.deepcopy(doc);bad['Config']['Cmd'].insert(0,'-Dauthlib.test=bad')
        with self.assertRaises(s.Refused):b.inspect_container(bad,root,image,r,cmd,peer)
 def test_actual_listener_parser(self):
    head=b' sl local_address rem_address st\n';port=f'{s.PORT:04X}'.encode('ascii')
    row=b' 0: 0100007F:'+port+b' 00000000:0000 0A\n'
    dns=b' 1: 0B00007F:1122 00000000:0000 0A\n'
    b.inspect_listeners(head+row+dns)
    for bad in (head+row.replace(b'0100007F',b'00000000'),head+row+row,head+dns,head+row+b' 2: 00000000:1234 00000000:0000 0A\n'):
        with self.assertRaises(s.Refused):b.inspect_listeners(bad)
 def test_summary_after_cleanup(self):
    src=Path(b.__file__).read_text();self.assertLess(src.index('finally:\n        try:subprocess.run'),src.index("print('TLC_NATIVE_PLAYER_BRIDGE_SMOKE"))
 def test_inert(self):
    with self.assertRaises(s.Refused):b.run_bridge_waiting(None,None,None,None,None,None)
if __name__=='__main__':unittest.main()

"""Pure mock and source checks, zero Docker/native activity."""
import contextlib,importlib.util,sys,pathlib,tempfile,types,unittest,dataclasses
from unittest.mock import patch
B=pathlib.Path(__file__).parent
def load(name,p):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
W=load('watch',B/'ground-reset-watch.py');L=load('launch',B/'ground-launch-v2.py')
O=W.Observation('a'*64,'b'*32,'started','engine','volume',('file','hash'),True);C=dataclasses.replace(O,running=False)
class Backend:
 def __init__(self,states,request=True):self.states=iter(states);self.request=request;self.events=[];self.depth=0
 @contextlib.contextmanager
 def lock(self):
  self.depth+=1;self.events.append('lock')
  try:yield
  finally:self.depth-=1;self.events.append('unlock')
 def observe(self):assert self.depth==1;self.events.append('observe');return next(self.states)
 def initial(self,p):assert self.depth==1;self.events.append('initial')
 def closed_request(self,p):assert self.depth==1;self.events.append('closed_request');return self.request
 def fresh(self,p,d):assert self.depth==1;self.events.append('fresh')
def run(b):return W.Supervisor(b,clock=lambda:1,sleep=lambda x:None).run()
class Test(unittest.TestCase):
 def test_locked(self):
  self.assertFalse(L.SOURCE_READY);self.assertFalse(L.DOCKER_PATH_QUALIFIED);self.assertEqual(W.LAUNCHER_SHA,'UNSEALED')
  with self.assertRaises(W.Hold):W.load_launcher(B/'ground-launch-v2.py')
 def test_one_reset(self):
  b=Backend([O,O,C]);self.assertEqual(run(b),'reset_ready');self.assertEqual(b.events.count('fresh'),1);self.assertEqual(b.events.count('initial'),1)
 def test_normal_stop(self):
  b=Backend([O,C],False);self.assertEqual(run(b),'normal_stop');self.assertNotIn('fresh',b.events)
 def test_stale(self):
  for field,value in [('cid','c'*64),('nonce','d'*32),('started','new'),('engine','new'),('volume','new'),('config',('file','changed'))]:
   b=Backend([O,dataclasses.replace(C,**{field:value})]);self.assertRaises(W.Hold,run,b);self.assertNotIn('fresh',b.events)
 def test_already_stopped(self):
  b=Backend([C]);self.assertRaises(W.Hold,run,b);self.assertNotIn('fresh',b.events)
 def test_timeout_and_cancel(self):
  b=Backend([O]);times=iter([0,1,1,W.LIMIT_SECONDS+1]);self.assertRaises(W.Hold,W.Supervisor(b,clock=lambda:next(times),sleep=lambda x:None).run);self.assertNotIn('fresh',b.events)
  b=Backend([O]);self.assertRaises(KeyboardInterrupt,W.Supervisor(b,clock=lambda:0,sleep=lambda x:(_ for _ in ()).throw(KeyboardInterrupt())).run);self.assertNotIn('fresh',b.events)
 def test_error_no_fresh(self):
  class F(Backend):
   def closed_request(self,p):raise W.Hold('not clean')
  b=F([O,C]);self.assertRaises(W.Hold,run,b);self.assertNotIn('fresh',b.events)
 def test_host_contract(self):
  s=(B/'GroundPlayerHost.java').read_text();self.assertIn('ACTIVATION_REVIEWED=false',s);self.assertIn('if(level.getGameTime()<=pendingTick)return',s);self.assertIn('getPlayerCount()!=1',s);self.assertIn('schema=2\\narchive_sha256=',s);self.assertIn('nonce="+generationNonce+"\\n',s)
  self.assertLess(s.index('f.force(true);}',s.index('Path requestPath')),s.index('TLC_GROUND_RESET_V2_COMMITTED'));self.assertLess(s.index('TLC_GROUND_RESET_V2_COMMITTED'),s.index('server.halt(false);',s.index('TLC_GROUND_RESET_V2_COMMITTED')))
 def test_receipt_v2(self):
  cid='a'*64;nonce='b'*32;uid='11111111-2222-3333-4444-555555555555';m={'nonce':nonce,'uuid':uid};row={'Config':{'Labels':{'com.tlc.nonce':nonce}}};good='schema=2\narchive_sha256='+L.ARCHIVE_SHA256+'\nuuid='+uid+'\nnonce='+nonce+'\n';logs='TLC_GROUND_RESET_V2_COMMITTED\nStopping server\nAll dimensions are saved\n'
  for receipt,events,expected in [(good,logs,True),('ABSENT',logs,False),(good.replace(nonce,'c'*32),logs,None),(good,logs.replace('TLC_GROUND_RESET_V2_COMMITTED\n',''),None),(good,logs+logs,None),(good,logs.replace('All dimensions are saved\n',''),None)]:
   with patch.object(L,'check_closed',return_value=row),patch.object(L,'reset_receipt',return_value=receipt),patch.object(L,'run',return_value=types.SimpleNamespace(stdout=events,stderr='')):
    if expected is None:self.assertRaises(L.Refused,L.reset_requested,cid,m)
    else:self.assertEqual(L.reset_requested(cid,m),expected)
 def test_transaction_order_no_delete(self):
  class FakeG:
   def __init__(self):self.actions=[];self.IMAGE_VALIDATED=False;self.current=None
   def source_guard(self,p):self.actions.append('source');return {'uuid':'u'}
   def create_volume(self,n):self.new=n;self.actions.append('volume')
   def prepare_fresh(self,*a):self.actions.append('prepare')
   def verify_root(self,*a,**kw):self.actions.append('verify')
   def attached(self,*a):self.actions.append('attached')
   def volume(self,n):self.actions.append('retained');return True
   def run(self,args,**kw):self.actions.append(tuple(args))
   def container(self):return None
   def create(self,m,p):self.actions.append('create');return 'f'*64
   def ready(self,*a):self.actions.append('ready')
   def inspect_owned(self,cid,nonce):self.actions.append(('cleanup_inspect',cid,nonce));return {'State':{'Running':True}}
   def clean_stop(self,cid):self.actions.append(('cleanup_stop',cid))
  class B(W.DockerBackend):
   def __init__(self,g):self.g=g;self.n=0
   def config(self):return O.config,[]
   def local_scope(self):return O.engine
   def volume_fingerprint(self,n):self.g.volume(n);return O.volume
   def local_image(self):pass
   def closed_request(self,p):self.n+=1;return True
   def observe(self):return dataclasses.replace(O,cid='f'*64,nonce=self.g.new,running=True)
  g=FakeG();backend=B(g)
  with patch.object(W.time,'monotonic',return_value=0):backend.fresh(O,100)
  self.assertEqual(backend.n,2);self.assertLess(g.actions.index('prepare'),g.actions.index(('docker','rm',O.cid)));self.assertLess(g.actions.index(('docker','rm',O.cid)),g.actions.index('create'));self.assertIn('retained',g.actions);self.assertNotIn('-v',[x for a in g.actions if isinstance(a,tuple) for x in a]);self.assertFalse(any(isinstance(a,tuple) and 'volume' in a and 'rm' in a for a in g.actions))
  for boundary in ('create','ready'):
   clock=[0];g=FakeG();backend=B(g);base=getattr(g,boundary)
   def late(*args,base=base):
    value=base(*args);clock[0]=100;return value
   setattr(g,boundary,late)
   with patch.object(W.time,'monotonic',side_effect=lambda:clock[0]):self.assertRaises(W.Hold,backend.fresh,O,100)
   self.assertEqual(g.actions.count(('cleanup_stop','f'*64)),1)
   self.assertEqual(('docker','start','f'*64) in g.actions,boundary=='ready')
   self.assertFalse(any(isinstance(a,tuple) and 'volume' in a and 'rm' in a for a in g.actions))
 def test_remaining_cli_budget(self):
  g=types.SimpleNamespace();calls=[];clock=[90]
  def run(args,**kw):calls.append(kw);return 'ok'
  g.run=run;b=object.__new__(W.DockerBackend);b.g=g
  with patch.object(W.time,'monotonic',side_effect=lambda:clock[0]):
   with b.bounded_calls(100):
    self.assertEqual(g.run(['docker','inspect'],timeout=60),'ok');self.assertEqual(calls[-1]['timeout'],10)
    clock[0]=100;self.assertRaises(W.Hold,g.run,['docker','start'])
  self.assertIs(g.run,run);self.assertEqual(len(calls),1)
 def test_prefetch_stale_and_failure_no_remove(self):
  class G:
   def __init__(self,fail):self.events=[];self.fail=fail
   def source_guard(self,p):return {}
   def create_volume(self,n):self.events.append('create_volume')
   def prepare_fresh(self,*a):
    self.events.append('prepare')
    if self.fail:raise W.Hold('prefetch')
   def verify_root(self,*a,**kw):self.events.append('verify')
   def run(self,args,**kw):self.events.append(tuple(args))
  class B(W.DockerBackend):
   def __init__(self,g):self.g=g;self.n=0
   def closed_request(self,p):self.n+=1;return self.n==1
   def config(self):return O.config,[]
   def local_image(self):pass
  for fail in (True,False):
   g=G(fail);backend=B(g)
   with patch.object(W.time,'monotonic',return_value=0):self.assertRaises(W.Hold,backend.fresh,O,100)
   self.assertNotIn(('docker','rm',O.cid),g.events)
if __name__=='__main__':unittest.main()

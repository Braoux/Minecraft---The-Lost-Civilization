"""Pure archive, launcher and smoke contract checks. No Docker or network."""
import base64,gzip,hashlib,importlib.util,io,json,pathlib,struct,subprocess,types,unittest,uuid
from unittest.mock import patch
B=pathlib.Path(__file__).resolve().parent
LAUNCH=B.parent.parent/'lab/playable/submarine415/sub415-launch.py'
def load(name,p):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
L=load('launch',LAUNCH);G=load('gate',B/'sub415_seed_gate.py');S=load('smoke',B/'sub415_docker_smoke.py')
UID=uuid.UUID('11111111-2222-3333-4444-555555555555');TICKETS=bytes.fromhex('0a00000a0004646174610900077469636b65747300000000000003000b4461746156657273696f6e00000f7300')
def page(ident=UID):
 payload=gzip.compress(b'\x0a\x00\x00\x0b\x00\x04uuid\x00\x00\x00\x04'+ident.bytes+b'\x00',mtime=0);p=bytearray(8192);struct.pack_into('>I',p,0,257);struct.pack_into('>IB',p,4096,len(payload)+1,0);p[4101:4101+len(payload)]=payload;return bytes(p)
class Tests(unittest.TestCase):
 def test_locked(self):
  self.assertFalse(L.SOURCE_READY);self.assertFalse(L.DOCKER_PATH_QUALIFIED)
  for player in (False,True):
   with self.assertRaises(L.Refused):L.source_guard(player)
 def test_activation_exact(self):
  original=LAUNCH.read_bytes();host='a'*64;active=S.stage_launcher(original,host)
  self.assertEqual(active.replace(b'SOURCE_READY=True',b'SOURCE_READY=False').replace(b"HOST_JAR_SHA256='"+host.encode()+b"'",b"HOST_JAR_SHA256='UNSEALED'"),original)
  self.assertIn(b'DOCKER_PATH_QUALIFIED=False',active)
  with self.assertRaises(ValueError):S.stage_launcher(original+b' ',host)
 def test_profile(self):
  m=L.inputs();self.assertEqual(len(m['world']),30);self.assertEqual(len(m['runtime']['libraries_sha256']),102)
  self.assertEqual(len(L.CORE),4);self.assertEqual(L.PORT,25583);self.assertEqual(L.WORLD,'tlc-sub415-station')
  self.assertEqual(L.props('smoke')['server-port'],'0');self.assertEqual(L.props('player')['server-ip'],'0.0.0.0')
  self.assertTrue(all(L.props(x)['gamemode']=='creative' and L.props(x)['enable-rcon']=='false' for x in ('player','smoke')))
 def test_page(self):
  self.assertEqual(G.nbt_uuid(G.canonical_page(page(),4096)[0][1]),UID)
  raw=bytearray(page());raw[-1]=1
  with self.assertRaises(ValueError):G.canonical_page(raw,4096)
  self.assertEqual(G.nbt_uuid(G.canonical_page(raw,4096,require_zero=False)[0][1]),UID)
  struct.pack_into('>I',raw,4,257)
  with self.assertRaises(ValueError):G.canonical_page(raw,4096,require_zero=False)
 def test_closed_storage(self):
  def response(payload):
   def mock(nonce,script,**kw):
    self.assertTrue(kw['readonly']);subprocess.run(['bash','-n'],input=script,text=True,check=True)
    return types.SimpleNamespace(stdout='\n'.join(base64.b64encode(x).decode() for x in payload)+'\n')
   return mock
  m={'nonce':'a'*32,'uuid':str(UID)};t=gzip.compress(TICKETS,mtime=0)
  with patch.object(L,'helper',response([page(),t,t,t])),patch.object(L,'HERE',B):L.closed_storage(m)
  for bad in ([page(uuid.UUID(int=1)),t,t,t],[page(),b'bad',t,t],[page(),t,t]):
   with patch.object(L,'helper',response(bad)),patch.object(L,'HERE',B):
    with self.assertRaises(Exception):L.closed_storage(m)
 def test_java_scope(self):
  with patch.object(L,'seed_receipt',return_value=str(UID)),patch.object(L,'check_bytes',return_value=b'fixture'):
   args=L.java_args('a'*32,'smoke');self.assertIn('-Dtlc.playerlab.sub415.player.root=/data/tlc-sub415-station-'+'a'*32,args)
   self.assertIn('-Dtlc.playerlab.sub415.player.nonce='+'a'*32,args);self.assertNotIn('-Dtlc.playerlab.sub415.player.control=',args)
 def test_no_reset_in_game(self):
  self.assertFalse(hasattr(L,'reset_requested'));self.assertIn('test ! -e reset.request',LAUNCH.read_text());self.assertNotIn('docker volume prune',LAUNCH.read_text())
 def test_manifest_paths(self):
  for bad in ('../escape','C:/x','/outside','foo/../x','CON'):
   with self.assertRaises(L.Refused):L.safe_member(bad)
if __name__=='__main__':unittest.main()

"""Synthetic parser/active-roster fixtures only; no native runtime."""
import gzip,hashlib,os,pathlib,struct,tempfile,unittest,uuid
import parse_ship_symmetric as p
import run_ship_symmetric as r
d=r.load_roster()
HERE=pathlib.Path(__file__).parent
U=uuid.UUID('11111111-2222-4333-8444-555555555555')
def named(t,n):b=n.encode('ascii');return bytes([t])+struct.pack('>H',len(b))+b
def nbt(fields):return gzip.compress(named(10,'')+b''.join(fields)+b'\0',mtime=0)
def ints(n,v):return named(11,n)+struct.pack('>i',len(v))+b''.join(struct.pack('>i',x) for x in v)
def longs(n,v):return named(12,n)+struct.pack('>i',len(v))+b''.join(struct.pack('>q',x) for x in v)
def integer(n,v):return named(3,n)+struct.pack('>i',v)
def compound(n,v):return named(10,n)+b''.join(v)+b'\0'
def holding():return nbt([ints('pointers',[(7<<16)|5])])
def body(u=U):return nbt([ints('uuid',struct.unpack('>4i',u.bytes)),compound('plot',[integer('plot_x',1),integer('plot_z',1)])])
def occupancy(bits):return nbt([compound('data',[longs('sub_level_occupancy',bits)]),integer('DataVersion',3955)])
def page(sector,records):
    out=bytearray(4096+sector*len(records))
    for i,(index,b) in enumerate(records.items()):
        n=4096//sector+i;struct.pack_into('>I',out,index*4,(n<<8)|1);struct.pack_into('>I',out,n*sector,len(b)+1);out[n*sector+5:n*sector+5+len(b)]=b
    return bytes(out)
class DiskTest(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.tmp.name).resolve();self.make(d.ORBIT)
 def tearDown(self):self.tmp.cleanup()
 def put(self,n,b):q=self.root/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
 def make(self,dim):
  self.put(dim+'sublevels/r.0.0.slvlr',page(128,{2:holding()}));self.put(dim+'sublevels/r.0.0.7.slvls',page(4096,{5:body()}));self.put(dim+d.OCC,occupancy([0,0,2]));self.put(d.SHARED,nbt([longs('occupancy',[0,0,2])]))
 def index(self):return {q.relative_to(self.root).as_posix():hashlib.sha256(q.read_bytes()).hexdigest() for q in self.root.rglob('*') if q.is_file()}
 def scan(self,dim=d.ORBIT):return d.scan(self.root,self.index(),U,dim)
 def test_valid(self):self.assertEqual(self.scan(),129)
 def test_duplicate(self):self.make('');self.assertRaises(d.Refused,self.scan)
 def test_wrong_dimension(self):self.assertRaises(d.Refused,self.scan,'')
 def test_wrong_identity(self):self.put(d.ORBIT+'sublevels/r.0.0.7.slvls',page(4096,{5:body(uuid.UUID(int=42))}));self.assertRaises(d.Refused,self.scan)
 def test_orphan(self):self.put(d.ORBIT+'sublevels/r.0.0.slvlr',page(128,{}));self.assertRaises(d.Refused,self.scan)
 def test_local_or_shared_duplicate(self):self.put(d.OCC,occupancy([0,0,2]));self.assertRaises(d.Refused,self.scan)
 def test_stale_not_active(self):
  # Historic unreferenced payload kept privately; active span header is empty.
  self.put('sublevels/r.0.0.7.slvls',bytes(4096)+b'x'*4096);self.assertEqual(self.scan(),129)
 def test_unknown_external(self):self.put('sublevels/r.0.0.7.s/1',b'unknown');self.assertRaises(d.Refused,self.scan)
class T(unittest.TestCase):
 def log(self,mode='seed',last=None):return ('\n'.join([p.N,'[15:42:00] [Server thread/INFO]: '+p.P+f'SCOPE mode={mode} players=0',p.MASS,last or p.SEED,'[Server thread/INFO]: Stopping server','[Server thread/INFO]: All dimensions are saved'])+'\n').encode()
 def test_parser(self):
  self.assertTrue(p.parse(self.log(),0,'seed')[0]);self.assertFalse(p.parse(self.log('cold'),0,'cold')[0])
  for raw in (self.log().replace(b'pilot=0',b'pilot=1'),self.log().replace(b'cutoff=1',b'cutoff=0'),self.log().replace(b'ascent=1',b'ascent=0'),self.log()+b'joined the game',self.log().replace(b'All dimensions are saved',b'not saved'),self.log(last=p.P+'REFUSED stage=ascent_gain'),self.log()+p.SEED.encode()):self.assertFalse(p.parse(raw,0,'seed')[0])
  self.assertFalse(p.parse(self.log(),1,'seed')[0]);self.assertEqual(p.diagnostic(b'NoSuchMethodError /private','1'),'phase=unknown signature=linkage')
 def test_scoped_diagnostic(self):
  scope=p.P+'SCOPE mode=seed players=0';diag=p.P+'DIAG failure=guard engine=no_signal fuel=full signal=zero lever=on motion=near burn=none mass=centered orientation=upright';ref=p.P+'REFUSED stage=ascent_ignition'
  raw=('\n'.join(['NoClassDefFoundError optional',p.N,scope,p.MASS,diag,ref,'Stopping server','All dimensions are saved'])+'\n').encode();ok,marks=p.parse(raw,0,'seed');self.assertFalse(ok);self.assertEqual(marks,[p.N,scope,p.MASS,diag,ref]);self.assertEqual(p.diagnostic(raw,0),'phase=native_scope signature=native_guard linkage_before_scope=1 linkage_after_scope=0')
  native=raw.replace(b'failure=guard',b'failure=linkage').replace(b'Stopping server',b'NoSuchMethodError\nStopping server');self.assertEqual(p.diagnostic(native,0),'phase=native_scope signature=native_linkage linkage_before_scope=1 linkage_after_scope=1')
  bad=raw.replace(b'engine=no_signal',b'engine=unbounded_name');self.assertEqual(p.parse(bad,0,'seed'),(False,[]))
  self.assertFalse(p.parse(self.log()+diag.encode(),0,'seed')[0]);self.assertFalse(p.parse(self.log().replace(p.MASS.encode()+b'\n',b''),0,'seed')[0])
 def test_mark(self):self.assertEqual(r.proof_marker((str(U)+'\n').encode()),U);self.assertRaises(RuntimeError,r.proof_marker,b'bad')
 def test_exact_activation(self):
  raw=(HERE/'ShipSymmetricProof.java').read_bytes();self.assertEqual(hashlib.sha256(r.activate(raw)).hexdigest(),r.ACTIVE);self.assertRaises(RuntimeError,r.activate,raw+b'\n')
 def test_scope_and_material(self):
  self.assertEqual(r.WORLD,'tlc-ship-symmetric');self.assertEqual(r.BRANCH,'refs/heads/ci/339-ship-symmetric-once-20261224');self.assertEqual(len(r.CLASS_NAMES),2);self.assertEqual(set(r.profile()),set(r.STOCK));self.assertEqual(len(r.STOCK),5);self.assertTrue(all(hashlib.sha256(path.read_bytes()).hexdigest()==digest for path,digest in r.PINS.items()))
  for token in ('--no-new-privs','--bounding-set=-all','env -i','ip -o -4 route show default','ip -o -6 route show default','-Dtlc.ship.symmetric.armed=true'):self.assertIn(token,r.NS)
 def test_exact_local_stock_when_available(self):
  path=os.environ.get('TLC_SHIP_SYMMETRIC_TEST_STOCK')
  if not path:self.skipTest('exact local artifacts not yet prefetched')
  root=pathlib.Path(path);self.assertTrue(all(r.verify_asset(a,(root/name).read_bytes()) for name,a in r.profile().items()));self.assertEqual(hashlib.sha256(r.nested_bytes(root/r.SABLE)).hexdigest(),r.NESTED_SHA);self.assertEqual(hashlib.sha256(r.nested_bytes(root/r.PONDER_OUTER,r.PONDER_OUTER,r.PONDER,r.PONDER_SIZE,r.PONDER_SHA)).hexdigest(),r.PONDER_SHA)
if __name__=='__main__':unittest.main()

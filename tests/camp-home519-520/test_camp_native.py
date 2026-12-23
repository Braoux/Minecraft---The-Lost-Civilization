"""Offline bounded runner/identity/receipt tests; never a game or network call."""
import hashlib,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
import parse_camp as p
import native_camp as n
a=n.archive
def good(mode="seed"):return [p.MARKS[mode][0],*[f"[Server thread/INFO] [STDOUT/]: [fr.tlc.camp.lab.CampHomeHost:1]: {m}" for m in p.MARKS[mode][1:]],"Stopping server","All dimensions are saved"]
def run(lines,rc=0,mode="seed"):return p.parse(("\n".join(lines)+"\n").encode(),rc,mode)
class Parse(unittest.TestCase):
 def test_seed(self):self.assertEqual(run(good()),(True,"PASS",3))
 def test_cold(self):self.assertEqual(run(good("cold"),mode="cold"),(True,"PASS",3))
 def test_cross_mode(self):self.assertFalse(run(good("cold"))[0])
 def test_duplicate(self):self.assertFalse(run(good()+[p.MARKS["seed"][2]])[0])
 def test_missing(self):self.assertFalse(run(good()[1:])[0])
 def test_wrong_order(self):self.assertFalse(run([good()[1],good()[0],*good()[2:]])[0])
 def test_actor(self):self.assertFalse(run(good()+["Fake joined the game"])[0])
 def test_nonzero(self):self.assertFalse(run(good(),1)[0])
 def test_no_save(self):self.assertFalse(run(good()[:-1])[0])
 def test_no_stop(self):self.assertFalse(run(good()[:-2]+good()[-1:])[0])
 def test_duplicate_save(self):self.assertFalse(run(good()+[good()[-1]])[0])
 def test_refused(self):self.assertEqual(run(good()[:1]+[p.P+"HOST_REFUSED stage=AUTH_CONFIG fixture=NONE"]),(False,"HOST_REFUSED_AUTH_CONFIG_NONE",1))
 def test_bad_marker(self):self.assertFalse(run(good()+["exception TLC_CAMP_SEED_CHECKED"])[0])
 def test_oversized(self):self.assertFalse(p.parse(b"x"*(p.MAX_LOG+1),0,"seed")[0])
 def test_closed_profile_mandatory(self):
  self.assertFalse(run([x for x in good() if "CLOSED_PROFILE" not in x])[0])
  self.assertFalse(run([x.replace("effective=not_tested","effective=1") for x in good()])[0])
  self.assertFalse(run([x.replace("actors=0","actors=1") for x in good()])[0])
 def test_player_capability_refused(self):
  self.assertFalse(run(good("seed"),mode="player")[0])
  self.assertFalse(run(good()+[p.P+"PLAYER_HOST_READY role_proof=0 gameplay_proof=0"])[0])
 def test_stage_bounded(self):
  self.assertFalse(run(good()[:1]+[p.P+"HOST_REFUSED stage=AUTH_CONFIG fixture=NONE extra"])[0])
  self.assertEqual(run(good()[:2]+[p.P+"HOST_REFUSED stage=INSTALL fixture=SHAPE"]),(False,"HOST_REFUSED_INSTALL_SHAPE",2))
 def test_cold_entity_stage(self):
  self.assertEqual(run(good("cold")[:2]+[p.P+"HOST_REFUSED stage=COLD_ENTITY_VERIFY fixture=ANIMAL_ID_NOT_LOADED"],mode="cold"),(False,"HOST_REFUSED_COLD_ENTITY_VERIFY_ANIMAL_ID_NOT_LOADED",2))
 def test_animal_stage_exact(self):
  for phase in ("ANIMAL_COUNT_LOW","ANIMAL_ID_NOT_LOADED","ANIMAL_ID_NOT_ALIVE","ANIMAL_OUTSIDE_REGION","ANIMAL_QUERY_MISMATCH","ANIMAL_COUNT_HIGH","ANIMAL_PEN_EMPTY","ANIMAL_PEN_MULTIPLE","ANIMAL_KIND","ANIMAL_ALIVE","ANIMAL_TYPE","ANIMAL_TAME","ANIMAL_OWNER","ANIMAL_PERSISTENCE","ANIMAL_AGE","ANIMAL_POSITION","ANIMAL_UUID"):
   self.assertEqual(run(good()[:2]+[p.P+"HOST_REFUSED stage=SETTLE_VERIFY fixture="+phase]),(False,"HOST_REFUSED_SETTLE_VERIFY_"+phase,2))
  self.assertFalse(run(good()[:2]+[p.P+"HOST_REFUSED stage=SETTLE_VERIFY fixture=ANIMAL_UUID private"])[0])
class Build(unittest.TestCase):
 def test_exact_fresh_trigger(self):
  self.assertEqual(n.BRANCH,'refs/heads/ci/519-camp-cold-loaded-once-20261223')
  self.assertEqual(n.WORKFLOW,'.github/workflows/camp519-cold-loaded-once.yml')

 def test_exact_activation(self):
  raw=(n.SRC/'CampHomeHost.java').read_bytes();active=n.activate(raw)
  self.assertEqual(active,raw.replace(b"ACTIVATION=false",b"ACTIVATION=true"))
  self.assertEqual(hashlib.sha256(active).hexdigest(),n.ACTIVATED)
  self.assertIn(b"ACTIVATION=false",(n.SRC/'CampHomeHost.java').read_bytes())
 def test_mutated_source_refused(self):
  with self.assertRaises(RuntimeError):n.activate((n.SRC/'CampHomeHost.java').read_bytes()+b"\n")
 def test_profile(self):
  q=n.properties('a'*32);self.assertEqual(q['server-ip'],'127.0.0.1');self.assertEqual(q['server-port'],'0')
  self.assertEqual(q['enforce-whitelist'],'true');self.assertEqual(q['enforce-secure-profile'],'true')
  self.assertEqual(q['gamemode'],'survival');self.assertEqual(q['difficulty'],'peaceful');self.assertEqual(q['spawn-animals'],'true');self.assertEqual(q['spawn-monsters'],'false');self.assertEqual(q['pvp'],'false')
 def test_recipe(self):
  from camp_fixture import build,canonical
  raw=canonical(build());self.assertEqual(len(raw),108293);self.assertEqual(hashlib.sha256(raw).hexdigest(),n.RECIPE)
class Marker(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name).resolve();self.nonce='a'*32
  self.a='00000000-0000-0000-0000-000000000001';self.b='00000000-0000-0000-0000-000000000002'
 def tearDown(self):self.t.cleanup()
 def marker(self,u,v):
  raw=f'TLC_CAMP_READY {self.nonce} {n.RECIPE}\n{u}\n{v}\n'.encode()
  (self.root/'.camp-ready').write_bytes(raw);return raw
 def test_private_identity(self):
  raw=self.marker(self.a,self.b);self.assertEqual(n.ready_marker(self.root,self.nonce),raw)
 def test_duplicate(self):
  self.marker(self.a,self.a)
  with self.assertRaises(RuntimeError):n.ready_marker(self.root,self.nonce)
 def test_wrong_nonce(self):
  self.marker(self.a,self.b)
  with self.assertRaises(RuntimeError):n.ready_marker(self.root,'b'*32)
 def test_noncanonical(self):
  self.marker(self.a,'arbitrary-private')
  with self.assertRaises(RuntimeError):n.ready_marker(self.root,self.nonce)
class Prefetch(unittest.TestCase):
 def invoke(self,poll,groups,budget=None,clock=None,code=0):
  proc=MagicMock(pid=1001,returncode=code);proc.poll.side_effect=poll
  root=Path('/synthetic/camp');java=Path('/synthetic/java');d=root/'installed'
  with patch.object(Path,'open',return_value=MagicMock()),patch.object(n.subprocess,'Popen',return_value=proc) as spawn,\
       patch.object(n,'group_exists',side_effect=groups),patch.object(n,'stop_group') as stop,\
       patch.object(n,'installer_budget',side_effect=budget) as guard,patch.object(n.time,'sleep'),\
       patch.object(n.time,'monotonic',side_effect=clock or [0,1,2,3,4,5]):
   n.run_installer(root,java,d,d/'installer.jar')
   self.assertTrue(spawn.call_args.kwargs['start_new_session'])
   self.assertEqual(spawn.call_args.args[0][-2:],['installer.jar','--installServer'])
   self.assertEqual(spawn.call_args.kwargs['env']['HOME'],str(root/'home'))
   stop.assert_not_called();self.assertEqual(guard.call_count,2)
 def test_success_absence(self):
  self.invoke([None,0,0,0],[False,False])
 def test_descendant_refused(self):
  with self.assertRaises(n.Refusal) as e:self.invoke([None,0,0,0],[True,False])
  self.assertEqual(e.exception.reason,'prefetch_cleanup')
 def test_deadline(self):
  with self.assertRaises(n.Refusal) as e:self.invoke([None,None,0],[False],[None],clock=[0,n.INSTALL_TIMEOUT+1])
  self.assertEqual(e.exception.reason,'prefetch_timeout')
 def test_budget_refused(self):
  with self.assertRaises(n.Refusal) as e:self.invoke([None,None,0],[False],budget=[n.Refusal('prefetch_log_limit')])
  self.assertEqual(e.exception.reason,'prefetch_log_limit')
 def test_failed_installer(self):
  with self.assertRaises(n.Refusal) as e:self.invoke([None,2,2,2],[False,False],code=2)
  self.assertEqual(e.exception.reason,'prefetch_exit')
 def test_combined_scratch(self):
  root=Path('/synthetic/camp')
  log=MagicMock();log.is_file.return_value=True;log.resolve.return_value=log;log.stat.return_value=MagicMock(st_nlink=1,st_size=0)
  with patch.object(n,'live_world_budget',side_effect=[(n.INSTALL_TREE_MAX,1),(1,1)]):
   with self.assertRaises(n.Refusal) as e:n.installer_budget(root,root/'home',log)
   self.assertEqual(e.exception.reason,'prefetch_scratch')
class Traversal(unittest.TestCase):
 def test_traversal_error(self):
  def walk(*args,**kwargs):
   kwargs['onerror'](PermissionError('synthetic'))
   return iter(())
  with patch.object(a.os,'walk',side_effect=walk):
   with self.assertRaises(a.ArchiveRefusal):list(a.strict_paths(Path('/synthetic/camp')))
class Copy(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name).resolve();self.source=self.root/'source';self.source.mkdir()
  (self.source/'level.dat').write_bytes(b'synthetic')
  (self.source/'session.lock').write_bytes(bytes.fromhex('e29883'))
 def tearDown(self):self.t.cleanup()
 def test_cold_copy(self):
  original=a.inventory(self.source);clean=self.root/'clean';expected=a.stage_world(self.source,clean)
  self.assertNotIn('session.lock',expected)
  p=self.root/'candidate.tar.gz';self.assertEqual(a.archive(clean,p),expected)
  a.extract_verified(p,self.root/'cold',expected);self.assertEqual(a.inventory(self.source),original)
 def test_invalid_lock(self):
  (self.source/'session.lock').write_bytes(b'bad')
  with self.assertRaises(ValueError):a.inventory(self.source)
 def test_private(self):
  (self.source/'playerdata').mkdir();(self.source/'playerdata'/'fake.dat').write_bytes(b'bad')
  with self.assertRaises(ValueError):a.inventory(self.source)
 def test_link(self):
  os.link(self.source/'level.dat',self.source/'level.dat_old')
  with self.assertRaises(ValueError):a.inventory(self.source)
 def test_unknown(self):
  (self.source/'unknown.dat').write_bytes(b'bad')
  with self.assertRaises(ValueError):a.inventory(self.source)
 def test_empty_sable(self):
  (self.source/'sublevels').mkdir();(self.source/'sublevels'/'r.0.0.slvlr').write_bytes(bytes(4096))
  self.assertTrue(a.stage_world(self.source,self.root/'clean'))
 def test_occupied_sable(self):
  (self.source/'sublevels').mkdir();(self.source/'sublevels'/'r.0.0.slvlr').write_bytes(b'B'+bytes(4095))
  with self.assertRaises(ValueError):a.stage_world(self.source,self.root/'clean')
 def test_shared_empty_native_dimensions(self):
  for d in ('DIM1','DIM-1'):(self.source/d/'sublevels').mkdir(parents=True)
  self.assertTrue(a.stage_world(self.source,self.root/'clean'))
 def test_shared_nonempty_native_dimension_refused(self):
  d=self.source/'DIM1'/'sublevels';d.mkdir(parents=True)
  (d/'r.0.0.slvlr').write_bytes(bytes(4096))
  with self.assertRaises(ValueError):a.stage_world(self.source,self.root/'clean')
 def test_existing_destination(self):
  with self.assertRaises(ValueError):a.stage_world(self.source,self.source)
if __name__=='__main__':unittest.main()

"""Pure parser/activation/copy tests, never a game or network call."""
import hashlib,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
import parse_weather as p
import weather_archive as a
import native_weather as n
def good():return [p.MARKS[0],*[f"[Server thread/INFO] [STDOUT/]: [fr.tlc.weather.lab.WeatherLab:1]: {m}" for m in p.MARKS[1:]],"Stopping server","All dimensions are saved"]
def run(lines,rc=0):return p.parse(("\n".join(lines)+"\n").encode(),rc)
class Parse(unittest.TestCase):
 def test_ok(self):self.assertEqual(run(good()),(True,"PASS",9))
 def test_raw(self):self.assertTrue(run([*p.MARKS,"Stopping server","All dimensions are saved"])[0])
 def test_duplicate(self):self.assertFalse(run(good()+[p.MARKS[2]])[0])
 def test_missing(self):self.assertFalse(run(good()[:3]+good()[4:])[0])
 def test_wrong_order(self):
  x=good();x[3],x[4]=x[4],x[3];self.assertFalse(run(x)[0])
 def test_actor(self):self.assertFalse(run(good()+["Fake joined the game"])[0])
 def test_nonzero(self):self.assertFalse(run(good(),1)[0])
 def test_no_save(self):self.assertFalse(run(good()[:-1])[0])
 def test_no_stop(self):self.assertFalse(run(good()[:-2]+good()[-1:])[0])
 def test_duplicate_save(self):self.assertFalse(run(good()+[good()[-1]])[0])
 def test_refused(self):self.assertEqual(run(good()[:2]+[p.P+"SMOKE_REFUSED"]),(False,"SMOKE_REFUSED",2))
 def test_lab_diag_exact(self):
  self.assertEqual(run(good()[:1]+[p.P+'LAB_DIAG stage=PREFLIGHT_NEW detail=CHUNK_ABSENT',p.P+'LAB_REFUSED']),(False,'LAB_REFUSED_PREFLIGHT_NEW_CHUNK_ABSENT',1))
  self.assertEqual(run(good()[:1]+[p.P+'LAB_DIAG stage=PROFILE_CONFIG detail=GUARD_OR_OTHER',p.P+'LAB_REFUSED']),(False,'LAB_REFUSED_PROFILE_CONFIG_GUARD_OR_OTHER',1))
 def test_lab_diag_invalid(self):
  for line in (p.P+'LAB_DIAG stage=PRIVATE detail=GROUND',p.P+'LAB_DIAG stage=AUTH detail=CHUNK_ABSENT',p.P+'LAB_DIAG stage=AUTH detail=PRIVATE'):
   self.assertEqual(run(good()[:1]+[line,p.P+'LAB_REFUSED']),(False,'LAB_DIAG_INVALID',1))
  self.assertFalse(run(good()+[p.P+'LAB_DIAG stage=AUTH detail=GUARD_OR_OTHER'])[0])
  self.assertEqual(run(good()[:1]+[p.P+'LAB_REFUSED']),(False,'LAB_DIAG_MISSING',1))
 def test_bad_marker(self):self.assertFalse(run(good()+["exception TLC_WEATHER_SMOKE_PASS"])[0])
 def test_oversized(self):self.assertFalse(p.parse(b"x"*(p.MAX_LOG+1),0)[0])
class Build(unittest.TestCase):
 def test_exact_activation(self):
  raw=(n.SRC/'WeatherLabMod.java').read_bytes();active=n.activate(raw)
  self.assertEqual(active,raw.replace(b"ACTIVATION=false",b"ACTIVATION=true"))
  self.assertEqual(hashlib.sha256(active).hexdigest(),n.ACTIVATED)
  self.assertIn(b"ACTIVATION=false",(n.SRC/'WeatherLabMod.java').read_bytes())
 def test_mutated_source_refused(self):
  for raw in (b"ACTIVATION=false",(n.SRC/'WeatherLabMod.java').read_bytes()+b"\n"):
   with self.assertRaises(RuntimeError):n.activate(raw)
 def test_profile(self):
  q=n.properties('a'*32);self.assertEqual(q['server-ip'],'127.0.0.1');self.assertEqual(q['server-port'],'0')
  self.assertEqual(q['enforce-whitelist'],'true');self.assertEqual(q['enforce-secure-profile'],'true')
  self.assertEqual(q['gamemode'],'adventure');self.assertEqual(q['difficulty'],'peaceful')
class Prefetch(unittest.TestCase):
 def invoke(self,poll,groups,budget=None,clock=None,code=0):
  proc=MagicMock(pid=1001,returncode=code);proc.poll.side_effect=poll
  root=Path('/synthetic/weather');java=Path('/synthetic/java');d=root/'installed'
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
  root=Path('/synthetic/weather')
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
   with self.assertRaises(a.ArchiveRefusal):list(a.strict_paths(Path('/synthetic/weather')))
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
 def test_existing_destination(self):
  with self.assertRaises(ValueError):a.stage_world(self.source,self.source)
if __name__=='__main__':unittest.main()

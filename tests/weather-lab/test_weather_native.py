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
class EmptyNativeDimDirectory(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name).resolve();self.source=self.root/'source';self.source.mkdir()
  (self.source/'level.dat').write_bytes(b'synthetic')
  (self.source/'session.lock').write_bytes(bytes.fromhex('e29883'))
 def tearDown(self):self.t.cleanup()
 def pair(self):
  return [(self.source/d/'sublevels') for d in ('DIM1','DIM-1')]
 def test_both_exact_empty_dirs_accepted_but_never_archived(self):
  for d in self.pair():d.mkdir(parents=True)
  before=a.inventory(self.source)
  self.assertEqual(set(before),{'level.dat','session.lock'})
  clean=self.root/'clean';expected=a.stage_world(self.source,clean)
  self.assertEqual(set(expected),{'level.dat'})
  candidate=self.root/'candidate.tar.gz';self.assertEqual(a.archive(clean,candidate),expected)
  import tarfile
  with tarfile.open(candidate,'r:gz') as z:self.assertEqual(z.getnames(),['level.dat'])
  target=self.root/'restored';a.extract_verified(candidate,target,expected)
  self.assertFalse((target/'DIM1').exists());self.assertFalse((target/'DIM-1').exists())
  self.assertEqual(a.inventory(self.source),before)
 def test_any_child_file_or_directory_refused_in_either_dimension(self):
  for base in self.pair():
   base.mkdir(parents=True)
   for child,mkdir in (('opaque.data',False),('r.0.0.slvlr',False),('r.0.0.0.slvls',False),('opaque-child',True)):
    p=base/child
    if mkdir:p.mkdir()
    else:p.write_bytes(bytes(4096))
    with self.assertRaises(a.ArchiveRefusal) as e:a.inventory(self.source)
    self.assertEqual(e.exception.reason,'non_overworld_sublevel_nonempty')
    if mkdir:p.rmdir()
    else:p.unlink()
   base.rmdir()
 def test_regular_file_not_directory_refused(self):
  for d in self.pair():
   d.parent.mkdir(parents=True);d.write_bytes(b'')
   with self.assertRaises(a.ArchiveRefusal) as e:a.inventory(self.source)
   self.assertEqual(e.exception.reason,'non_overworld_sublevel')
   d.unlink()
 def test_case_alias_never_admitted(self):
  d=self.source/'DIM1'/'Sublevels';d.mkdir(parents=True)
  with self.assertRaises(a.ArchiveRefusal):a.inventory(self.source)
  (d.parent/'sublevels').mkdir()
  with self.assertRaises(a.ArchiveRefusal):a.inventory(self.source)
 def test_other_dimension_family_refused(self):
  (self.source/'DIM2'/'sublevels').mkdir(parents=True)
  with self.assertRaises(a.ArchiveRefusal):a.inventory(self.source)
 def test_symlink_never_admitted(self):
  actual=self.root/'empty';actual.mkdir()
  for d in self.pair():
   d.parent.mkdir(parents=True);d.symlink_to(actual,target_is_directory=True)
   with self.assertRaises(a.ArchiveRefusal):a.inventory(self.source)
   d.unlink()
 def test_empty_check_io_refused(self):
  base=self.pair()[0];base.mkdir(parents=True)
  with patch.object(a.os,'scandir',side_effect=PermissionError('opaque synthetic')):
   with self.assertRaises(a.ArchiveRefusal) as e:a.verify_empty_native_dim_dir(base,base.lstat())
  self.assertEqual(e.exception.reason,'non_overworld_sublevel_io')
class ArchiveWitness(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name).resolve();(self.root/'level.dat').write_bytes(b'synthetic')
 def tearDown(self):self.t.cleanup()
 def make(self,name):
  p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'opaque test only')
 def refused(self,expected):
  with self.assertRaises(a.ArchiveRefusal) as e:a.inventory(self.root)
  self.assertEqual(e.exception.reason,expected)
  self.assertEqual(n.archive_reason(e.exception),'archive_'+expected)
  return e.exception
 def test_fixed_labels_unknown_fallback(self):
  for reason in n.ARCHIVE_REASONS:
   self.assertEqual(n.archive_reason(a.ArchiveRefusal(reason)),'archive_guard' if reason=='archive_guard' else 'archive_'+reason)
  for reason in ('token=opaque\\nREFUSED','SECRET','data_filename\\nraw',None,[],{'reason':'root'}):
   self.assertEqual(n.archive_reason(a.ArchiveRefusal(reason)),'archive_guard')
 def test_known_create_candidate_still_refused(self):
  self.make('data/create_tracks.dat');f=self.refused('data_filename')
  with patch.object(Path,'open',side_effect=AssertionError('diagnostic must not read payload')):
   self.assertEqual(n.rejected_archive_path_family(self.root,f.reason),'known_create_railway_data')
 def test_unknown_data_filename_no_echo(self):
  self.make('data/opaque-probe.dat');f=self.refused('data_filename')
  self.assertEqual(n.rejected_archive_path_family(self.root,f.reason),'overworld_data')
 def test_unknown_root_no_echo(self):
  self.make('opaque-probe.dat');f=self.refused('file_depth')
  self.assertEqual(n.rejected_archive_path_family(self.root,f.reason),'overworld_other')
 def test_multiple_families(self):
  self.make('data/opaque-one.dat');self.make('DIM1/data/opaque-two.dat')
  f=self.refused('data_filename')
  self.assertEqual(n.rejected_archive_path_family(self.root,f.reason),'multiple_families')
 def test_private_guard_disables_path_witness(self):
  self.make('data/opaque-probe.dat');self.make('playerdata/opaque-account.dat')
  self.assertEqual(n.rejected_archive_path_family(self.root,'data_filename'),'diagnostic_refused')
  self.assertEqual(n.rejected_archive_path_family(self.root,'private_payload'),'not_applicable')
 def test_link_guard_disables_path_witness(self):
  self.make('data/opaque-probe.dat');os.link(self.root/'level.dat',self.root/'level.dat_old')
  self.assertEqual(n.rejected_archive_path_family(self.root,'data_filename'),'diagnostic_refused')
 def test_valid_tree_reports_not_observed(self):
  self.assertEqual(n.rejected_archive_path_family(self.root,'data_filename'),'not_observed')
  self.assertEqual(n.rejected_archive_path_family(self.root,'file_race'),'not_applicable')
if __name__=='__main__':unittest.main()

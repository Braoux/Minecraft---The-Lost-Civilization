"""Offline collector tests: synthetic console chunks + mock launcher, no live game/Docker."""
import io,json,os,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
import session_report as R
class Tests(unittest.TestCase):
 def test_bounded_filter_and_redaction(self):
  f=R.Filter("ground","start")
  f.feed(b"account=DO_NOT_SHARE password=PASS123\nchat: Labo sol local pr")
  f.feed("êt pour essai joueur : 127.0.0.1:25579. Aucun test joueur n'est encore revendiqué.\n".encode())
  f.feed(b"X"*100000+b"\n"+b"C:\\Users\\Alice\\secret\n")
  raw="Labo sol local prêt pour essai joueur : 127.0.0.1:25579. Aucun test joueur n'est encore revendiqué.\r\n".encode()
  f.feed(raw[:24]);f.feed(raw[24:]);f.feed(raw)
  self.assertEqual(f.markers,["launcher_ready_message"])
  self.assertLessEqual(len(f.buf),R.MAX_LINE)
 def test_control_and_unterminated_refuse(self):
  f=R.Filter("create","start")
  f.feed(b"\x1bPLAYLAB_READY_PASS mode=player\nPLAYLAB_UP_PASS mode=player")
  self.assertEqual(f.markers,[])
  f.feed(b"\nPLAYLAB_ACCESS_PASS mode=player\nPLAYLAB_REFUSED stage=bogus_stage\n")
  self.assertEqual(f.markers,["player_up","player_access","refused_unknown"])
 def test_all_release_labels(self):
  for profile,label in R.LABELS.items():
   f=R.Filter(profile,"start");f.feed(f"Labo {label} local prêt pour essai joueur : 127.0.0.1:{R.PORTS[profile]}. Aucun test joueur n'est encore revendiqué.\n".encode("cp1252"))
   self.assertEqual(f.markers,["launcher_ready_message"])
   g=R.Filter(profile,"stop");g.feed(f"Labo {label} arrêté. Volume conservé.\n".encode());self.assertEqual(g.markers,["launcher_stop_message"])
 def test_space_exact_messages_and_refusal_scope(self):
  f=R.Filter("adastra-stock","start")
  actual="Labo spatial local prêt pour essai joueur : 127.0.0.1:25582. Aucun test joueur n'est encore revendiqué."
  f.feed((actual.replace("25582","25581")+"\n"+"private prefix "+actual+"\n").encode())
  f.feed("Labo spatial arrêté. Volume conservé.\n".encode())
  self.assertEqual(f.markers,[])
  f.feed((actual+"\r\n").encode())
  self.assertEqual(f.markers,["launcher_ready_message"])
  g=R.Filter("adastra-stock","stop")
  g.feed((actual+"\nLancement spatial non confirmé, étape closed_stop_fifo. Volume conservé.\n").encode())
  g.feed("Lancement spatial non confirmé, étape stock_readback_typed_witness. Volume conservé.\n".encode())
  g.feed("Lancement spatial non confirmé, étape /private/file. Volume conservé.\n".encode())
  self.assertEqual(g.markers,["refused_closed_stop_fifo","refused_unknown"])
  old=R.Filter("ground","stop")
  old.feed("Lancement sol non confirmé, étape closed_stop_fifo. Volume conservé.\n".encode())
  self.assertEqual(old.markers,["refused_unknown"])
  self.assertNotIn("private",json.dumps(g.markers))
 def test_incidental_internal_stop_not_session_stop(self):
  f=R.Filter("create","start");f.feed(b"PLAYLAB_STOP_PASS\nPLAYLAB_CONFIG_PASS\nPLAYLAB_READY_PASS mode=player\nPLAYLAB_ACCESS_PASS mode=player\n")
  self.assertEqual(f.markers,["config_pass","player_ready","player_access"])
  g=R.Filter("rail","stop");g.feed(b"PLAYLAB_STOP_PASS\n")
  self.assertEqual(g.markers,[])
 def test_overflow_refusal_reserved(self):
  f=R.Filter("create","start")
  for i in range(25):f.add("test_"+str(i))
  f.add("refused_boot");self.assertIn("refused_unknown",f.markers);self.assertEqual(len(f.markers),20)
 def test_result_semantics(self):
  d={"observations":[R.blank("start")]}
  self.assertEqual(R.finish(d),"in_progress")
  d["observations"][-1].update(result="exit",exit_code=0,markers=["player_ready"])
  self.assertEqual(R.finish(d),"incomplete")
  d["observations"][-1]["markers"].append("player_access")
  self.assertEqual(R.finish(d),"awaiting_stop")
  d["observations"][-1]["markers"].append("refused_boot");self.assertEqual(R.finish(d),"incomplete")
  d["observations"].append(R.blank("stop"));d["observations"][-1].update(result="exit",exit_code=0,markers=["launcher_stop_message"])
  self.assertEqual(R.finish(d),"ended")
 def test_pure_subprocess_wrapper(self):
  class FakeReports:
   def __init__(self):self.data={"observations":[R.blank("start")]};self.final=False
   def publish(self):pass
   def complete(self):self.final=True
  r=FakeReports()
  stream=io.BytesIO(b"secret=DO_NOT_SHARE\nPLAYLAB_CONFIG_PASS\nPLAYLAB_READY_PASS mode=player\nPLAYLAB_ACCESS_PASS mode=player\n")
  proc=types.SimpleNamespace(stdout=stream,wait=lambda:0)
  out=types.SimpleNamespace(buffer=io.BytesIO(),write=lambda x:None,flush=lambda:None)
  with patch.object(R.S,"argv",return_value=(["python","-I","-B","local","start"],Path("."))),patch.object(R.subprocess,"Popen",return_value=proc) as p,patch.object(R.sys,"stdout",out):
   self.assertEqual(R.run_launcher(Path("."),{"id":"create"},"start",r),0)
  self.assertTrue(r.final)
  self.assertEqual(R.finish(r.data),"awaiting_stop")
  self.assertNotIn("DO_NOT_SHARE",json.dumps(r.data))
  self.assertEqual(p.call_args.args[0],["python","-u","-I","-B","local","start"])
  self.assertEqual(p.call_args.kwargs["shell"],False)
 def test_unrepresentable_windows_exit(self):
  class FakeReports:
   data={'observations':[R.blank('start')]}
   def publish(self):pass
   def complete(self):pass
  r=FakeReports();proc=types.SimpleNamespace(stdout=io.BytesIO(b''),wait=lambda:0xffffffff)
  with patch.object(R.S,'argv',return_value=(['python','-I','-B','local','start'],Path('.'))),patch.object(R.subprocess,'Popen',return_value=proc),patch('builtins.print'):
   self.assertEqual(R.run_launcher(Path('.'),{'id':'create'},'start',r),2)
  self.assertEqual(r.data['observations'][-1]['result'],'interrupted');self.assertIsNone(r.data['observations'][-1]['exit_code']);self.assertEqual(R.finish(r.data),'incomplete')
 def test_spawn_failure_still_reports(self):
  class FakeReports:
   data={"observations":[R.blank("stop")]};final=False
   def publish(self):pass
   def complete(self):self.final=True
  r=FakeReports()
  with patch.object(R.S,"argv",side_effect=ValueError("private path")),patch("builtins.print"):
   self.assertEqual(R.run_launcher(Path("."),{"id":"create"},"stop",r),2)
  self.assertTrue(r.final)
  self.assertEqual(R.finish(r.data),"incomplete")
  self.assertNotIn("private path",json.dumps(r.data))
 def test_actual_temp_publication_and_pairing(self):
  # Exact known manifest fields from the actual installed catalog fixture.
  p=next(x for x in R.S.catalog() if x["id"]=="create")
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve();a=R.Reports(root,p,"start")
   a.data["observations"][-1].update(result="exit",exit_code=0,elapsed_seconds=2,package_verified=True,markers=["launcher_ready_message"])
   a.complete()
   b=R.Reports(root,p,"stop");self.assertEqual(a.path,b.path)
   b.data["observations"][-1].update(result="exit",exit_code=0,elapsed_seconds=1,package_verified=True,markers=["launcher_stop_message"])
   b.complete()
   v=R.load_receipt(a.path.read_bytes());self.assertEqual(v["state"],"ended");self.assertEqual(len(v["observations"]),2)
   self.assertFalse(b.pointer.exists());self.assertTrue(a.path.with_suffix(".txt").is_file())
   self.assertRaises(FileExistsError,R.atomic_update,a.path,b"bad")
   self.assertRaises(ValueError,R.atomic_update,a.path,b"bad",b"wrong")
   b.pointer.write_bytes(b'prefix BAD_PRIVATE DATA')
   c=R.Reports(root,p,'stop');self.assertFalse(c.pointer_valid);self.assertNotEqual(c.path,b.path)
   c.data['observations'][-1].update(result='exit',exit_code=0,elapsed_seconds=1,package_verified=True,markers=['launcher_stop_message']);c.complete()
   self.assertEqual(b.pointer.read_bytes(),b'prefix BAD_PRIVATE DATA');self.assertNotIn(b'BAD_PRIVATE',c.path.read_bytes())
if __name__=="__main__":unittest.main()

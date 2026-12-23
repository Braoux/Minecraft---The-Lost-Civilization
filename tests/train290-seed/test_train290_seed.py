#!/usr/bin/env python3
"""Train290 source-stage pure tests. No Minecraft or file writes."""
import gzip,struct,unittest,contextlib,io,tempfile,tarfile,json
from pathlib import Path
from unittest.mock import patch
import train_world_gate as w
import run_train290_seed as r
def good(mode):
 stages=["LOAD","GRAPH","STATIONS","ASSEMBLY","VERIFY_IDLE"] if mode=="build" else ["LOAD","VERIFY_IDLE"]
 return ["TLC_TRAIN290_NAMESPACE_LOOPBACK_ONLY",*["[Server thread/INFO] [STDOUT/]: "+("TLC_TRAIN290_STAGE "+p) for p in stages],
  "TLC_TRAIN290_"+mode.upper()+"_PASS players=0 parked=1 track=128 carriage_blocks=21 seats=2 controls=2 tickets=0","Stopping server","All dimensions are saved"]
def raw(lines):return ("\n".join(lines)+"\n").encode()
class Protocol(unittest.TestCase):
 def test_build(self):self.assertTrue(r.parse(raw(good("build")),"build"))
 def test_verify(self):self.assertTrue(r.parse(raw(good("verify")),"verify"))
 def test_negative_sequence(self):
  a=good("build")
  for b in (a[1:],a[:3]+a[4:],a[:3]+[a[2]]+a[3:],a[:-1],a[:-2]+a[-1:],a+["TLC_TRAIN290_UNKNOWN"],a+["Player joined the game"],a+["exception TLC_TRAIN290_STAGE LOAD"]):
   with self.assertRaises(r.Refused):r.parse(raw(b),"build")
 def test_stop_order_and_uniqueness(self):
  a=good("build");self.assertTrue(r.parse(raw(a[:1]+["All dimensions are saved"]+a[1:]),"build"))
  for b in (a[:-2]+a[-2:][::-1],a+["Stopping server"],a+["All dimensions are saved"],a[:-2]+["untrusted Stopping server",a[-1]],a[:-1]+["untrusted All dimensions are saved"]):
   with self.assertRaises(r.Refused):r.parse(raw(b),"build")
  logged=a[:-2]+["[Server thread/INFO] [minecraft/MinecraftServer]: Stopping server","[Server thread/INFO] [minecraft/MinecraftServer]: ThreadedAnvilChunkStorage: All dimensions are saved"]
  self.assertTrue(r.parse(raw(logged),"build"))
 def test_fail_only(self):
  row="TLC_TRAIN290_REFUSED stage=STATIONS gate=STATION_GRAPH"
  a=["TLC_TRAIN290_NAMESPACE_LOOPBACK_ONLY","TLC_TRAIN290_STAGE LOAD",row]
  with self.assertRaises(r.Refused):r.parse(raw(a),"build")
  for candidate,expected in ((a,"TLC_TRAIN290_DIAGNOSTIC stage=STATIONS gate=STATION_GRAPH\n"),(a+[row],""),(a[:-1]+[row+" secret"],"")):
   buf=io.StringIO()
   with contextlib.redirect_stdout(buf):r.failure(raw(candidate))
   self.assertEqual(buf.getvalue(),expected)
 def test_preflight_diagnostics(self):
  for gate in ("PREFLIGHT_CHUNKS","PREFLIGHT_FLOOR","PREFLIGHT_AIR","PREFLIGHT_ENTITY"):
   a=["TLC_TRAIN290_NAMESPACE_LOOPBACK_ONLY","TLC_TRAIN290_STAGE LOAD","TLC_TRAIN290_REFUSED stage=LOAD gate="+gate]
   buf=io.StringIO()
   with contextlib.redirect_stdout(buf):r.failure(raw(a))
   self.assertEqual(buf.getvalue(),"TLC_TRAIN290_DIAGNOSTIC stage=LOAD gate="+gate+"\n")
 def test_profile(self):
  p=r.props("0"*32)
  self.assertEqual(p["server-ip"],"127.0.0.1");self.assertEqual(p["server-port"],"0")
  self.assertEqual(p["online-mode"],"true");self.assertEqual(p["enforce-whitelist"],"true")
  self.assertEqual(p["level-name"],r.TRAIN+"0"*32);self.assertEqual(p["level-seed"],"2902026")
  layers=json.loads(p["generator-settings"])["layers"]
  self.assertEqual(layers,[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:dirt","height":2},{"block":"minecraft:grass_block","height":1}])
  self.assertEqual(-64+sum(layer["height"] for layer in layers)-1,-61) # exact grass top
  self.assertEqual(-64+sum(layer["height"] for layer in layers),-60) # intended fixture air
  self.assertTrue(all(p[k]=="false" for k in ("enable-rcon","enable-query","enable-status","enable-jmx-monitoring","generate-structures")))
class World(unittest.TestCase):
 def test_format(self):
  b=gzip.compress(b"\x0a\x00\x00\x00",mtime=0)
  self.assertEqual(w.verify_member("data/create_tracks.dat",b),("nbt",0,None))
  for n in ("DIM1/data/create_tracks.dat","playerdata/x.dat","datapacks/private.zip","serverconfig/unknown.toml","region/r.00.0.mca","../level.dat"):
   with self.assertRaises(w.Refused):w.family(n)
  for b2 in (b+b"tail",gzip.compress(b"x")):
   with self.assertRaises(w.Refused):w.verify_member("data/create_tracks.dat",b2)
  self.assertEqual(w.verify_member("sublevels/r.0.0.slvlr",bytes(4096)),("slvlr",0,None))
 def test_empty_mca_narrow(self):
  for name in ("entities/r.0.0.mca","poi/r.-1.0.mca","DIM1/poi/r.0.0.mca","DIM-1/entities/r.0.-1.mca"):
   self.assertEqual(w.verify_member(name,b""),("mca",0,None))
   for invalid in (b"x",bytes(4096),bytes(8191)):
    with self.assertRaises(w.Refused):w.verify_member(name,invalid)
  for name in ("region/r.0.0.mca","DIM1/region/r.0.0.mca","Entities/r.0.0.mca","entities/r.-0.0.mca","entities/r.00.0.mca","data/unknown.dat"):
   with self.assertRaises(w.Refused):w.verify_member(name,b"")
 def test_lock_and_notice(self):
  self.assertEqual(w.verify_member(w.LOCK,w.LOCK_BYTES),("lock",0,None))
  with self.assertRaises(w.Refused):w.verify_member(w.LOCK,b"x")
  # Public synthetic fixture, not upstream notice text. Production digest unchanged.
  candidate=b"z"*469
  with self.assertRaises(w.Refused):w.verify_member(w.NOTICE,candidate)
  with patch.object(w,"NOTICE_HASH",w.sha(candidate)):self.assertEqual(w.verify_member(w.NOTICE,candidate),("notice",0,None))
 def test_export_hold(self):
  lock={"bytes":3,"sha256":w.sha(w.LOCK_BYTES)}
  s={"files":{"level.dat":{"bytes":1,"sha256":"0"*64},w.LOCK:lock},"dirs":["playerdata"],"export_hold":[]}
  self.assertEqual(set(w.export_index(s)),{"level.dat"});self.assertIn(w.LOCK,s["files"])
  with self.assertRaises(w.Refused):w.export_index(s|{"export_hold":["UNKNOWN"]})
class Filesystem(unittest.TestCase):
 def test_runtime_roster_extra_refused(self):
  with tempfile.TemporaryDirectory(prefix="tlc-train290-roster-") as tmp:
   root=Path(tmp).resolve();(root/"libraries").mkdir();(root/"mods").mkdir()
   data=b"fixture";h=w.sha(data);host=root/"host.jar";host.write_bytes(data)
   core={n:("unused",h,len(data)) for n in ("one.jar","two.jar","three.jar")}
   for n in set(core)|{host.name}:(root/"mods"/n).write_bytes(data)
   with patch.object(r,"CORE",core):
    r.runtime_roster(root,host,{})
    extra=root/"mods"/"extra.jar";extra.write_bytes(data)
    with self.assertRaises(r.Refused):r.runtime_roster(root,host,{})
    extra.unlink();(root/"mods"/"one.jar").write_bytes(b"changed")
    with self.assertRaises(r.Refused):r.runtime_roster(root,host,{})
 def test_archive_clone(self):
  with tempfile.TemporaryDirectory(prefix="tlc-train290-test-") as tmp:
   root=Path(tmp).resolve();a=root/"seed";a.mkdir();(a/"data").mkdir();(a/"playerdata").mkdir()
   b=gzip.compress(b"\x0a\x00\x00\x00",mtime=0)
   (a/"level.dat").write_bytes(b);(a/"data/create_tracks.dat").write_bytes(b);(a/w.LOCK).write_bytes(w.LOCK_BYTES)
   (a/"entities").mkdir();(a/"entities/r.0.0.mca").write_bytes(b"")
   (a/"poi").mkdir();(a/"poi/r.-1.0.mca").write_bytes(b"")
   before=w.snapshot(a,True);cold=root/"cold"
   self.assertTrue(w.clone_without_lock(a,cold,before))
   self.assertEqual(w.snapshot(a,True),before);self.assertEqual(w.snapshot(cold,False),w.without_lock(before))
   archive=root/"candidate.tar.gz";self.assertEqual(r.archive_candidate(a,archive,before),r.sha(archive))
   with tarfile.open(archive,"r:gz") as tar:
    self.assertEqual(set(tar.getnames()),{"level.dat","data/create_tracks.dat","entities/r.0.0.mca","poi/r.-1.0.mca"})
    self.assertEqual(tar.extractfile("entities/r.0.0.mca").read(),b"")
    self.assertEqual(tar.extractfile("poi/r.-1.0.mca").read(),b"")
   self.assertEqual(w.snapshot(a,True),before)
   for name in ("playerdata/fixture.dat","unknown.bin","serverconfig/unknown.toml"):
    p=a/name;p.parent.mkdir(exist_ok=True);p.write_bytes(b)
    with self.assertRaises(w.Refused):w.snapshot(a,True)
    p.unlink()
if __name__=="__main__":unittest.main()

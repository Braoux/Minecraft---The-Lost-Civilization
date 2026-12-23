"""Offline exact log protocol fixture tests; no game run."""
import unittest
from parse_sub415_seed import parse,MARKS,COLD_MARKS,P,MAX_LOG
def good():
 return [MARKS[0],*[f"[Server thread/INFO] [STDOUT/]: [fr.tlc.playlab.Submarine415StationEntry:1]: {m}" for m in MARKS[1:]],"Stopping server","All dimensions are saved"]
def run(lines,rc=0):return parse(("\n".join(lines)+"\n").encode(),rc)
class Tests(unittest.TestCase):
 def test_cold_protocol(self):
  raw=("\n".join(COLD_MARKS+["Stopping server","All dimensions are saved"])+"\n").encode()
  self.assertEqual(parse(raw,0,True),(True,"PASS",5))
  self.assertFalse(parse(raw,0)[0])
  self.assertFalse(parse(raw.replace(b"same_uuid=1",b"same_uuid=0"),0,True)[0])
  self.assertFalse(parse(raw.replace(b"Stopping server",b"no stop"),0,True)[0])
  self.assertFalse(parse(raw.replace(b"network_nonzero=1",b"network_nonzero=0"),0,True)[0])
  self.assertFalse(parse(raw+b"Test joined the game\n",0,True)[0])
 def test_good(self):self.assertEqual(run(good()),(True,"PASS",8))
 def test_raw(self):self.assertTrue(run([*MARKS,"Stopping server","All dimensions are saved"])[0])
 def test_duplicate(self):self.assertFalse(run(good()+[MARKS[-1]])[0])
 def test_missing(self):self.assertFalse(run(good()[:3]+good()[4:])[0])
 def test_reorder(self):
  a=good();a[2],a[3]=a[3],a[2];self.assertFalse(run(a)[0])
 def test_refused(self):self.assertEqual(run(good()[:2]+[P+"STATION_REFUSED stage=dry_no_motor"]),(False,"REFUSED_dry_no_motor",2))
 def test_dry_detail(self):self.assertEqual(run(good()[:2]+[P+"STATION_REFUSED stage=dry_hull_shape family=pipe op=canonical completed=89"]),(False,"REFUSED_dry_hull_shape_pipe_canonical_n89",2))
 def test_no_unknown_detail(self):self.assertEqual(run(good()[:2]+[P+"STATION_REFUSED stage=dry_static_write family=arbitrary op=set completed=1"])[1],"STAGE_SEQUENCE")
 def test_no_unbounded_count(self):self.assertEqual(run(good()[:2]+[P+"STATION_REFUSED stage=dry_static_write family=wall op=set completed=99999"])[1],"STAGE_SEQUENCE")
 def test_unknown_refusal(self):self.assertFalse(run(good()[:2]+[P+"STATION_REFUSED stage=arbitrary"])[0])
 def test_bad_marker(self):self.assertFalse(run(good()+["exception "+MARKS[1]])[0])
 def test_nonzero(self):self.assertFalse(run(good(),1)[0])
 def test_player(self):self.assertFalse(run(good()+["Test joined the game"])[0])
 def test_save_early(self):self.assertFalse(run(good()[:-2]+good()[-2:][::-1])[0])
 def test_duplicate_stop(self):self.assertFalse(run(good()+["Stopping server"])[0])
 def test_duplicate_post_stop_save(self):self.assertFalse(run(good()+["All dimensions are saved"])[0])
 def test_prior_save_allowed(self):self.assertTrue(run([*good()[:2],"All dimensions are saved",*good()[2:]])[0])
 def test_save_before_stop_allowed(self):self.assertTrue(run([*good()[:-2],"All dimensions are saved",*good()[-2:]])[0])
 def test_stop_missing(self):self.assertFalse(run(good()[:-2]+good()[-1:])[0])
 def test_bad_encoding(self):self.assertFalse(parse(b"\xff",0)[0])
 def test_bound(self):self.assertFalse(parse(b"x"*(MAX_LOG+1),0)[0])
 def test_dry_native_subgate(self):
  for fam,op in [("panel","panel_author_target"),("panel","panel_rate"),("panel","panel_command"),("tank","tank_zero"),("pipe","source_readback")]:
   stage="dry_panel_setup" if op=="panel_author_target" else "dry_no_motor"
   self.assertEqual(run(good()[:2]+[P+f"STATION_REFUSED stage={stage} family={fam} op={op} completed=0"]),(False,f"REFUSED_{stage}_{fam}_{op}_n0",2))
 def test_motor_warm_refusal(self):
  self.assertEqual(run(good()[:6]+[P+"STATION_REFUSED stage=wet_motor_warm family=motor op=motor_network_warm completed=0"]),(False,"REFUSED_wet_motor_warm_motor_motor_network_warm_n0",6))
 def test_cold_refusal_scope(self):
  for fam,op in [["none","ring_air"],["none","ring_water"],["none","ring_lava"],["none","ring_other"],["none","ring_be"],["none","reset_air"],["none","reset_water"],["none","reset_lava"],["none","reset_other"],["none","reset_be"],["wall","cold_wall_shape"],["water","cold_water_read"],["water","cold_water_air"],["water","cold_water_lava"],["water","cold_water_other"],["water","cold_source_water"],["none","cold_source_aircell_air"],["none","cold_source_aircell_water"],["none","cold_source_aircell_other"],["none","cold_source_aircell_lava"],["none","cold_source_aircell_be"],["none","mapped_identity"],["none","mapped_pose"],["none","mapped_cell"],["none","mapped_corner"],["none","mapped_count"]]:
   marker=P+f"STATION_REFUSED stage=cold_observation family={fam} op={op} completed=0"
   raw=("\n".join(COLD_MARKS[:4]+[marker])+"\n").encode()
   self.assertEqual(parse(raw,0,True),(False,f"REFUSED_cold_observation_{fam}_{op}_n0",4))
   self.assertFalse(parse(raw+COLD_MARKS[4].encode()+b"\n",0,True)[0])
  raw=("\n".join(COLD_MARKS[:4]+[P+"STATION_REFUSED stage=cold_observation family=none op=reset_raw_xyz completed=0"])+"\n").encode()
  self.assertFalse(parse(raw,0,True)[0])
 def test_storage_water_protocol(self):
  for cold,marks in ((False,MARKS),(True,COLD_MARKS)):
   complete=("\n".join(marks+["Stopping server","All dimensions are saved"])+"\n").encode()
   self.assertTrue(parse(complete,0,cold)[0])
   self.assertFalse(parse(complete.replace(b" storage_water=17383",b""),0,cold)[0])
   self.assertFalse(parse(complete.replace(b" storage_water=17383",b" storage_water=17382"),0,cold)[0])
  for fam,op in [["water","storage_water_read"],["water","storage_water_air"],["water","storage_water_lava"],["water","storage_water_other"],["water","storage_water_projection"],["water","storage_water_sealed_identity"],["water","storage_water_count"],["none","cold_source_storage_air"]]:
   marker=P+f"STATION_REFUSED stage=cold_observation family={fam} op={op} completed=0"
   raw=("\n".join(COLD_MARKS[:4]+[marker])+"\n").encode()
   self.assertEqual(parse(raw,0,True),(False,f"REFUSED_cold_observation_{fam}_{op}_n0",4))
 def test_no_missing_mapped_motor_witness(self):
  self.assertFalse(run([x for x in good() if "MAPPED_MOTORS_READY" not in x])[0])
if __name__=="__main__":unittest.main()

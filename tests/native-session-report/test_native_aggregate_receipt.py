"""Synthetic tests only, no Minecraft/Docker or player observations."""
import copy,json,unittest
import native_aggregate_receipt as R
def metric(n=0,coverage="complete",failures=0):return {"value":n,"coverage":coverage,"failures":failures}
def fixture(profile="ground",source="native_host",mode="player"):
 e={"profile":profile,"release_version":"0.2.0-prequalification","release_sha256":"a"*64,"seed_sha256":"b"*64,"host_sha256":"c"*64,"session_id":"d"*32,"generation":"e"*32,"source":source,"mode":mode}
 native=source=="native_host"
 d={**e,"schema":2,"sequence":0,"phase":"checkpoint","ticks_observed":metric(20) if native else metric(None,"unavailable"),"authenticated_peak":metric(0 if mode=="closed_smoke" else 1) if native else metric(None,"unavailable"),"metrics":{k:metric() for k in R.EVENTS[profile]}}
 return e,d
class Tests(unittest.TestCase):
 def refuse(self,d,e):self.assertRaises(R.Refused,R.validate_receipt,d,e)
 def test_profile_matrix(self):
  for profile in R.EVENTS:
   e,d=fixture(profile);b=R.canonical_bytes(d,e);self.assertEqual(R.load_receipt(b,e),d);self.assertEqual(len(R.hash_receipt(d,e)),64)
 def test_scope_and_challenge(self):
  e,d=fixture()
  for k,v in (("release_sha256","0"*64),("seed_sha256","1"*64),("host_sha256","2"*64),("generation","3"*32),("session_id","4"*32),("release_version","0.3.0")):
   q={**d,k:v};self.refuse(q,e)
  self.refuse(d,{**e,"generation":e["session_id"]})
 def test_self_asserted_native_not_enough(self):
  e,d=fixture();self.assertEqual(R.interpretation(d,e),"unverified_native_claim")
  self.assertRaises(R.Refused,R.interpretation,d,e,False,True)
  self.assertEqual(R.interpretation(d,e,True),"native_aggregate_incomplete_session")
  d["phase"]="terminal";self.assertEqual(R.interpretation(d,e,True,True),"native_aggregate_observed_not_human_qualification")
 def test_source_separation(self):
  for source,mode,label in (("simulated","fixture","simulation_only"),("player_declared","player","self_report_only")):
   e,d=fixture(source=source,mode=mode);self.assertEqual(R.interpretation(d,e,True,True),label)
   q=copy.deepcopy(d);q["authenticated_peak"]=metric(1);self.refuse(q,e)
   q=copy.deepcopy(d);q["ticks_observed"]=metric(90);self.refuse(q,e)
 def test_closed_smoke_not_player(self):
  e,d=fixture(mode="closed_smoke");self.assertEqual(R.interpretation(d,e,True,True),"native_closed_smoke_aggregate_only")
  q=copy.deepcopy(d);q["authenticated_peak"]=metric(1);self.refuse(q,e)
  q=copy.deepcopy(d);q["metrics"]["actor_reset_request"]=metric(1);self.refuse(q,e)
 def test_prohibited_payload_fields(self):
  e,d=fixture()
  for k,v in (("player_name","Alice"),("uuid","a"*32),("position",[1,2,3]),("ip","127.0.0.1"),("chat","secret"),("raw","secret"),("path","/home/name"),("proof_success",True)):
   self.refuse({**d,k:v},e)
   q=copy.deepcopy(d);q["metrics"][next(iter(q["metrics"]))][k]=v;self.refuse(q,e)
 def test_no_unknown_event_name(self):
  e,d=fixture("rail");d["metrics"]["drive_motion_segment_observed"]=metric(1);self.refuse(d,e)
 def test_exact_metrics_present(self):
  e,d=fixture();d["metrics"].pop("actor_reset_request");self.refuse(d,e)
 def test_boolean_and_limit(self):
  e,d=fixture()
  for x in (-1,True,1.3,R.MAX_COUNT+1,"2"):
   q=copy.deepcopy(d);q["metrics"]["drive_stop_observed"]=metric(x);self.refuse(q,e)
  q=copy.deepcopy(d);q["ticks_observed"]=metric(R.MAX_TICKS+1);self.refuse(q,e)
  q=copy.deepcopy(d);q["authenticated_peak"]=metric(5);self.refuse(q,e)
 def test_unknown_zero_and_coverage(self):
  e,d=fixture()
  for bad in (metric(None,"complete"),metric(0,"unavailable"),metric(1,"complete",1),metric(0,"UNKNOWN")):
   q=copy.deepcopy(d);q["metrics"]["drive_stop_observed"]=bad;self.refuse(q,e)
  d["metrics"]["drive_stop_observed"]=metric(None,"unavailable");R.validate_receipt(d,e)
  d["metrics"]["drive_stop_observed"]=metric(0,"complete");R.validate_receipt(d,e)
 def test_actor_zero(self):
  e,d=fixture();d["authenticated_peak"]=metric(0);d["metrics"]["actor_reset_request"]=metric(2);self.refuse(d,e)
 def test_reset_order(self):
  e,d=fixture("rail");m=d["metrics"]
  m["actor_reset_request"]=metric(1);m["actor_cart_reset_accepted"]=metric(1);m["actor_cart_reset_complete"]=metric(1);R.validate_receipt(d,e)
  m["actor_reset_refused"]=metric(1);self.refuse(d,e)
  m["actor_reset_refused"]=metric(0);m["actor_cart_reset_complete"]=metric(2);self.refuse(d,e)
 def test_create_reset_disjoint(self):
  e,d=fixture("create");m=d["metrics"]
  m["actor_reset_request"]=metric(1);m["actor_reset_applied_observed"]=metric(1)
  R.validate_receipt(d,e)
  m["actor_reset_refused"]=metric(1);self.refuse(d,e)
  m["actor_reset_request"]=metric(2);R.validate_receipt(d,e)
  m["actor_reset_request"]=metric(0,"partial",1);R.validate_receipt(d,e)
 def test_actor_dependent_weather_outcomes(self):
  for mode in ("closed_smoke","player"):
   for result in ("weather_command_verified","weather_command_superseded"):
    e,d=fixture("weather",mode=mode);d["authenticated_peak"]=metric(0);m=d["metrics"]
    for unavailable in (metric(None,"unavailable"),metric(0,"partial",1)):
     m["actor_weather_command_applied"]=unavailable;m[result]=metric(1);self.refuse(d,e)
     m[result]=metric(0);R.validate_receipt(d,e)
    m["weather_state_transition_observed"]=metric(1);m["weather_restore_observed"]=metric(1);m["weather_storm_safety_cancel"]=metric(1)
    R.validate_receipt(d,e)
  e,d=fixture("weather");m=d["metrics"]
  m["actor_weather_command_applied"]=metric(None,"unavailable");m["weather_command_verified"]=metric(1)
  R.validate_receipt(d,e)
 def test_weather_order(self):
  e,d=fixture("weather");m=d["metrics"];m["actor_weather_command_attempt"]=metric(1);m["actor_weather_command_applied"]=metric(1);m["weather_command_verified"]=metric(1);R.validate_receipt(d,e)
  m["weather_command_superseded"]=metric(1);self.refuse(d,e)
  m["weather_command_superseded"]=metric(0);m["actor_weather_command_refused"]=metric(1);self.refuse(d,e)
 def test_partial_precursor_not_false_success(self):
  e,d=fixture("rail");m=d["metrics"];m["actor_reset_request"]=metric(0,"partial",1);m["actor_cart_reset_accepted"]=metric(0,"partial",1);m["actor_cart_reset_complete"]=metric(1,"partial",1)
  R.validate_receipt(d,e);self.assertEqual(R.interpretation(d,e),"unverified_native_claim")
 def test_successor_and_duplicate(self):
  e,d=fixture();q=copy.deepcopy(d);q["sequence"]=1;q["ticks_observed"]=metric(24);q["metrics"]["drive_stop_observed"]=metric(1)
  self.assertEqual(R.compare_receipts(d,d,e),"duplicate")
  self.assertEqual(R.compare_receipts(d,q,e),"successor")
  q["sequence"]=0;self.assertRaises(R.Refused,R.compare_receipts,d,q,e)
 def test_monotonic_and_terminal(self):
  e,d=fixture();d["metrics"]["drive_stop_observed"]=metric(3,"partial",1)
  for changed in (metric(2,"partial",1),metric(4,"partial",0),metric(4,"complete"),metric(None,"unavailable",1)):
   q=copy.deepcopy(d);q["sequence"]=1;q["metrics"]["drive_stop_observed"]=changed;self.assertRaises(R.Refused,R.compare_receipts,d,q,e)
  q=copy.deepcopy(d);q["sequence"]=2;self.assertRaises(R.Refused,R.compare_receipts,d,q,e)
  q["sequence"]=1;d["phase"]="terminal";self.assertRaises(R.Refused,R.compare_receipts,d,q,e)
 def test_unknown_cannot_become_complete_mid_session(self):
  e,d=fixture();d["metrics"]["drive_stop_observed"]=metric(None,"unavailable")
  q=copy.deepcopy(d);q["sequence"]=1;q["metrics"]["drive_stop_observed"]=metric(0);self.assertRaises(R.Refused,R.compare_receipts,d,q,e)
  q["metrics"]["drive_stop_observed"]=metric(0,"partial");self.assertEqual(R.compare_receipts(d,q,e),"successor")
 def test_strict_parser(self):
  e,d=fixture();raw=R.canonical_bytes(d,e)
  for bad in (b"",b"\xff",b"x"*16385,raw+b"{}",b'{"schema":2,"schema":2}',b'{"x":true,"x":1}',b'{"x":1.0}',b'{"x":NaN}',b'{"x":123456789012345}',b"\xef\xbb\xbf"+raw):
   self.assertRaises(R.Refused,R.load_receipt,bad,e)
if __name__=="__main__":unittest.main()

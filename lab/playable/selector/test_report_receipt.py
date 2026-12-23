"""Offline synthetic receipt shape/state/replay/privacy tests only."""
import json,unittest
from copy import deepcopy
from report_receipt import load_receipt,validate_receipt,render_summary,compare_receipts,load_manual,render_manual,fingerprint,PINS,Refused
def obs(action="start",result="exit",exit_code=0,markers=None,elapsed=8,verified=True):
    return {"action":action,"result":result,"exit_code":exit_code,"elapsed_seconds":elapsed,"package_verified":verified,"markers":list(markers or [])}
def base(profile="train",state="awaiting_stop",observations=None):
    if observations is None:observations=[obs(markers=["launcher_ready_message"])]
    return dict(schema=1,profile=profile,**PINS[profile],session_id="a"*32,state=state,observations=observations)
def wire(r):return json.dumps(r,ensure_ascii=True).encode()
def ended(profile="train"):
    r=base(profile);r["observations"].append(obs(action="stop",markers=["launcher_stop_message"]));r["state"]="ended";return r
class Tests(unittest.TestCase):
    def bad(self,change,r=None):
        data=base() if r is None else r
        change(data)
        with self.assertRaises(Refused):load_receipt(wire(data))
    def test_exact_profiles(self):
        for p in PINS:
            r=ended(p);self.assertEqual(load_receipt(wire(r)),r);self.assertIn("non preuve de jeu",render_summary(r))
    def test_space_exact_pin_and_profile_stage(self):
        r=ended("adastra-stock");self.assertEqual(load_receipt(wire(r)),r)
        self.assertIn("Espace",render_summary(r));self.assertIn("non preuve de jeu",render_summary(r))
        self.assertEqual(r["package_sha256"],"17cb7d192e719b8a0b0a113262fa3267c3c9d41c1f3d2a48c6676c61ca5ee09b")
        self.assertEqual(r["launcher_sha256"],"a2781dcd09e6d8cd77911b4493c99e3a8c0b8adfb59a01783d58e49b2dce7324")
        q=base("adastra-stock","incomplete",[obs(action="stop",exit_code=2,markers=["refused_closed_stop_fifo"])])
        self.assertEqual(load_receipt(wire(q)),q)
        self.bad(lambda x:x["observations"][0].update(markers=["refused_stock_exercise"]),deepcopy(q))
        self.bad(lambda x:x["observations"][0].update(markers=["refused_stock_readback_typed_witness"]),deepcopy(q))
        self.bad(lambda x:x["observations"][0].update(markers=["refused_closed_stop_fifo"]),base("ground","incomplete",[obs(exit_code=2)]))
        self.bad(lambda x:x.update(launcher_sha256="b"*64),deepcopy(q))
        m=dict(schema=1,profile="adastra-stock",session_id=r["session_id"],observations={"pilotage":"NT","rendu":"KO"})
        self.assertEqual(load_manual(wire(m),r),m)
        m["observations"]["pilotage"]="raw personal note"
        with self.assertRaises(Refused):load_manual(wire(m),r)
    def test_start_ready(self):self.assertIn("Démarrage : message",render_summary(base()))
    def test_start_ordinary_exit_no_ready(self):
        r=base(state="incomplete",observations=[obs()]);self.assertEqual(validate_receipt(r)["state"],"incomplete");self.assertIn("NT",render_summary(r))
    def test_start_exit_no_ready_conflict(self):self.bad(lambda r:r["observations"][0].update(markers=[]))
    def test_create_pair(self):
        r=base("create",observations=[obs(markers=["player_ready","player_access"])]);self.assertEqual(validate_receipt(r)["state"],"awaiting_stop")
    def test_create_partial_pair_not_ready(self):self.bad(lambda r:r["observations"][0].update(markers=["player_ready"]),base("create"))
    def test_remote_pair_not_ready(self):self.bad(lambda r:r["observations"][0].update(markers=["player_ready","player_access"]))
    def test_stop_success(self):self.assertIn("Arrêt : message",render_summary(ended()))
    def test_stop_standalone(self):
        r=base(state="ended",observations=[obs(action="stop",markers=["launcher_stop_message"])]);self.assertEqual(validate_receipt(r)["state"],"ended")
    def test_stop_without_marker(self):self.bad(lambda r:r["observations"][1].update(markers=[]),ended())
    def test_refused_marker_zero_exit_not_success(self):
        r=base(state="incomplete",observations=[obs(markers=["launcher_ready_message","refused_unknown"])]);self.assertIn("KO",render_summary(r))
    def test_refused_marker_conflict(self):self.bad(lambda r:r["observations"][0]["markers"].append("refused_boot"))
    def test_refused_safe(self):
        r=base(state="incomplete",observations=[obs(markers=["refused_boot"],exit_code=2)]);self.assertIn("KO",render_summary(r))
    def test_running_before_verify(self):
        r=base(state="in_progress",observations=[obs(result="running",exit_code=None,elapsed=None,verified=False)]);self.assertEqual(validate_receipt(r)["state"],"in_progress")
    def test_no_running_marks(self):self.bad(lambda r:r["observations"][0]["markers"].append("player_ready"),base(state="in_progress",observations=[obs(result="running",exit_code=None,elapsed=None)]))
    def test_refused_before_spawn(self):
        r=base(state="incomplete",observations=[obs(result="launch_refused",exit_code=None,elapsed=None,verified=False)]);self.assertIn("KO",render_summary(r))
    def test_interrupted_no_code(self):
        r=base(state="incomplete",observations=[obs(result="interrupted",exit_code=None,elapsed=1)]);self.assertIn("interrompu",render_summary(r))
    def test_wrong_version(self):self.bad(lambda r:r.update(version="0.9.9"))
    def test_wrong_hash(self):self.bad(lambda r:r.update(package_sha256="b"*64))
    def test_unknown_profile(self):self.bad(lambda r:r.update(profile="space_unreleased"))
    def test_bad_session(self):self.bad(lambda r:r.update(session_id="../secret"))
    def test_bool_schema(self):self.bad(lambda r:r.update(schema=True))
    def test_bool_exit(self):self.bad(lambda r:r["observations"][0].update(exit_code=False))
    def test_out_of_bounds_elapsed(self):self.bad(lambda r:r["observations"][0].update(elapsed_seconds=86401))
    def test_no_elapsed_exit(self):self.bad(lambda r:r["observations"][0].update(elapsed_seconds=None))
    def test_unknown_marker(self):self.bad(lambda r:r["observations"][0]["markers"].append("raw secret log"))
    def test_duplicate_marker(self):self.bad(lambda r:r["observations"][0]["markers"].append("launcher_ready_message"))
    def test_unknown_field(self):self.bad(lambda r:r.update(log="synthetic secret"))
    def test_duplicate_key(self):
        raw=wire(base()).replace(b'"schema": 1',b'"schema": 1, "schema": 1')
        with self.assertRaises(Refused):load_receipt(raw)
    def test_nested_duplicate(self):
        raw=wire(base()).replace(b'"action": "start"',b'"action":"start","action":"start"')
        with self.assertRaises(Refused):load_receipt(raw)
    def test_no_extra_text(self):
        for raw in (wire(base())+b"bad",b"\xef\xbb\xbf"+wire(base()),b"\xff",b"["*5000+b"]"*5000,b" "*16385):
            with self.assertRaises(Refused):load_receipt(raw)
    def test_no_float_nan(self):
        for n in (b"3.0",b"NaN",b"999999999999999999999"):
            raw=wire(base()).replace(b'"exit_code": 0',b'"exit_code": '+n)
            with self.assertRaises(Refused):load_receipt(raw)
    def test_wrong_order(self):self.bad(lambda r:r["observations"].reverse(),ended())
    def test_start_stop_marker(self):self.bad(lambda r:r["observations"][0]["markers"].append("stop_pass"))
    def test_duplicate_canonical(self):
        r=base();v=load_receipt(json.dumps(r,sort_keys=True).encode());self.assertEqual(compare_receipts(r,v),"DUPLICATE");self.assertEqual(fingerprint(r),fingerprint(v))
    def test_monotonic_start_stop(self):self.assertEqual(compare_receipts(base(),ended()),"ADVANCE")
    def test_running_completion(self):
        r=base(state="in_progress",observations=[obs(result="running",exit_code=None,elapsed=None,verified=False)])
        self.assertEqual(compare_receipts(r,base()),"ADVANCE")
    def test_conflicting_replay(self):
        r=base();v=deepcopy(r);v["observations"][0]["elapsed_seconds"]=7;self.assertEqual(compare_receipts(r,v),"CONFLICT")
    def test_regression_replay(self):self.assertEqual(compare_receipts(ended(),base()),"CONFLICT")
    def test_manual_separate(self):
        r=base();m=dict(schema=1,profile="train",session_id=r["session_id"],observations={"rendu":"KO","pilotage":"NT"})
        self.assertEqual(load_manual(wire(m),r),m);self.assertIn("déclaré (non vérifié)",render_manual(m,r))
    def test_manual_mismatched_session_refused(self):
        m=dict(schema=1,profile="train",session_id="b"*32,observations={"rendu":"OK"})
        with self.assertRaises(Refused):load_manual(wire(m),base())
    def test_manual_arbitrary_text_refused(self):
        m=dict(schema=1,profile="train",session_id="a"*32,observations={"rendu":"my secret"})
        with self.assertRaises(Refused):load_manual(wire(m),base())
    def test_manual_not_collector_field(self):self.bad(lambda r:r.update(manual={"rendu":"OK"}))
if __name__=="__main__":unittest.main()

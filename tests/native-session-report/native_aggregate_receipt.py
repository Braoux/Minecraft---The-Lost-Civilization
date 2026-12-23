"""TLC v2 candidate: bounded native-action aggregate receipt validation only.

No file, network, Docker, game or activation authority. Source labels and exact
bindings are data until the separately reviewed launcher attests the transport.
This contract never accepts raw player names, UUIDs, positions or event payloads.
"""
import json,re,hashlib
MAX_BYTES=16384
MAX_COUNT=1_000_000
MAX_TICKS=432_000  # 6 hours at nominal 20 ticks/s; longer sessions are partial/HOLD.
HEX32=re.compile(r"[0-9a-f]{32}")
HEX64=re.compile(r"[0-9a-f]{64}")
SOURCES={"native_host","simulated","player_declared"}
MODES={"player","closed_smoke","fixture"}
COVERAGE={"complete","partial","unavailable"}
PHASES={"checkpoint","terminal"}
COMMON={"actor_reset_request","actor_reset_refused"}
# Only events named here can be reported. These are candidate observer contracts,
# not a statement that any delivered v1 mod currently implements them.
EVENTS={
 "create":COMMON|{"transmission_active_observed","transmission_stopped_observed","actor_station_entry","actor_hub_return","actor_reset_applied_observed"},
 "rail":COMMON|{"cart_motion_segment_observed","cart_stop_observed","actor_hub_return","actor_cart_reset_accepted","actor_cart_reset_complete","cart_passenger_present_observed"},
 "ground":COMMON|{"stock_debit_observed","drive_motion_segment_observed","drive_stop_observed","brake_engaged_observed","actor_reset_confirmed","actor_reset_halt_requested"},
 "train":COMMON|{"train_motion_segment_observed","train_stop_observed","station_arrival_observed"},
 "naval":COMMON|{"hull_motion_segment_observed","hull_stop_observed","stock_debit_observed","hull_passenger_present_observed","actor_reset_confirmed","actor_reset_halt_requested"},
 "sub415":COMMON|{"hull_motion_segment_observed","hull_stop_observed","depth_band_transition_observed","ballast_state_transition_observed","stored_water_observation","hull_passenger_present_observed"},
 "crew120":COMMON|{"train_motion_segment_observed","train_stop_observed","station_arrival_observed","stock_debit_observed","cargo_transfer_observed","actor_role_confirmation"},
 "civilair":COMMON|{"airframe_motion_segment_observed","airframe_grounded_observed","airframe_last_grounded_after_airborne_observed"},
 # Reserved candidate, not an available package. Caller must pin a future
 # independently reviewed weather lab release before accepting any receipt.
 "weather":COMMON|{"actor_weather_command_attempt","actor_weather_command_refused","actor_weather_command_applied","weather_command_verified","weather_command_superseded","weather_state_transition_observed","actor_weather_sample_request","actor_weather_sample_verified","actor_weather_sample_refused","weather_storm_safety_cancel","weather_restore_observed"},
}
TOP={"schema","profile","release_version","release_sha256","seed_sha256","host_sha256","session_id","generation","source","mode","sequence","phase","ticks_observed","authenticated_peak","metrics"}
BIND={"profile","release_version","release_sha256","seed_sha256","host_sha256","session_id","generation","source","mode"}
METRIC={"value","coverage","failures"}
class Refused(ValueError):pass
def need(test,reason):
 if not test:raise Refused(reason)
def integer(x,lo,hi):return type(x) is int and lo<=x<=hi
def obj(pairs):
 d={}
 for k,v in pairs:
  need(k not in d,"DUPLICATE");d[k]=v
 return d
def int_parser(s):
 need(len(s)<=10,"INTEGER_SIZE");return int(s)
def no_number(_):raise Refused("NON_INTEGER")
def parse(raw):
 need(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,"INPUT_SIZE")
 try:return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=obj,parse_int=int_parser,parse_float=no_number,parse_constant=no_number)
 except (UnicodeError,json.JSONDecodeError,RecursionError):raise Refused("FORMAT") from None
def check_binding(d):
 need(type(d) is dict and set(d)==BIND,"BIND_FIELDS")
 need(type(d["profile"]) is str and d["profile"] in EVENTS,"PROFILE")
 need(type(d["release_version"]) is str and re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}(?:-prequalification)?",d["release_version"]),"VERSION")
 for k in ("release_sha256","seed_sha256","host_sha256"):need(type(d[k]) is str and HEX64.fullmatch(d[k]),"HASH")
 for k in ("session_id","generation"):need(type(d[k]) is str and HEX32.fullmatch(d[k]) and d[k]!="0"*32,"CHALLENGE")
 need(d["session_id"]!=d["generation"],"CHALLENGE_ALIAS")
 need(type(d["source"]) is str and d["source"] in SOURCES and type(d["mode"]) is str and d["mode"] in MODES,"SOURCE_MODE")
 need((d["source"]=="native_host" and d["mode"] in {"player","closed_smoke"}) or (d["source"]=="simulated" and d["mode"]=="fixture") or (d["source"]=="player_declared" and d["mode"]=="player"),"SOURCE_MODE")
 return d
def metric(x,cap=MAX_COUNT):
 need(type(x) is dict and set(x)==METRIC,"METRIC_FIELDS")
 need(type(x["coverage"]) is str and x["coverage"] in COVERAGE and integer(x["failures"],0,MAX_COUNT),"COVERAGE")
 if x["coverage"]=="unavailable":
  need(x["value"] is None,"UNKNOWN_VALUE")
 else:
  need(integer(x["value"],0,cap),"METRIC_VALUE")
 if x["coverage"]=="complete":need(x["failures"]==0,"COMPLETE_FAILURE")
 return x
def val(m):return m["value"]
def complete(m):return m["coverage"]=="complete"
def bound_relation(a,b):
 # If the antecedent is a complete count, a known later count cannot exceed it.
 # With partial observations do not fabricate missing precursor evidence.
 if complete(b) and val(a) is not None:need(val(a)<=val(b),"EVENT_ORDER")
def disjoint(a,b,total):
 if complete(total) and val(a) is not None and val(b) is not None:need(val(a)+val(b)<=val(total),"EVENT_ORDER")
def validate_receipt(d,expected):
 """Expected binding MUST be separately trusted. Matching it is not transport proof."""
 e=check_binding(expected)
 need(type(d) is dict and set(d)==TOP and type(d["schema"]) is int and d["schema"]==2,"FIELDS")
 actual=check_binding({k:d[k] for k in BIND});need(actual==e,"SCOPE")
 need(integer(d["sequence"],0,4095),"SEQUENCE")
 need(type(d["phase"]) is str and d["phase"] in PHASES,"PHASE")
 ticks=metric(d["ticks_observed"],MAX_TICKS)
 peak=metric(d["authenticated_peak"],4)
 if d["source"]!="native_host":
  # A simulation/manual report can count its own events but cannot present
  # actual authenticated actor count or actual native tick observations.
  need(val(ticks) is None and val(peak) is None,"NON_NATIVE_AUTHORITY")
 elif d["mode"]=="closed_smoke":
  need(val(peak) in (None,0),"SMOKE_ACTOR")
 need(type(d["metrics"]) is dict and set(d["metrics"])==EVENTS[d["profile"]],"METRIC_SET")
 for k,v in d["metrics"].items():
  metric(v)
  if (k.startswith("actor_") or k in {"weather_command_verified","weather_command_superseded"}) and d["source"]=="native_host":
   if d["mode"]=="closed_smoke" or (complete(peak) and val(peak)==0):need(val(v) in (None,0),"ACTOR_EVENT")
 m=d["metrics"]
 bound_relation(m["actor_reset_refused"],m["actor_reset_request"])
 if "actor_reset_confirmed" in m:
  bound_relation(m["actor_reset_confirmed"],m["actor_reset_request"])
  disjoint(m["actor_reset_refused"],m["actor_reset_confirmed"],m["actor_reset_request"])
  if "actor_reset_halt_requested" in m:bound_relation(m["actor_reset_halt_requested"],m["actor_reset_confirmed"])
 if "actor_cart_reset_accepted" in m:
  bound_relation(m["actor_cart_reset_accepted"],m["actor_reset_request"])
  disjoint(m["actor_reset_refused"],m["actor_cart_reset_accepted"],m["actor_reset_request"])
  bound_relation(m["actor_cart_reset_complete"],m["actor_cart_reset_accepted"])
 if "actor_reset_applied_observed" in m:
  bound_relation(m["actor_reset_applied_observed"],m["actor_reset_request"])
  disjoint(m["actor_reset_refused"],m["actor_reset_applied_observed"],m["actor_reset_request"])
 if "actor_weather_command_attempt" in m:
  bound_relation(m["actor_weather_command_refused"],m["actor_weather_command_attempt"])
  bound_relation(m["actor_weather_command_applied"],m["actor_weather_command_attempt"])
  disjoint(m["actor_weather_command_refused"],m["actor_weather_command_applied"],m["actor_weather_command_attempt"])
  bound_relation(m["weather_command_verified"],m["actor_weather_command_applied"])
  bound_relation(m["weather_command_superseded"],m["actor_weather_command_applied"])
  disjoint(m["weather_command_verified"],m["weather_command_superseded"],m["actor_weather_command_applied"])
  bound_relation(m["actor_weather_sample_verified"],m["actor_weather_sample_request"])
  bound_relation(m["actor_weather_sample_refused"],m["actor_weather_sample_request"])
  disjoint(m["actor_weather_sample_verified"],m["actor_weather_sample_refused"],m["actor_weather_sample_request"])
 # Terminal means host snapshot closed to further updates, NOT that Minecraft
 # saved or Docker successfully stopped. External finalization remains separate.
 return d
def load_receipt(raw,expected):return validate_receipt(parse(raw),expected)
def canonical_bytes(d,expected):
 validate_receipt(d,expected)
 raw=(json.dumps(d,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")
 need(len(raw)<=MAX_BYTES,"INPUT_SIZE");return raw
def hash_receipt(d,expected):return hashlib.sha256(canonical_bytes(d,expected)).hexdigest()
def monotone(old,new):
 # A once-observed value remains a historical lower bound. Failure increases
 # can degrade coverage but cannot erase old observations or recover complete
 # coverage after a missed interval.
 need(new["failures"]>=old["failures"],"FAILURE_REWIND")
 if old["value"] is not None:need(new["value"] is not None and new["value"]>=old["value"],"COUNTER_REWIND")
 if old["coverage"]=="partial":need(new["coverage"]=="partial","COVERAGE_REWIND")
 if old["coverage"]=="complete":need(new["coverage"]!="unavailable","COVERAGE_REWIND")
 if old["coverage"]=="unavailable":need(new["coverage"]!="complete","COVERAGE_REWIND")
def compare_receipts(old,new,expected):
 """Same-generation comparison, not storage or a global anti-replay service."""
 validate_receipt(old,expected);validate_receipt(new,expected)
 if old["sequence"]==new["sequence"]:
  need(canonical_bytes(old,expected)==canonical_bytes(new,expected),"SEQUENCE_CONFLICT")
  return "duplicate"
 need(old["phase"]!="terminal","AFTER_TERMINAL")
 need(new["sequence"]==old["sequence"]+1,"SEQUENCE_GAP")
 for key in ("ticks_observed","authenticated_peak"):monotone(old[key],new[key])
 for k in old["metrics"]:monotone(old["metrics"][k],new["metrics"][k])
 return "successor"
def interpretation(receipt,expected,transport_verified=False,clean_stop_verified=False):
 """Conservative labels. Booleans originate in an independent local launcher adapter,
 never in the supplied receipt. No caller/validator may turn these into human QA."""
 validate_receipt(receipt,expected);need(type(transport_verified) is bool and type(clean_stop_verified) is bool,"ADAPTER_FLAG")
 need(not clean_stop_verified or transport_verified,"UNBOUND_STOP")
 if receipt["source"]=="simulated":return "simulation_only"
 if receipt["source"]=="player_declared":return "self_report_only"
 if not transport_verified:return "unverified_native_claim"
 if receipt["mode"]=="closed_smoke":return "native_closed_smoke_aggregate_only"
 if receipt["phase"]!="terminal" or not clean_stop_verified:return "native_aggregate_incomplete_session"
 return "native_aggregate_observed_not_human_qualification"

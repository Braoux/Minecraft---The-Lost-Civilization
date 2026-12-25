"""Private bounded inverse travel author budget, not evidence or a route.
Continuous independent hypothetical speed/overhead intervals; integer
design distances in blocks. Exact rational arithmetic, no observation.
"""
from fractions import Fraction
from math import floor,ceil
import json,re,sys

MAX_INPUT=16384
MAX_T=14400
MAX_D=100000
ID=re.compile(r"[a-z][a-z0-9-]{0,31}")
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d
def keys(o,s):
    if type(o)is not dict or set(o)!=set(s.split()):raise ValueError("schema")
def integer(x,lo,hi):
    return type(x)is int and lo<=x<=hi
def pair(a,lo,hi):
    if type(a)is not list or len(a)!=2 or not all(integer(v,lo,hi)for v in a)or a[0]>a[1]:
        raise ValueError("bounds")
    return a
def leg(o):
    keys(o,"speed_milliblocks_per_sim_second stop_s turn_s resupply_s target_s")
    v=tuple(Fraction(x,1000)for x in pair(o["speed_milliblocks_per_sim_second"],1,100000))
    durations=[pair(o[k],0,MAX_T)for k in ("stop_s","turn_s","resupply_s")]
    h=tuple(sum(r[i]for r in durations)for i in (0,1))
    t=tuple(pair(o["target_s"],0,MAX_T))
    if h[1]>MAX_T:raise ValueError("overhead")
    return v,h,t
def envelope(l,mode):
    (v0,v1),(h0,h1),(t0,t1)=l
    if mode=="possible":
        lo=ceil((t0-h1)*v0);hi=floor((t1-h0)*v1)
    else:
        lo=ceil((t0-h0)*v1);hi=floor((t1-h1)*v0)
    lo=max(0,lo);hi=min(MAX_D,hi)
    return (lo,hi)if lo<=hi else None
def relevant_time(l,d,mode):
    (v0,v1),(h0,h1),(t0,t1)=l
    if mode=="possible":
        # Lowest achievable in-band time, NOT just fastest travel.
        return max(Fraction(t0),Fraction(d)/v1+h0)
    return Fraction(d)/v0+h1
def max_given(l,env,remaining,mode):
    if env is None:return None
    (v0,v1),(h0,h1),(t0,t1)=l
    if mode=="possible":
        if remaining<t0:return None
        hi=floor((remaining-h0)*v1)
    else:hi=floor((remaining-h1)*v0)
    hi=min(hi,env[1])
    return hi if hi>=env[0]else None
def seconds_exact(x):
    return {"numerator_s":x.numerator,"denominator":x.denominator}
def calculate(out,back,dwell,horizon,mode):
    ea,eb=envelope(out,mode),envelope(back,mode)
    result={"independent_outbound_distance_blocks":ea,
            "independent_return_distance_blocks":eb,
            "joint_projection_outbound_blocks":None,"joint_projection_return_blocks":None,
            "minimum_distance_pair_blocks":None,"minimum_pair_relevant_total_seconds":None,
            "both_projection_upper_joint_feasible":None,
            "coupling":"independent intervals are NOT a joint rectangle; choose both and re-evaluate sum"}
    if ea is None or eb is None:return {**result,"state":"EMPTY_LEG_INTERVAL"}
    dwell_used=dwell[0]if mode=="possible"else dwell[1]
    ma=relevant_time(out,ea[0],mode);mb=relevant_time(back,eb[0],mode)
    total=ma+mb+dwell_used
    if total>horizon:
        return {**result,"state":"HORIZON_INFEASIBLE","minimum_pair_relevant_total_seconds":seconds_exact(total)}
    cap_a=max_given(out,ea,Fraction(horizon)-dwell_used-mb,mode)
    cap_b=max_given(back,eb,Fraction(horizon)-dwell_used-ma,mode)
    if cap_a is None or cap_b is None:raise ValueError("internal bound")
    at_upper=relevant_time(out,cap_a,mode)+relevant_time(back,cap_b,mode)+dwell_used
    return {**result,"state":"CONDITIONAL_PAIR_EXISTS",
        "joint_projection_outbound_blocks":[ea[0],cap_a],
        "joint_projection_return_blocks":[eb[0],cap_b],
        "minimum_distance_pair_blocks":[ea[0],eb[0]],
        "minimum_pair_relevant_total_seconds":seconds_exact(total),
        "both_projection_upper_joint_feasible":at_upper<=horizon,
        "both_projection_upper_relevant_total_seconds":seconds_exact(at_upper)}
def main(doc):
    keys(doc,"schema kind status scenarios")
    if type(doc["schema"])is not int or doc["schema"]!=1 or doc["kind"]!="synthetic_author_travel_budget_hypothesis"or doc["status"]!="HYPOTHESIS_NOT_OBSERVED":raise ValueError("hypothesis only")
    if type(doc["scenarios"])is not list or not 1<=len(doc["scenarios"])<=8:raise ValueError("count")
    seen=set();rows=[]
    for o in doc["scenarios"]:
        keys(o,"id outbound return destination_dwell_s horizon_s")
        id=o["id"]
        if type(id)is not str or not ID.fullmatch(id)or id in seen:raise ValueError("scenario")
        seen.add(id)
        a,b=leg(o["outbound"]),leg(o["return"])
        dwell=pair(o["destination_dwell_s"],0,MAX_T);h=o["horizon_s"]
        if not integer(h,1,MAX_T):raise ValueError("horizon")
        rows.append({"id":id,"horizon_s":h,"destination_dwell_s":dwell,
                     "possible_assumption_overlap":calculate(a,b,dwell,h,"possible"),
                     "robust_entire_assumption_box":calculate(a,b,dwell,h,"robust")})
    return {"schema":1,"kind":"inverse_travel_budget_author_hypotheses_only",
            "distance_cap_blocks":MAX_D,"rows":rows,"authority":"none",
            "actual_speed":None,"actual_route":None,"actual_site":None}
if __name__=="__main__":
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:raise ValueError("size")
        doc=json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
        print(json.dumps(main(doc),indent=2,sort_keys=True))
    except (ValueError,TypeError,KeyError,RecursionError):
        print("invalid author hypothesis",file=sys.stderr);raise SystemExit(2)

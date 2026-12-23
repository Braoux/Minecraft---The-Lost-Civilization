"""Pure model only: accepts hypothetical trusted-observation shape, never gameplay credit.

No server hooks, authenticators, game classes, fake actors, I/O, persistence or
authority. Caller-provided booleans are NOT authentication. Fixed roster only;
role handoff/concurrency/recovery require an independent server adapter.
"""
from collections.abc import Mapping

ROLES = ("driver", "engineer", "navigation", "cargo")
STATIONS = {"A", "B", "C"}
DEMAND = {"B": 1, "C": 2}

def integer(x):
    return type(x) is int and 0 <= x < (1 << 63)

def truth(x):
    return x is True

def evaluate(record):
    """Return a model classification; MODEL_MATCH is never actual team success."""
    try:
        if record["mode"] == "individual":
            return "DIAGNOSTIC_ONLY"
        if record["mode"] != "team" or record["scope"] != "synthetic_design_model":
            return "MODEL_REFUSED"
        roles = record["roles"]
        if not isinstance(roles, Mapping) or set(roles) != set(ROLES):
            return "MODEL_REFUSED"
        actors = tuple(roles[r] for r in ROLES)
        if any(type(a) is not str or not a or len(a)>64 for a in actors) or len(set(actors))!=4:
            return "MODEL_REFUSED"
        train=record["train"]
        if type(train) is not str or not train or len(train)>64:
            return "MODEL_REFUSED"
        # This proof-of-shape model accepts only a continuous fixed-roster mission.
        # It deliberately does not implement binding/authentication or role changes.
        legs=record["legs"]
        if not isinstance(legs,list) or len(legs)!=3:
            return "MODEL_REFUSED"
        path=[legs[0]["from"]]+[leg["to"] for leg in legs]
        if path not in (["A","B","C","A"],["A","C","B","A"]):
            return "MODEL_REFUSED"
        for i,leg in enumerate(legs):
            if (leg["from"]!=path[i] or leg["train"]!=train or leg["selected"]!=leg["to"]
                or leg["selected_by"]!=roles["navigation"] or leg["controlled_by"]!=roles["driver"]
                or not truth(leg["native_movement"]) or not truth(leg["native_parked"])
                or not truth(leg["authenticated_observation"])
                or not truth(leg["continuous_boarding_observation"])
                or type(leg["aboard"]) is not list or len(leg["aboard"])!=4
                or set(leg["aboard"])!=set(actors)
                or not integer(leg["depart_tick"]) or not integer(leg["arrive_tick"])
                or leg["arrive_tick"]<=leg["depart_tick"]
                or (i and leg["depart_tick"]<=legs[i-1]["arrive_tick"])):
                return "MODEL_REFUSED"
        mounted=3
        deliveries=record["deliveries"]
        if not isinstance(deliveries,list) or len(deliveries)!=2:
            return "MODEL_REFUSED"
        for i,event in enumerate(deliveries):
            station=path[i+1]; quantity=DEMAND[station]
            if (event["station"]!=station or event["train"]!=train or event["actor"]!=roles["cargo"]
                or not truth(event["authenticated_observation"]) or not truth(event["native_transfer"])
                or not integer(event["tick"]) or not legs[i]["arrive_tick"]<event["tick"]<legs[i+1]["depart_tick"]
                or any(not integer(event[k]) for k in ("mounted_before","mounted_after","depot_before","depot_after"))
                or event["item"]!="minecraft:iron_ingot" or event["mounted_before"]!=mounted
                or event["mounted_after"]!=mounted-quantity or event["depot_before"]!=0
                or event["depot_after"]!=quantity):
                return "MODEL_REFUSED"
            mounted-=quantity
        final=record["final"]
        expected={"A":0,"B":1,"C":2}
        if (final["train"]!=train or final["station"]!="A" or not truth(final["native_parked"])
            or not truth(final["native_inventory_observation"]) or not integer(final["tick"])
            or final["tick"]<legs[-1]["arrive_tick"] or not integer(final["mounted_iron"])
            or final["mounted_iron"]!=mounted or not isinstance(final["depot_delta"],Mapping)
            or set(final["depot_delta"])!=set(expected)
            or any(not integer(final["depot_delta"][k]) or final["depot_delta"][k]!=v for k,v in expected.items())):
            return "MODEL_REFUSED"
        # The resource proof is an engineering contribution, not a physical
        # movement interlock. Separate diagnostics remain valid without it.
        fuel=record["fuel"]
        if (fuel["actor"]!=roles["engineer"] or fuel["train"]!=train or fuel["station"]!="A"
            or fuel["item"]!="minecraft:coal" or not truth(fuel["authenticated_observation"])
            or not truth(fuel["native_transfer"]) or not truth(fuel["native_consumption"])
            or any(not integer(fuel[k]) for k in ("load_tick","consume_tick","quay_before","quay_after","mounted_before","mounted_after_load","mounted_after_consume"))
            or not fuel["load_tick"]<legs[0]["depart_tick"]<=fuel["consume_tick"]<=legs[-1]["arrive_tick"]
            or (fuel["quay_before"],fuel["quay_after"],fuel["mounted_before"],fuel["mounted_after_load"],fuel["mounted_after_consume"])!=(2,1,0,1,0)):
            return "MODEL_REFUSED"
        return "MODEL_MATCH"
    except (KeyError,TypeError,IndexError,ValueError):
        return "MODEL_REFUSED"

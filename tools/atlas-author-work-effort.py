"""Author-only comparison of voluntary infrastructure effort vs no-work.

All amounts are declared person-minutes, not measurements or elapsed time.
No game/world/inventory/network I/O, decision, allocation or authority.
"""
import json
import sys

MAX_INPUT = 8192
MAX_MINUTES = 1_000_000
MAX_HORIZON = 1000
SCHEMA = "tlc-author-work-effort-v1"
PHASES = ("prepare", "transport", "build")
LEGS = ("outbound", "return")
DECLARATION = "same-purpose-no-work-vs-optional-work"


def need(ok):
    if not ok:
        raise ValueError("invalid or incomparable work effort hypothesis")


def fields(x, keys):
    need(type(x) is dict and set(x) == set(keys))


def integer(v, low, high):
    return type(v) is int and low <= v <= high


def interval(x):
    if x is None:
        return None
    need(type(x) is list and len(x) == 2
         and all(integer(v, 0, MAX_MINUTES) for v in x) and x[0] <= x[1])
    return tuple(x)


def total(values):
    return tuple(sum(x[i] for x in values) for i in (0, 1))


def positive_roundtrip_break_even(investment, saving):
    # First strictly positive integer count with n*saving >= investment.
    # A zero upfront cost and no saving ties at the first positive round trip.
    if saving < 0 or (saving == 0 and investment > 0):
        return None
    if saving == 0:
        return 1
    return max(1, (investment + saving - 1) // saving)


def calculate(doc):
    fields(doc, ("schema", "kind", "comparison", "roundtrips", "no_work",
                 "optional_work", "one_time", "upkeep_per_roundtrip"))
    need(doc["schema"] == SCHEMA and doc["kind"] == "hypothesis-only"
         and doc["comparison"] == DECLARATION
         and integer(doc["roundtrips"], 1, MAX_HORIZON))
    fields(doc["no_work"], LEGS)
    fields(doc["optional_work"], LEGS)
    fields(doc["one_time"], PHASES)
    values = {}
    for key, group, phases in (("no_work", doc["no_work"], LEGS),
                               ("optional_work", doc["optional_work"], LEGS),
                               ("one_time", doc["one_time"], PHASES)):
        for phase in phases:
            values[key + "." + phase] = interval(group[phase])
    values["upkeep_per_roundtrip"] = interval(doc["upkeep_per_roundtrip"])
    unknown = sorted(k for k, v in values.items() if v is None)
    out = dict(schema=SCHEMA, kind="hypothesis-only", unit="person-minutes",
               status="HOLD_UNKNOWN_DECLARED_EFFORT", unknown=unknown,
               roundtrips=doc["roundtrips"], budget=None,
               execution_authorized=False, measurement=False)
    if unknown:
        return out
    baseline = total([values["no_work." + k] for k in LEGS])
    active = total([values["optional_work." + k] for k in LEGS]
                   + [values["upkeep_per_roundtrip"]])
    investment = total([values["one_time." + k] for k in PHASES])
    saving = (baseline[0] - active[1], baseline[1] - active[0])
    n = doc["roundtrips"]
    benefit = (n * saving[0] - investment[1], n * saving[1] - investment[0])
    # "Possible" uses optimistic independent endpoints; not a probability.
    # "Guaranteed" is a lower bound only within these declared intervals.
    possible = positive_roundtrip_break_even(investment[0], saving[1])
    guaranteed = positive_roundtrip_break_even(investment[1], saving[0])
    if benefit[0] > 0:
        result = "NET_GAIN_ALL_DECLARED_VALUES"
    elif benefit[1] < 0:
        result = "NET_LOSS_ALL_DECLARED_VALUES"
    elif benefit == (0, 0):
        result = "TIE_ALL_DECLARED_VALUES"
    elif benefit[0] == 0:
        result = "NON_NEGATIVE_ALL_DECLARED_VALUES"
    elif benefit[1] == 0:
        result = "NON_POSITIVE_ALL_DECLARED_VALUES"
    else:
        result = "INDETERMINATE_DECLARED_VALUES"
    out.update(status="HYPOTHETICAL_EFFORT_COMPARISON_ONLY",
               budget=dict(no_work_per_roundtrip=baseline,
                           optional_work_per_roundtrip_with_upkeep=active,
                           one_time_effort=investment,
                           saving_per_roundtrip=saving,
                           net_saving_at_horizon=benefit,
                           classified_at_horizon=result,
                           possible_break_even_positive_roundtrips=possible,
                           guaranteed_break_even_positive_roundtrips=guaranteed))
    return out


def unique(items):
    result = {}
    for key, value in items:
        need(key not in result)
        result[key] = value
    return result


if __name__ == "__main__":
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT + 1)
        need(0 < len(raw) <= MAX_INPUT)
        doc = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=unique,
                         parse_constant=lambda _: need(False))
        print(json.dumps(calculate(doc), sort_keys=True, allow_nan=False))
    except (ValueError, TypeError, RecursionError):
        print("invalid or incomparable work effort hypothesis", file=sys.stderr)
        raise SystemExit(2)

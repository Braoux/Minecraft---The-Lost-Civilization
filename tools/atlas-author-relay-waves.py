"""Author-only two-leg relay wave calculation for one exact public drawing bill.

No network topology, inventory, transport model, receipt, game/world I/O, or
measured capacity/duration. Lots are hypothetical indivisible homogeneous groups.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import stat
import sys

BILL_SHA256 = "64d7db83f4ab4c8a2eee01263b7e600f191d5bbb785d81e4944ee85d53a6dc2f"
BILL_RELATIVE_PATH = "examples/atlas-masonry-rise-bay-composition-nomenclature.json"
MAX_BILL, MAX_INPUT = 16 * 1024, 16 * 1024
MATERIALS = {
    "minecraft:stone": 48,
    "minecraft:stone_bricks": 78,
    "minecraft:polished_andesite": 72,
    "minecraft:stone_brick_slab": 40,
    "minecraft:polished_andesite_slab": 12,
}
MAX_LOTS = 250
SCENARIO_KEYS = {"lot_units_max", "first_capacity_lots", "second_capacity_lots", "relay_buffer_lots"}


def need(ok):
    if not ok:
        raise ValueError("author relay calculation refused")


def pairs(items):
    result = {}
    for key, value in items:
        need(key not in result)
        result[key] = value
    return result


def decode(raw):
    return json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=pairs,
                      parse_constant=lambda _: need(False))


def pinned_bill(raw):
    need(0 < len(raw) <= MAX_BILL and hashlib.sha256(raw).hexdigest() == BILL_SHA256)
    value = decode(raw)
    need(value["schema"] == "tlc-author-masonry-nomenclature-v1"
         and value["scope"] == "RELATIVE_FINISHED_CELLS_ONLY_NO_WORLD"
         and value["site_authority"] is False
         and value["stock_hypothesis"] is None
         and value["nominal_cells"] == 250
         and value["bill_finished_cells"] == MATERIALS)
    return dict(MATERIALS)


def ceil_div(a, b):
    return (a + b - 1) // b


def lots_for(bill, limit):
    lots = []
    for material, count in sorted(bill.items()):
        while count:
            quantity = min(count, limit)
            lots.append((material, quantity))
            count -= quantity
    need(0 < len(lots) <= MAX_LOTS)
    return lots


def choose_waves(n, first, second, buffer):
    # DP minimizes the number of loaded legs, then number of sequential waves.
    # Descending k and strict score improvement select larger first k on ties.
    best = [(0, 0)] + [None] * n
    selected = [0] * (n + 1)
    for remaining in range(1, n + 1):
        for k in range(min(buffer, remaining), 0, -1):
            prior = best[remaining - k]
            score = (prior[0] + ceil_div(k, first) + ceil_div(k, second), prior[1] + 1)
            if best[remaining] is None or score < best[remaining]:
                best[remaining], selected[remaining] = score, k
    counts, remaining = [], n
    while remaining:
        k = selected[remaining]
        need(0 < k <= min(buffer, remaining))
        counts.append(k)
        remaining -= k
    return best[n], counts


def one(bill, scenario):
    need(type(scenario) is dict and set(scenario) == SCENARIO_KEYS)
    limit = scenario["lot_units_max"]
    need(type(limit) is int and 1 <= limit <= 64)
    first, second, buffer = (scenario[k] for k in
                             ("first_capacity_lots", "second_capacity_lots", "relay_buffer_lots"))
    need(all(x is None or (type(x) is int and 0 <= x <= 128) for x in (first, second, buffer)))
    lots = lots_for(bill, limit)
    n = len(lots)
    package_count = Counter(material for material, _ in lots)
    summary = {"hypothesis": scenario, "lot_count": n,
               "lot_count_by_material": dict(package_count), "finished_bill": bill,
               "status": None, "wave_plan": None,
               "whole_batch_model_admissible": None,
               "independent_loaded_count_lower_bound": None,
               "site_or_transfer_authority": False}
    if any(x is None for x in (first, second, buffer)):
        summary["status"] = "HOLD_UNKNOWN_DECLARED_CAPACITY"
        return summary
    if first == 0 or second == 0 or buffer == 0:
        summary["status"] = "NO_WAVE_FEASIBLE_UNDER_DECLARED_POLICY"
        summary["whole_batch_model_admissible"] = False
        return summary
    bound = ceil_div(n, first) + ceil_div(n, second)
    score, counts = choose_waves(n, first, second, buffer)
    offset, waves, all_units = 0, [], Counter()
    for k in counts:
        # Mixed material lots count equally by declared hypothesis only.
        group = lots[offset:offset + k]
        need(len(group) == k)
        unit_counts = Counter()
        for material, amount in group:
            unit_counts[material] += amount
        all_units.update(unit_counts)
        waves.append({"lots": k, "finished_units_by_material": dict(unit_counts),
                      "first_loaded_legs": ceil_div(k, first),
                      "second_loaded_legs": ceil_div(k, second)})
        offset += k
    f = sum(w["first_loaded_legs"] for w in waves)
    s = sum(w["second_loaded_legs"] for w in waves)
    need(offset == n and dict(all_units) == bill and (f + s, len(waves)) == score
         and f + s >= bound)
    summary.update(status="HYPOTHETICAL_WAVE_PLAN_ONLY",
                   whole_batch_model_admissible=n <= buffer,
                   independent_loaded_count_lower_bound=bound,
                   wave_plan={"waves": waves, "peak_buffer_lots_under_policy": max(counts),
                              "first_loaded_legs": f, "second_loaded_legs": s,
                              "loaded_leg_count": f+s,
                              "first_required_return_legs_by_assumption": f,
                              "second_required_return_legs_by_assumption": s,
                              "return_leg_count_by_assumption": f+s,
                              "all_leg_count_by_assumption": 2*(f+s)})
    return summary


def calculate(bill_source, raw_hypotheses):
    bill = pinned_bill(bill_source)
    need(0 < len(raw_hypotheses) <= MAX_INPUT)
    data = decode(raw_hypotheses)
    need(type(data) is dict and set(data) == {"schema", "evidence", "scenarios"}
         and data["schema"] == "tlc-author-relay-waves-hypothesis-v1"
         and data["evidence"] == "HYPOTHETICAL_NOT_OBSERVED")
    scenarios = data["scenarios"]
    need(type(scenarios) is list and 1 <= len(scenarios) <= 8)
    return {"schema": "tlc-author-relay-waves-result-v1",
            "scope": "HYPOTHETICAL_SEQUENTIAL_RELAY_COUNTS_ONLY",
            "bill_source_sha256": BILL_SHA256,
            "return_policy": "ONE_UNLOADED_OF_THESE_LOTS_RETURN_PER_LOADED_LEG_ASSUMPTION",
            "duration": None, "actual_stock": None, "actual_capacity": None,
            "observed_network": False, "site_or_transfer_authority": False,
            "scenarios": [one(bill, scenario) for scenario in scenarios]}


def main():
    need(len(sys.argv) == 1)
    root = Path(__file__).absolute().parent.parent
    path = root / BILL_RELATIVE_PATH
    need(path.resolve(strict=True) == path and stat.S_ISREG(path.lstat().st_mode))
    with path.open("rb") as stream:
        raw = stream.read(MAX_BILL + 1)
    output = calculate(raw, sys.stdin.buffer.read(MAX_INPUT + 1))
    print(json.dumps(output, sort_keys=True, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, UnicodeError, RecursionError, TypeError, KeyError):
        print("AUTHOR_RELAY_WAVES_REFUSED", file=sys.stderr)
        sys.exit(2)

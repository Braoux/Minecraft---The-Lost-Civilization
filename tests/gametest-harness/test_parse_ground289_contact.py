#!/usr/bin/env python3
"""14 exact synthetic geometry parser regressions. Offline only; no native evidence."""
import parse_ground289_contact as target

rows = ["TLC_GROUND289_NETPID_LOOPBACK_ONLY"]
rows += [
    f"TLC_GROUND289_GEOMETRY_CONVENTION role={role} corners=56 roundtrip=56"
    for role in target.ROLES
]
for tick in target.TICKS:
    for role in target.ROLES:
        rows.append(
            f"TLC_GROUND289_GEOMETRY_HULL tick={tick} role={role} cubemin_clearance=0.01000"
        )
        for wheel in range(4):
            rows.append(
                f"TLC_GROUND289_GEOMETRY_WHEEL tick={tick} role={role} wheel={wheel} "
                "rpm=-32.00000 brake=0 radius=0.96875 tire_min_friction=0.00000 "
                "extension=1.47000 centre_x=0.50000 centre_y=1.47000 centre_z=0.50000 "
                "nominal_rays=3 in_range=2 min_gap=1.47000 floor_friction=0.60000"
            )

def parse(lines):
    return target.parse(("\n".join(lines) + "\n").encode())

assert parse(rows)[:4] == (True, 2, 8, 32)
assert parse(rows[:-1])[:4] == (False, 2, 8, 31)
assert parse(rows + [
    "TLC_GROUND289_GEOMETRY_REFUSED tick=140 role=candidate cause=NO_CLASS_DEF"
])[0] is False
assert parse(rows[:2])[:4] == (False, 1, 0, 0)

bad_cases = (
    rows + [rows[-1]],
    rows + ["joined the game"],
    rows[1:],
    rows[:-1] + [rows[-1].replace("brake=0", "brake=16")],
    rows[:-1] + [rows[-1].replace("in_range=2", "in_range=0")],
    rows[:-1] + [rows[-1].replace("rpm=-32.00000", "rpm=RAW_PRIVATE")],
    rows[:1] + rows[2:],
    rows[:1] + [rows[2], rows[1]] + rows[3:],
    rows + [rows[1]],
    rows[:2] + [rows[1]] + rows[2:],
)
for case in bad_cases:
    try:
        parse(case)
    except target.Refused:
        pass
    else:
        raise AssertionError("invalid synthetic geometry fixture was accepted")

print("Ground289 contact parser fixture: 14 cases passed (not runtime)")

"""Offline checker for two normalized Sable 2.0.6 console captures."""
import argparse
import json
import math
from pathlib import Path
import re

COUNT = re.compile(r"Found (\d+) sub-levels:")
POSITION = re.compile(r"Position: (-?\d+\.\d{2}) (-?\d+\.\d{2}) (-?\d+\.\d{2})")
RIG = re.compile(r"Rig: ([a-zA-Z0-9][a-zA-Z0-9_.:-]{0,95})")


def parse(raw):
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    groups = []
    for prefix, pattern in (("Rig:", RIG), ("Found ", COUNT), ("Position:", POSITION)):
        hits = [line for line in lines if line.startswith(prefix)]
        if len(hits) != 1 or not (match := pattern.fullmatch(hits[0])):
            raise ValueError(f"expected exactly one valid {prefix} line")
        groups.append(match.groups())
    rig, count, xyz = groups
    if count[0] != "1":
        raise ValueError("the selection did not identify exactly one sub-level")
    position = tuple(map(float, xyz))
    if not all(map(math.isfinite, position)):
        raise ValueError("non-finite position")
    return rig[0], position


def compare(before, after, minimum=1.0):
    if not math.isfinite(minimum) or minimum <= 0:
        raise ValueError("threshold must be finite and positive")
    rig, (x0, y0, z0) = parse(before)
    other, (x1, y1, z1) = parse(after)
    if rig != other:
        raise ValueError("capture rig labels do not match")
    horizontal = math.hypot(x1 - x0, z1 - z0)
    vertical = y1 - y0
    if not math.isfinite(horizontal) or not math.isfinite(vertical):
        raise ValueError("non-finite displacement")
    return {"rig": rig, "horizontal_blocks": horizontal, "vertical_delta_blocks": vertical,
            "threshold_blocks": minimum, "meets_threshold": horizontal >= minimum,
            "scope": "observed position change only; powered cause not established"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--min-horizontal", type=float, default=1.0)
    args = parser.parse_args()
    try:
        result = compare(args.before.read_text(encoding="utf-8"),
                         args.after.read_text(encoding="utf-8"), args.min_horizontal)
    except (ValueError, OSError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    print(json.dumps(result, allow_nan=False))
    return 0 if result["meets_threshold"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

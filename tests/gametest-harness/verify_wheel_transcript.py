"""Verify the structured wheel-RPM transcript, offline. Never launch Minecraft."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re

CORE = ("create", "sable", "aeronautics_bundled", "flywheel", "ponder",
        "sablecompanion", "veil", "aeronautics", "offroad", "simulated")
CONTROL_TICKS = (40, 41)
CAP_BYTES = 16 * 1024 * 1024
ROUNDING_TOLERANCE = Decimal("0.011")
RPM = r"-?[0-9]{1,6}\.[0-9]{3}"
OBSERVATION = re.compile(
    r"TLC_WHEEL_OBSERVATION tick=(40|41) coal=(true|false) "
    rf"generated_rpm=({RPM}) engine_rpm=({RPM}) mount_rpm=({RPM})"
)


def verify(text):
    lines = text.splitlines()
    if lines.count("TLC_GAMETEST_NETNS_LOOPBACK_ONLY") != 1:
        raise ValueError("expected one loopback-only runtime marker")
    if len([line for line in lines if line.endswith("[minecraft/GameTestServer]: All 5 required tests passed :)")]) != 1:
        raise ValueError("expected one actual five-test GameTestServer summary")
    if any(re.search(r"\b[1-9][0-9]* required tests? failed\b", line) for line in lines):
        raise ValueError("failed required GameTest reported")
    core = [line.partition("TLC_FUEL_CORE_IDS=")[2] for line in lines if "TLC_FUEL_CORE_IDS=" in line]
    if core != [",".join(CORE)]:
        raise ValueError("missing, duplicate or unrecognized live Core IDs")
    fuel = [line.partition("TLC_FUEL_OBSERVATION ")[2] for line in lines if "TLC_FUEL_OBSERVATION " in line]
    if len(fuel) != 2 or set(fuel) != {"tick=20 coal=true lit=true", "tick=20 coal=false lit=false"}:
        raise ValueError("missing, duplicate or contradictory fuel control")
    found = {}
    for line in lines:
        if "TLC_WHEEL_OBSERVATION" not in line:
            continue
        if line.count("TLC_WHEEL_OBSERVATION") != 1:
            raise ValueError("ambiguous wheel marker")
        raw = line[line.index("TLC_WHEEL_OBSERVATION"):]
        match = OBSERVATION.fullmatch(raw)
        if not match:
            raise ValueError("malformed wheel observation")
        tick, coal, generated, engine, mount = match.groups()
        key = (int(tick), coal == "true")
        if key in found:
            raise ValueError("duplicate wheel observation")
        measured = tuple(Decimal(raw) for raw in (generated, engine, mount))
        expected = Decimal(32 if key[1] else 0)
        if any(abs(abs(value) - expected) > ROUNDING_TOLERANCE for value in measured):
            raise ValueError("wheel observation outside magnitude tolerance")
        if abs(abs(measured[1]) - abs(measured[2])) > ROUNDING_TOLERANCE:
            raise ValueError("wheel and engine magnitudes disagree")
        found[key] = {"tick": key[0], "coal": key[1], "generated_rpm": generated,
                      "engine_rpm": engine, "mount_rpm": mount}
    expected_keys = {(tick, coal) for tick in CONTROL_TICKS for coal in (False, True)}
    if set(found) != expected_keys:
        raise ValueError("missing wheel control at one or more exact ticks")
    return {"required_tests_passed": 5, "core_ids": list(CORE),
            "wheel_observations": [found[key] for key in sorted(found)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript", type=Path)
    args = parser.parse_args()
    try:
        with args.transcript.open("rb") as stream:
            raw = stream.read(CAP_BYTES + 1)
        if len(raw) > CAP_BYTES:
            raise ValueError("oversized transcript")
        report = verify(raw.decode("utf-8", errors="strict"))
    except (OSError, ValueError) as error:
        parser.exit(2, f"Wheel transcript refused: {error}\n")
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()

"""Fail closed unless ordered RCON probes prove one rig assembly."""
import argparse
from pathlib import Path
import re
import sys

ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|§[0-9A-FK-ORa-fk-or]")
COUNT = re.compile(r"Found ([0-9]+) sub-levels:")
UUID = re.compile(r"(?<![0-9a-f])[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}(?=:)", re.I)
ASSEMBLED = re.compile(r"Assembled a region [1-9][0-9]* blocks to a new sub-level")


def clean(text):
    return ANSI.sub("", text).strip()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def contains_storage_value(text, marker, message):
    require(clean(text).count(f'has the following contents: "{marker}"') == 1, message)


def one_sublevel(text, selector):
    reply = clean(text)
    require(COUNT.findall(reply) == ["1"], f"Sable {selector} did not report exactly one sub-level")
    identifiers = [value.lower() for value in UUID.findall(reply)]
    require(len(identifiers) == 1, f"Sable {selector} did not identify one unnamed sub-level")
    return identifiers[0]


def verify(fetch, stage):
    contains_storage_value(fetch("loaded"), "TLC_CHUNK_LOADED", "The test chunk is not proven loaded")
    baseline = clean(fetch("before"))
    require(baseline == "No sub-levels found", "No clean assembly baseline")
    if stage == "baseline":
        return
    contains_storage_value(fetch("placed"), "TLC_WHEEL_PLACED", "Wheel placement not proven")
    if stage == "placement":
        return
    require(len(ASSEMBLED.findall(clean(fetch("assemble")))) == 1, "Assembly command did not report success")
    contains_storage_value(fetch("vacated"), "TLC_SOURCE_VACATED", "Source position not proven vacant")
    require(one_sublevel(fetch("all"), "@e") == one_sublevel(fetch("latest"), "@l"),
            "Latest and only Sable sub-level identifiers differ")


def main(argv=None):
    cmd = argparse.ArgumentParser(description=__doc__)
    modes = cmd.add_mutually_exclusive_group()
    modes.add_argument("--baseline-only", action="store_true")
    modes.add_argument("--before-assembly", action="store_true")
    cmd.add_argument("directory", type=Path)
    args = cmd.parse_args(argv)
    stage = "baseline" if args.baseline_only else "placement" if args.before_assembly else "complete"
    try:
        verify(lambda name: (args.directory / name).read_text(encoding="utf-8"), stage)
    except (OSError, ValueError) as e:
        print(f"Rig evidence refused: {e}", file=sys.stderr)
        return 2
    if stage == "complete":
        print("Rig: wheel placement confirmed; source vacated; one Sable sub-level confirmed with @e and @l.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

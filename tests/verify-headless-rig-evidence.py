"""Fail closed unless ordered RCON probes prove one rig assembly."""
import argparse
from pathlib import Path
import re
import sys

ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|§[0-9A-FK-ORa-fk-or]")
NUMBER = r"-?[0-9]+(?:\.[0-9]+)?"
POSE = re.compile(r"Position:\s*(" + NUMBER + r")\s+(" + NUMBER + r")\s+(" + NUMBER + r")")
COUNT = re.compile(r"Found ([0-9]+) sub-levels:")
UUID = re.compile(r"(?<![0-9a-f])[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}(?=:)", re.I)
ASSEMBLED = re.compile(r"Assembled a region [1-9][0-9]* blocks to a new sub-level")


def clean(text):
    return ANSI.sub("", text).strip()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def contains_storage_value(text, marker, message):
    require(clean(text) in (
        f'Storage tlc_lab03:probe has the following contents: "{marker}"',
        f'tlc_lab03:probe has the following contents: "{marker}"',
    ), message)


def one_sublevel(text, selector):
    reply = clean(text)
    require(COUNT.findall(reply) == ["1"], f"Sable {selector} did not report exactly one sub-level")
    identifiers = [value.lower() for value in UUID.findall(reply)]
    require(len(identifiers) == 1, f"Sable {selector} did not identify one unnamed sub-level")
    poses = POSE.findall(reply)
    require(len(poses) == 1, f"Sable {selector} did not report one numeric pose")
    x, y, z = map(float, poses[0])
    require(1598 <= x <= 1606 and 70 <= y <= 90 and 1598 <= z <= 1606,
            f"Sable {selector} pose outside the test pad bounds")
    return identifiers[0]


def verify(fetch, stage, report=lambda _message: None):
    contains_storage_value(fetch("loaded"), "TLC_CHUNK_LOADED", "The test chunk is not proven loaded")
    baseline = clean(fetch("before"))
    require(baseline == "No sub-levels found", "No clean assembly baseline")
    if stage == "baseline":
        return
    contains_storage_value(fetch("placed"), "TLC_WHEEL_PLACED", "Wheel placement not proven")
    if stage == "placement":
        return
    reply = clean(fetch("assemble"))
    ack = "seen" if len(ASSEMBLED.findall(reply)) == 1 else "not-seen"
    explicit_failure = bool(re.search(r"couldn['’]t assemble sub-level|too many blocks", reply, re.I))
    if explicit_failure:
        ack = "failure"
    faults = []
    try:
        contains_storage_value(fetch("vacated"), "TLC_SOURCE_VACATED", "Source position not proven vacant")
        source = "yes"
    except ValueError as e:
        faults.append(str(e))
        source = "no"
    identities = {}
    for key, selector in (("all", "@e"), ("latest", "@l")):
        try:
            identities[key] = one_sublevel(fetch(key), selector)
        except ValueError as e:
            faults.append(str(e))
    match = len(identities) == 2 and identities["all"] == identities["latest"]
    if len(identities) == 2 and not match:
        faults.append("Latest and only Sable sub-level identifiers differ")
    report(f"Rig evidence: command-ack={ack}; source-vacated={source}; "
           f"global-single={'yes' if 'all' in identities else 'no'}; "
           f"latest-single={'yes' if 'latest' in identities else 'no'}; "
           f"same-identity={'yes' if match else 'no'}.")
    require(not faults, "; ".join(faults))


def main(argv=None):
    cmd = argparse.ArgumentParser(description=__doc__)
    modes = cmd.add_mutually_exclusive_group()
    modes.add_argument("--baseline-only", action="store_true")
    modes.add_argument("--before-assembly", action="store_true")
    cmd.add_argument("directory", type=Path)
    args = cmd.parse_args(argv)
    stage = "baseline" if args.baseline_only else "placement" if args.before_assembly else "complete"
    try:
        verify(lambda name: (args.directory / name).read_text(encoding="utf-8"), stage,
               lambda message: print(message, file=sys.stderr))
    except (OSError, ValueError) as e:
        print(f"Rig evidence refused: {e}", file=sys.stderr)
        return 2
    if stage == "complete":
        print("Rig: wheel placement confirmed; source vacated; one Sable sub-level confirmed with @e and @l.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

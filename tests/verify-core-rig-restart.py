"""Validate that the same unique Sable rig was recovered after a real restart."""
import argparse
import importlib.util
from pathlib import Path
import sys

spec = importlib.util.spec_from_file_location("rig_verifier", Path(__file__).with_name("verify-headless-rig-evidence.py"))
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


def check(before, after):
    verifier.verify(before, "complete")
    verifier.contains_storage_value(after("loaded"), "TLC_CHUNK_LOADED", "persisted chunk marker not recovered")
    verifier.contains_storage_value(after("vacated"), "TLC_SOURCE_VACATED", "source wheel location not vacant after restart")
    original = verifier.one_sublevel(before("all"), "pre-restart global")
    recovered = verifier.one_sublevel(after("all"), "post-restart global")
    latest = verifier.one_sublevel(after("latest"), "post-restart latest")
    verifier.require(recovered == latest == original, "post-restart rig identity did not match baseline")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--quiet", action="store_true")
    cli.add_argument("before", type=Path)
    cli.add_argument("after", type=Path)
    p = cli.parse_args(argv)
    try:
        check(lambda key: (p.before / key).read_text(encoding="utf-8"),
              lambda key: (p.after / key).read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        if not p.quiet:
            reason = str(err) if isinstance(err, ValueError) else "restart diagnostic file unavailable"
            print("Restart evidence refused: " + reason, file=sys.stderr)
        return 2
    if not p.quiet:
        print("Restart rig: persisted loaded marker, vacant source, unique Sable rig, same identity and two bounded poses.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

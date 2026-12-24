"""One-click read-only verification of the latest local TLC alpha backup.

No Docker commands, no extraction, no world access or automatic upload.
The enclosing backup folder is assumed to be under the operator's control.
Only a structural/integrity result is returned, never a proof of lineage,
closure, authenticity, a successful restore or gameplay.
"""
import os
from pathlib import Path
import re
import stat
import sys
import tarfile

from alpha_tar_restore import MAX_ARCHIVE, verify_or_restore, windows_api
from world_backup import need, safe_path

MAX_DIRECTORY_ENTRIES = 20_000
NAME = re.compile(r"(alpha-[0-9]{8}-[0-9]{6}-[a-f0-9]{8}\.tar)(\.sha256|\.partial)?")
PREFIX = "TLC_BACKUP_CHECK"
STAGES = {"host", "selection", "verification", "recheck"}


class CheckRefused(ValueError):
    def __init__(self, stage):
        need(stage in STAGES, "invalid stage")
        self.stage = stage
        super().__init__(stage)


def directory(path):
    need(path.is_absolute() and ".." not in path.parts, "local absolute folder required")
    p = safe_path(path)
    need(p.resolve() == p and p.is_dir(), "folder not confirmed")
    if os.name == "nt":
        need(re.fullmatch(r"[A-Za-z]:\\", p.anchor) and windows_api().drive(p.anchor) in (2, 3),
             "local disk required")
    return p


def stamp(st):
    # All comparisons here are pathname snapshots; archive/sidecar handles are
    # independently verified by the strict #359 parser using native identities.
    return (st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def inventory(path):
    p = directory(path)
    parent = stamp(p.lstat())
    entries = {}
    groups = {}
    with os.scandir(p) as listing:
        for index, entry in enumerate(listing, 1):
            need(index <= MAX_DIRECTORY_ENTRIES, "directory bound")
            if not entry.name.casefold().startswith("alpha-"):
                continue  # unrelated files are not read
            m = NAME.fullmatch(entry.name)
            need(m is not None, "ambiguous alpha filename")
            base, suffix = m.groups()
            need(suffix != ".partial", "unfinished backup present")
            member = safe_path(p / entry.name)
            st = member.lstat()
            need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, "non-regular backup member")
            need(0 < st.st_size <= (4096 if suffix else MAX_ARCHIVE), "backup member size")
            entries[entry.name] = stamp(st)
            groups.setdefault(base, set()).add(suffix)
    need(stamp(directory(p).lstat()) == parent, "backup folder changed")
    need(groups and all(s == {None, ".sha256"} for s in groups.values()), "incomplete backup pair")
    # Use actual archive last-write timestamp, not the random file suffix.
    # Refuse equal latest timestamps rather than selecting arbitrarily.
    ranked = sorted(groups, key=lambda a: entries[a][-2], reverse=True)
    latest = ranked[0]
    need(len(ranked) == 1 or entries[latest][-2] > entries[ranked[1]][-2], "latest backup ambiguous")
    # If filename time and observed modification order disagree, do not claim
    # that the most recently modified archive is the most recently created.
    need(all(latest[6:21] >= name[6:21] for name in ranked), "backup order ambiguous")
    return p, parent, entries, latest


def check_latest(path):
    try:
        before = inventory(path)
    except (OSError, ValueError, UnicodeError, RecursionError):
        raise CheckRefused("selection") from None
    try:
        report = verify_or_restore(before[0] / before[3])
    except (OSError, ValueError, TypeError, tarfile.TarError, UnicodeError, EOFError, RecursionError):
        raise CheckRefused("verification") from None
    try:
        need(inventory(path) == before, "selection changed during verification")
    except (OSError, ValueError, UnicodeError, RecursionError):
        raise CheckRefused("recheck") from None
    return report


def main():
    # The command is a local Windows convenience entrypoint. Tests use the
    # same check_latest function in disposable folders on Windows and Linux.
    try:
        need(os.name == "nt" and len(sys.argv) == 1, "Windows local entrypoint required")
        local = Path(os.environ["LOCALAPPDATA"])
        path = directory(local / "TLC-Campaign-Alpha" / "backups")
    except (OSError, KeyError, ValueError, UnicodeError, RecursionError):
        print(f"{PREFIX}_REFUSED stage=host")
        return 2
    try:
        result = check_latest(path)
    except CheckRefused as e:
        print(f"{PREFIX}_REFUSED stage={e.stage}")
        return 2
    print(f"{PREFIX}_PASS files={result['files']} bytes={result['bytes']} "
          "archive_integrity=1 lineage=0 restored=0 gameplay=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

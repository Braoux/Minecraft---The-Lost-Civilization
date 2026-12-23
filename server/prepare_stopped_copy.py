"""Private stopped-copy preparation. No CLI or promotion."""
import hashlib
import os
import stat
import types
from pathlib import Path

def load_comparator():
    path = Path(__file__).absolute().with_name("compare_stopped_tree.py")
    if path.resolve(strict=True) != path:
        raise ValueError("untrusted comparator module")
    for item in (path, *path.parents):
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("untrusted comparator module")
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= 65536:
        raise ValueError("untrusted comparator module")
    with path.open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) != info.st_size or hashlib.sha256(raw).hexdigest() != "0e6d3cb69b39cd2700cfcacf432c621ab643ef9621c83102ca3dd9efaeed0e79":
        raise ValueError("untrusted comparator module")
    module = types.ModuleType("_tlc376_pinned_tree")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


_comparator = load_comparator()
receipt, LEVEL_CAP, compare_tree = _comparator.guard, _comparator.LEVEL_CAP, _comparator.compare_tree

SCOPE = "stopped-restored-disposable-copy"


def canonical_existing(path):
    path = Path(os.path.abspath(path))
    receipt.ancestor_guard(path)
    resolved = path.resolve(strict=True)
    receipt.ancestor_guard(resolved)
    return resolved


def canonical_new(path):
    path = Path(os.path.abspath(path))
    parent = canonical_existing(path.parent)
    receipt.need(receipt.directory(parent))
    target = parent / path.name
    receipt.ancestor_guard(target, may_absent_leaf=True)
    receipt.need(path.name not in {"", ".", ".."} and not os.path.lexists(target)
                 and path.name.casefold() not in receipt.prior_names(parent))
    return target


def overlaps(first, second):
    a, b = str(first).casefold(), str(second).casefold()
    try:
        return os.path.commonpath((a, b)) in (a, b)
    except ValueError:  # distinct Windows drives
        return False


def prepare(archive, backup_receipt, destination, base_receipt, *, baseline_level, expected_baseline_sha256, expected_backup_receipt_sha256,
            expected_lineage, expected_release, expected_manifest_sha256, expected_pack_sha256):
    """Both source and destination must be under the caller's exclusive stopped-copy scope.

    Uses the adjacent independent comparator and an exact pinned #375 decoder.
    Caller pins an independent level.dat from the exact externally reviewed release manifest.
    Keep paths and receipts private.
    """
    receipt.need(all(receipt.hx(x) for x in (
        expected_backup_receipt_sha256, expected_manifest_sha256, expected_pack_sha256, expected_baseline_sha256)))
    archive, backup_receipt, baseline_level = map(canonical_existing, (archive, backup_receipt, baseline_level))
    destination, base_receipt = map(canonical_new, (destination, base_receipt))
    receipt.need(not overlaps(destination, base_receipt) and
                 all(not overlaps(out, source) for out in (destination, base_receipt)
                     for source in (archive, backup_receipt, receipt.sidecar_for(archive), baseline_level))
                 and all(not overlaps(baseline_level, source) for source in
                         (archive, backup_receipt, receipt.sidecar_for(archive))))
    receipt.need(baseline_level.name == "level.dat")
    baseline = receipt.small_read(baseline_level, LEVEL_CAP)
    receipt.need(receipt.digest(baseline[0]) == expected_baseline_sha256)
    raw, receipt_token = receipt.small_read(backup_receipt, receipt.MAX_RECEIPT)
    receipt.need(receipt.digest(raw) == expected_backup_receipt_sha256)
    value = receipt.verify_receipt_locally(backup_receipt, archive, receipt.exact_verify_tar)
    receipt.need(receipt.parse_receipt(raw) == value and value["lineage"] == expected_lineage
                 and value["release_version"] == expected_release
                 and value["release_manifest_sha256"] == expected_manifest_sha256
                 and value["pack_sha256"] == expected_pack_sha256)
    seal = receipt.inspect_backup(archive, value["archive_sha256"], archive.parent)
    _, restore = receipt.support()
    restored = restore.verify_or_restore(archive, destination=destination, expected=value["archive_sha256"])
    receipt.need(receipt.directory(destination) and not os.path.lexists(destination / "session.lock"))
    receipt.need(receipt.exact_verify_tar(archive, value["archive_sha256"]) is True)
    tree = compare_tree(archive=archive, world=destination, expected_archive_sha256=value["archive_sha256"],
                        baseline_level=baseline_level, expected_baseline_sha256=expected_baseline_sha256)
    receipt.need(type(tree) is dict and tree.keys() == {"world_tree_sha256", "files", "bytes"}
                 and receipt.hx(tree["world_tree_sha256"])
                 and type(tree["files"]) is int and type(tree["bytes"]) is int
                 and tree["files"] == restored["files"] and tree["bytes"] == restored["bytes"])
    # Recompare at the publication boundary. Exclusive caller ownership still mandatory;
    # neither tree reads nor exclusive name creation make this an atomic world CAS.
    final_tree = compare_tree(archive=archive, world=destination, expected_archive_sha256=value["archive_sha256"],
                              baseline_level=baseline_level, expected_baseline_sha256=expected_baseline_sha256)
    receipt.need(final_tree == tree)
    receipt.need(receipt.inspect_backup(archive, value["archive_sha256"], archive.parent) == seal
                 and receipt.small_read(backup_receipt, receipt.MAX_RECEIPT) == (raw, receipt_token)
                 and receipt.small_read(baseline_level, LEVEL_CAP) == baseline
                 and receipt.directory(destination) and not os.path.lexists(destination / "session.lock"))
    base = {"schema": 1, "source_lineage": expected_lineage, "source_release": expected_release,
            "base_pack_sha256": expected_pack_sha256, "world_tree_sha256": tree["world_tree_sha256"],
            "copy_scope": SCOPE}
    receipt.publish(base_receipt, receipt.canonical(base))
    return {"status": "stopped-copy-prepared", "base_receipt_created": True,
            "placement_authorized": False}

"""Private read-only pre-promotion comparison of an exact #376 base receipt
with a newly and independently receipted closed backup (#372).

No CLI, extraction, world/volume access, Docker, network, update, promotion
or signature claim. A match concerns two opaque receipted trees, not the
current host or an atomic source revision CAS. Trust caller's exclusive local
custody and independently pinned receipts/observed stopped epoch.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import types

COMPARATOR_SHA = "0e6d3cb69b39cd2700cfcacf432c621ab643ef9621c83102ca3dd9efaeed0e79"
SCOPE = "stopped-restored-disposable-copy"
BASE_FIELDS = {"schema", "source_lineage", "source_release", "base_pack_sha256",
               "world_tree_sha256", "copy_scope"}
PRIVATE_WORLD_PARTS = {"world", "playerdata", "advancements", "stats", "region",
                       "entities", "poi", "session.lock", "datapacks"}


def need(ok):
    if not ok:
        raise ValueError("closed base revision comparison refused")


def _stamp(st):
    need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and type(st.st_ino) is int and st.st_ino > 0
         and not getattr(st, "st_file_attributes", 0) & 0x400
         and 0 < st.st_size <= 65536)
    return (st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_size,
            st.st_mtime_ns, st.st_ctime_ns)


def _load_comparator():
    """Execute only the existing exact #376 comparator bytes. That module
    retains its own pinned #372/#359/world helper chain. Do not repin old
    source or import an unverified/cached substitute."""
    path = Path(__file__).absolute().with_name("compare_stopped_tree.py")
    if os.name == "nt":
        need(re.fullmatch(r"[A-Za-z]:\\", path.anchor))
    need(path.resolve(strict=True) == path)
    for part in (path, *path.parents):
        st = part.lstat()
        need(not stat.S_ISLNK(st.st_mode)
             and not getattr(st, "st_file_attributes", 0) & 0x400)
    before = _stamp(path.lstat())
    if os.name == "posix":
        need(hasattr(os, "O_NOFOLLOW"))
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0))
        try:
            stream = os.fdopen(fd, "rb")
        except Exception:
            os.close(fd)
            raise
    else:
        need(os.name == "nt")
        stream = path.open("rb")  # code bytes only, exact pinned digest
    with stream:
        if os.name == "posix":
            need(_stamp(os.fstat(stream.fileno())) == before)
        raw = stream.read(65537)
        if os.name == "posix":
            need(_stamp(os.fstat(stream.fileno())) == before)
        need(len(raw) == before[4] and _stamp(path.lstat()) == before
             and hashlib.sha256(raw).hexdigest() == COMPARATOR_SHA)
    module = types.ModuleType("_tlc_base_revision_exact_comparator")
    module.__file__ = str(path)
    need(module.__name__ not in sys.modules)
    sys.modules[module.__name__] = module
    try:
        exec(compile(raw, str(path), "exec"), module.__dict__)
    finally:
        del sys.modules[module.__name__]
    return module


def _local_file(path, guard, world, restore):
    """Only explicit canonical local archive and receipt file paths.
    Caller independently establishes a private local FS, never a world root.
    No symlink/reparse, network Windows drive, or known world data subpath."""
    path = Path(path)
    need(path.is_absolute() and ".." not in path.parts
         and not any(part.casefold() in PRIVATE_WORLD_PARTS for part in path.parts))
    if os.name == "nt":
        need(re.fullmatch(r"[A-Za-z]:\\", path.anchor)
             and restore.windows_api().drive(path.anchor) in (2, 3))
    else:
        need(os.name == "posix")
    # Apply the exact pinned portable-member name guard to each non-anchor
    # lexical component before resolution, including ADS, trailing dot/space
    # and DOS devices. Additional console-device and common 8.3 alias forms
    # are refused conservatively; this is not an exhaustive alias detector.
    parts = path.parts[1:]
    need(bool(parts) and not any(
        any(0xD800 <= ord(c) <= 0xDFFF for c in part)
        or re.fullmatch(r"CONIN\$|CONOUT\$", part.split(".")[0], re.I)
        or re.search(r"~[0-9]+(?:\.|$)", part) for part in parts))
    need(world.file_name("/".join(parts)) == list(parts))
    need(path.resolve(strict=True) == path)
    return guard.ancestor_guard(path)


def _base_value(raw, guard, expected_lineage, expected_release, expected_pack):
    """Exact canonical #376 base receipt shape, no added fields or recreated
    receipts. Uses same schema, scope/domain and JSON canonicalizer as the
    existing copy preparation and candidate pack code."""
    value = json.loads(raw, object_pairs_hook=guard.distinct)
    need(type(value) is dict and value.keys() == BASE_FIELDS
         and type(value["schema"]) is int and value["schema"] == 1
         and raw == guard.canonical(value)
         and value["source_lineage"] == expected_lineage
         and value["source_release"] == expected_release
         and value["base_pack_sha256"] == expected_pack
         and value["copy_scope"] == SCOPE
         and guard.hx(value["world_tree_sha256"]))
    return value


def compare_base_revision(*, base_receipt, fresh_archive, expected_base_receipt_sha256,
                          expected_fresh_receipt_sha256, expected_stopped_epoch_sha256,
                          expected_lineage, expected_release, expected_manifest_sha256,
                          expected_pack_sha256):
    """Trusted private owner API, not an automatic promotion step.

    Pin values must be independently retained for the exact prepared base and
    newly observed stopped backup/receipt, including the host's independently
    observed current stopped epoch. Neither filename, bytes of receipt alone,
    newest timestamp, digest copied from the same input, nor this comparison
    establish freshness, authenticity, ownership or atomicity. Output is
    aggregate only. Caller still holds the exact project lock over capture
    and later revalidation/promotion, never passes live world/player files.
    """
    try:
        comparator = _load_comparator()
        guard = comparator.guard
        need(all(guard.hx(x) for x in (expected_base_receipt_sha256,
                                     expected_fresh_receipt_sha256, expected_stopped_epoch_sha256,
                                     expected_manifest_sha256, expected_pack_sha256))
             and guard.matches(guard.LINEAGE, expected_lineage)
             and guard.matches(guard.VER, expected_release))
        world, restore = guard.support()
        source = Path(fresh_archive)
        need(guard.matches(guard.NAME, source.name))
        archive = _local_file(source, guard, world, restore)
        base_path = _local_file(base_receipt, guard, world, restore)
        need(base_path.suffix == ".json")
        fresh_path = _local_file(guard.receipt_for(archive), guard, world, restore)
        sidecar = _local_file(guard.sidecar_for(archive), guard, world, restore)
        chosen = (archive, base_path, fresh_path, sidecar)
        need(len({str(p).casefold() for p in chosen}) == len(chosen))

        base_raw, base_token = guard.small_read(base_path, guard.MAX_RECEIPT)
        need(guard.digest(base_raw) == expected_base_receipt_sha256)
        base = _base_value(base_raw, guard, expected_lineage, expected_release, expected_pack_sha256)
        fresh_raw, fresh_token = guard.small_read(fresh_path, guard.MAX_RECEIPT)
        need(guard.digest(fresh_raw) == expected_fresh_receipt_sha256)
        fresh = guard.parse_receipt(fresh_raw)
        need(fresh["lineage"] == expected_lineage and fresh["release_version"] == expected_release
             and fresh["release_manifest_sha256"] == expected_manifest_sha256
             and fresh["pack_sha256"] == expected_pack_sha256
             and fresh["closed_proof"]["epoch_sha256"] == expected_stopped_epoch_sha256
             and fresh["archive_name"] == archive.name)
        archive_sha = fresh["archive_sha256"]
        seal = guard.inspect_backup(archive, archive_sha, archive.parent)
        # Exact native verification in #372/#359 remains independent of the
        # subsequently observed opaque TAR tree. Refuse aliases as well.
        need(len({(v[0], v[1]) for v in (base_token, fresh_token, seal[0], seal[1])}) == 4)
        need(guard.verify_receipt_locally(fresh_path, archive, guard.exact_verify_tar) == fresh)
        tree, _opaque_level = comparator.tar_inventory(archive, archive_sha, restore)
        # Identical private tree commitment domain used in #376 and
        # add_candidate_pack; tar_inventory excludes only the canonical root
        # session.lock and hashes the remaining opaque files/types/paths.
        observed_commitment = guard.digest(
            b"TLC-RESTORED-TREE-V1\0" + guard.canonical(sorted(tree.items())))
        same = observed_commitment == base["world_tree_sha256"]
        # Re-read seals and exact independently pinned receipts after the full
        # comparison; no inference about freshness/currentness of live volume.
        need(guard.inspect_backup(archive, archive_sha, archive.parent) == seal
             and guard.small_read(base_path, guard.MAX_RECEIPT) == (base_raw, base_token)
             and guard.small_read(fresh_path, guard.MAX_RECEIPT) == (fresh_raw, fresh_token))
        return {"status": "same-receipted-tree" if same else "changed-receipted-tree",
                "same_opaque_tree": same,
                "live_source_verified": False, "promotion_authorized": False}
    except Exception:
        # Private paths, archive contents, digests and raw exceptions never
        # leave the owner, even on invalid input. No partial success returned.
        raise ValueError("closed base revision comparison refused") from None

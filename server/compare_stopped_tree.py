"""Exact opaque TAR/restored-tree comparison on an exclusively owned stopped copy."""
import hashlib
import os
from pathlib import Path
import stat
import sys
import tarfile
import types
import unicodedata
import zlib

def load_receipt():
    path = Path(__file__).absolute().with_name("alpha_backup_receipt.py")
    if path.resolve(strict=True) != path:
        raise ValueError("untrusted receipt module")
    for item in (path, *path.parents):
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("untrusted receipt module")
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= 65536:
        raise ValueError("untrusted receipt module")
    with path.open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) != info.st_size or hashlib.sha256(raw).hexdigest() != (
        "f215fe53ee7209101b13bb305ec82d9af0c4567c7dec1889d17e5b8be536313f"
    ):
        raise ValueError("untrusted receipt module")
    module = types.ModuleType("_tlc376_pinned_receipt")
    module.__file__ = str(path)
    if module.__name__ in sys.modules:
        raise ValueError("unexpected module collision")
    sys.modules[module.__name__] = module
    try:
        exec(compile(raw, str(path), "exec"), module.__dict__)
    finally:
        del sys.modules[module.__name__]
    return module


guard = load_receipt()

LEVEL_SHA = "173763384fc13e3135e4eed027b4e240f9becb419d7be97b04b5add364483718"
LEVEL_CAP = 4 * 1024**2
BLOCK = 1024 * 1024


def load_level():
    path = Path(__file__).absolute().with_name("compare_level_identity.py")
    raw = guard.support_bytes(path, LEVEL_SHA)
    module = types.ModuleType("_tlc376_pinned_level")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def state(info):
    guard.need(not getattr(info, "st_file_attributes", 0) & 0x400)
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns,
            info.st_mode, info.st_nlink)


def measure(stream, size, hold=False):
    digest = hashlib.sha256()
    remaining = size
    buffer = bytearray() if hold else None
    while remaining:
        block = stream.read(min(BLOCK, remaining))
        guard.need(bool(block))
        remaining -= len(block)
        digest.update(block)
        if buffer is not None:
            buffer.extend(block)
    guard.need(not stream.read(1))
    return digest.hexdigest(), bytes(buffer) if buffer is not None else None


def read_file(path, restore, bound, hold):
    before = guard.ancestor_guard(path).lstat()
    stamp = state(before)
    size = before.st_size
    guard.need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_ino > 0
               and 0 <= size <= bound and (not hold or 0 < size <= LEVEL_CAP))
    win = os.name == "nt"
    stream = restore.windows_api().open(path) if win else guard.posix_open(path)
    with stream:
        if win:
            native = restore.windows_api().snapshot(stream)
            guard.need(native[2] == size)
            restore.windows_unchanged(path, before, stream, native)
        else:
            guard.need(state(os.fstat(stream.fileno())) == stamp)
        digest, raw = measure(stream, size, hold)
        if win:
            restore.windows_unchanged(path, before, stream, native)
        else:
            guard.need(state(os.fstat(stream.fileno())) == stamp)
    guard.need(state(guard.ancestor_guard(path).lstat()) == stamp)
    return (size, digest), stamp, raw


def inventory(world, backup, restore):
    paths, fingerprints, folded = {}, {}, {}
    root = state(guard.ancestor_guard(world).lstat())
    guard.need(stat.S_ISDIR(root[5]))
    budget, total_entries, level_raw = restore.MAX_ARCHIVE, 0, None

    def visit(directory, parts):
        nonlocal budget, total_entries, level_raw
        guard.need(len(parts) <= 63)
        stamp = state(guard.ancestor_guard(directory).lstat())
        guard.need(stat.S_ISDIR(stamp[5]))
        with os.scandir(directory) as rows:
            for row in rows:
                total_entries += 1
                guard.need(total_entries < restore.MAX_ENTRIES)
                relative = "/".join((*parts, row.name))
                backup.file_name("world/" + relative)
                guard.need(relative.split("/")[0].casefold() != "session.lock")
                key = unicodedata.normalize("NFC", relative).casefold()
                guard.need(key not in folded)
                folded[key] = relative
                info = row.stat(follow_symlinks=False)
                path = directory / row.name
                if stat.S_ISDIR(info.st_mode):
                    paths[relative] = ("directory",)
                    visit(path, (*parts, row.name))
                else:
                    value, fingerprints[relative], raw = read_file(path, restore, budget, relative == "level.dat")
                    budget -= value[0]
                    paths[relative] = ("file", *value)
                    if relative == "level.dat":
                        level_raw = raw
        guard.need(state(guard.ancestor_guard(directory).lstat()) == stamp)
        fingerprints["/".join(parts)] = stamp

    visit(world, ())
    guard.need(level_raw is not None and fingerprints[""] == root)
    return paths, fingerprints, level_raw


def tar_inventory(archive, expected, restore):
    path, before = restore.regular(archive)
    guard.need(0 < before.st_size <= restore.MAX_ARCHIVE and before.st_size % 512 == 0)
    with restore.open_source(path) as stream:
        win = os.name == "nt"
        stamp = restore.windows_api().snapshot(stream) if win else None
        def unchanged():
            if win:
                guard.need(stamp[2] == before.st_size)
                restore.windows_unchanged(path, before, stream, stamp)
            else:
                guard.need(restore.identity(os.fstat(stream.fileno())) == restore.identity(before)
                           and restore.identity(path.lstat()) == restore.identity(before))
        unchanged()
        guard.need(restore.hash_file(stream) == (before.st_size, expected))
        restore.raw_preflight(stream, before.st_size)
        paths, level_raw = {}, None
        with tarfile.open(fileobj=stream, mode="r:") as archive_reader:
            members = restore.scan(archive_reader, stream, before.st_size)
            for name, member in members.items():
                if name in {"world", "world/session.lock"}:
                    continue
                relative = name[len("world/"):]
                parts = relative.split("/")
                for end in range(1, len(parts)):
                    paths.setdefault("/".join(parts[:end]), ("directory",))
                if member.isdir():
                    paths[relative] = ("directory",)
                    continue
                hold = relative == "level.dat"
                guard.need(not hold or 0 < member.size <= LEVEL_CAP)
                content = archive_reader.extractfile(member)
                guard.need(content is not None)
                with content:
                    digest, raw = measure(content, member.size, hold)
                paths[relative] = ("file", member.size, digest)
                if hold:
                    level_raw = raw
        guard.need(restore.hash_file(stream) == (before.st_size, expected))
        unchanged()
        guard.need(restore.read_sidecar(path) == expected and level_raw is not None)
    return paths, level_raw


def _compare_tree(*, archive, world, expected_archive_sha256, baseline_level, expected_baseline_sha256):
    guard.need(guard.hx(expected_archive_sha256) and guard.hx(expected_baseline_sha256))
    baseline = guard.small_read(baseline_level, LEVEL_CAP)
    guard.need(guard.digest(baseline[0]) == expected_baseline_sha256)
    backup, restore = guard.support()
    world = guard.ancestor_guard(Path(world))
    observed = inventory(world, backup, restore)
    expected, tar_level = tar_inventory(archive, expected_archive_sha256, restore)
    guard.need(observed[0] == expected)
    level = load_level()
    guard.need(level.decode(tar_level) == level.decode(observed[2]))
    baseline_result = level.compare(baseline_level, world / "level.dat")
    observations = baseline_result["observations_equal"]
    guard.need(baseline_result["status"] == "MATCH" and baseline_result["generation_consistent"] is True
               and observations.keys() == {"data_version", "seed", "dimensions", "worldgen_settings", "spawn"}
               and all(value is True for value in observations.values())
               and guard.small_read(baseline_level, LEVEL_CAP) == baseline)
    guard.need(inventory(world, backup, restore) == observed)
    files = [value for value in expected.values() if value[0] == "file"]
    commitment = guard.digest(b"TLC-RESTORED-TREE-V1\0" + guard.canonical(sorted(expected.items())))
    return {"world_tree_sha256": commitment, "files": len(files), "bytes": sum(row[1] for row in files)}

def compare_tree(*, archive, world, expected_archive_sha256, baseline_level, expected_baseline_sha256):
    try:
        return _compare_tree(archive=archive, world=world, expected_archive_sha256=expected_archive_sha256,
                             baseline_level=baseline_level, expected_baseline_sha256=expected_baseline_sha256)
    except (ValueError, OSError, tarfile.TarError, RecursionError, zlib.error):
        raise ValueError("restored tree comparison refused") from None

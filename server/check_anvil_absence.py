"""Offline inspection of selected Overworld Anvil slots, never an editor."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

from alpha_tar_restore import windows_api, windows_unchanged

LAYERS = ("region", "entities", "poi")
SECTOR = 4096
MAX_CHUNKS = 512
MAX_BYTES = 128 * 1024 * 1024
MAX_FILES = 96


def reparse(info):
    return bool(getattr(info,"st_file_attributes",0) & getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0x400))


def checked(path, directory=False, missing=False):
    for parent in reversed(path.parents):
        info=parent.lstat()
        if reparse(info) or not stat.S_ISDIR(info.st_mode):
            raise ValueError("unsafe-parent")
    try:
        info = path.lstat()
    except FileNotFoundError:
        if missing:
            return None
        raise
    if reparse(info):
        raise ValueError("unsafe-reparse")
    if directory:
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError("unsafe-directory")
    elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("unsafe-file")
    return info


def absent(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return
    raise ValueError("lock-or-sidecar-present")


def fingerprint(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_nlink


def read_region(path, limit):
    initial = checked(path, missing=True)
    if initial is None:
        return None, b"", 0
    if not 2 * SECTOR <= initial.st_size <= limit or initial.st_size % SECTOR:
        raise ValueError("region-size-or-budget")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    # Windows path st_ctime may represent creation while fstat reports ChangeTime.
    # Use the measured same-API Win32 handle identity guard from #359.
    win = os.name == "nt"
    stream = windows_api().open(path) if win else os.fdopen(os.open(path, flags), "rb")
    with stream:
        if win:
            native = windows_api().snapshot(stream)
            if native[2] != initial.st_size:
                raise ValueError("source-changed")
            windows_unchanged(path, initial, stream, native)
        else:
            opened=os.fstat(stream.fileno())
            if reparse(opened) or fingerprint(opened) != fingerprint(initial):
                raise ValueError("source-changed")
        header = stream.read(2 * SECTOR)
        digest = hashlib.sha256(header)
        remaining = initial.st_size - len(header)
        while remaining:
            block = stream.read(min(remaining, 1024 * 1024))
            if not block:
                raise ValueError("source-changed")
            digest.update(block)
            remaining -= len(block)
        if stream.read(1):
            raise ValueError("source-changed")
        if win:
            windows_unchanged(path, initial, stream, native)
        else:
            after=os.fstat(stream.fileno())
            if reparse(after) or fingerprint(after) != fingerprint(initial):
                raise ValueError("source-changed")
    if len(header) != 2 * SECTOR or fingerprint(checked(path)) != fingerprint(initial):
        raise ValueError("source-changed")
    return (fingerprint(initial), digest.hexdigest()), header, initial.st_size


def occupied_slots(header, size):
    occupied, ranges = set(), []
    for slot in range(1024):
        offset = slot * 4
        value = int.from_bytes(header[offset:offset + 4], "big")
        timestamp = int.from_bytes(header[SECTOR + offset:SECTOR + offset + 4], "big")
        if bool(value) != bool(timestamp):
            raise ValueError("orphan-location-or-timestamp")
        if not value:
            continue
        start, count = value >> 8, value & 255
        if start < 2 or not count or start + count > size // SECTOR:
            raise ValueError("invalid-location")
        ranges.append((start, start + count))
        occupied.add(slot)
    ranges.sort()
    if any(left[1] > right[0] for left, right in zip(ranges, ranges[1:])):
        raise ValueError("overlapping-sectors")
    return occupied


def selection(request):
    if type(request) is not dict or set(request) != {"chunks", "halo"}:
        raise ValueError("request-shape")
    chunks, halo = request["chunks"], request["halo"]
    if type(halo) is not int or not 0 <= halo <= 4 or type(chunks) is not list or not 1 <= len(chunks) <= 64:
        raise ValueError("selection-limit")
    chosen = set()
    for pair in chunks:
        if type(pair) is not list or len(pair) != 2 or not all(type(v) is int and abs(v) <= 1_875_000 - halo for v in pair):
            raise ValueError("chunk-coordinate")
        x, z = pair
        chosen.update((nx, nz) for nx in range(x - halo, x + halo + 1)
                      for nz in range(z - halo, z + halo + 1))
        if len(chosen) > MAX_CHUNKS:
            raise ValueError("selection-limit")
    return sorted(chosen)


def verify(world, request, *, _between=None):
    world = Path(os.path.abspath(world))
    checked(world, directory=True)
    checked(world / "level.dat")  # Check the directory marker, never decode it.
    absent(world / "session.lock")
    chunks = selection(request)
    grouped = {}
    for x, z in chunks:
        grouped.setdefault((x // 32, z // 32), set()).add((z % 32) * 32 + x % 32)
    if len(grouped) * len(LAYERS) > MAX_FILES:
        raise ValueError("region-count-limit")

    def snapshot():
        remaining = MAX_BYTES
        root_marker=(fingerprint(checked(world,directory=True)),fingerprint(checked(world/"level.dat")))
        directories=[]
        fingerprints, count = [], 0
        for layer in LAYERS:
            directory = world / layer
            info=checked(directory, directory=True, missing=True)
            directories.append((layer,fingerprint(info) if info else None))
            if info is None:
                fingerprints.extend((layer, rx, rz, None) for rx, rz in sorted(grouped))
                continue
            for x, z in chunks:
                absent(directory / f"c.{x}.{z}.mcc")
            for (rx, rz), slots in sorted(grouped.items()):
                path = directory / f"r.{rx}.{rz}.mca"
                entry, header, size = read_region(path, remaining)
                remaining -= size
                fingerprints.append((layer, rx, rz, entry))
                if entry is not None:
                    count += len(occupied_slots(header, size) & slots)
        absent(world / "session.lock")
        return fingerprints, count, root_marker, directories

    before, count, markers, dirs = snapshot()
    if _between is not None:
        _between()  # Test seam only; never exposed in CLI.
    after, count_after, markers_after, dirs_after = snapshot()
    if before != after or count != count_after or markers != markers_after or dirs != dirs_after:
        raise ValueError("source-changed")
    # Hash only selected coordinates plus hashes of touched region files, never paths or OS metadata.
    evidence = [chunks, [(layer,info is not None) for layer,info in dirs], [(layer, rx, rz, entry[1] if entry else None) for layer, rx, rz, entry in before]]
    return {"selected_chunks": len(chunks), "occupied_slots": count, "layers": len(LAYERS),
            "status": "occupied" if count else "absent",
            "control_sha256": hashlib.sha256(json.dumps(evidence, separators=(",", ":")).encode()).hexdigest(),
            "placement_authorized": False}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate-field")
        result[key] = value
    return result


def main():
    if len(sys.argv) != 2:
        print("usage: python3 check_anvil_absence.py WORLD_COPY < selection.json", file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.buffer.read(8193)
        if len(raw) > 8192:
            raise ValueError("input-limit")
        result = verify(sys.argv[1], json.loads(raw, object_pairs_hook=unique_object))
    except (ValueError, OSError, RecursionError):
        print("inspection refused: unsafe, malformed, changed or outside limits", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return int(result["occupied_slots"] != 0)


if __name__ == "__main__":
    sys.exit(main())

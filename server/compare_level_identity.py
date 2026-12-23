"""Read-only consistency comparison for two closed Minecraft 0.3.5 alpha saves."""
import argparse
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import sys
import types
import zlib

CAP = 4 * 1024**2
ITEMS = 500_000


def require(ok):
    if not ok:
        raise ValueError("invalid or unstable level.dat")


RECEIPT_SHA256 = "f215fe53ee7209101b13bb305ec82d9af0c4567c7dec1889d17e5b8be536313f"


@lru_cache(maxsize=1)
def _load_receipt():
    # Fixed adjacent code only; verify exact bytes before execution, as receipt
    # itself does with its two native helper pins. World data never uses Path.open.
    candidate = Path(__file__).absolute().with_name("alpha_backup_receipt.py")
    require(candidate.resolve(strict=True) == candidate)
    for part in (candidate, *candidate.parents):
        info = part.lstat()
        require(not stat.S_ISLNK(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400)
    info = candidate.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= 65536)
    with candidate.open("rb") as stream:
        raw = stream.read(65537)
    require(len(raw) == info.st_size and hashlib.sha256(raw).hexdigest() == RECEIPT_SHA256)
    module = types.ModuleType("_tlc375_receipt_pinned")
    module.__file__ = str(candidate)
    require(module.__name__ not in sys.modules)
    sys.modules[module.__name__] = module
    try:
        exec(compile(raw, str(candidate), "exec"), module.__dict__)
    finally:
        del sys.modules[module.__name__]
    return module


def _snapshot_windows(path):
    path = Path(path).absolute()
    require(path.name == "level.dat" and ".." not in path.parts)
    raw, receipt_token = _load_receipt().small_read(path, CAP)
    require(type(receipt_token) is tuple and len(receipt_token) == 8)
    native = receipt_token[-1]
    require(type(native) is tuple and len(native) == 8 and
            type(native[0]) is int and type(native[1]) is bytes and len(native[1]) == 16 and any(native[1])
            and type(raw) is bytes and 0 < len(raw) == native[2] <= CAP)
    return native[:2], receipt_token, raw


def snapshot(path):
    if os.name == "nt":
        return _snapshot_windows(path)
    require(os.name == "posix")
    return _snapshot_posix(path)


def _snapshot_posix(path):
    """Walk parent descriptors without following links; return stat identities and bytes."""
    path = Path(path).absolute()
    require(path.name == "level.dat" and ".." not in path.parts)
    def identity(info):
        return info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    parents = []
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
            info = os.fstat(fd)
            parents.append((info.st_dev, info.st_ino))
        before = os.stat(path.name, dir_fd=fd, follow_symlinks=False)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and 0 < before.st_size <= CAP)
        file_fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        with os.fdopen(file_fd, "rb") as stream:
            stamp = identity(before)
            require(identity(os.fstat(stream.fileno())) == stamp)
            raw = stream.read(CAP + 1)
            require(len(raw) == before.st_size and identity(os.fstat(stream.fileno())) == stamp
                    and identity(os.stat(path.name, dir_fd=fd, follow_symlinks=False)) == stamp)
        return stamp[:2], (tuple(parents), stamp), raw
    finally:
        os.close(fd)


def decode(payload):
    zipped = zlib.decompressobj(31)
    raw = zipped.decompress(payload, CAP + 1)
    require(0 < len(raw) <= CAP and zipped.eof and not zipped.unused_data and not zipped.unconsumed_tail)
    pos = count = 0

    def take(n):
        nonlocal pos
        require(0 <= n <= len(raw) - pos)
        result = raw[pos:pos+n]
        pos += n
        return result

    def number(fmt):
        return struct.unpack(">" + fmt, take(struct.calcsize(fmt)))[0]

    def string():
        # This conservative UTF-8 subset does not guess alternate/modified encodings.
        encoded = take(number("H"))
        require(b"\0" not in encoded and all(byte < 0xf0 for byte in encoded))
        return encoded.decode("utf-8", "strict")

    def read(kind, depth):
        nonlocal count
        count += 1
        require(count <= ITEMS and depth <= 64)
        if kind in range(1, 7):
            item = take((1, 2, 4, 8, 4, 8)[kind - 1])
        elif kind == 8:
            item = string()
        elif kind == 9:
            child, length = number("B"), number("i")
            require(0 <= length <= ITEMS-count and (child in range(1, 13) or child == length == 0))
            item = child, tuple(read(child, depth + 1) for _ in range(length))
        elif kind == 10:
            item = {}
            while (child := number("B")) != 0:
                require(child in range(1, 13))
                key = string()
                require(key not in item)
                item[key] = read(child, depth + 1)
        elif kind in (7, 11, 12):
            length = number("i")
            require(0 <= length <= ITEMS)
            item = take(length * {7: 1, 11: 4, 12: 8}[kind])
        else:
            require(False)
        return kind, item

    require(number("B") == 10)
    root_name = string()
    require(root_name == "")
    _, root = read(10, 0)
    require(pos == len(raw))

    def tag(container, name, kind):
        actual, item = container.get(name, (None, None))
        require(actual == kind)
        return item

    data = tag(root, "Data", 10)
    version = tag(data, "DataVersion", 3)
    world = tag(data, "WorldGenSettings", 10)
    seed = tag(world, "seed", 4)
    dimensions = tag(world, "dimensions", 10)
    require("minecraft:overworld" in dimensions and all(
        value[0] == 10 and value[1].get("generator", (None,))[0] == 10 for value in dimensions.values()))
    spawn = tuple(tag(data, key, kind) for key, kind in
                  (("SpawnX", 3), ("SpawnY", 3), ("SpawnZ", 3), ("SpawnAngle", 5)))
    return version, seed, dimensions, world, spawn


def compare(first, second):
    a0, b0 = snapshot(first), snapshot(second)
    require(a0[0] != b0[0])  # Same object is not two independent observations.
    a, b = decode(a0[2]), decode(b0[2])
    require(snapshot(first) == a0 and snapshot(second) == b0)
    fields = dict(zip(("data_version", "seed", "dimensions", "worldgen_settings", "spawn"),
                      (x == y for x, y in zip(a, b))))
    generation = all(fields[key] for key in fields if key != "spawn")
    return {"status": "MATCH" if generation and fields["spawn"] else "HOLD",
            "generation_consistent": generation, "observations_equal": fields}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first")
    parser.add_argument("second")
    args = parser.parse_args()
    try:
        result = compare(args.first, args.second)
    except (OSError, ValueError, zlib.error, NotImplementedError, AttributeError):
        result = {"status": "HOLD", "reason": "invalid-or-unstable-input"}
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "MATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())

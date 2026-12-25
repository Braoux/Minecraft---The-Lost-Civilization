"""Owner-side exact receipt check for a bounded, single-layer STORED ZIP.

This program cannot authorize publication, decide what is a spoiler, prove
recipient identity, inspect a world, execute or distribute anything.
"""
import argparse
import hashlib
import json
import os
from pathlib import PurePosixPath
import re
import stat
import struct
import sys
import zlib

MAX_RECEIPT = 128 << 10
MAX_ZIP = 8 << 20
MAX_MEMBER = 2 << 20
MAX_MEMBERS = 128
HEX = re.compile(r"[a-f0-9]{64}")
SEGMENT = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,95}")
AUDIENCES = {"public-synthetic", "client-common", "server-controlled", "author-private"}
# This is a conservative staging-path refusal, never proof that an allowed
# directory is outside every possible world. Owner review remains required.
FORBIDDEN_PATH_PARTS = {"world", "world_nether", "world_the_end", "saves", "datapacks",
                        "playerdata", "advancements", "stats", "region", "entities", "poi",
                        "session.lock", ".git", ".ssh", ".codex", ".aws"}
FORBIDDEN_ROOTS = {"proc", "dev", "sys", "run", "etc"}
WINDOWS_RESERVED = {"con", "prn", "aux", "nul",
                    *("com" + str(i) for i in range(1, 10)),
                    *("lpt" + str(i) for i in range(1, 10))}
# V1 intentionally refuses containers in a container. A leaf still needs
# independent semantic inspection; this list is NOT a spoiler detector.
LEAF_SUFFIXES = {".json", ".mcmeta", ".nbt", ".txt", ".md"}
PK_MAGIC = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
SUCCESS = '{"ok":true,"archive_matches":true,"publication_authorized":false,"content_reviewed":false,"installed":false}'
REFUSAL = '{"ok":false,"archive_matches":false,"publication_authorized":false,"content_reviewed":false,"installed":false}'


def require(ok):
    if not ok:
        raise ValueError("handoff refused")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def hex64(value):
    return type(value) is str and HEX.fullmatch(value) is not None


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result)
        result[key] = value
    return result


def shape(obj, fields):
    require(type(obj) is dict and obj.keys() == set(fields.split()))


def canonical_path(raw):
    require(type(raw) is str and 0 < len(raw) <= 1024
            and all(ord(c) >= 32 and ord(c) != 127 for c in raw))
    path = PurePosixPath(raw)
    require(path.is_absolute() and path.root == "/" and str(path) == raw
            and len(path.parts) >= 3 and len(path.parts) <= 32
            and path.parts[1].casefold() not in FORBIDDEN_ROOTS
            and all(SEGMENT.fullmatch(p) and p.casefold() not in FORBIDDEN_PATH_PARTS
                    and not p.endswith(".") for p in path.parts[1:])
            and path.suffix == ".zip")
    return path


def member_name(raw):
    require(type(raw) is str and 0 < len(raw) <= 240 and raw.isascii())
    parts = raw.split("/")
    require(1 <= len(parts) <= 12 and all(SEGMENT.fullmatch(p)
            and not p.endswith(".") and p.split(".", 1)[0].casefold() not in WINDOWS_RESERVED
            for p in parts))
    require(PurePosixPath(raw).suffix.lower() in LEAF_SUFFIXES)
    return raw


def receipt(raw, expected_pin, audience, destination, artifact):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_RECEIPT
            and hex64(expected_pin) and digest(raw) == expected_pin
            and type(audience) is str and audience in AUDIENCES and hex64(destination))
    obj = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=pairs,
                     parse_constant=lambda _: require(False))
    shape(obj, "schema kind audience destination_receipt_sha256 artifact_path artifact_size artifact_sha256 members")
    require(type(obj["schema"]) is int and obj["schema"] == 1
            and obj["kind"] == "stored-zip-leaf-v1"
            and obj["audience"] == audience and obj["destination_receipt_sha256"] == destination
            and canonical_path(obj["artifact_path"]) == canonical_path(artifact)
            and type(obj["artifact_size"]) is int and 22 <= obj["artifact_size"] <= MAX_ZIP
            and hex64(obj["artifact_sha256"]))
    members = obj["members"]
    require(type(members) is list and 1 <= len(members) <= MAX_MEMBERS)
    expected = {}
    folded = set()
    actual_prefixes = {}
    total = 0
    for member in members:
        shape(member, "path size sha256")
        name = member_name(member["path"])
        require(name.casefold() not in folded and type(member["size"]) is int
                and 0 <= member["size"] <= MAX_MEMBER and hex64(member["sha256"]))
        folded.add(name.casefold())
        parts = name.split("/")
        for i in range(1, len(parts) + 1):
            prefix = "/".join(parts[:i])
            require(actual_prefixes.setdefault(prefix.casefold(), prefix) == prefix)
        expected[name] = (member["size"], member["sha256"])
        total += member["size"]
        require(total <= MAX_ZIP)
    require(list(expected) == sorted(expected))
    # No file can also be the ancestor of another file (alias on extraction).
    for name in folded:
        parts = name.split("/")
        require(all("/".join(parts[:i]) not in folded for i in range(1, len(parts))))
    return obj, expected


def mark(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_nlink,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def read_exact(path, size, expected_hash):
    """No scan, extraction, following aliases or reading any other file."""
    require(os.name == "posix" and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY")
            and hasattr(os, "O_NONBLOCK") and hasattr(os, "O_CLOEXEC"))
    components = canonical_path(path).parts[1:]
    dirs = []
    fd = None
    dflags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC

    def chain_unchanged():
        for i, component in enumerate(components[:-1]):
            actual = os.stat(component, dir_fd=dirs[i], follow_symlinks=False)
            held = os.fstat(dirs[i + 1])
            require(stat.S_ISDIR(actual.st_mode) and os.path.samestat(actual, held))

    try:
        dirs.append(os.open("/", dflags))
        for component in components[:-1]:
            dirs.append(os.open(component, dflags, dir_fd=dirs[-1]))
        parent = os.fstat(dirs[-1])
        require(stat.S_ISDIR(parent.st_mode) and parent.st_uid == os.getuid()
                and parent.st_mode & 0o077 == 0)
        chain_unchanged()
        # Refuse non-regular/special/link before opening it at all. The
        # owner is required to hold the private staging scope exclusive;
        # fstat below independently checks the exact opened inode.
        declared = os.stat(components[-1], dir_fd=dirs[-1], follow_symlinks=False)
        require(stat.S_ISREG(declared.st_mode) and declared.st_nlink == 1
                and declared.st_uid == os.getuid() and declared.st_mode & 0o077 == 0
                and declared.st_size == size)
        fd = os.open(components[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                     dir_fd=dirs[-1])
        before = os.fstat(fd)
        require(mark(before) == mark(declared) and stat.S_ISREG(before.st_mode)
                and before.st_nlink == 1 and before.st_uid == os.getuid()
                and before.st_mode & 0o077 == 0 and before.st_size == size
                and os.path.samestat(before, os.stat(components[-1], dir_fd=dirs[-1], follow_symlinks=False)))
        # Hold the exact descriptor throughout; size and bytes are bounded by
        # the independently pinned receipt, not by ZIP headers.
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(size + 1)
        require(len(raw) == size and digest(raw) == expected_hash
                and mark(before) == mark(os.fstat(fd))
                and mark(before) == mark(os.stat(components[-1], dir_fd=dirs[-1], follow_symlinks=False))
                and mark(parent) == mark(os.fstat(dirs[-1])))
        chain_unchanged()
        return raw
    finally:
        if fd is not None:
            os.close(fd)
        for directory in reversed(dirs):
            os.close(directory)


def verify_zip(raw, expected):
    """Strict ZIP32/STORED only, exact extents and member bytes, no ZIP readers
    with permissive trailer/prefix handling, decompressors or extraction."""
    require(type(raw) is bytes and 22 <= len(raw) <= MAX_ZIP)
    end = len(raw) - 22
    sig, disk, cd_disk, here, total, cd_size, cd_start, comment = struct.unpack_from("<4s4H2LH", raw, end)
    require(sig == b"PK\x05\x06" and disk == cd_disk == comment == 0
            and here == total == len(expected) and 1 <= total <= MAX_MEMBERS
            and 0 < cd_start <= end and cd_size == end - cd_start)
    central = cd_start
    records = []
    names = set()
    for _ in range(total):
        require(central <= end - 46)
        (sig, made, version, flags, method, stamp, date, crc, compressed, length,
         name_len, extra_len, comment_len, disk_start, internal_attr, external_attr,
         local) = struct.unpack_from("<4s6H3L5H2L", raw, central)
        require(sig == b"PK\x01\x02" and method == 0 and flags in (0, 0x800)
                and 10 <= version <= 20 and extra_len == comment_len == disk_start == 0
                and compressed == length <= MAX_MEMBER
                and 1 <= name_len <= 240 and central + 46 + name_len <= end
                and stat.S_IFMT(external_attr >> 16) in (0, stat.S_IFREG)
                and not (external_attr & 0x18) and 0 <= local < cd_start)
        name_raw = raw[central + 46:central + 46 + name_len]
        name = member_name(name_raw.decode("ascii", "strict"))
        require(name in expected and name not in names and expected[name][0] == length)
        names.add(name)
        records.append((local, name_raw, name, version, flags, stamp, date, crc, length))
        central += 46 + name_len
    require(central == end and names == set(expected))
    offset = 0
    for local, name_raw, name, version, flags, stamp, date, crc, length in sorted(records):
        require(local == offset and local <= cd_start - 30)
        (sig, lv, lf, method, ls, ld, lc, compressed, uncompressed,
         name_len, extra_len) = struct.unpack_from("<4s5H3L2H", raw, local)
        require(sig == b"PK\x03\x04" and (lv, lf, method, ls, ld, lc, compressed, uncompressed)
                == (version, flags, 0, stamp, date, crc, length, length)
                and name_len == len(name_raw) and extra_len == 0)
        start = local + 30 + name_len
        require(start <= cd_start and length <= cd_start - start
                and raw[local + 30:start] == name_raw)
        content = raw[start:start + length]
        require(not any(magic in content for magic in PK_MAGIC)
                and zlib.crc32(content) == crc and digest(content) == expected[name][1])
        offset = start + length
    # Reject hidden local records, prefixes, gaps, overlap, trailers, comments,
    # split archives, zip64 and alternate local/central member names.
    require(offset == cd_start)


class QuietParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("handoff refused")


def main():
    parser = QuietParser(description="Check owner-reviewed ZIP receipt; no publication authorization.",
                         allow_abbrev=False)
    parser.add_argument("--receipt-sha256", required=True)
    parser.add_argument("--audience", required=True)
    parser.add_argument("--destination-receipt-sha256", required=True)
    parser.add_argument("--artifact", required=True)
    args = parser.parse_args()
    raw = sys.stdin.buffer.read(MAX_RECEIPT + 1)
    manifest, expected = receipt(raw, args.receipt_sha256, args.audience,
                                 args.destination_receipt_sha256, args.artifact)
    artifact = read_exact(args.artifact, manifest["artifact_size"], manifest["artifact_sha256"])
    verify_zip(artifact, expected)
    print(SUCCESS)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (Exception, KeyboardInterrupt):
        # Never echo exception text, receipt, path, digest, member or audience.
        print(REFUSAL, file=sys.stderr)
        raise SystemExit(2)

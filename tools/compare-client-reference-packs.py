"""Plan changes between two independently pinned, reference-only TLC mrpacks.

No download, unpack, installation, instance/account inspection, data mutation,
server, Minecraft execution or proof of artifact/engine compatibility.
Unsupported ZIP layouts, overrides, and manifests refuse; never auto-promote.
"""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import zlib

MAX_PACK = 1 << 20
MAX_INDEX = 256 << 10
MAX_FILES = 256
MAX_JAR = 512 << 20
INDEX = b"modrinth.index.json"
HEX64 = re.compile(r"[0-9a-f]{64}")
HEX40 = re.compile(r"[0-9a-f]{40}")
HEX128 = re.compile(r"[0-9a-f]{128}")
JAR = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+\-]{0,150}\.jar")
VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+\-]{0,63}")
DOWNLOAD = re.compile(r"https://cdn\.modrinth\.com/data/[A-Za-z0-9]{8}/versions/[A-Za-z0-9]{8}/([^/?#]+)")
SIDES = ("client", "server")
ENV = {"required", "optional", "unsupported"}
RESERVED = {"con", "prn", "aux", "nul",
            *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}
LOCAL = struct.Struct("<4s5H3I2H")
CENTRAL = struct.Struct("<4s6H3I5H2I")
EOCD = struct.Struct("<4s4H2IH")


def require(ok):
    if not ok:
        raise ValueError("reference refused")


def exact_hex(value, pattern):
    return type(value) is str and pattern.fullmatch(value) is not None


def regular(st):
    # The explicit input is a single local pack; no traversal or archive
    # extraction. Windows reparse points and symlinks are refused.
    return stat.S_ISREG(st.st_mode) and not (
        getattr(st, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    )


def identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def read_pinned(path, pin):
    require(exact_hex(pin, HEX64))
    path = Path(path)
    require(path.suffix.lower() == ".mrpack")
    before = path.lstat()
    require(regular(before) and 0 < before.st_size <= MAX_PACK)
    # O_NONBLOCK avoids hanging if a FIFO replaces a regular file
    # between lstat and open; fstat and the expected digest still decide.
    flags = (os.O_RDONLY | getattr(os, "O_BINARY", 0)
             | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        require(regular(opened) and identity(opened) == identity(before))
        raw = stream.read(MAX_PACK + 1)
        require(len(raw) == before.st_size <= MAX_PACK)
        require(identity(os.fstat(stream.fileno())) == identity(before))
    after = path.lstat()
    require(regular(after) and identity(after) == identity(before))
    require(hmac.compare_digest(hashlib.sha256(raw).hexdigest(), pin))
    return raw


def unique_pairs(items):
    result = {}
    for key, value in items:
        require(key not in result)
        result[key] = value
    return result


def no_constant(_value):
    raise ValueError("reference refused")


def single_stored_index(raw):
    """Precisely one canonical STORED member; no extra regions, hidden ZIP
    members, descriptors, attributes for symlinks, comments, or trailing data.
    Deliberately excludes compressed/override/ZIP64 packs, even if legitimate.
    """
    require(LOCAL.size + CENTRAL.size + EOCD.size < len(raw) <= MAX_PACK)
    sig, disk, cd_disk, disk_count, count, cd_size, cd_offset, comment = EOCD.unpack_from(raw, len(raw)-EOCD.size)
    require(sig == b"PK\x05\x06" and disk == cd_disk == comment == 0
            and disk_count == count == 1
            and cd_offset + cd_size == len(raw)-EOCD.size
            and cd_size == CENTRAL.size + len(INDEX))
    lsig, needed, flags, method, _time, _date, crc, packed, size, name_len, extra_len = LOCAL.unpack_from(raw)
    require(lsig == b"PK\x03\x04" and 10 <= needed <= 20
            and flags in (0, 0x800) and method == 0 and packed == size
            and 0 < size <= MAX_INDEX and name_len == len(INDEX) and extra_len == 0)
    start = LOCAL.size + name_len
    require(raw[LOCAL.size:start] == INDEX and start + size == cd_offset)
    csig, _made, cneeded, cflags, cmethod, ctime, cdate, ccrc, cpacked, csize, cn, ce, cc, disk_start, _internal, attrs, offset = CENTRAL.unpack_from(raw, cd_offset)
    require(csig == b"PK\x01\x02" and cneeded == needed and cflags == flags
            and cmethod == method and ctime == _time and cdate == _date
            and ccrc == crc and cpacked == packed and csize == size
            and cn == name_len and ce == cc == disk_start == offset == 0)
    # Unix external mode may be unset for canonical Python ZIP members;
    # reject nonregular file types, DOS directory and DOS reparse bit.
    require(stat.S_IFMT(attrs >> 16) in (0, stat.S_IFREG)
            and not attrs & (0x10 | 0x400))
    require(raw[cd_offset+CENTRAL.size:cd_offset+cd_size] == INDEX)
    data = raw[start:cd_offset]
    require(zlib.crc32(data) & 0xFFFFFFFF == crc)
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_pairs, parse_constant=no_constant)


def short_string(value, maximum):
    return type(value) is str and 0 < len(value) <= maximum and all(ord(c) >= 0x20 for c in value)


def checked_index(index):
    require(type(index) is dict)
    required = {"formatVersion", "game", "versionId", "name", "dependencies", "files"}
    require(required <= set(index) <= required | {"summary"})
    require(type(index["formatVersion"]) is int and index["formatVersion"] == 1
            and index["game"] == "minecraft"
            and short_string(index["name"], 128)
            and short_string(index["versionId"], 80))
    if "summary" in index:
        require(type(index["summary"]) is str and len(index["summary"]) <= 4096)
    runtime = index["dependencies"]
    require(type(runtime) is dict and set(runtime) == {"minecraft", "neoforge"}
            and all(type(v) is str and VERSION.fullmatch(v) for v in runtime.values()))
    files = index["files"]
    require(type(files) is list and 0 < len(files) <= MAX_FILES)
    artifacts = {}
    names = set()
    content_pins = set()
    for entry in files:
        require(type(entry) is dict and set(entry) == {"path", "hashes", "env", "downloads", "fileSize"})
        path = entry["path"]
        require(type(path) is str and path.startswith("mods/"))
        name = path[5:]
        require(JAR.fullmatch(name) and name.split(".")[0].casefold() not in RESERVED
                and path.casefold() not in names)
        names.add(path.casefold())
        hashes = entry["hashes"]
        require(type(hashes) is dict and set(hashes) == {"sha1", "sha512"}
                and exact_hex(hashes["sha1"], HEX40) and exact_hex(hashes["sha512"], HEX128)
                and hashes["sha512"] not in content_pins)
        content_pins.add(hashes["sha512"])
        env = entry["env"]
        require(type(env) is dict and set(env) == set(SIDES)
                and all(type(v) is str and v in ENV for v in env.values())
                and any(v != "unsupported" for v in env.values()))
        downloads = entry["downloads"]
        require(type(downloads) is list and len(downloads) == 1 and type(downloads[0]) is str
                and len(downloads[0]) <= 512)
        match = DOWNLOAD.fullmatch(downloads[0])
        require(match is not None and match[1] in (name, name.replace("+", "%2B")))
        require(type(entry["fileSize"]) is int and 0 < entry["fileSize"] <= MAX_JAR)
        artifacts[path] = (hashes["sha1"], hashes["sha512"], entry["fileSize"],
                           env["client"], env["server"], downloads[0])
    return runtime, artifacts


def delta(old, new):
    common = set(old) & set(new)
    return {"added": len(set(new) - set(old)),
            "removed": len(set(old) - set(new)),
            "changed": sum(old[k] != new[k] for k in common),
            "unchanged": sum(old[k] == new[k] for k in common)}


def side_view(artifacts, side):
    # Side applicability is explicit metadata, not resolution of actual mods.
    pos = 3 if side == "client" else 4
    return {path: (v[0], v[1], v[2], v[pos], v[5])
            for path, v in artifacts.items() if v[pos] != "unsupported"}


def compare(old_raw, new_raw):
    old_index = single_stored_index(old_raw)
    new_index = single_stored_index(new_raw)
    old_runtime, old = checked_index(old_index)
    new_runtime, new = checked_index(new_index)
    runtime_changed = old_runtime != new_runtime
    client = delta(side_view(old, "client"), side_view(new, "client"))
    server = delta(side_view(old, "server"), side_view(new, "server"))
    client_changed = any(client[k] for k in ("added", "removed", "changed"))
    server_changed = any(server[k] for k in ("added", "removed", "changed"))
    if runtime_changed or client_changed:
        decision = "separate_client_candidate_required"
    elif server_changed:
        decision = "server_reference_change_review_required"
    elif old == new:
        decision = "same_declared_reference_set"
    else:
        # Defensive: all effective entries should be represented by at
        # least one side; never infer installation safety from a discrepancy.
        decision = "review_required"
    return {"ok": True, "reference_indices_compared": True,
            "archive_bytes_identical": old_raw == new_raw,
            "runtime_changed": runtime_changed, "client_references": client,
            "server_references": server, "planning_signal": decision,
            "compatibility_proven": False, "installed": False,
            "promotion_authorized": False}


class PrivateArgumentParser(argparse.ArgumentParser):
    def error(self, _message):
        # argparse's default diagnostics may echo a typed path or value.
        raise ValueError("reference refused")


def main():
    parser = PrivateArgumentParser(description=__doc__)
    parser.add_argument("--previous", required=True)
    parser.add_argument("--previous-sha256", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--candidate-sha256", required=True)
    try:
        args = parser.parse_args()
        old = read_pinned(args.previous, args.previous_sha256)
        new = read_pinned(args.candidate, args.candidate_sha256)
        out = compare(old, new)
    except (OSError, ValueError, UnicodeError, struct.error, TypeError, RecursionError):
        out = {"ok": False, "reference_indices_compared": False,
               "compatibility_proven": False, "installed": False,
               "promotion_authorized": False, "planning_signal": "reference_refused"}
    # Aggregate only: never print paths, names, versions, URLs, exception
    # contents or private metadata. The operator owns the two exact pins.
    print(json.dumps(out, sort_keys=True, separators=(",", ":")))
    return 0 if out["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())

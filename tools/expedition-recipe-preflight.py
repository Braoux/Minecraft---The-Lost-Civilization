"""Read-only, in-memory preflight for the exact five generic recipe resources.
No filesystem, world, extraction, mod loading, resource resolution or install.
The caller supplies independently approved SHA-256 pins and bytes; no authority
is established by this module. The result is limited to these simple archives.
"""
import hashlib
import io
import json
import re
import stat
import struct
import zipfile
import zlib

MAX_ARCHIVE = 262_144
MAX_EXPANDED = 262_144
MAX_MEMBERS = 64
MAX_REFS = 8
META = b'{"pack":{"description":"TLC - trousse expedition facultative v1","pack_format":48}}\n'
RECIPES = {
    "data/tlc_cartography/recipe/carnet_cartes.json": (1276, "2d456ebd117019dbe2eb4c8a62f2ef81d7755f36ffef6282cee3a53b2882e526"),
    "data/tlc_crew_maintenance/recipe/intervention.json": (1600, "3f14d905a257022db190646d567cb15802b82f1920e9ce83de4656ee1a790735"),
    "data/tlc_expedition_markers/recipe/detour.json": (586, "b25ea34eab4753c0a3ea12ceee8f2f581aee663d21a88984d4dfab99d1f66723"),
    "data/tlc_expedition_markers/recipe/return.json": (569, "43afc7a297a0ec8778431eb2ae9e90a982ce355cca2da2197490af53937f3f5a"),
    "data/tlc_expedition_markers/recipe/review.json": (569, "f30554ce9617e3dbaf2faf9d5965c2d0e4f3b47c3c5e0dfe781103819899c7d9"),
}
PIN = re.compile(r"[0-9a-f]{64}", re.ASCII)
RESOURCE = re.compile(
    r"data/[a-z0-9_.-]+/(?:recipe/[a-z0-9_./-]+\.json|structure/[a-z0-9_./-]+\.nbt)", re.ASCII
)

class Refusal(ValueError):
    """Fixed refusal marker; do not expose archive paths or parser messages."""


def require(condition):
    if not condition:
        raise Refusal("archive_or_scope_refused")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result)
        result[key] = value
    return result


def metadata(raw):
    require(len(raw) <= 8192)
    obj = json.loads(raw.decode("utf-8", errors="strict"), object_pairs_hook=pairs,
                     parse_constant=lambda _: require(False))
    require(type(obj) is dict and set(obj) == {"pack"})
    pack = obj["pack"]
    require(type(pack) is dict and set(pack) == {"description", "pack_format"})
    require(type(pack["pack_format"]) is int and pack["pack_format"] == 48)
    require(type(pack["description"]) is str and 0 < len(pack["description"]) <= 512
            and pack["description"].isprintable())


def resource_name(name):
    if name == "pack.mcmeta":
        return True
    return (len(name) <= 240 and RESOURCE.fullmatch(name) is not None
            and all(part not in ("", ".", "..") for part in name.split("/")))


def read_simple_pack(blob, expected_sha):
    """Inspect explicit bytes only; refuse unknown ZIP/pack features."""
    require(type(blob) is bytes and 22 <= len(blob) <= MAX_ARCHIVE)
    require(type(expected_sha) is str and PIN.fullmatch(expected_sha) is not None
            and digest(blob) == expected_sha)
    try:
        # Exact unspanned ZIP32 with no prefix/trailer/comment. No data descriptors,
        # ZIP64, extra fields, explicit directories, encryption, or overlays.
        eo = len(blob) - 22
        sig, disk, disk_cd, n_local, n_total, size, offset, comment = struct.unpack_from(
            "<I4H2IH", blob, eo)
        require(sig == 0x06054B50 and disk == disk_cd == comment == 0
                and n_local == n_total and 2 <= n_total <= MAX_MEMBERS
                and offset + size == eo and 0 < offset < eo)
        # Parse central records ourselves before asking zipfile to index them.
        # A tolerant central-directory parser must not normalize/truncate names
        # or permit a per-entry disk start, ZIP64 sentinel or hidden extra field.
        records = []
        cursor = offset
        for _ in range(n_total):
            require(cursor <= eo - 46)
            rec = struct.unpack_from("<I6H3I5H2I", blob, cursor)
            (signature, made, needed, flags, method, stamp, date, crc, compressed,
             expanded, n, extra, comment_len, disk_start, internal, external, pos) = rec
            require(signature == 0x02014B50 and needed in (10, 20)
                    and flags in (0, 0x800)
                    and method in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                    and disk_start == extra == comment_len == 0
                    and 0 < compressed <= MAX_ARCHIVE and 0 < expanded <= MAX_EXPANDED
                    and 0 <= pos <= offset - 30 and 0 < n <= 240
                    and cursor + 46 + n <= eo)
            name = blob[cursor + 46:cursor + 46 + n].decode("ascii", errors="strict")
            require(resource_name(name))
            records.append((name, made, needed, flags, method, stamp, date, crc,
                            compressed, expanded, internal, external, pos))
            cursor += 46 + n
        require(cursor == eo)
        files = {}
        intervals = []
        payloads = []
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            entries = archive.infolist()
            require(len(entries) == n_total and not archive.comment)
            names = [entry.filename for entry in entries]
            require(len(set(names)) == len(names)
                    and all(resource_name(name) for name in names)
                    and "pack.mcmeta" in names)
            require(sum(entry.file_size for entry in entries) <= MAX_EXPANDED)
            for entry, rec in zip(entries, records):
                (name, made, needed, flags, method, stamp, date, crc, compressed,
                 expanded, internal, external, pos) = rec
                require(entry.filename == name
                        and entry.create_system == (made >> 8)
                        and entry.create_version == (made & 0xFF)
                        and entry.extract_version == needed and entry.reserved == 0
                        and entry.flag_bits == flags and entry.compress_type == method
                        and entry.CRC == crc and entry.compress_size == compressed
                        and entry.file_size == expanded and entry.internal_attr == internal
                        and entry.external_attr == external and entry.header_offset == pos)
                mode = (entry.external_attr >> 16) & 0xFFFF
                require(entry.orig_filename == entry.filename and not entry.is_dir()
                        and stat.S_IFMT(mode) in (0, stat.S_IFREG)
                        and not (entry.external_attr & 0x10) and entry.volume == 0
                        and entry.flag_bits in (0, 0x800)
                        and entry.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                        and not entry.extra and not entry.comment
                        and 0 < entry.file_size <= MAX_EXPANDED
                        and 0 < entry.compress_size <= MAX_ARCHIVE)
                pos = entry.header_offset
                require(type(pos) is int and 0 <= pos <= offset - 30)
                head = struct.unpack_from("<I5H3I2H", blob, pos)
                (local_sig, local_needed, local_flags, local_method, local_stamp,
                 local_date, local_crc, local_compressed, local_expanded, n, extra) = head
                name_raw = entry.filename.encode("ascii")
                require(local_sig == 0x04034B50 and local_needed == needed
                        and local_flags == flags and local_method == method
                        and local_stamp == stamp and local_date == date
                        and local_crc == crc and local_compressed == compressed
                        and local_expanded == expanded and extra == 0 and n == len(name_raw)
                        and blob[pos + 30:pos + 30 + n] == name_raw)
                finish = pos + 30 + n + compressed
                require(finish <= offset)
                intervals.append((pos, finish))
                payloads.append((entry, pos + 30 + n, finish))
            stop = 0
            for start, finish in sorted(intervals):
                require(start == stop and finish > start)
                stop = finish
            require(stop == offset)
            for entry, start, finish in payloads:
                # Decode only after complete metadata and total expanded-size bound.
                encoded = blob[start:finish]
                if entry.compress_type == zipfile.ZIP_STORED:
                    raw = encoded
                else:
                    decoder = zlib.decompressobj(-15)
                    raw = decoder.decompress(encoded, entry.file_size + 1)
                    require(decoder.eof and not decoder.unconsumed_tail
                            and not decoder.unused_data)
                require(len(raw) == entry.file_size
                        and zlib.crc32(raw) == entry.CRC)
                files[entry.filename] = raw
        metadata(files["pack.mcmeta"])
        return files
    except Refusal:
        raise
    except (OSError, EOFError, ValueError, UnicodeError, RuntimeError,
            RecursionError, NotImplementedError, struct.error, zipfile.BadZipFile, zlib.error):
        raise Refusal("archive_or_scope_refused") from None


def inspect(candidate_bytes, candidate_sha256, references):
    """References: tuple of 1–8 (bytes, independently supplied SHA-256) pairs.
    Exact recipe-kit resources only; aggregate comparisons, not a resolution order.
    """
    require(type(references) is tuple and 1 <= len(references) <= MAX_REFS)
    candidate = read_simple_pack(candidate_bytes, candidate_sha256)
    require(set(candidate) == set(RECIPES) | {"pack.mcmeta"}
            and candidate["pack.mcmeta"] == META)
    for name, (size, sha) in RECIPES.items():
        require(len(candidate[name]) == size and digest(candidate[name]) == sha)
    seen_pins = set()
    observed = {}
    identical = different = 0
    affected = set()
    for ref in references:
        require(type(ref) is tuple and len(ref) == 2 and type(ref[1]) is str
                and ref[1] not in seen_pins)
        files = read_simple_pack(*ref)
        seen_pins.add(ref[1])
        for name, raw in files.items():
            if name == "pack.mcmeta":
                continue
            observed.setdefault(name, []).append(digest(raw))
            if name in RECIPES:
                affected.add(name)
                if raw == candidate[name]:
                    identical += 1
                else:
                    different += 1
    duplicate_paths = sum(len(hashes) > 1 for hashes in observed.values())
    divergent_paths = sum(len(set(hashes)) > 1 for hashes in observed.values())
    state = ("DIFFERING_CANDIDATE_RESOURCE_HOLD" if different else
             "BASELINE_DUPLICATE_RESOURCE_HOLD" if duplicate_paths else
             "IDENTICAL_OVERLAP_DO_NOT_STACK" if identical else
             "NO_MATCH_IN_SUPPLIED_ARCHIVES")
    return {"schema": 1, "candidate_resources": len(RECIPES),
            "reference_archives": len(references),
            "reference_distinct_resources": len(observed),
            "candidate_overlapping_paths": len(affected),
            "identical_occurrences": identical, "different_occurrences": different,
            "baseline_duplicate_paths": duplicate_paths,
            "baseline_divergent_paths": divergent_paths,
            "state": state, "external_coverage": "UNKNOWN",
            "install_authorized": False}

"""Private structural preflight of an additive author catalogue revision.

No snapshot, world, handler lookup, migration, resource pack or activation.
The owner independently selects and anchors both source and compiled catalogs.
"""
import hashlib
import os
from pathlib import Path
import re
import stat
import struct
import types

COMPILER_SHA256 = "316657e0c33cd239b499fae2a20e6de66e0baa7eba8ee7b35829486d7f2e3193"
PIN = re.compile(r"[0-9a-f]{64}")
MAX_BYTES = 131072
MAX_NODES = 64
MAGIC = "TLC-CAMPAIGN-CATALOG-1"


def need(ok):
    if not ok:
        raise ValueError("campaign extension preview refused")


def _stamp(info):
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
         and not getattr(info, "st_file_attributes", 0) & 0x400
         and type(info.st_ino) is int and info.st_ino > 0
         and 0 < info.st_size <= 65536)
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_mode, info.st_nlink)


def _compiler():
    # Trusted checkout and custody still required. Execute exact pinned code
    # bytes only; no supplied path, source program, CLI or extra read.
    path = Path(__file__).absolute().with_name("compile-campaign-catalog.py")
    need(path.resolve(strict=True) == path)
    for item in (path, *path.parents):
        info = item.lstat()
        need(not stat.S_ISLNK(info.st_mode)
             and not getattr(info, "st_file_attributes", 0) & 0x400)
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
        stream = path.open("rb")
    with stream:
        if os.name == "posix":
            need(_stamp(os.fstat(stream.fileno())) == before)
        raw = stream.read(65537)
        if os.name == "posix":
            need(_stamp(os.fstat(stream.fileno())) == before)
        need(len(raw) == before[2] and _stamp(path.lstat()) == before
             and hashlib.sha256(raw).hexdigest() == COMPILER_SHA256)
    module = types.ModuleType("_tlc_extension_pinned_compiler")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def _pinned(data, expected):
    return (type(data) is bytes and 0 < len(data) <= MAX_BYTES
            and type(expected) is str and PIN.fullmatch(expected) is not None
            and hashlib.sha256(data).hexdigest() == expected)


def _canonical_index(raw):
    """Read the exact output of the historical pinned compiler, not arbitrary
    client-supplied binary. Compare old rule byte slices in canonical format;
    no alternate parsing of author semantics, no snapshot decode/replay.
    """
    need(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES)
    pos = 0

    def take(size):
        nonlocal pos
        need(type(size) is int and 0 <= size <= len(raw)-pos)
        out = raw[pos:pos+size]
        pos += size
        return out

    def integer(low, high):
        value = struct.unpack(">i", take(4))[0]
        need(low <= value <= high)
        return value

    def token():
        size = struct.unpack(">H", take(2))[0]
        need(0 < size <= 64)
        return take(size).decode("ascii")

    def tokens(low, high):
        values = [token() for _ in range(integer(low, high))]
        need(len(set(values)) == len(values))
        return values

    need(token() == MAGIC)
    revision = integer(1, 2147483647)
    witnesses = set(tokens(0, MAX_NODES))
    effects = set(tokens(0, MAX_NODES))
    rules = {}
    for _ in range(integer(1, MAX_NODES)):
        start = pos
        event = token()
        need(event not in rules)
        token()  # effect
        integer(1, 16)
        for _ in range(integer(1, 8)):
            tokens(0, 8)
        tokens(1, 8)
        rules[event] = raw[start:pos]
    need(pos == len(raw))
    return revision, witnesses, effects, rules


def compare_extension(old_source, next_source, *, expected_old_source,
                      expected_next_source, expected_old_catalog,
                      expected_next_catalog):
    """Mirror only the structural additive predicates of CampaignFacts.migrate.

    Both sources and canonical binary identities must be independently pinned
    by the future owner. No snapshot read or rewrite, no handler authority.
    """
    try:
        need(_pinned(old_source, expected_old_source)
             and _pinned(next_source, expected_next_source))
        compiler = _compiler()
        old_binary = compiler.compile_catalog(old_source)
        next_binary = compiler.compile_catalog(next_source)
        need(_pinned(old_binary, expected_old_catalog)
             and _pinned(next_binary, expected_next_catalog))
        old_revision, old_witnesses, old_effects, old_rules = _canonical_index(old_binary)
        next_revision, next_witnesses, next_effects, next_rules = _canonical_index(next_binary)
        revision = old_revision < 2147483647 and next_revision == old_revision+1
        witnesses = old_witnesses <= next_witnesses
        effects = old_effects <= next_effects
        rules = all(next_rules.get(key) == value for key, value in old_rules.items())
        status = "additive-structure-candidate" if revision and witnesses and effects and rules else "non-additive-structure"
        result = dict(schema="tlc-catalog-extension-preview-v1",status=status,
                      revision_step=revision,previous_witnesses_preserved=witnesses,
                      previous_effects_preserved=effects,previous_rules_preserved=rules,
                      migration_authorized=False)
        if status=="additive-structure-candidate":
            result.update(added_witnesses=len(next_witnesses-old_witnesses),
                          added_effect_keys=len(next_effects-old_effects),
                          added_rules=len(next_rules.keys()-old_rules.keys()))
            if not any(result[k] for k in ("added_witnesses","added_effect_keys","added_rules")):
                result["status"]="revision-only-structure-candidate"
        return result
    except Exception:
        raise ValueError("campaign extension preview refused") from None

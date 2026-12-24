"""Produce private item-stack JSON templates for optional written documents.

This is not a datapack, loot table, recipe, command or server installation.
Texts must be approved independently, and no document is delivered to players.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import unicodedata
import zipfile

HEX = re.compile(r"[0-9a-f]{64}")
KEY = re.compile(r"doc_[a-z0-9_]{1,32}")
MAX_INPUT = 64 * 1024
MAX_OUTPUT = 128 * 1024


def require(ok):
    if not ok:
        raise ValueError("author documents refused")


def pairs(value):
    d = {}
    for key, v in value:
        require(key not in d)
        d[key] = v
    return d


def shape(obj, fields):
    require(type(obj) is dict and obj.keys() == set(fields.split()))


def plain(value, limit, *, lines=False):
    require(type(value) is str and 0 < len(value) <= limit and bool(value.strip()))
    require(all((c == "\n" and lines) or (unicodedata.category(c)[0] != "C"
                and unicodedata.category(c) not in {"Zl", "Zp"}) for c in value))
    require(value.count("\n") <= (10 if lines else 0))
    # UTF-16 code units conservatively bound presentation without claiming fit.
    require(len(value.encode("utf-16-le")) // 2 <= limit)
    return value


def encode(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def compile_templates(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_INPUT)
    obj = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=pairs,
                     parse_constant=lambda _: require(False))
    shape(obj, "schema documents")
    require(type(obj["schema"]) is int and obj["schema"] == 1)
    require(type(obj["documents"]) is list and 1 <= len(obj["documents"]) <= 12)
    files, seen = {}, set()
    count_pages = 0
    for document in obj["documents"]:
        shape(document, "key title pages")
        key = document["key"]
        require(type(key) is str and KEY.fullmatch(key) is not None and key not in seen)
        seen.add(key)
        title = plain(document["title"], 32)
        pages = document["pages"]
        require(type(pages) is list and 1 <= len(pages) <= 12)
        # Minecraft 1.21.1 predates the 1.21.5 text-component format change.
        # Written-book pages contain encoded JSON chat component strings.
        # Construct exactly one literal text node; never accept arbitrary JSON.
        raw_pages = [{"raw": json.dumps({"text": plain(page, 240, lines=True)},
                      ensure_ascii=False, separators=(",", ":"))} for page in pages]
        count_pages += len(pages)
        # These are reading copies without a historically attested author.
        # Empty author is explicit absence of attribution, not an invented person.
        item = {"id": "minecraft:written_book", "count": 1,
                "components": {"minecraft:written_book_content": {
                    "title": {"raw": title}, "author": "", "generation": 1,
                    "resolved": True, "pages": raw_pages}}}
        files[f"items/{key}.json"] = encode(item)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as archive:
        for path, data in sorted(files.items()):
            info = zipfile.ZipInfo(path, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_STORED)
    blob = out.getvalue()
    require(len(blob) <= MAX_OUTPUT)
    return blob, len(files), count_pages


class QuietParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("arguments refused")


def main():
    p = QuietParser(description="Create private, non-installable, literal written-book item templates.")
    p.add_argument("--source-sha256", required=True)
    args = p.parse_args()
    require(HEX.fullmatch(args.source_sha256) is not None)
    raw = sys.stdin.buffer.read(MAX_INPUT + 1)
    require(hashlib.sha256(raw).hexdigest() == args.source_sha256)
    blob, count, pages = compile_templates(raw)
    require(os.name == "posix")
    parent = Path(tempfile.mkdtemp(prefix="tlc-author-documents-", dir="/tmp")).absolute()
    require(parent.parent == Path("/tmp") and parent.resolve(strict=True) == parent)
    before = parent.lstat()
    require(stat.S_ISDIR(before.st_mode) and before.st_uid == os.getuid() and not before.st_mode & 0o077)
    target = parent / "candidate.zip"
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "wb") as stream:
        st = os.fstat(stream.fileno())
        require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == os.getuid()
                and not st.st_mode & 0o077 and os.path.samestat(st, target.lstat())
                and os.path.samestat(before, parent.lstat()))
        stream.write(blob)
        stream.flush()
        os.fsync(stream.fileno())
        require(os.path.samestat(st, target.lstat()) and os.path.samestat(before, parent.lstat()))
    print(f"TLC_AUTHOR_DOCUMENTS_BUILT documents={count} pages={pages} bytes={len(blob)} installed=0 stage={parent.name}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, UnicodeError, OSError, TypeError, RecursionError, OverflowError, zipfile.BadZipFile):
        print("TLC_AUTHOR_DOCUMENTS_REFUSED", file=sys.stderr)
        raise SystemExit(2)

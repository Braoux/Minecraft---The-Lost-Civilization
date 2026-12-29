#!/usr/bin/env python3
"""Compose explicitly chosen author photos into one private HOLD pack pair.

No screenshots, input paths, archive imports, network, installation, world
or player records. All supplied pixels need owner visual approval before
any future distribution; author choice is not publication permission.
"""
import argparse
import base64
import binascii
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import tempfile
import types
import zipfile
import zlib

COMPILER = "build-private-photo-variant.py"
COMPILER_SHA256 = "1145da88d7555993697f56d4cc8e09e9afc61ce1dd7ce72cb7e36e5c754dc10c"
MAX_PHOTOS = 8
MAX_PHOTO = 8 * 1024 * 1024
MAX_TOTAL = 16 * 1024 * 1024
MAX_INPUT = (MAX_TOTAL + 2) // 3 * 4 + 8192
MAX_TEXTURE = 64 * 1024
MAX_PACK = MAX_PHOTOS * (MAX_TEXTURE + 1024) + 4096
NAMESPACE = "tlc_photo_author"
OPAQUE = re.compile(r"photo_[0-9a-f]{16}")
DIGEST = re.compile(r"[0-9a-f]{64}")
PNG = b"\x89PNG\r\n\x1a\n"


def require(ok):
    if not ok:
        raise ValueError("private author album refused")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def exact_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def selection(raw, approved_sha):
    """Only finite exact stdin bytes and independently selected source digests.
    No automatic discovery, implicit deduplication, or globally fresh-ID proof.
    """
    require(type(raw) is bytes and 0 < len(raw) <= MAX_INPUT
            and type(approved_sha) is str and DIGEST.fullmatch(approved_sha)
            and sha(raw) == approved_sha)
    obj = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=exact_pairs,
                     parse_constant=lambda _: require(False))
    require(type(obj) is dict and obj.keys() == {"schema", "photos"}
            and type(obj["schema"]) is int and obj["schema"] == 1)
    photos = obj["photos"]
    require(type(photos) is list and 1 <= len(photos) <= MAX_PHOTOS)
    chosen = []
    slots, digests = set(), set()
    total = 0
    for part in photos:
        require(type(part) is dict and part.keys() == {"slot", "approved_source_sha256", "source_base64"})
        slot, digest, encoded = part["slot"], part["approved_source_sha256"], part["source_base64"]
        require(type(slot) is str and OPAQUE.fullmatch(slot)
                and type(digest) is str and DIGEST.fullmatch(digest)
                and slot not in slots and digest not in digests
                and type(encoded) is str and len(encoded) <= (MAX_PHOTO + 2) // 3 * 4)
        blob = base64.b64decode(encoded, validate=True)
        require(0 < len(blob) <= MAX_PHOTO and base64.b64encode(blob).decode("ascii") == encoded
                and sha(blob) == digest and blob.startswith(PNG))
        total += len(blob)
        require(total <= MAX_TOTAL)
        slots.add(slot)
        digests.add(digest)
        chosen.append((slot, digest, blob))
    return sorted(chosen, key=lambda x: x[0])


def load_compiler():
    """Exact trusted sibling source, not an arbitrary module or ZIP."""
    path = Path(__file__).absolute().parent / COMPILER
    require(path.resolve(strict=True) == path)
    for p in (path, *path.parents):
        require(not stat.S_ISLNK(p.lstat().st_mode))
    with path.open("rb") as stream:
        raw = stream.read(64 * 1024 + 1)
    require(len(raw) <= 64 * 1024 and sha(raw) == COMPILER_SHA256)
    module = types.ModuleType("tlc_private_photo_compiler")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def validate_texture(raw):
    """Structural check of expected trusted RGB output, not pixel privacy
    review. No ancillary metadata or arbitrary chunk, bounded inflate only.
    """
    require(type(raw) is bytes and 33 <= len(raw) <= MAX_TEXTURE and raw.startswith(PNG))
    pos, count, saw_header, saw_end = 8, 0, False, False
    data = []
    while pos < len(raw):
        require(pos + 12 <= len(raw) and not saw_end)
        length, kind = struct.unpack_from(">I4s", raw, pos)
        end = pos + 12 + length
        require(end <= len(raw))
        body = raw[pos + 8:end - 4]
        require(zlib.crc32(kind + body) & 0xffffffff == struct.unpack_from(">I", raw, end - 4)[0])
        count += 1
        require(count <= 64)
        if count == 1:
            require(kind == b"IHDR" and length == 13 and struct.unpack(">IIBBBBB", body) == (128,128,8,2,0,0,0))
            saw_header = True
        elif kind == b"IDAT":
            require(saw_header and not saw_end and length > 0)
            data.append(body)
        elif kind == b"IEND":
            require(length == 0 and data and end == len(raw))
            saw_end = True
        else:
            require(False)
        pos = end
    require(saw_end and pos == len(raw))
    size = 128 * (1 + 128 * 3)
    inflater = zlib.decompressobj()
    decoded = inflater.decompress(b"".join(data), size + 1)
    require(len(decoded) == size and inflater.eof and not inflater.unused_data and not inflater.unconsumed_tail
            and all(decoded[i] <= 4 for i in range(0,size,385)))


def pack(entries):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, value in sorted(entries.items()):
            info = zipfile.ZipInfo(name, (1980,1,1,0,0,0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            archive.writestr(info, value, compress_type=zipfile.ZIP_STORED)
    blob = output.getvalue()
    require(len(blob) <= MAX_PACK)
    return blob


def assemble(compiled, approved_sha):
    """Private internal pack assembly from trusted compiler outputs. No
    caller-provided ZIP or manifest accepted; never installs or publishes.
    """
    require(type(approved_sha) is str and DIGEST.fullmatch(approved_sha)
            and 1 <= len(compiled) <= MAX_PHOTOS)
    data = {"pack.mcmeta": canonical({"pack":{"pack_format":48,"description":"TLC — album auteur en attente"}})}
    resources = {"pack.mcmeta": canonical({"pack":{"pack_format":34,"description":"TLC — images auteur en attente"}})}
    rows, seen, digests = [], set(), set()
    total = 0
    for slot, digest, length, texture in sorted(compiled, key=lambda x:x[0]):
        require(type(slot) is str and OPAQUE.fullmatch(slot) and slot not in seen
                and type(digest) is str and DIGEST.fullmatch(digest) and digest not in digests
                and type(length) is int and 0 < length <= MAX_PHOTO)
        total += length
        require(total <= MAX_TOTAL)
        validate_texture(texture)
        seen.add(slot)
        digests.add(digest)
        ident = NAMESPACE + ":" + slot
        data["data/"+NAMESPACE+"/painting_variant/"+slot+".json"] = canonical({"width":1,"height":1,"asset_id":ident})
        resources["assets/"+NAMESPACE+"/textures/painting/"+slot+".png"] = texture
        rows.append({"variant":ident,"source_sha256":digest,"source_bytes":length,
                     "texture_sha256":sha(texture),"texture_bytes":len(texture),"texture_dimensions":[128,128]})
    outputs = {"tlc-photo-album-author-data.zip":pack(data),
               "tlc-photo-album-author-resources.zip":pack(resources)}
    metadata = {"schema":1,"status":"HOLD_AUTHOR_ONLY","not_installable":True,
                "placement_guard":"required and unavailable","selection_sha256":approved_sha,
                "compiler_sha256":COMPILER_SHA256,
                "visible_pixels":"not anonymized; owner visual approval required before any distribution",
                "photos":rows,"files":[{"name":name,"bytes":len(content),"sha256":sha(content)}
                                       for name,content in outputs.items()]}
    return outputs, canonical(metadata)


def compile_album(raw, approved_sha):
    chosen = selection(raw, approved_sha)
    compiler = load_compiler()
    # Existing exact conversion; no substitute provider on failure.
    compiled = [(slot,digest,len(blob),compiler.to_texture(blob)) for slot,digest,blob in chosen]
    return assemble(compiled, approved_sha)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("arguments refused")


def main():
    parser = Parser(description="Private author photo album; no placement.")
    parser.add_argument("--approved-selection-sha256",required=True)
    parser.add_argument("--acknowledge-visible-to-clients",action="store_true")
    args = parser.parse_args()
    require(os.name=="posix" and args.acknowledge_visible_to_clients)
    source = sys.stdin.buffer.read(MAX_INPUT+1)
    outputs, metadata = compile_album(source,args.approved_selection_sha256)
    os.umask(0o077)
    directory = Path(tempfile.mkdtemp(prefix="tlc-private-photo-album-",dir="/tmp")).absolute()
    before = directory.lstat()
    require(directory.parent==Path("/tmp") and directory.resolve(strict=True)==directory
            and stat.S_ISDIR(before.st_mode) and before.st_uid==os.getuid() and not before.st_mode&0o077)
    for name,value in list(outputs.items())+[("MANIFEST-PRIVATE.json",metadata)]:
        path=directory/name
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o600)
        with os.fdopen(fd,"wb") as stream:
            st=os.fstat(stream.fileno())
            require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==os.getuid()
                    and not st.st_mode&0o077 and os.path.samestat(st,path.lstat())
                    and os.path.samestat(before,directory.lstat()))
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
            require(os.path.samestat(st,path.lstat()) and os.path.samestat(before,directory.lstat()))
    print("TLC_PHOTO_ALBUM_AUTHOR_BUILT not_installable=1 stage="+directory.name)


if __name__=="__main__":
    try:
        main()
    except Exception:
        # Owner must inspect the explicitly selected input privately; no
        # traceback or input details, paths, raw pixels or secret IDs.
        print("TLC_PHOTO_ALBUM_AUTHOR_REFUSED",file=sys.stderr)
        raise SystemExit(2)

#!/usr/bin/env python3
"""Reproduce the exact published TLC Create laboratory ZIP, without executing Minecraft."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "lab/playable/releases/core-0.1.0-prequalification.json"
TEMPLATES = RELEASE.with_suffix("")
DESCRIPTOR_SHA = "debf3f918342a5c48bcb40114e920f2a080d5f837386f1987f0ae78d74146ed1"
SOURCE = "47f1ccef41931ca5ce7697ba2ba58a13bafc2396"
SUPPLEMENTS = {"Lancer-le-labo.cmd", "Arreter-le-labo.cmd", "LIRE-MOI.txt"}
PACK = "dist/tlc-lab-core.mrpack"
MAX_BYTES = 256 * 1024

def digest(data):
    return hashlib.sha256(data).hexdigest()

def need(value, message):
    if not value:
        raise ValueError(message)

def read_exact(root, name):
    parts = PurePosixPath(name).parts
    need(bool(re.fullmatch(r"[A-Za-z0-9._/-]+", name)) and not name.startswith("/")
         and all(p not in ("", ".", "..") for p in name.split("/")), "unsafe path")
    path = root
    for part in parts:
        path = path / part
        need(not path.is_symlink(), "symlink refused: " + name)
    need(path.is_file() and path.stat().st_size <= MAX_BYTES, "missing or oversized file: "+name)
    return path.read_bytes()

def make_pack(index_bytes):
    # Same reference-only ZIP algorithm reviewed in the pinned pack/build.py;
    # all inputs are hash-checked before packaging. No imports from the checkout.
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        member = zipfile.ZipInfo("modrinth.index.json")
        member.create_system = 3
        archive.writestr(member, json.dumps(json.loads(index_bytes), sort_keys=True, indent=2)+"\n")
    return output.getvalue()

def contents(source):
    raw = RELEASE.read_bytes()
    need(digest(raw) == DESCRIPTOR_SHA, "descriptor hash mismatch")
    d = json.loads(raw)
    need(d["source_commit"] == SOURCE and d["profile"] == "core" and d["zip_entries"] == 30, "release identity")
    expected = d["files"]
    need(len(expected) == 29 and all(re.fullmatch(r"[a-f0-9]{64}", s) for s in expected.values()), "manifest shape")
    result = {}
    for name in sorted(set(expected)-{PACK}):
        if name in SUPPLEMENTS:
            root = TEMPLATES
        elif name.startswith("lab/playable/") or name in {"pack/build.py","pack/core.index.json"}:
            root = source
        else:
            raise ValueError("unapproved member: "+name)
        data = read_exact(root, name)
        need(digest(data) == expected[name], "file hash mismatch: "+name)
        result[name] = data
    result[PACK] = make_pack(result["pack/core.index.json"])
    need(digest(result[PACK]) == expected[PACK], "reference pack mismatch")
    embedded = {k:v for k,v in d.items() if k not in {"human_result","zip_entries","zip_bytes","zip_sha256"}}
    result["LAB-RELEASE.json"] = (json.dumps(embedded, ensure_ascii=False, sort_keys=True, indent=2)+"\n").encode("utf-8")
    need(len(result) == d["zip_entries"], "entry count")
    return d,result

def archive_bytes(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name,data in sorted(files.items()):
            member = zipfile.ZipInfo(name)
            member.create_system = 3
            member.external_attr = 0o600<<16
            archive.writestr(member,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    return out.getvalue()

def verify_zip(blob, files):
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        names=archive.namelist()
        need(names == sorted(files) and len(names)==len(set(names)), "unexpected archive entries")
        need(archive.testzip() is None, "CRC mismatch")
        for name,data in files.items():
            need(archive.read(name)==data, "archive member mismatch: "+name)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="directory exported from the pinned source commit")
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out",type=Path,help="new ZIP; refuse existing destination or historical hash mismatch")
    mode.add_argument("--check-content",action="store_true",help="verify exact payload and archive round-trip; no binary equivalence claim")
    mode.add_argument("--verify-existing",type=Path,help="verify a previously delivered ZIP")
    args=parser.parse_args()
    d,files=contents(args.source.resolve())
    if args.verify_existing:
        need(args.verify_existing.stat().st_size==d["zip_bytes"],"historical ZIP size mismatch")
        blob=args.verify_existing.read_bytes()
    else:
        blob=archive_bytes(files)
    verify_zip(blob,files)
    exact=len(blob)==d["zip_bytes"] and digest(blob)==d["zip_sha256"]
    if not args.check_content:
        need(exact,"historical ZIP mismatch (compression/runtime); exact payload verified, no delivery")
    if args.out:
        with args.out.open("xb") as f:
            f.write(blob)
    print(json.dumps({"payload":"verified","entries":len(files),"historical_zip_exact":exact,"sha256":digest(blob)},sort_keys=True))
    return 0

if __name__=="__main__":
    try:
        raise SystemExit(main())
    except (ValueError,OSError,KeyError,zipfile.BadZipFile) as exc:
        print("REFUSED: "+str(exc),file=sys.stderr)
        raise SystemExit(2)
